#!/usr/bin/env python3
"""pochitron2 の BOM（Excel）を組立マニュアルのパーツリストから作る。

  python3 penplotter/manual/build_bom.py      # -> penplotter/manual/pochitron2_bom.xlsx

パーツリストは pochitron2_assembly_manual.md の表がもと（数量はアセンブリの
実体の数）。

pochitron2_bom.xlsx には購入先・URL・価格などの手入力があり、作り直すと消える。
そのため、ファイルがあるときは上書きせずに止まる。部品を変えたら xlsx を直接直す。
手入力を捨てて作り直すときだけ --force を付ける。
"""
import os
import re
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, 'pochitron2_assembly_manual.md')
OUT = os.path.join(HERE, 'pochitron2_bom.xlsx')

FONT = 'Arial'
HEAD_FILL = PatternFill('solid', start_color='1F3864')
TOTAL_FILL = PatternFill('solid', start_color='D9E1F2')
THIN = Side(style='thin', color='BFBFBF')
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def clean(cell):
    """Markdown のセルを Excel の文字に（\\_ や ** やリンクを外す）"""
    cell = cell.replace('\\_', '_').replace('**', '').strip()
    cell = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1 (\2)', cell)
    return cell


def tables(section):
    """見出し section の下にある表（行のリスト）を順に返す"""
    text = open(MD, encoding='utf-8').read()
    start = text.index('## ' + section + '\n')
    end = text.find('\n## ', start + 1)
    body = text[start:end if end > 0 else None]
    out, cur = [], []
    for line in body.split('\n'):
        if line.startswith('|'):
            cells = [clean(c) for c in line.strip().strip('|').split('|')]
            if not all(re.fullmatch(r'\s*-+\s*', c) for c in cells):
                cur.append(cells)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def qty(text):
    """「各 1」「12」などから数を取り出す"""
    m = re.search(r'\d+', text)
    return int(m.group()) if m else None


def sheet(wb, title, note, header, rows, widths, qty_col, total_label=None):
    ws = wb.create_sheet(title)
    ws['A1'] = title
    ws['A1'].font = Font(name=FONT, size=14, bold=True)
    ws['A2'] = note
    ws['A2'].font = Font(name=FONT, size=9, color='595959')
    r0 = 4
    for c, h in enumerate(header, 1):
        cell = ws.cell(row=r0, column=c, value=h)
        cell.font = Font(name=FONT, bold=True, color='FFFFFF')
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = BOX
    for i, row in enumerate(rows, 1):
        for c, v in enumerate(row, 1):
            cell = ws.cell(row=r0 + i, column=c, value=v)
            cell.font = Font(name=FONT)
            cell.border = BOX
            cell.alignment = Alignment(vertical='top', wrap_text=True,
                                       horizontal='center' if c in (1, qty_col) else 'left')
    last = r0 + len(rows)
    if total_label:
        t = last + 1
        ws.cell(row=t, column=2, value=total_label)
        col = get_column_letter(qty_col)
        ws.cell(row=t, column=qty_col, value=f'=SUM({col}{r0 + 1}:{col}{last})')
        for c in range(1, len(header) + 1):
            cell = ws.cell(row=t, column=c)
            cell.font = Font(name=FONT, bold=True)
            cell.fill = TOTAL_FILL
            cell.border = BOX
            cell.alignment = Alignment(horizontal='center' if c in (1, qty_col) else 'left')
    for c, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.freeze_panes = ws.cell(row=r0 + 1, column=1)
    ws.print_title_rows = f'{r0}:{r0}'
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return ws


if os.path.exists(OUT) and '--force' not in sys.argv[1:]:
    sys.exit(f'{OUT} には手入力があるので上書きしません（作り直すなら --force）')

wb = Workbook()
wb.remove(wb.active)

# 印刷部品（「A / B」で「各 1」の行は 2 行に分ける）
printed = []
for name, n, step, note in tables('パーツリスト：印刷部品')[0][1:]:
    names = [s.strip() for s in name.split('/')] if '各' in n else [name]
    for nm in names:
        printed.append([len(printed) + 1, nm, qty(n), step, note])
sheet(wb, '印刷部品', 'STL/3MF は penplotter/stl/。同じ部品が複数でもファイルは 1 つ。',
      ['No.', '部品', '個数', '使う工程', '備考'], printed, [6, 34, 8, 12, 70], 3, '計')

# 購入品（ねじ・ナット・ワッシャは別シート）
bought = []
for name, spec, n, step in tables('パーツリスト：購入品')[0][1:]:
    each = '各' in n
    bought.append([len(bought) + 1, name, spec, qty(n), '各' if each else '', step])
sheet(wb, '購入品', '数量はアセンブリに置いてある実体の数。「各」は仕様欄の部品それぞれの数。'
      'ねじ・ナット・ワッシャの内訳は「ねじ」シート。',
      ['No.', '部品', '型番・仕様', '個数', '', '使う工程'], bought, [6, 24, 80, 8, 5, 12], 4)

# オプション（電池）：本体の個数には含めない
option = [[i, a, s, qty(n), step] for i, (a, s, n, step)
          in enumerate(tables('パーツリスト：オプション（電池で動かす）')[0][1:], 1)]
sheet(wb, 'オプション（電池）', '充電器の代わりにモバイルバッテリーで動かすときの部品。ほかのシートの個数には含まない。',
      ['No.', '部品', '型番・仕様', '個数', '使う工程'], option, [6, 24, 80, 8, 12], 4)

# ねじ：購入数（合計は式）と使う場所
t = tables('パーツリスト：購入品（ねじ・ナット・ワッシャ）')
screws = [[i, a, qty(b)] for i, (a, b) in enumerate([r for r in t[0][1:] if '計' not in r[0]], 1)]
ws = sheet(wb, 'ねじ', '購入数（ペンヘッドの分を含む）。予備を少し多めに用意すると安心。',
           ['No.', 'ねじ', '購入数'], screws, [6, 24, 10], 3, 'ねじ 計')
nuts = [[i, a, qty(b)] for i, (a, b) in enumerate(t[1][1:], 1)]
sheet(wb, 'ナット・ワッシャ', '購入数', ['No.', '品名', '購入数'], nuts, [6, 24, 10], 3)

use = []
for part, rows in (('本体', t[2][1:]), ('本体', t[3][1:]), ('ペンヘッド', t[4][1:])):
    for a, b, c in rows:
        use.append([len(use) + 1, part, a, qty(b), c])
sheet(wb, '使う場所', 'ワッシャは表に書いた場所以外には入れない。',
      ['No.', '部位', 'ねじ・ナット・ワッシャ', '数', '使う場所（工程）'], use, [6, 12, 24, 6, 90], 4)

wb.save(OUT)
print(OUT)
