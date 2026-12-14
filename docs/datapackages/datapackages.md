# Datapackages

{% raw %}
| Datapackage | Conteúdo | Publicado em |
| --- | --- | --- |
| [dados_apoio_loa](apoio_loa.md) | Tabelas de apoio aos volumes da LOA e PPAG (roda em setembro). | `dados-apoio-loa` |
| [dados_aux_contratos](aux_contratos.md) | Tabelas auxiliares de contratos do SIAD. | `dados-aux-contratos` |
| [dados_check_siafi](check_siafi.md) | Validador do dados_siafi. | `dados-check-siafi` |
| [dados_classificadores](classificadores.md) | Tabelas auxiliares de classificadores. | `dados-classificadores` |
| [dados_fonte_80_95](fonte_80_95.md) | Usado no volume 7 da LOA (manual). | `dados-fonte-80-95` |
| [dados_ppo](ppo.md) | Dados do PPO usados nos volumes da LOA e PPAG (roda em setembro). | `dados-ppo-{{year1}}` |
| [dados_siad](siad.md) | Dados de execução do SIAD. | `dados-siad` |
| [dados_siafi](siafi.md) | Dados anuais do SIAFI. | `dados-siafi-{{year0}}` |
{% endraw %}

## Adicionando um datapackage

1. Crie as pastas:

    ```bash
    NAME=datapackage_name
    mkdir -p datapackages/$NAME/{data,data_raw,schemas}
    touch datapackages/$NAME/{data,data_raw}/.gitkeep
    touch datapackages/$NAME/raw_datapackage.yaml
    ```

    > **Nota**: troque `datapackage_name` pelo nome do novo datapackage

2. Para a construção do `raw_datapackage.yaml`, siga o seguinte esqueleto:

    ```yaml
    name: datapackage_name
    title: Título do datapackage
    owner_org: secretaria-de-estado-de-planejamento-e-gestao-seplag
    dpetl_load:
      owner: splor-mg
      repo: datapackage-name
      level: orgs
      visibility: public
    etl:                        # opcional
      months: [1, 2, 3, 4, 5]   # meses em que roda no agendamento
      depends_on: [dados_name]  # pacotes que devem rodar antes

    resources:                  # exemplo de arquivo em .csv
      - name: table_name
        type: table
        path: data_raw/table_name.csv
        scheme: file
        format: csv
        mediatype: text/csv
        encoding: utf-8
        schema: schemas/table_name.yaml
        dpetl_extract:
          mode:
        dpetl_transform:
          format:

      - ...
    ```

3. Crie o schema de cada recurso em `schemas/`, com o `name` de cada coluna da origem e, para renomeá-la, o `target`:

    ```yaml
    fields:
      - name: column_name
        target: column_name_new

      - ...
    ```

4. Se algum campo ainda não existir, inclua-o no [`datapackages/fields.yaml`](https://github.com/splor-mg/dados-orcamentarios/blob/main/datapackages/fields.yaml).

    - Rode [`task build`](../tasks/pre_extract/build.md) para conferir se está tudo ok.

5. Inclua o novo datapackage na lista `options` do input `package`, no [`.github/workflows/etl.yaml`](https://github.com/splor-mg/dados-orcamentarios/blob/main/.github/workflows/etl.yaml), para que ele apareça nas opções do **Run workflow**.
