# [dados_fonte_80_95](https://github.com/splor-mg/dados-orcamentarios/blob/main/datapackages/dados_fonte_80_95/draft_datapackage.yaml)

Orçamento da despesa nas fontes 80 (Acordo de Repactuação do Rio Doce) e 95 (danos advindos de desastres socioambientais), utilizado no volume 7 da [LOA](https://github.com/splor-mg/volumes-loa).

## Extract e Transform

A base é igual ao recurso `orcamento_despesa` do [PPO](ppo.md), mas filtrando apenas as fontes 80 e 95. O arquivo filtrado deve ser encaminhado para a DFPE Rio Doce, que preenche quatro colunas a mais: `acordo_decisao`, `anexo`, `instrumento_entrada` e `iniciativa`. Depois, o arquivo preenchido deve ser colocado direto na pasta `data/`.

Por isso, não há extract nem transform:

```yaml
resources:
  - name: orcamento_despesa_fonte_80_95
    type: table
    path: data/orcamento_despesa_fonte_80_95.csv
    scheme: file
    format: csv
    mediatype: text/csv
    encoding: utf-8
    schema: schemas/orcamento_despesa_fonte_80_95.yaml
    dpetl_extract: false
    dpetl_transform: false
```

## Load

Como os dados são preparados manualmente, o descriptor se chama `draft_datapackage.yaml`, para que o pacote não rode automaticamente no [workflow](../workflow.md) `etl.yaml`.

Para publicá-lo, ele deve ser renomeado para `raw_datapackage.yaml` antes de rodar o ETL e voltar ao nome original depois:

```bash
mv datapackages/dados_fonte_80_95/draft_datapackage.yaml datapackages/dados_fonte_80_95/raw_datapackage.yaml
ETL_DESCRIPTOR="-d datapackages/dados_fonte_80_95/datapackage.yaml" task etl
mv datapackages/dados_fonte_80_95/raw_datapackage.yaml datapackages/dados_fonte_80_95/draft_datapackage.yaml
```

> **Nota**: o `task load` publica todos os `datapackage.json` que encontrar em `datapackages/`, então não deve haver nenhum outro além do `dados_fonte_80_95`.
