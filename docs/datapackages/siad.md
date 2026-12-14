# [dados_siad](https://github.com/splor-mg/dados-orcamentarios/tree/main/datapackages/dados_siad)

Dados de execução do Portal de Compras (SIAD).

Roda automaticamente pelo [workflow](../workflow.md) `etl.yaml`. Também pode ser ativado manualmente no [Actions](https://github.com/splor-mg/dados-orcamentarios/actions/workflows/etl.yaml).

## Extract

{% raw %}
A consulta `dados_siad/current/execucao_siad` do [BO](https://www.bicorporativo.mg.gov.br/BOE/BI/) é exportada para `data_raw/` pelo [bo-cli](https://github.com/splor-mg/bo-cli), no modo `cli`:

```yaml
resources:
  - name: execucao_siad
    type: table
    path: data_raw/execucao_siad.csv
    scheme: file
    format: csv
    mediatype: text/csv
    encoding: utf-8
    schema: schemas/execucao_siad.yaml
    dpetl_extract:
      mode: cli
      arguments:
        - bo export dados_siad/current/execucao_siad -q --dp DP0 -p "Ano Empenho={{year0}}" -o datapackages/dados_siad/data_raw/execucao_siad.csv
    dpetl_transform:
      format: csv
```

Os dados são filtrados pelo ano de empenho, que é o ano atual ou o valor definido na variável `YEAR` (veja os [placeholders](../tasks/pre_extract/build.md#placeholders)).
{% endraw %}

## Transform

As colunas são renomeadas conforme o `target` de cada campo no schema.

Em seguida, o `join` adiciona as descrições dos códigos, a partir dos arquivos do [`dados_classificadores`](classificadores.md). Como a descrição de um código pode mudar de um ano para outro, esses arquivos são filtrados pelo ano do empenho.

Depois, o `anonymize` criptografa os CPFs do campo `cnpj_cpf_formatado`, sem alterar os CNPJs.

Por fim, o arquivo é gravado como `csv` em `data/`.
