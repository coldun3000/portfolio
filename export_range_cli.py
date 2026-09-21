"""
Export a single Excel range to PDF and render to cropped PNG.
Usage: py export_range_cli.py <sheet_idx> <range_str> <output_png>
"""
import sys, os, time
sys.stdout.reconfigure(encoding='utf-8')

if len(sys.argv) < 4:
    print("Usage: py export_range_cli.py <sheet_idx> <range_str> <output_png>")
    sys.exit(1)

sheet_idx = int(sys.argv[1])
range_str = sys.argv[2]
out_png = os.path.abspath(sys.argv[3])

import win32com.client, fitz
from PIL import Image, ImageOps

excel_path = os.path.abspath(r'C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\clean_lab2.xlsx')
temp_pdf = os.path.splitext(out_png)[0] + '.pdf'

xl = win32com.client.Dispatch('Excel.Application')
xl.Visible = False
xl.DisplayAlerts = False

try:
    wb = xl.Workbooks.Open(excel_path)
    ws = wb.Worksheets(sheet_idx)
    rng = ws.Range(range_str)
    rng.ExportAsFixedFormat(0, temp_pdf)
    try:
        wb.Close(False)
    except:
        pass
finally:
    try:
        xl.Quit()
    except:
        pass

if os.path.exists(temp_pdf):
    doc = fitz.open(temp_pdf)
    pix = doc[0].get_pixmap(dpi=200)
    doc.close()
    try:
        os.remove(temp_pdf)
    except:
        pass
    
    im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    inv = ImageOps.invert(im)
    bbox = inv.getbbox()
    if bbox:
        cropped = im.crop((bbox[0]-4, bbox[1]-4, bbox[2]+4, bbox[3]+4))
        cropped.save(out_png)
        print(f"SUCCESS: {out_png} -> {cropped.size}")
    else:
        im.save(out_png)
        print(f"SUCCESS: {out_png} (no crop) -> {im.size}")
else:
    print(f"ERROR: {temp_pdf} was not created")
    sys.exit(1)
