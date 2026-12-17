"""
Compila as planilhas do Orçamento Base Zero (uma por unidade orçamentária)
em um único CSV, para ser o recurso bruto do datapackage dados_obz.

Com --site, baixa antes todas as planilhas .xlsx da pasta --folder do
SharePoint para --raw-dir. Sem --site, compila as planilhas já presentes
em --raw-dir.

Este script cuida apenas da estrutura: localiza a aba e o cabeçalho, remove
linhas vazias e colunas auxiliares da planilha e acrescenta `ano` e `uo_cod`
(este último vindo do nome do arquivo). Renomear, padronizar valores e
separar códigos de descrições fica a cargo do schema (dpetl transform).
"""
import argparse
import csv
import logging
import os
import re
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote, urlparse

import openpyxl
import requests
from dotenv import find_dotenv, load_dotenv

logger = logging.getLogger('obz')

GRAPH_URL = 'https://graph.microsoft.com/v1.0'

SHEET = 'BASE OBZ'
HEADER_ROW = 2

# Colunas da aba BASE OBZ, sem os espaços que algumas têm no fim do nome.
# Ficam de fora as colunas auxiliares das fórmulas da planilha:
# PROGRAMAUO, prog cod, ELEMENTO e FONTEUO.
COLUMNS = [
    'UNIDADE ORÇAMENTÁRIA',
    'N2',
    'SUB SIGLA',
    'N3',
    'PROGRAMA',
    'AÇÃO',
    'ELEMENTO_ITEM',
    'Agrupamento',
    'GRUPO',
    'FONTE',
    'DESCRIÇÃO DO ITEM',
    'NOVO?',
    'PREMISSA VOLUME',
    'VOLUME',
    'PREMISSA DE PREÇO',
    'PREÇO UNITÁRIO',
    'FREQUÊNCIA PAGAMENTO',
    'VALOR TOTAL ITEM',
    'CLASSIFICAÇÃO CENÁRIO',
    'DESCRIÇÃO DO CENÁRIO',
    'RISCO DE NÃO FAZER',
    'BENEFICIO AO FAZER',
    'PRIORIDADE N3',
    'PRIORIDADE N2',
    'PRIORIDADE N1',
    'PARECER DCMEFO',
    'DELIBERAÇÃO COFIN',
]

# Colunas preenchidas depois pela DCMEFO e pela COFIN: algumas planilhas
# não as têm, e então elas ficam vazias.
OPTIONAL = {'PARECER DCMEFO', 'DELIBERAÇÃO COFIN'}

# Colunas numéricas: um valor digitado como texto ('R$ 1.500,00') é
# convertido para número; o que não for reconhecido fica como está, para a
# validação do schema apontar.
NUMERIC = {
    'VOLUME', 'PREÇO UNITÁRIO', 'FREQUÊNCIA PAGAMENTO', 'VALOR TOTAL ITEM',
    'PRIORIDADE N3', 'PRIORIDADE N2', 'PRIORIDADE N1',
    'PARECER DCMEFO', 'DELIBERAÇÃO COFIN',
}
BRAZILIAN_NUMBER = re.compile(r'^-?\d{1,3}(\.\d{3})*(,\d+)?$|^-?\d+(,\d+)?$')

# Erros de fórmula do Excel, gravados como vazios
EXCEL_ERRORS = {'#N/A', '#REF!', '#VALUE!', '#DIV/0!', '#NAME?', '#NUM!',
                '#NULL!'}

FILENAME = re.compile(r'^(\d{4})\.xlsx$', re.IGNORECASE)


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


def download(site, drive, folder, raw_dir):
    """Baixa as planilhas da pasta do SharePoint, substituindo as locais."""
    session = graph_session()
    base = drive_url(session, site, drive)

    url = f'{base}/root:/{quote(folder.strip("/"))}:/children'
    items = []
    while url:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        body = response.json()
        items.extend(body['value'])
        url = body.get('@odata.nextLink')

    files = [item for item in items
             if 'file' in item and FILENAME.match(item['name'])]
    ignored = [item['name'] for item in items
               if 'file' in item and not FILENAME.match(item['name'])]

    if ignored:
        logger.warning('Arquivos ignorados na pasta: %s.', ', '.join(ignored))

    if not files:
        sys.exit(f'Nenhuma planilha <uo_cod>.xlsx encontrada em {folder}.')

    # Remove as planilhas antigas, para não compilar uma que saiu da pasta
    raw_dir.mkdir(parents=True, exist_ok=True)
    for path in raw_dir.glob('*.xlsx'):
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
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value).strip()


