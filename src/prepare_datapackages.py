import argparse
import json
import os
import re
from datetime import date
from http import HTTPStatus
from pathlib import Path

import requests
import yaml
from dpetl.load import lfs
from frictionless import Package, Schema

today = date.today()
year_input = os.environ.get('YEAR')
year = int(year_input) if year_input else today.year

# Packages whose fields don't keep the join from fields.yaml
REMOVE_JOIN = ('dados_aux_contratos', 'dados_classificadores', 'dados_ppo', 'dados_siad')

# Packages built by dpetl linktable: fields.yaml is not applied, since its
# constraints (e.g. required) don't hold in the linktable
SKIP_FIELDS = ('dados_roperacional',)

RAW_URL = 'https://raw.githubusercontent.com'
LFS_POINTER = b'version https://git-lfs.github.com/spec/v1'
LFS_MEDIATYPE = 'application/vnd.git-lfs+json'


def replace_placeholders(text, previous):
    """Replace {{date}}, {{yearN}} and {{current}} in a text."""
    text = text.replace('{{date}}', today.strftime('%Y-%m-%d'))
    text = re.sub(r'\{\{year(\d+)\}\}', lambda m: str(year + int(m.group(1))), text)
    return text.replace('{{current}}', 'previous' if previous else 'current')


def apply_fields(package, fields, match_by, previous, remove_join):
    """Replace the package fields with the ones in fields.yaml."""
    missing = []

    for resource in package.resources:
        schema = resource.schema.fields

        if previous:
            schema[:] = [field for field in schema if field.custom.get('previous', True)]

        for index, field in enumerate(schema):
            custom = dict(field.custom)

            if match_by == 'target':
                name = custom.get('target', field.name)
            else:
                name = field.name

            if name not in fields:
                if name not in missing:
                    missing.append(name)
                continue

            schema[index] = fields[name].to_copy(name=field.name)
            schema[index].custom.update(custom)

            if 'join' in custom:
                schema[index].custom['join'] = {**fields[name].custom.get('join', {}), **custom['join']}

            if match_by == 'name':
                for prop in ('anonymize', 'join', 'replace', 'compute'):
                    schema[index].custom.pop(prop, None)

        for field in schema:
            field.custom.pop('previous', None)
            if remove_join:
                field.custom.pop('join', None)

    return missing


def build_descriptors(source, output_name, match_by, fields):
    """Build datapackages/*/<output_name> from datapackages/*/<source>."""
    for descriptor in Path('datapackages').glob(f'*/{source}'):
        if descriptor.parent.name in SKIP_FIELDS:
            continue

        previous = year <= today.year - 5 and descriptor.parent.name == 'dados_siafi'
        remove_join = descriptor.parent.name in REMOVE_JOIN
        package = Package(descriptor)

        missing = apply_fields(package, fields, match_by, previous, remove_join)
        if missing:
            print(f'[WARNING] {descriptor}: {len(missing)} field name(s) '
                  f'not found in fields.yaml: {", ".join(missing)}')

        output = descriptor.parent / output_name
        if output.suffix == '.yaml':
            package.to_yaml(output)
        else:
            package.to_json(output)

        text = output.read_text(encoding='utf-8')
        output.write_text(replace_placeholders(text, previous), encoding='utf-8')


def pre_extract(fields):
    build_descriptors('raw_datapackage.yaml', 'datapackage.yaml', 'target', fields)


def pre_load(fields):
    build_descriptors('datapackage.json', 'datapackage.json', 'name', fields)


def get_published(owner, repo):
    """
    Return the repo and descriptor of the last published version of a
    package. Packages published for the next year (e.g. dados-ppo-{{year1}})
    only exist after their yearly update, so the previous year is tried
    when the repo is not found.
    """
    candidates = [repo]
    match = re.fullmatch(r'(.*-)(\d{4})', repo)
    if match:
        candidates.append(f'{match.group(1)}{int(match.group(2)) - 1}')

    for candidate in candidates:
        r = requests.get(f'{RAW_URL}/{owner}/{candidate}/HEAD/datapackage.json', timeout=60)
        if r.status_code == HTTPStatus.OK:
            return candidate, r.json()
        if r.status_code != HTTPStatus.NOT_FOUND:
            r.raise_for_status()

    raise SystemExit(f'[ERROR] No published package found in {owner}/{" or ".join(candidates)}.')


