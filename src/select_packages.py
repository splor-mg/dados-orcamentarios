"""
Imprime o `ETL_DESCRIPTOR` com os datapackages a executar.
"""
import os
import yaml
from datetime import date
from pathlib import Path

package = os.environ.get('ETL_PACKAGE')
schedule = os.environ.get('GITHUB_EVENT_NAME') == 'schedule'
month = date.today().month

configs = {
    path.parent.name: yaml.safe_load(path.read_text(encoding='utf-8')).get('etl', {})
    for path in sorted(Path('datapackages').glob('*/raw_datapackage.yaml'))
}

if package:
    selected = [package]
else:
    selected = [
        name for name, config in configs.items()
        if not schedule or month in config.get('months', range(1, 13))
    ]

packages = []
for name in selected:
    for dependency in [*configs[name].get('depends_on', []), name]:
        if dependency not in packages:
            packages.append(dependency)

print(' '.join(f'-d datapackages/{name}/datapackage.yaml' for name in packages))
