# [dados_classificadores](https://github.com/splor-mg/dados-orcamentarios/blob/main/datapackages/dados_classificadores/raw_datapackage.yaml)

Tabelas auxiliares de classificadores, como ação, função, programa e unidade orçamentária.

Roda automaticamente pelo [workflow](../workflow.md) `etl.yaml`. Também pode ser ativado manualmente no [Actions](https://github.com/splor-mg/dados-orcamentarios/actions/workflows/etl.yaml), mas sem escolher o ano, pois a consulta não faz esse filtro.

## Extract

As consultas ficam na pasta `dados_classificadores/` do [BO](https://www.bicorporativo.mg.gov.br/BOE/BI/), divididas nas subpastas `current/` (base atual) e `previous/` (base histórica), pois os dois universos não se misturam.

As consultas são montadas como **consulta combinada**, pois ela:

- Evita linhas repetidas, sem precisar adicionar uma coluna de valor ou montar um relatório.

- Junta pastas de diferentes contextos, como execução e alteração orçamentária.

- Ordena as linhas por ano, código e descrição.

Assim, elas são exportadas para `data_raw/`, pelo [bo-cli](https://github.com/splor-mg/bo-cli), no modo [`cli`](https://splor-mg.github.io/dpetl/extract/#cli-extractor):

```yaml
resources:
  - name: acao
    type: table
    path: [data_raw/acao_previous.csv, data_raw/acao_current.csv]
    scheme: multipart
    format: csv
    mediatype: text/csv
    encoding: utf-8
    schema: schemas/acao.yaml
    dpetl_extract:
      mode: cli
      arguments:
        - bo export dados_classificadores/current/acao -q --dp DP0 -o datapackages/dados_classificadores/data_raw/acao_current.csv
        - bo export dados_classificadores/previous/acao -q --dp DP0 -o datapackages/dados_classificadores/data_raw/acao_previous.csv
    dpetl_transform:
      format: csv
```

Apenas os recursos `uo` e `razao_social` têm uma única consulta em `current/`.

## Transform

Cada recurso junta as duas consultas, `current` e `previous`, em um único arquivo, gravado como `csv` em `data/`. As colunas são renomeadas conforme o `target` de cada campo no schema.

A exceção é a `razao_social`, que não é transformada nem publicada, pois serve apenas para incluir a razão social do credor no `dados_siafi`.
