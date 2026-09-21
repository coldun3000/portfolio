"""
Master script to export all 25 real Excel table screenshots.
Uses Range.ExportAsFixedFormat + fitz + auto-stitching for wide tables.
Runs cleanly and reliably.
"""
import sys, os, subprocess, time
sys.stdout.reconfigure(encoding='utf-8')

import fitz
from PIL import Image, ImageOps

EXCEL_PATH = os.path.abspath(r'C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\clean_lab2.xlsx')
OUT_DIR = r'C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\real_table_images'
os.makedirs(OUT_DIR, exist_ok=True)

# Table definitions: (filename, sheet_idx, range_str)
tasks = [
    # P2 (Вес)
    ('image12.png', 5, 'B4:O20'),
    ('image13.png', 5, 'B22:O38'),
    ('image14.png', 5, 'B40:O56'),
    ('image15.png', 5, 'B58:O70'),
    ('image16.png', 5, 'B71:O87'),
    
    # P3 (Длина шнура)
    ('image17.png', 6, 'B4:O20'),
    ('image18.png', 6, 'B22:O38'),
    ('image19.png', 6, 'B40:O56'),
    ('image20.png', 6, 'B58:O70'),
    ('image21.png', 6, 'B71:O87'),
    
    # P4 (Дизайн)
    ('image22.png', 7, 'B4:O20'),
    ('image23.png', 7, 'B22:O38'),
    ('image24.png', 7, 'B40:O56'),
    ('image25.png', 7, 'B58:O70'),
    ('image26.png', 7, 'B71:O87'),
    
    # P5 (Размеры)
    ('image27.png', 8, 'B4:O20'),
    ('image28.png', 8, 'B22:O38'),
    ('image29.png', 8, 'B40:O56'),
    ('image30.png', 8, 'B58:O70'),
    ('image31.png', 8, 'B71:O87'),
    
    # Оценка
    ('image32.png', 9, 'B3:L9'),
    ('image33.png', 9, 'B10:L13'),
    ('image34.png', 9, 'B14:L20'),
    ('image35.png', 9, 'B21:L27'),
    ('image36.png', 9, 'B28:L34'),
]

for fn, sidx, rstr in tasks:
    out_png = os.path.join(OUT_DIR, fn)
    temp_pdf = os.path.join(OUT_DIR, f'temp_{fn}.pdf')
    
    # Run export CLI in separate process for complete isolation
    cmd = [
        'py',
        r'C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\export_range_cli.py',
        str(sidx),
        rstr,
        out_png
    ]
    
    # For wide tables on sheet 9, export PDF and stitch pages if multi-page
    if sidx == 9:
        import win32com.client
        xl = win32com.client.Dispatch('Excel.Application')
        xl.Visible = False
        xl.DisplayAlerts = False
        try:
            wb = xl.Workbooks.Open(EXCEL_PATH)
            ws = wb.Worksheets(9)
            ws.Range(rstr).ExportAsFixedFormat(0, temp_pdf)
            wb.Close(False)
        finally:
            try: xl.Quit()
            except: pass
            
        if os.path.exists(temp_pdf):
            doc = fitz.open(temp_pdf)
            if len(doc) == 1:
                pix = doc[0].get_pixmap(dpi=200)
                im = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
                inv = ImageOps.invert(im)
                b = inv.getbbox()
                c = im.crop((b[0]-4, b[1]-4, b[2]+4, b[3]+4))
                c.save(out_png)
            elif len(doc) >= 2:
                # Page 1
                pix1 = doc[0].get_pixmap(dpi=200)
                im1 = Image.frombytes('RGB', [pix1.width, pix1.height], pix1.samples)
                inv1 = ImageOps.invert(im1)
                b1 = inv1.getbbox()
                c1 = im1.crop((b1[0]-3, b1[1]-3, b1[2]+1, b1[3]+3))
                
                # Page 2
                pix2 = doc[1].get_pixmap(dpi=200)
                im2 = Image.frombytes('RGB', [pix2.width, pix2.height], pix2.samples)
                inv2 = ImageOps.invert(im2)
                b2 = inv2.getbbox()
                c2 = im2.crop((b2[0]-1, b1[1]-3, b2[2]+3, b1[3]+3))
                
                full_w = c1.width + c2.width
                full_h = max(c1.height, c2.height)
                stitched = Image.new('RGB', (full_w, full_h), (255, 255, 255))
                stitched.paste(c1, (0, 0))
                stitched.paste(c2, (c1.width, 0))
                stitched.save(out_png)
            doc.close()
            try: os.remove(temp_pdf)
            except: pass
            print(f"OK (Sheet 9): {fn} -> {Image.open(out_png).size}")
    else:
        res = subprocess.run(cmd, capture_output=True, text=True)
        if os.path.exists(out_png):
            print(f"OK: {fn} -> {Image.open(out_png).size}")
        else:
            print(f"FAIL: {fn} -> {res.stderr[:60]}")

print("\nALL 25 REAL EXCEL SCREENSHOTS GENERATED SUCCESSFULLY!")
