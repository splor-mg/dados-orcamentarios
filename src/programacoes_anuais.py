"""
Compila as planilhas da Programação Anual da DPO (Decreto de Programação
Orçamentária) para os recursos brutos do datapackage
dados_programacoes_anuais.

Dois subcomandos, um por recurso:

- programacao: junta as planilhas <uo_cod>.xlsx (uma por unidade
  orçamentária) e passa os meses de colunas para linhas (mes_cod).
- limite: lê a aba anexo_DPO de controle_limite_dpo.xlsx e passa os
  trimestres de colunas para linhas (trimestre).

Com --site, baixa antes as planilhas da pasta --folder do SharePoint para
--raw-dir. Sem --site, usa as planilhas já presentes em --raw-dir.

Este script cuida apenas da estrutura: localiza a aba e o cabeçalho, remove
linhas vazias e colunas que não fazem parte do modelo, e passa os períodos
para linhas, o que o dpetl transform não faz. Renomear e validar fica a
cargo do schema.
"""
import argparse
import csv
import logging
import os
import re
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote, urlparse

import openpyxl
import requests
from dotenv import find_dotenv, load_dotenv

logger = logging.getLogger('programacoes_anuais')

GRAPH_URL = 'https://graph.microsoft.com/v1.0'

PROGRAMACAO = re.compile(r'^(\d{4})\.xlsx$', re.IGNORECASE)
LIMITE = 'controle_limite_dpo.xlsx'

# Colunas de classificação da planilha de programação, na ordem do modelo
KEYS = ['UO', 'AÇÃO', 'GRUPO', 'IAG', 'FONTE', 'IPU', 'Elem. Item']
MONTHS = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
          'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']

# Colunas da aba anexo_DPO; os trimestres viram linhas
LIMITE_SHEET = 'anexo_DPO'
LIMITE_KEYS = [
    'Unidade Orçamentária - Código',
    'Unidade Orçamentária - Sigla',
    'Grupo de Despesa - Código',
    'Fonte de Recurso - Código',
    'Identificador de Procedência e Uso - Código',
]
QUARTERS = ['1º Trimestre', '2º Trimestre', '3º Trimestre', '4º Trimestre']
LIMITE_INFO = ['Autorização', 'Justificativa', 'Operador', 'Data']

# Erros de fórmula do Excel, gravados como vazios
EXCEL_ERRORS = {'#N/A', '#REF!', '#VALUE!', '#DIV/0!', '#NAME?', '#NUM!',
                '#NULL!'}

# Número digitado como texto no formato brasileiro ('R$ 1.500,00')
BRAZILIAN_NUMBER = re.compile(r'^-?\d{1,3}(\.\d{3})*(,\d+)?$|^-?\d+(,\d+)?$')


def graph_session():
    """Autentica no Microsoft Graph com as credenciais do aplicativo."""
    load_dotenv(find_dotenv(usecwd=True))
    tenant_id = os.environ.get('TENANT_ID')
    client_id = os.environ.get('CLIENT_ID')
    client_secret = os.environ.get('CLIENT_SECRET')

    if not all([tenant_id, client_id, client_secret]):
        sys.exit('Faltam as variáveis TENANT_ID, CLIENT_ID ou CLIENT_SECRET.')

    response = requests.post(
        f'https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token',
        data={
            'grant_type': 'client_credentials',
            'client_id': client_id,
            'client_secret': client_secret,
            'scope': 'https://graph.microsoft.com/.default',
        },
        timeout=30,
    )
    response.raise_for_status()

    session = requests.Session()
    session.headers['Authorization'] = (
        f'Bearer {response.json()["access_token"]}'
    )
    return session


def drive_url(session, site, drive):
    """Monta a URL da biblioteca de documentos `drive` do site `site`."""
    site_url = urlparse(site)
    site_path = site_url.path.rstrip('/')
    site_ref = (f'{site_url.netloc}:{site_path}' if site_path
                else site_url.netloc)

    response = session.get(f'{GRAPH_URL}/sites/{site_ref}', timeout=30)
    response.raise_for_status()
    site_id = response.json()['id']

    if not drive:
        return f'{GRAPH_URL}/sites/{site_id}/drive'

    response = session.get(f'{GRAPH_URL}/sites/{site_id}/drives', timeout=30)
    response.raise_for_status()
    drives = {item['name']: item['id'] for item in response.json()['value']}

    if drive not in drives:
        sys.exit(f'Biblioteca {drive} não encontrada. '
                 f'Disponíveis: {", ".join(drives)}.')

    return f'{GRAPH_URL}/drives/{drives[drive]}'


