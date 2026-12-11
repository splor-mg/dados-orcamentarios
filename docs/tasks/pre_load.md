# task pre_load

Executa o script `src/prepare_datapackages.py load`, que sobrescreve o `datapackage.json` gerado pelo `dpetl transform`.

Ela é precedida pela [`task transform`](transform.md) e sempre roda antes da [`task load`](load.md).

Esse script é necessário quando um recurso usa o modo cli do transform, pois o `datapackage.json` gerado traz só os campos inferidos para as colunas novas.

Portanto, o script usa novamente o `datapackages/fields.yaml` para completar os metadados dos campos.

> **Nota**: a ligação é feita pelo `name` do campo (e não mais pelo `target`).

??? note "Por que o dpetl infere os campos?"
    O dpetl não sabe o que o cli muda no arquivo (e o datapackage.yaml estará desatualizado).

    Por exemplo, caso o cli adicione uma nova coluna, o datapackage.yaml não a prevê no seu schema, então o dpetl infere o campo a partir do arquivo gerado.
