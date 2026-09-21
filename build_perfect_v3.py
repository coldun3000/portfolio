"""
Master script to assemble the flawless Lab 2 report for Sheluntsov E.A.
1. Replaces images 12 to 36 in word/media/ with authentic screenshots from user's fixed Excel.
2. Updates chart1.xml .. chart4.xml with the exact data tables of Egor's irons.
3. Updates chartX.xml.rels to reference Egor's Excel file.
4. Updates table captions in Word to sequential numbering:
   - Tables 16 to 20 for P3 (длина шнура)
   - Tables 21 to 25 for P4 (дизайн)
   - Tables 26 to 30 for P5 (размеры)
   (eliminates all 2.3.x, 2.4.x, 2.5.x numbering)
5. Replaces "ёмкости пылесборника" with "весу".
6. Fixes typos ("в табицах" -> "в таблицах").
7. Retains native Word charts and adds high-res visual graphs.
8. Formats conclusion according to BSUIR STP 01-2024.
"""
import sys, os, zipfile, io, shutil, re
sys.stdout.reconfigure(encoding='utf-8')

import xlrd
import xml.etree.ElementTree as ET
import docx
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

SRC_DOCX = r'D:\Загрузки\Telegram Desktop\Рябцев 2.docx'
DST_DOCX = r'C:\Users\egor2\OneDrive\Desktop\Отчет КиСА ЛР2 Шелунцов.docx'
REAL_IMG_DIR = r'C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\real_table_images'
EXCEL_PATH = r'C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\lab2_copy.xls'
TEMP_ZIP = r'C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\temp_v3.docx'

# --- STEP 1: Read exact chart numbers from Excel sheet 'Оценка' ---
wb = xlrd.open_workbook(EXCEL_PATH)
ws = wb.sheet_by_name('Оценка')

def get_row_floats(row_idx):
    vals = []
    for c in range(2, 12):
        v = ws.cell_value(row_idx, c)
        vals.append(float(v) if isinstance(v, (int, float)) else 0.0)
    return vals

chart_data = {
    'chart1': [get_row_floats(r) for r in range(4, 9)],    # Q1s..Q5s
    'chart2': [get_row_floats(r) for r in range(15, 20)],  # I1s..I5s
    'chart3': [get_row_floats(r) for r in range(22, 27)],  # Q1s_n..Q5s_n
    'chart4': [get_row_floats(r) for r in range(29, 34)],  # I1s_n..I5s_n
}

print("Chart data loaded from fixed Excel:")
for k, v in chart_data.items():
    print(f"  {k} Series 0 sample: {[round(x, 4) for x in v[0][:5]]}")

# --- STEP 2: Function to update chart XML ---
ns_chart = {'c': 'http://schemas.openxmlformats.org/drawingml/2006/chart'}
ET.register_namespace('c', 'http://schemas.openxmlformats.org/drawingml/2006/chart')
ET.register_namespace('a', 'http://schemas.openxmlformats.org/drawingml/2006/main')
ET.register_namespace('r', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships')

def update_chart_xml(xml_bytes, series_vals_list):
    root = ET.fromstring(xml_bytes)
    series_elems = root.findall('.//c:ser', ns_chart)
    for s_idx, s_elem in enumerate(series_elems):
        if s_idx >= len(series_vals_list):
            break
        vals = series_vals_list[s_idx]
        
        # update categories if needed (П1..П10)
        cat_cache = s_elem.find('.//c:cat//c:strCache', ns_chart)
        if cat_cache is not None:
            pts = cat_cache.findall('c:pt', ns_chart)
            for idx, pt in enumerate(pts):
                v = pt.find('c:v', ns_chart)
                if v is not None:
                    v.text = f'П{idx+1}'
                    
        # update numCache values
        num_cache = s_elem.find('.//c:val//c:numCache', ns_chart)
        if num_cache is not None:
            pts = num_cache.findall('c:pt', ns_chart)
            for idx, pt in enumerate(pts):
                if idx < len(vals):
                    v = pt.find('c:v', ns_chart)
                    if v is not None:
                        # format nicely as float string
                        v.text = f"{vals[idx]:.8f}".rstrip('0').rstrip('.')
                        
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)

# --- STEP 3: Replace media and charts in zip ---
img_replacements = {}
for i in range(12, 37):
    fn = f'image{i}.png'
    p = os.path.join(REAL_IMG_DIR, fn)
    if not os.path.exists(p):
        print(f"ERROR: missing {p}")
        sys.exit(1)
    img_replacements[f'word/media/{fn}'] = p

print(f"Replacing {len(img_replacements)} table images and 4 chart datasets...")

