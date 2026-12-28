# [dados_aux_contratos](https://github.com/splor-mg/dados-orcamentarios/blob/main/datapackages/dados_aux_contratos/raw_datapackage.yaml)

Tabela auxiliar que relaciona os processos de compra aos contratos do SIAD, com os valores homologado e atualizado. É utilizada no relatório operacional.

Roda automaticamente pelo [workflow](../workflow.md) `etl.yaml`. Também pode ser ativado manualmente no [Actions](https://github.com/splor-mg/dados-orcamentarios/actions/workflows/etl.yaml), mas sem escolher o ano, pois a consulta não faz esse filtro.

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
