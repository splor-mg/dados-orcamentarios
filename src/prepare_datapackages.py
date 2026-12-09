import argparse
import os
import re
from frictionless import Field, Package, Schema
from datetime import date
from pathlib import Path

today = date.today()
year_input = os.environ.get('YEAR')
year = int(year_input) if year_input else today.year


def replace_placeholders(text, previous):
    """Replace {{date}}, {{yearN}} and {{current}} in a text."""
    text = text.replace('{{date}}', today.strftime('%Y-%m-%d'))
    text = re.sub(r'\{\{year(\d+)\}\}', lambda m: str(year + int(m.group(1))), text)
    return text.replace('{{current}}', 'previous' if previous else 'current')


def apply_fields(package, fields, previous):
    """Replace the package fields with the ones in fields.yaml."""
    missing = []

    for resource in package.resources:
        schema = resource.schema.fields

        if previous:
            schema[:] = [field for field in schema if field.custom.get('previous', True)]

        for index, field in enumerate(schema):
            name = field.custom.get('target', field.name)

            if name not in fields:
                if name not in missing:
                    missing.append(name)
                continue

            # The schema properties replace the ones in fields.yaml
            descriptor = field.to_descriptor()

            # Frictionless sets 'string' when the schema has no type
            if descriptor['type'] == 'string':
                del descriptor['type']

            schema[index] = Field.from_descriptor(
                {**fields[name].to_descriptor(), **descriptor}
            )

        for field in schema:
            field.custom.pop('previous', None)

    return missing


def build_descriptors(source, output_name, fields):
    """Build datapackages/*/<output_name> from datapackages/*/<source>."""
    for descriptor in Path('datapackages').glob(f'*/{source}'):
        previous = year <= today.year - 5 and descriptor.parent.name == 'dados_siafi'
        package = Package(descriptor)
        package.custom.pop('etl', None)

        missing = apply_fields(package, fields, previous)

        for resource in package.resources:
            schema = resource.schema.to_descriptor()
            resource.schema = Schema.from_descriptor(schema)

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


def main():
    parser = argparse.ArgumentParser(description='Prepare the datapackages before extract or load.')
    parser.add_argument('step', choices=['extract', 'load'])
    args = parser.parse_args()

    schema = Schema('datapackages/fields.yaml')
    fields = {field.name: field for field in schema.fields}

    if args.step == 'extract':
        build_descriptors('raw_datapackage.yaml', 'datapackage.yaml', fields)
    else:
        build_descriptors('datapackage.json', 'datapackage.json', fields)


if __name__ == '__main__':
    main()