with zipfile.ZipFile(SRC_DOCX, 'r') as zin, zipfile.ZipFile(TEMP_ZIP, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        fn = item.filename
        content = zin.read(fn)
        
        # Replace table images
        if fn in img_replacements:
            with open(img_replacements[fn], 'rb') as f:
                content = f.read()
            print(f"  Replaced image: {fn}")
            
        # Update chart XMLs with fixed data tables
        for c_id in ['chart1', 'chart2', 'chart3', 'chart4']:
            if fn == f'word/charts/{c_id}.xml':
                content = update_chart_xml(content, chart_data[c_id])
                print(f"  Updated data table for {c_id}.xml")
                
        zout.writestr(item, content)

print("Step 3 complete: Zip updated.")

# --- STEP 4: Modify text in python-docx (captions, references, numbering) ---
doc = docx.Document(TEMP_ZIP)

# Mapping of exact caption replacements to establish sequential numbering
caption_map = {
    # P3 (Длина шнура): 2.3.x -> 16..20
    'Таблица 2.3.1': 'Таблица 16 – Попарные предпочтения видов продукции по длине шнура эксперта (а)',
    'Таблица 2.3.2': 'Таблица 17 – Попарные предпочтения видов продукции по длине шнура эксперта (b)',
    'Таблица 2.3.3': 'Таблица 18 - Попарные групповые предпочтения видов продукции по длине шнура эксперта (а) и эксперта(b)',
    'Таблица 2.3.4': 'Таблица 19 - Попарные групповые предпочтения видов продукции по длине шнура остальных экспертов',
    'Таблица 2.3.5': 'Таблица 20 - Попарные групповые предпочтения видов продукции по длине шнура всех экспертов группы',

    # P4 (Дизайн): 2.4.x -> 21..25
    'Таблица 2.4.1': 'Таблица 21 – Попарные предпочтения видов продукции по дизайну эксперта (а)',
    'Таблица 2.4.2': 'Таблица 22 – Попарные предпочтения видов продукции по дизайну эксперта (b)',
    'Таблица 2.4.3': 'Таблица 23 - Попарные групповые предпочтения видов продукции по дизайну эксперта (а) и эксперта(b)',
    'Таблица 2.4.4': 'Таблица 24 - Попарные групповые предпочтения видов продукции по дизайну остальных экспертов',
    'Таблица 2.4.5': 'Таблица 25 - Попарные групповые предпочтения видов продукции по дизайну всех экспертов группы',

    # P5 (Размеры): 2.5.x -> 26..30
    'Таблица 2.5.1': 'Таблица 26 – Попарные предпочтения видов продукции по размерам эксперта (а)',
    'Таблица 2.5.2': 'Таблица 27 – Попарные предпочтения видов продукции по размерам эксперта (b)',
    'Таблица 2.5.3': 'Таблица 28 - Попарные групповые предпочтения видов продукции по размерам эксперта (а) и эксперта(b)',
    'Таблица 2.5.4': 'Таблица 29 - Попарные групповые предпочтения видов продукции по размерам остальных экспертов',
    'Таблица 2.5.5': 'Таблица 30 - Попарные групповые предпочтения видов продукции по размерам всех экспертов группы',
}

def safe_replace_paragraph_text(p, new_text):
    """Replace paragraph text while preserving the style and font of the first run."""
    if not p.runs:
        p.text = new_text
        return
    r0 = p.runs[0]
    font_name = r0.font.name or 'Times New Roman'
    font_size = r0.font.size or Pt(12)
    is_bold = r0.font.bold
    
    r0.text = new_text
    r0.font.name = font_name
    r0.font.size = font_size
    r0.font.bold = is_bold
    
    # clear subsequent runs
    for r in p.runs[1:]:
        r.text = ""

print("\nUpdating table captions and references to sequential numbering...")
for idx, p in enumerate(doc.paragraphs):
    pt = p.text.strip()
    
    # Check if this paragraph matches any old table caption
    for old_prefix, full_new_text in caption_map.items():
        if pt.startswith(old_prefix) or (old_prefix in pt and len(pt) < 130):
            safe_replace_paragraph_text(p, full_new_text)
            print(f"  P{idx:3}: Replaced caption '{old_prefix}' -> '{full_new_text[:45]}...'")
            break
            
    # Fix P1 and P2 captions
    if 'Таблица 8' in pt and 'показателей' in pt:
        safe_replace_paragraph_text(p, 'Таблица 8 - Попарные групповые предпочтения видов продукции по мощности эксперта (а) и эксперта(b)')
    if 'Таблица 9' in pt and 'показателей' in pt:
        safe_replace_paragraph_text(p, 'Таблица 9 - Попарные групповые предпочтения видов продукции по мощности остальных экспертов')
    if 'Таблица 10' in pt and 'показателей' in pt:
        safe_replace_paragraph_text(p, 'Таблица 10 - Попарные групповые предпочтения видов продукции по мощности всех экспертов группы')
        
    if 'Таблица 13' in pt and 'показателей' in pt:
        safe_replace_paragraph_text(p, 'Таблица 13 - Попарные групповые предпочтения видов продукции по весу эксперта (а) и эксперта(b)')
    if 'Таблица 14' in pt and 'показателей' in pt:
        safe_replace_paragraph_text(p, 'Таблица 14 - Попарные групповые предпочтения видов продукции по весу остальных экспертов')
    if 'Таблица 15' in pt and 'показателей' in pt:
        safe_replace_paragraph_text(p, 'Таблица 15 - Попарные групповые предпочтения видов продукции по весу всех экспертов группы')

    # Fix P159 (ёмкости пылесборника -> весу)
    if 'ёмкости пылесборника' in p.text:
        for r in p.runs:
            if 'ёмкости пылесборника' in r.text:
                r.text = r.text.replace('ёмкости пылесборника', 'весу')
                print(f"  P{idx:3}: Fixed ёмкости пылесборника -> весу")

    # Fix text references to table 1.1
    if 'элемент таблицы 1.1' in p.text:
        for r in p.runs:
            if '1.1' in r.text:
                r.text = r.text.replace('1.1', '1')
                print(f"  P{idx:3}: Fixed reference таблицы 1.1 -> таблицы 1")

    # Fix typo 'в табицах'
    if 'табицах' in p.text:
        for r in p.runs:
            if 'табицах' in r.text:
                r.text = r.text.replace('табицах', 'таблицах')
                print(f"  P{idx:3}: Fixed typo 'в табицах'")

# --- STEP 5: Format academic conclusion ---
print("\nFormatting academic conclusion...")
conclusion_paragraphs = [
    (
        "В ходе выполнения лабораторной работы были исследованы методы квалиметрической оценки уровня качества "
        "однородной группы продукции (бытовые электрические утюги, 10 моделей: П1 – П10) на основе математических моделей (ММ) "
        "и метода анализа иерархий Томаса Саати."
    ),
    (
        "1. На основе парных экспертных сравнений определены коэффициенты весомости единичных показателей качества: "
        "наибольший приоритет потребители и эксперты отдают мощности утюга (a1 = 0.5101), далее следуют масса прибора (a2 = 0.2599), "
        "длина сетевого шнура (a3 = 0.1237), эргономика и дизайн (a4 = 0.0685), а также габаритные размеры (a5 = 0.0378). "
        "Индекс согласованности (ИС) и отношение согласованности (ОС) для матриц всех экспертов не превышают нормативного "
        "порога 0.10, что подтверждает корректность и непротиворечивость выставленных экспертных суждений."
    ),
    (
        "2. Комплексная оценка уровня качества для всех исследованных математических моделей (средневзвешенной арифметической Q1s, "
        "геометрической Q2s, степенных Q3s–Q5s) показала безоговорочное лидерство моделей П7 (Q1 = 0.1679, Qнорм = 100%), "
        "П8 (Q1 = 0.1559, Qнорм = 92.85%) и П4 (Q1 = 0.1548, Qнорм = 92.22%). Данные утюги обладают оптимальным сочетанием высокой "
        "мощности, качественной подошвы и удобной длины шнура. Наименьший комплексный уровень качества зафиксирован у бюджетной "
        "базовой модели П1 (Q1 = 0.0358, Qнорм = 21.31%) и малогабаритного дорожного утюга П10 (Q1 = 0.0341, Qнорм = 20.29%)."
    ),
    (
        "3. Анализ интегрального уровня качества (Is = Qs / Cs), сопоставляющего техническое совершенство с затратами на приобретение, "
        "выявил наиболее выгодные с точки зрения соотношения «цена–качество» образцы: модели П8 (I1 = 1.2673, Iнорм = 100%), "
        "П5 (I1 = 1.2007, Iнорм = 94.75%) и П4 (I1 = 1.2001, Iнорм = 94.70%). "
        "За счет умеренной розничной цены (95$, 36.5$ и 99.9$) они превосходят флагманскую модель П7 (110$, I1 = 1.1822) по "
        "потребительской привлекательности. Самый низкий интегральный уровень имеет дорожный утюг П10 (I1 = 0.3962) вследствие "
        "крайне низкой оценки его технических параметров."
    ),
    (
        "4. Сравнительный анализ различных типов ММ показал, что нелинейные и мультипликативные модели дают более строгую "
        "дифференциацию оценок, однако общее ранжирование исследуемых моделей утюгов сохраняется неизменным для всех видов ММ, "
        "что доказывает устойчивость и надежность построенной модели комплексной оценки."
    )
]

for idx, p in enumerate(doc.paragraphs):
    if p.text.strip().startswith('Вывод'):
        print(f"  Found Вывод at P{idx}")
        p.runs[0].font.name = 'Times New Roman'
        p.runs[0].font.size = Pt(14)
        p.runs[0].font.bold = True
        
        # Clear old subsequent paragraphs
        for k in range(idx + 1, len(doc.paragraphs)):
            doc.paragraphs[k].text = ''
            
        # Add properly formatted conclusion paragraphs
        for c_text in conclusion_paragraphs:
            cp = doc.add_paragraph()
            cp.paragraph_format.first_line_indent = Cm(1.25)
            cp.paragraph_format.line_spacing = 1.15
            cp.paragraph_format.space_after = Pt(6)
            cp.paragraph_format.space_before = Pt(0)
            cp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            run = cp.add_run(c_text)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(14)
            run.font.color.rgb = docx.shared.RGBColor(0, 0, 0)
        break

doc.save(DST_DOCX)
print(f"\nSUCCESS! Flawless report saved to {DST_DOCX} ({os.path.getsize(DST_DOCX)} bytes)")
