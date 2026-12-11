{% raw %}
# dados_check_siafi

Dados de validação do `dados_siafi`: as mesmas consultas, sem filtro de ano, cobrindo todo o banco atual do SIAFI. O workflow os compara com a versão publicada para detectar anos que mudaram retroativamente e republicá-los.

Roda automaticamente de segunda a sexta, pelo workflow `etl.yaml`, junto com os demais datapackages.

## Extract

As consultas em `dados_check_siafi/current/` do [BO](https://www.bicorporativo.mg.gov.br/BOE/BI/) são exportadas para `data_raw/` pelo [bo-cli](https://github.com/splor-mg/bo-cli), no modo `cli`, sem o parâmetro do ano. Há uma consulta para cada recurso do [`dados_siafi`](siafi.md): `alteracoes_orcamentarias`, `cota`, `credito`, `execucao`, `execucao_alem_credito`, `receita`, `restos_pagar` e `restos_pagar_folha`:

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

Os arquivos são gravados como `csv` em `data/`, sem outras transformações.

## Load

O pacote é publicado no repositório `dados-check-siafi`, com os `data/*.csv` e o `datapackage.json`.

## Auditoria do SIAFI

O SIAFI muda retroativamente: valores de anos anteriores podem ser corrigidos depois que o ano acabou. A auditoria detecta esses anos e republica os dados deles.

### Banco atual e histórico

O "banco atual" do SIAFI é uma janela deslizante de **5 anos** (hoje 2022 a 2026). A cada virada de ano ela se desloca (em 2027 passa a ser 2023 a 2027), e o ano mais antigo sai do atual e vai para o **histórico**.

Para um ano de referência de 5 anos atrás ou mais, que já está no histórico, a [task `build`](../tasks/pre_extract/build.md):

- Troca o placeholder `{{current}}` por `previous` nos comandos `bo export`.

- Remove os campos marcados com `previous: false` nos schemas, que não existem no histórico.

### Comparação no workflow

Quando o workflow roda todos os datapackages (ou só o `dados_check_siafi`), ele executa o `src/check_siafi.py` em duas etapas:

1. Antes do `task etl`, com `--save-snapshot`: baixa a versão publicada de cada recurso em `dados-check-siafi` para `datapackages/dados_check_siafi/data_snapshot/`.

2. Depois do `task etl`: compara cada CSV de `datapackages/dados_check_siafi/data/` com a sua versão em `data_snapshot/`. Se não existe, o recurso é ignorado.

    - Soma as colunas numéricas por `ano`, nas duas versões, e compara só os anos presentes nas duas. Um ano é **divergente** se alguma soma difere em mais de 0,01.

    - Descarta o ano atual (que já é atualizado pelo ETL normal) e os anos que já estão no histórico, e imprime os anos divergentes.

Para cada ano divergente, o job `siafi` do workflow roda de novo o `task etl` só para o `dados_siafi`, com `YEAR=<ano>`, o que atualiza o `dados-siafi-<ano>`:

```yaml
- name: Run etl process
  id: etl
  run: |
    source .venv/bin/activate
    export ETL_DESCRIPTOR=$(python3 src/select_packages.py)
    python3 src/check_siafi.py --save-snapshot
    task etl
    divergent_years=$(python3 src/check_siafi.py)
    echo "divergent_years=$(echo "$divergent_years" | jq -cR 'split(" ")')" >> "$GITHUB_OUTPUT"
```
{% endraw %}
