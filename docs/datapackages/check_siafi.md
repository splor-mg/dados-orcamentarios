{% raw %}
# [dados_check_siafi](https://github.com/splor-mg/dados-orcamentarios/blob/main/datapackages/dados_check_siafi/raw_datapackage.yaml)

Dados de validação do [`dados_siafi`](siafi.md). O workflow confere se houve alteração retroativa nos valores totais das bases históricas do SIAFI.

Roda automaticamente pelo [workflow](../workflow.md) `etl.yaml`. Também pode ser ativado manualmente no [Actions](https://github.com/splor-mg/dados-orcamentarios/actions/workflows/etl.yaml), mas sem escolher o ano, pois a consulta não faz esse filtro.

## Extract

As consultas em `dados_check_siafi/current/` do [BO](https://www.bicorporativo.mg.gov.br/BOE/BI/) são exportadas para `data_raw/` pelo [bo-cli](https://github.com/splor-mg/bo-cli), no modo `cli`. Há uma consulta para cada recurso do `dados_siafi`.

```yaml
resources:
  - name: execucao
    dpetl_extract:
      mode: cli
      arguments:
        - bo export dados_check_siafi/current/execucao -q --dp DP0 -o datapackages/dados_check_siafi/data_raw/execucao.csv
    dpetl_transform:
      format: csv
```

## Transform

As colunas são renomeadas conforme o `target` de cada campo no schema, e o arquivo é gravado como `csv` em `data/`.

## Load

O pacote é publicado no repositório `dados-check-siafi`, com os `data/*.csv` e o `datapackage.json`.

## Checagem do SIAFI

O SIAFI pode ter mudanças retroativas, em que valores de anos anteriores são corrigidos depois que o ano acabou. Para manter os dados atualizados, a checagem detecta esses anos e os republica.

Ela considera só os anos anteriores ainda presentes no banco atual do SIAFI, com os dados dos últimos **5 anos**. A cada virada de ano, essa janela avança, e o ano mais antigo sai do banco atual e vai para o **histórico**.

> O ano atual não entra na comparação, pois o ETL normal já o atualiza.

### Fluxo

Para detectar as mudanças, o [workflow](../workflow.md) executa o script [`src/check_siafi.py`](https://github.com/splor-mg/dados-orcamentarios/blob/main/src/check_siafi.py) duas vezes:

1. Antes do ETL, passando a flag `--save-snapshot`, para guardar em `data_snapshot/` a versão mais recente publicada de cada recurso no [`dados-check-siafi`](https://github.com/splor-mg/dados-check-siafi).

2. Depois do ETL, o script compara essa versão com a nova, somando as colunas por `ano`. Se alguma soma difere, o ano é considerado **divergente**.

Por fim, o job `siafi` do workflow roda de novo o ETL só para o `dados_siafi`, um ano divergente por vez, com `YEAR=<ano>`, e atualiza o `dados-siafi-<ano>`:

```yaml
- name: Run etl process
  id: etl
  run: |
    source .venv/bin/activate
    export ETL_DESCRIPTOR=$(python3 src/select_packages.py)
    python3 src/check_siafi.py --save-snapshot
    task extract || (sleep 60 && task extract)
    task transform
    task load
    divergent_years=$(python3 src/check_siafi.py)
    echo "divergent_years=$(echo "$divergent_years" | jq -cR 'split(" ")')" >> "$GITHUB_OUTPUT"
```
{% endraw %}