def download(site, drive, folder, raw_dir, wanted):
    """Baixa da pasta do SharePoint os arquivos aceitos por `wanted`."""
    session = graph_session()
    base = drive_url(session, site, drive)

    url = f'{base}/root:/{quote(folder.strip("/"))}:/children'
    items = []
    while url:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        body = response.json()
        items.extend(item for item in body['value'] if 'file' in item)
        url = body.get('@odata.nextLink')

    files = [item for item in items if wanted(item['name'])]
    if not files:
        sys.exit(f'Nenhuma planilha encontrada em {folder}.')

    # Remove as planilhas antigas, para não compilar uma que saiu da pasta
    raw_dir.mkdir(parents=True, exist_ok=True)
    for path in raw_dir.glob('*.xlsx'):
        if wanted(path.name):
            path.unlink()

    for item in files:
        path = raw_dir / item['name'].lower()
        with session.get(item['@microsoft.graph.downloadUrl'],
                         stream=True, timeout=60) as response:
            response.raise_for_status()
            with open(path, 'wb') as f:
                for chunk in response.iter_content(8192):
                    f.write(chunk)

    logger.info('%s planilhas baixadas para %s.', len(files), raw_dir)
    return [item['name'] for item in items]


def normalize(name):
    """Nome de coluna comparável: sem espaços extras nem diferença de caixa."""
    text = unicodedata.normalize('NFC', str(name or ''))
    return re.sub(r'\s+', ' ', text).strip().casefold()


def to_text(value):
    """Converte o valor de uma célula para o texto gravado no CSV."""
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, float):
        # 1724.8200000000002 -> 1724.82; 10.0 -> 10
        value = round(value, 10)
        return str(int(value)) if value.is_integer() else repr(value)
    if isinstance(value, datetime) and value.time() == datetime.min.time():
        return value.date().isoformat()
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    text = str(value).strip()
    return '' if text in EXCEL_ERRORS else text


def to_number(value):
    """Texto de uma célula numérica; número digitado como texto é convertido.

    Só células de texto: um número da planilha (1.125) já vem com ponto
    decimal e não pode ser lido no formato brasileiro. O que não for
    reconhecido fica como está, para a validação do schema apontar.
    """
    text = to_text(value)
    if isinstance(value, str) and text:
        number = re.sub(r'^R\$\s*', '', text).replace(' ', '')
        if number in {'-', '–'}:
            return ''
        if BRAZILIAN_NUMBER.match(number):
            return number.replace('.', '').replace(',', '.')
    return text


def is_zero(text):
    """Se o texto de uma célula numérica é zero."""
    try:
        return float(text) == 0
    except ValueError:
        return False


def read_sheet(path, sheet, columns, required):
    """Lê as linhas da aba `sheet` (cabeçalho na 1ª linha) com `columns`.

    `sheet` None usa a primeira aba. Retorna as linhas como listas na ordem
    de `columns`; colunas ausentes que não estão em `required` ficam vazias.
    """
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        if sheet is None:
            worksheet = workbook.worksheets[0]
        else:
            names = {normalize(name): name for name in workbook.sheetnames}
            if normalize(sheet) not in names:
                raise ValueError(f'aba "{sheet}" não encontrada')
            worksheet = workbook[names[normalize(sheet)]]

        rows = worksheet.iter_rows(values_only=True)
        header = [normalize(name) for name in next(rows, ())]

        # Nomes repetidos ficam com a primeira coluna
        position = {}
        for index, name in enumerate(header):
            position.setdefault(name, index)

        missing = [name for name in columns if normalize(name) not in position]
        absent = [name for name in missing if name in required]
        if absent:
            raise ValueError(f'colunas não encontradas na aba '
                             f'"{worksheet.title}": {", ".join(absent)}')
        if missing:
            logger.warning('%s: colunas não encontradas, deixadas vazias: %s.',
                           path.name, ', '.join(missing))

        indexes = [position.get(normalize(name)) for name in columns]
        for values in rows:
            yield [None if index is None or index >= len(values)
                   else values[index] for index in indexes]
    finally:
        workbook.close()


def read_programacao(path):
    """Lê uma planilha de programação, com um mês por linha."""
    uo_cod = PROGRAMACAO.match(path.name).group(1)
    output = []
    others = set()
    totals = 0

    for row in read_sheet(path, None, KEYS + MONTHS,
                          required=set(KEYS + MONTHS)):
        keys = [to_text(value) for value in row[:len(KEYS)]]
        # Mês sem valor ou com zero não tem programação
        months = [to_number(value) for value in row[len(KEYS):]]
        months = ['' if is_zero(valor) else valor for valor in months]

        # Sem classificação além da UO: é o modelo vazio da planilha
        # (fórmulas e formatação) ou uma linha de total
        if not any(keys[1:]):
            totals += any(months)
            continue
        if keys[0] and keys[0] != uo_cod:
            others.add(keys[0])

        output.extend([*keys, mes_cod, valor]
                      for mes_cod, valor in enumerate(months, start=1)
                      if valor)

    if totals:
        logger.warning('%s: %s linhas com valor e sem classificação '
                       '(total?) ignoradas.', path.name, totals)
    if others:
        logger.info('%s: linhas de outras unidades: %s.',
                    path.name, ', '.join(sorted(others)))
    return output