def to_number(text):
    """Converte um número em texto no formato brasileiro ('R$ 1.500,00')."""
    value = re.sub(r'^R\$\s*', '', text).replace(' ', '')
    if BRAZILIAN_NUMBER.match(value):
        return value.replace('.', '').replace(',', '.')
    return text


def read_workbook(path):
    """Lê as linhas preenchidas da aba BASE OBZ, com as colunas de COLUMNS."""
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        if SHEET not in workbook.sheetnames:
            raise ValueError(f'aba "{SHEET}" não encontrada')

        rows = workbook[SHEET].iter_rows(min_row=HEADER_ROW,
                                         values_only=True)
        header = [to_text(name) for name in next(rows, ())]

        # Nomes repetidos ficam com a primeira coluna
        position = {}
        for index, name in enumerate(header):
            position.setdefault(name, index)

        missing = [name for name in COLUMNS if name not in position]
        required = [name for name in missing if name not in OPTIONAL]
        if required:
            raise ValueError(f'colunas não encontradas: {", ".join(required)}')
        if missing:
            logger.warning('%s: colunas não encontradas, deixadas vazias: %s.',
                           path.name, ', '.join(missing))

        indexes = [position.get(name) for name in COLUMNS]
        uo = position['UNIDADE ORÇAMENTÁRIA']
        values = [position['PREÇO UNITÁRIO'], position['VALOR TOTAL ITEM']]
        errors = Counter()

        for values_row in rows:
            row = [*values_row, *[None] * (len(header) - len(values_row))]
            # Linhas sem unidade ou sem valor são o modelo vazio da planilha
            if not row[uo] or not any(row[index] for index in values):
                continue

            cells = []
            for name, index in zip(COLUMNS, indexes):
                value = None if index is None else row[index]
                text = to_text(value)
                if text in EXCEL_ERRORS:
                    errors[name, text] += 1
                    text = ''
                # Só células de texto: um número da planilha (1.125) já vem
                # com ponto decimal e não pode ser lido no formato brasileiro
                elif name in NUMERIC and isinstance(value, str) and text:
                    text = to_number(text)
                cells.append(text)
            yield cells

        for (name, error), count in errors.items():
            logger.warning('%s: %s células %s em "%s", deixadas vazias.',
                           path.name, count, error, name)
    finally:
        workbook.close()


def compile_workbooks(raw_dir, output, ano):
    """Junta as planilhas de raw_dir em um CSV. Retorna as que falharam."""
    paths = sorted(path for path in raw_dir.glob('*')
                   if FILENAME.match(path.name))

    if not paths:
        sys.exit(f'Nenhuma planilha <uo_cod>.xlsx encontrada em {raw_dir}.')

    failed = []
    total = 0
    output.parent.mkdir(parents=True, exist_ok=True)

    with open(output, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['ano', 'uo_cod', *COLUMNS])

        for path in paths:
            uo_cod = FILENAME.match(path.name).group(1)
            try:
                count = 0
                for row in read_workbook(path):
                    writer.writerow([ano, uo_cod, *row])
                    count += 1
            except Exception as error:
                logger.error('%s: %s', path.name, error)
                failed.append(path.name)
                continue

            if not count:
                logger.warning('%s: nenhuma linha preenchida.', path.name)
            total += count

    logger.info('%s linhas de %s planilhas gravadas em %s.',
                total, len(paths) - len(failed), output)
    return failed


def main():
    parser = argparse.ArgumentParser(
        description='Compila as planilhas do OBZ em um único CSV.')
    parser.add_argument('--output', required=True, type=Path,
                        help='CSV compilado.')
    parser.add_argument('--ano', required=True,
                        help='Ano de exercício do orçamento.')
    parser.add_argument('--raw-dir', type=Path,
                        help='Pasta das planilhas. Padrão: '
                             '<pasta do output>/unidades.')
    parser.add_argument('--site', help='Site do SharePoint.')
    parser.add_argument('--drive', help='Biblioteca de documentos do site.')
    parser.add_argument('--folder', help='Pasta das planilhas na biblioteca.')
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)-5.5s [%(name)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )

    raw_dir = args.raw_dir or args.output.parent / 'unidades'

    if args.site:
        if not args.folder:
            parser.error('--folder é obrigatório com --site.')
        download(args.site, args.drive, args.folder, raw_dir)

    failed = compile_workbooks(raw_dir, args.output, args.ano)
    if failed:
        logger.error('Planilhas não compiladas: %s.', ', '.join(failed))
        sys.exit(1)


if __name__ == '__main__':
    main()
