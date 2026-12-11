# dados_aux_contratos

Tabela auxiliar que relaciona os processos de compra aos contratos do SIAD, com os valores homologado e atualizado. É utilizada no relatório operacional.

Roda automaticamente de segunda a sexta, pelo workflow `etl.yaml`.

## Extract

A consulta `dados_aux_contratos/aux_contratos` do [BO](https://www.bicorporativo.mg.gov.br/BOE/BI/) é exportada para `data_raw/` pelo [bo-cli](https://github.com/splor-mg/bo-cli), no modo [`cli`](https://splor-mg.github.io/dpetl/extract/#cli-extractor):

```yaml
resources:
  - name: aux_contratos
    type: table
    path: data_raw/aux_contratos.csv
    scheme: file
    format: csv
    mediatype: text/csv
    encoding: utf-8
    schema: schemas/aux_contratos.yaml
    dpetl_extract:
      mode: cli
      arguments:
        - bo export dados_aux_contratos/aux_contratos -q --dp DP0 -o datapackages/dados_aux_contratos/data_raw/aux_contratos.csv
    dpetl_transform:
      format: csv
```

A consulta traz todos os anos, então o `YEAR` não se aplica a este datapackage.

## Transform

As colunas são renomeadas conforme o `target` de cada campo no schema, e o arquivo é gravado como `csv` em `data/`.