def lfs_download(pointer, endpoint, auth):
    """Download the content of an LFS pointer file from the LFS server."""
    oid = re.search(r'^oid sha256:([0-9a-f]{64})$', pointer, re.M).group(1)
    size = int(re.search(r'^size (\d+)$', pointer, re.M).group(1))

    r = requests.post(
        f'{endpoint}/objects/batch',
        json={'operation': 'download', 'transfers': ['basic'], 'objects': [{'oid': oid, 'size': size}]},
        headers={'Accept': LFS_MEDIATYPE, 'Content-Type': LFS_MEDIATYPE},
        auth=auth,
        timeout=60,
    )
    r.raise_for_status()
    obj = r.json()['objects'][0]

    if 'error' in obj:
        raise SystemExit(f'[ERROR] LFS object {oid}: {obj["error"].get("message")}')

    action = obj['actions']['download']
    headers = action.get('header', {})
    r = requests.get(action['href'], headers=headers, auth=lfs.transfer(endpoint, auth, action['href'], headers), timeout=600)
    r.raise_for_status()
    return r.content


def fetch_published(folder):
    """
    Download the last published version of a package that was not
    transformed in this run (e.g. dados_ppo, which only changes in
    September), so the linktable still has its data. The package keeps its
    local dpetl_linktable and is not loaded again.
    """
    local = yaml.safe_load((folder / 'datapackage.yaml').read_text(encoding='utf-8'))
    settings = local['dpetl_load']
    owner = settings['owner']

    repo, descriptor = get_published(owner, settings['repo'])
    print(f'[INFO] {folder.name} not transformed in this run: using the data published in {owner}/{repo}.')

    lfs_settings = settings.get('lfs')
    url = lfs_settings.get('url') if isinstance(lfs_settings, dict) else None
    endpoint = lfs.get_endpoint(url, owner, repo)
    auth = lfs.get_auth(url, None) if url else None

    for resource in descriptor['resources']:
        r = requests.get(f'{RAW_URL}/{owner}/{repo}/HEAD/{resource["path"]}', timeout=600)
        r.raise_for_status()
        content = r.content

        if content.startswith(LFS_POINTER):
            content = lfs_download(content.decode(), endpoint, auth)

        path = folder / resource['path']
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    descriptor['dpetl_linktable'] = local['dpetl_linktable']
    descriptor['dpetl_load'] = False

    output = folder / 'datapackage.json'
    output.write_text(json.dumps(descriptor, indent=2, ensure_ascii=False), encoding='utf-8')


def pre_linktable():
    """
    Download the published version of packages with dpetl_linktable that
    were not transformed in this run, and build datapackages/*/datapackage.json
    from linktable.yaml, so that dpetl linktable keeps its metadata (e.g.
    dpetl_load) and only adds the resources.
    """
    for descriptor in Path('datapackages').glob('*/datapackage.yaml'):
        transformed = (descriptor.parent / 'datapackage.json').exists()
        config = yaml.safe_load(descriptor.read_text(encoding='utf-8')).get('dpetl_linktable')

        if config and not transformed:
            fetch_published(descriptor.parent)

    for descriptor in Path('datapackages').glob('*/linktable.yaml'):
        text = replace_placeholders(descriptor.read_text(encoding='utf-8'), False)
        metadata = {**yaml.safe_load(text), 'resources': []}

        output = descriptor.parent / 'datapackage.json'
        output.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description='Prepare the datapackages before extract, linktable or load.')
    parser.add_argument('step', choices=['extract', 'linktable', 'load'])
    args = parser.parse_args()

    if args.step == 'linktable':
        pre_linktable()
        return

    schema = Schema('datapackages/fields.yaml')
    fields = {field.name: field for field in schema.fields}

    if args.step == 'extract':
        pre_extract(fields)
    else:
        pre_load(fields)


if __name__ == '__main__':
    main()
