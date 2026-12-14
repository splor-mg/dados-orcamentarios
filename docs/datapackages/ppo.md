# [dados_ppo](https://github.com/splor-mg/dados-orcamentarios/blob/main/datapackages/dados_ppo/raw_datapackage.yaml)

Dados do [Portal de Planejamento e Orçamento](https://ppo.mg.gov.br/) (PPO-MG), com as tabelas de classificação, orçamento e planejamento, usados nos volumes da [LOA](https://github.com/splor-mg/volumes-loa) e [PPAG](https://github.com/splor-mg/volumes-ppag).

Roda automaticamente em setembro (`months: [9]`). Também pode ser ativado manualmente no [Actions](https://github.com/splor-mg/dados-orcamentarios/actions/workflows/etl.yaml), mas sem escolher o ano, pois ainda não há base histórica disponível.

## Extract

Os dados são extraídos das bases brutas do PPO no Impala (DataLake da Prodemge), no modo [`sql`](https://splor-mg.github.io/dpetl/extract/#sql-extractor):

```yaml
resources:
  - name: classificacao_fonte
    type: table
    path: data/classificacao_fonte.csv
    scheme: file
    format: csv
    mediatype: text/csv
    encoding: utf-8
    schema: schemas/classificacao_fonte.yaml
    dpetl_extract:
      mode: sql
    dpetl_transform: false
```

Cada recurso usa a consulta [`sql/<nome do recurso>.sql`](https://github.com/splor-mg/dados-orcamentarios/tree/main/datapackages/dados_ppo/sql):

```sql
SELECT
    CAST(tb_tx_ppag.ano AS BIGINT) AS ano,
    CAST(tb_tab_fonte.cod_fonte AS BIGINT) AS fonte_cod,
    tb_tab_fonte.descricao AS fonte_desc,
    from_timestamp(CAST(tb_tab_fonte.data_cadastro AS TIMESTAMP), 'yyyy-MM-dd HH:mm:ss') AS data_cadastro
FROM db_dlseplag_prod_ppo_staging.tb_tab_fonte
CROSS JOIN db_dlseplag_prod_ppo_staging.tb_tx_ppag
WHERE tb_tx_ppag.vigente = 'SIM'
    AND tb_tab_fonte.status = 'N'
ORDER BY fonte_cod
```

A conexão com o banco é definida pela variável de ambiente `DATABASE_URL`.

## Transform

Na maioria dos recursos, o resultado da consulta já é gravado em `data/` e não há transform.

As exceções são `orcamento_despesa` e `orcamento_receita`, que são extraídos para `data_raw/` e transformados pelo `zendt`, no modo [`cli`](https://splor-mg.github.io/dpetl/transform/#cli):

```yaml
  - name: orcamento_despesa
    type: table
    path: data_raw/orcamento_despesa.csv
    scheme: file
    format: csv
    mediatype: text/csv
    encoding: utf-8
    schema: schemas/orcamento_despesa.yaml
    dpetl_extract:
      mode: sql
    dpetl_transform:
      cli:
        pre_process: false
        arguments:
          - zendt flow despesa -i datapackages/dados_ppo/data_raw/orcamento_despesa.csv -o datapackages/dados_ppo/data/orcamento_despesa.csv
```

As regras do `zendt` ficam em `dpetl_transform.custom`, no nível do pacote, e o dpetl as repassa ao comando como variáveis de ambiente:

```yaml
dpetl_transform:
  custom:
    - sources:
      - id: relatorios
        source: https://github.com/splor-mg/regras-orcamentarias-mg/tree/main/rules/DCAF/relatorios
    - flows:
      - id: receita
        rules:
          - is_asps_rec
          - ...
      - id: despesa
        rules:
          - is_asps_desp
```

## Load

{% raw %}
O nome do repositório de destino leva o ano seguinte ao de referência (`{{year1}}`), que é o ano atual ou o valor definido na variável `YEAR` (veja os [placeholders](../tasks/pre_extract/build.md#placeholders)):

```yaml
dpetl_load:
  owner: splor-mg
  repo: dados-ppo-{{year1}}
  level: orgs
  visibility: public
```
{% endraw %}
