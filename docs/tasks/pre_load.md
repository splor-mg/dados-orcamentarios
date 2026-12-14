# task pre_load

Executa o script [`src/prepare_datapackages.py`](https://github.com/splor-mg/dados-orcamentarios/blob/main/src/prepare_datapackages.py) com o argumento `load`.

O script sobrescreve o `datapackage.json` gerado pelo `dpetl transform` (veja [`task transform`](transform.md)).

É necessário quando um recurso usa o [modo cli](https://splor-mg.github.io/dpetl/transform/#cli) do transform, porque o dpetl infere as colunas criadas pelo cli, que ficam só com nome e tipo.

Portanto, o script usa novamente o [`datapackages/fields.yaml`](https://github.com/splor-mg/dados-orcamentarios/blob/main/datapackages/fields.yaml) para completar os metadados dos campos.

> **Nota**: os campos do `datapackage.json` são ligados ao `fields.yaml` pelo `name`.

??? note "Por que o dpetl infere os campos?"
    O dpetl não sabe o que o cli muda no arquivo, e o `datapackage.yaml` não tem essas mudanças no seu schema.

    Por exemplo, caso o cli adicione uma nova coluna, o datapackage.yaml não a prevê no seu schema, então o dpetl infere o campo a partir do arquivo gerado.
