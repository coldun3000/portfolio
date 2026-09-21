"""
Regenerate high-resolution line graphs from the fixed Excel data.
"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')

import xlrd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

EXCEL = r'C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\lab2_copy.xls'
OUT = r'c:\Users\egor2\.gemini\antigravity\playground\azure-meteor\tbl_imgs'
os.makedirs(OUT, exist_ok=True)

wb = xlrd.open_workbook(EXCEL)
ws = wb.sheet_by_name('Оценка')

products = [f'П{i}' for i in range(1, 11)]
x = np.arange(10)

def get_row_data(start_r, end_r):
    res = {}
    for r in range(start_r, end_r):
        label = str(ws.cell_value(r, 1)).strip()
        vals = []
        for c in range(2, 12):
            v = ws.cell_value(r, c)
            try:
                vals.append(float(v))
            except:
                vals.append(0.0)
        res[label] = vals
    return res

# Chart 1: Qs (rows 4 to 8, 0-indexed: 4..9)
Q = get_row_data(4, 9)
# Chart 2: Is (rows 15 to 19, 0-indexed: 15..20)
I = get_row_data(15, 20)
# Chart 3: Qs норм (rows 22 to 26, 0-indexed: 22..27)
Qn = get_row_data(22, 27)
# Chart 4: Is норм (rows 29 to 33, 0-indexed: 29..34)
In = get_row_data(29, 34)

colors = ['#1F4E79', '#C00000', '#2E75B6', '#FFC000', '#70AD47']
markers = ['o', 's', '^', 'D', 'v']

def make_graph(data_dict, title, ylabel, path):
    fig, ax = plt.subplots(figsize=(10, 5), dpi=200)
    for i, (label, vals) in enumerate(data_dict.items()):
        ax.plot(x, vals, marker=markers[i % len(markers)], label=label,
                color=colors[i % len(colors)], markersize=5, linewidth=1.8)
    ax.set_xticks(x)
    ax.set_xticklabels(products, fontsize=10, fontweight='bold')
    ax.set_ylabel(ylabel, fontsize=10, fontweight='bold')
    ax.set_title(title, fontsize=11, fontweight='bold', pad=10)
    ax.legend(fontsize=9, loc='best', framealpha=0.9)
    ax.grid(True, linestyle='--', alpha=0.4)
    plt.tight_layout()
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    print(f"Generated {os.path.basename(path)} ({os.path.getsize(path)} bytes)")

make_graph(Q, 'График 1 – Сравнение комплексных оценок качества различных моделей', 'Комплексная оценка Qs', os.path.join(OUT, 'graph1.png'))
make_graph(I, 'График 2 – Сравнение интегральных уровней качества различных моделей', 'Интегральный уровень Is', os.path.join(OUT, 'graph2.png'))
make_graph(Qn, 'График 3 – Нормированные комплексные оценки уровня качества продукции', 'Нормированная оценка Qs норм', os.path.join(OUT, 'graph3.png'))
make_graph(In, 'График 4 – Нормированный интегральный уровень качества продукции', 'Нормированный уровень Is норм', os.path.join(OUT, 'graph4.png'))

print("ALL 4 GRAPHS REGENERATED!")
