# task build

Executa o script [`src/prepare_datapackages.py`](https://github.com/splor-mg/dados-orcamentarios/blob/main/src/prepare_datapackages.py) com o argumento `extract`.

O script gera o `datapackage.yaml` a partir do `raw_datapackage.yaml`, para ser usado pelo `dpetl extract` e pelo `dpetl transform`.

## fields.yaml

O script usa o arquivo [`datapackages/fields.yaml`](https://github.com/splor-mg/dados-orcamentarios/blob/main/datapackages/fields.yaml), que reúne os metadados dos campos para completar o schema de todos os datapackages.

No schema de cada recurso, a ligação com o `fields.yaml` é feita pelo `target` ou pelo `name`:

```yaml
--8<-- "docs/templates/ano.yaml:schema"
```

O `fields.yaml` traz o restante da definição do campo:

```yaml
--8<-- "docs/templates/ano.yaml:fields"
```

No `datapackage.yaml`, o campo é completado com as propriedades do `fields.yaml`, sem alterar as do schema:

```yaml
--8<-- "docs/templates/ano.yaml:datapackage"
```

Caso não encontre um correspondente no `name` do `fields.yaml`, é gerado um aviso, como: `[WARNING] datapackages/dados_siafi/raw_datapackage.yaml: 1 field name(s) not found in fields.yaml: ano`

> **Nota**: para manter o `fields.yaml` organizado, a ordenação dos campos por nome pode ser feita com o script [`src/sort_fields.py`](https://github.com/splor-mg/dados-orcamentarios/blob/main/src/sort_fields.py).

## Placeholders

O script também substitui os placeholders escritos no `raw_datapackage.yaml`.

{% raw %}
- `{{date}}`: data de hoje, no formato `AAAA-MM-DD`.

- `{{year0}}`, `{{year1}}`...: o ano de referência (ano atual ou variável `YEAR`) somado ao número. Com `YEAR=2002`, `{{year0}}` vira `2002` e `{{year1}}`, `2003`.

- `{{current}}`: vira `current` ou `previous`, conforme o ano de referência (veja a seção abaixo).

## SIAFI

Para lidar com o universo **histórico do SIAFI**, quando o ano de referência é de 5 anos atrás ou mais, o `{{current}}` vira `previous` no `bo export`, e nos anos atuais vira apenas `current`.

Além disso, caso um campo não exista na base histórica, é possível informar `previous: false` nos schemas, para removê-lo do datapackage.

No exemplo, o [`raw_datapackage.yaml`](https://github.com/splor-mg/dados-orcamentarios/blob/main/datapackages/dados_siafi/raw_datapackage.yaml) do `dados_siafi` é processado com `YEAR=2002 task build`:

```yaml
--8<-- "docs/templates/siafi.yaml:raw_datapackage"
```

Após a execução, os placeholders `{{year0}}` viraram `2002`, o `{{current}}` virou `previous`, e o campo `vlr_cota_cancelada` foi removido.
{% endraw %}

```yaml
--8<-- "docs/templates/siafi.yaml:datapackage"
```
