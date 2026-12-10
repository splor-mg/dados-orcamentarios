# Datapackages

Datapackages atuais em `datapackages/`.

| Datapackage | Conteúdo | Publicado em |
| --- | --- | --- |
| [dados_classificadores](classificadores.md) | Tabelas auxiliares de classificadores. | `dados-classificadores` |
| [dados_siafi](siafi.md) | Dados anuais do SIAFI. | `dados-siafi-{{year0}}` |
| [dados_check_siafi](siafi.md#auditoria-do-siafi) | Validador do dados_siafi. | `dados-check-siafi` |
| [dados_siad](siad.md) | Dados de execução do SIAD. | `dados-siad` |
| [dados_aux_contratos](siad.md) | Tabelas auxiliares de contratos do SIAD. | `dados-aux-contratos` |
| [dados_ppo](ppo.md) | Dados do PPO (roda em setembro). | `dados-ppo-{{year1}}` |
| dados_apoio_loa | Tabelas de apoio aos volumes da LOA (roda em setembro). | `dados-apoio-loa` |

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
    etl:           # opcional
      months: [9]  # meses em que roda no agendamento
      depends_on: [dados_classificadores]  # pacotes que devem rodar antes

    resources:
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

3. Se algum campo ainda não existir, inclua-o no `datapackages/fields.yaml`.

    - Rode [`task build`](../tasks/pre_extract/build.md) para conferir se está tudo ok.

4. Inclua o novo datapackage na lista `options` do input `package`, no `.github/workflows/etl.yaml`, para que ele apareça nas opções do **Run workflow**.