def compile_programacao(raw_dir, output, ano):
    """Junta as planilhas de programação em um CSV, um mês por linha.

    Retorna as planilhas que falharam.
    """
    paths = sorted(path for path in raw_dir.glob('*.xlsx')
                   if PROGRAMACAO.match(path.name))
    if not paths:
        sys.exit(f'Nenhuma planilha <uo_cod>.xlsx encontrada em {raw_dir}.')

    failed = []
    total = 0
    output.parent.mkdir(parents=True, exist_ok=True)

    with open(output, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['ano', *KEYS, 'mes_cod', 'valor'])

        for path in paths:
            try:
                rows = read_programacao(path)
            except Exception as error:
                logger.error('%s: %s', path.name, error)
                failed.append(path.name)
                continue

            writer.writerows([ano, *row] for row in rows)
            if not rows:
                logger.warning('%s: nenhum valor programado.', path.name)
            total += len(rows)

    logger.info('%s linhas de %s planilhas gravadas em %s.',
                total, len(paths) - len(failed), output)
    return failed


def compile_limite(raw_dir, output, ano):
    """Grava os limites do anexo da DPO em um CSV, um trimestre por linha."""
    path = raw_dir / LIMITE
    if not path.exists():
        sys.exit(f'Planilha {LIMITE} não encontrada em {raw_dir}.')

    columns = LIMITE_KEYS + QUARTERS + LIMITE_INFO
    total = 0
    output.parent.mkdir(parents=True, exist_ok=True)

    with open(output, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['ano', *LIMITE_KEYS, *LIMITE_INFO, 'trimestre',
                         'valor'])

        rows = read_sheet(path, LIMITE_SHEET, columns,
                          required=set(LIMITE_KEYS + QUARTERS))
        for row in rows:
            keys = [to_text(value) for value in row[:len(LIMITE_KEYS)]]
            quarters = [to_number(value) for value in
                        row[len(LIMITE_KEYS):len(LIMITE_KEYS) + 4]]
            info = [to_text(value) for value in row[len(LIMITE_KEYS) + 4:]]

            if not any(keys) and not any(quarters):
                continue

            for trimestre, valor in enumerate(quarters, start=1):
                if valor and not is_zero(valor):
                    writer.writerow([ano, *keys, *info, trimestre, valor])
                    total += 1

    logger.info('%s linhas gravadas em %s.', total, output)


def main():
    parser = argparse.ArgumentParser(
        description='Compila as planilhas da Programação Anual da DPO.')
    parser.add_argument('recurso', choices=['programacao', 'limite'])
    parser.add_argument('--output', required=True, type=Path,
                        help='CSV compilado.')
    parser.add_argument('--ano', required=True,
                        help='Ano de exercício da programação.')
    parser.add_argument('--raw-dir', type=Path,
                        help='Pasta das planilhas. Padrão: '
                             '<pasta do output>/planilhas.')
    parser.add_argument('--site', help='Site do SharePoint.')
    parser.add_argument('--drive', help='Biblioteca de documentos do site.')
    parser.add_argument('--folder', help='Pasta das planilhas na biblioteca.')
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)-5.5s [%(name)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )

    raw_dir = args.raw_dir or args.output.parent / 'planilhas'

    if args.recurso == 'programacao':
        def wanted(name):
            return bool(PROGRAMACAO.match(name))
    else:
        def wanted(name):
            return name.lower() == LIMITE

    if args.site:
        if not args.folder:
            parser.error('--folder é obrigatório com --site.')
        names = download(args.site, args.drive, args.folder, raw_dir, wanted)

        if args.recurso == 'programacao':
            ignored = [name for name in names if not wanted(name)
                       and name.lower() not in {LIMITE,
                                                'programacao_anual.xlsx'}]
            if ignored:
                logger.warning('Arquivos ignorados na pasta: %s.',
                               ', '.join(ignored))

    if args.recurso == 'programacao':
        failed = compile_programacao(raw_dir, args.output, args.ano)
        if failed:
            logger.error('Planilhas não compiladas: %s.', ', '.join(failed))
            sys.exit(1)
    else:
        compile_limite(raw_dir, args.output, args.ano)


if __name__ == '__main__':
    main()
