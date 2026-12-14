{% raw %}
# [dados_siafi](https://github.com/splor-mg/dados-orcamentarios/blob/main/datapackages/dados_siafi/raw_datapackage.yaml)

Dados anuais do Sistema Integrado de Administração Financeira (SIAFI).

Roda automaticamente pelo [workflow](../workflow.md) `etl.yaml`. Também pode ser ativado manualmente no [Actions](https://github.com/splor-mg/dados-orcamentarios/actions/workflows/etl.yaml).

## Extract

As consultas em `dados_siafi/` do [BO](https://www.bicorporativo.mg.gov.br/BOE/BI/) são exportadas para `data_raw/` pelo [bo-cli](https://github.com/splor-mg/bo-cli), no modo `cli`.

Elas ficam nas subpastas `current` (banco atual) e `previous` (histórico), e o placeholder `{{current}}` escolhe uma delas conforme o ano (veja [SIAFI histórico](check_siafi/#siafi-histórico)):

```yaml
resources:
  - name: execucao
    type: table
    path: data_raw/execucao.csv
    scheme: file
    format: csv
    mediatype: text/csv
    encoding: utf-8
    schema: schemas/execucao.yaml
    dpetl_extract:
      mode: cli
      arguments:
        - bo export dados_siafi/{{current}}/execucao -q --dp DP0 -p "Ano de Exercício={{year0}}" -o datapackages/dados_siafi/data_raw/execucao.csv
```

Os dados são filtrados pelo ano de exercício, que é o ano atual ou o valor definido na variável `YEAR` (veja os [placeholders](../tasks/pre_extract/build.md#placeholders)).

Apenas os recursos `restos_pagar` e `restos_pagar_folha` sempre usam a subpasta `current`, pois a base atual possui os dados de todos os anos.

### Parâmetro do ano

Para o `-p "Ano de Exercício={{year0}}"` funcionar, o filtro da consulta no BO precisa ser um **prompt** com o mesmo nome do parâmetro.

Adicione o filtro `Ano de Exercício`, escolha a opção `Prompt` e escreva o nome `Ano de Exercício`:

![Filtro Ano de Exercício configurado como Prompt na consulta do BO](../assets/prompt_ano_exercicio.png)

## Transform

As colunas são renomeadas conforme o `target` de cada campo no schema.

Em seguida, o `join` adiciona as descrições dos códigos, a partir dos arquivos do `dados_classificadores`. Como a descrição de um código pode mudar de um ano para outro, esses arquivos são filtrados pelo ano de exercício.

Nos recursos `execucao` e `restos_pagar`, o `join` também adiciona a razão social do credor, a partir da `razao_social` do `dados_classificadores`.

Depois, o `anonymize` criptografa os CPFs do campo `cnpj_cpf_formatado`, sem alterar os CNPJs.

Por fim, o `dpetl` envia o resultado ao `zendt` (`stdin: true`), que aplica as regras do fluxo `despesa` (ou `receita`) e grava o arquivo compactado em `data/`:

```yaml
    dpetl_transform:
      cli:
        stdin: true
        arguments:
          - zendt flow despesa -o datapackages/dados_siafi/data/execucao.csv.gz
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
          - is_impostos
      - id: despesa
        rules:
          - is_asps_desp
```

## Load

O nome do repositório de destino leva o ano de referência (`{{year0}}`), então cada ano tem o seu (`dados-siafi-2026`, `dados-siafi-2025`...). O `mode: git` envia os arquivos por um clone temporário, o que permite arquivos grandes, acima de 100 MB, com Git LFS:

```yaml
dpetl_load:
  owner: splor-mg
  repo: dados-siafi-{{year0}}
  level: orgs
  visibility: public
  mode: git
```
{% endraw %}
