"""
Export tables 32 to 36 from Sheet 9 of fixed clean_lab2.xlsx with stitching.
"""
import sys, os, time
sys.stdout.reconfigure(encoding='utf-8')

import win32com.client, fitz
from PIL import Image, ImageOps

EXCEL_PATH = os.path.abspath(r'C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\clean_lab2.xlsx')
OUT_DIR = r'C:\Users\egor2\.gemini\antigravity\playground\azure-meteor\real_table_images'

tasks = [
    ('image32.png', 'B3:L9'),
    ('image33.png', 'B10:L13'),
    ('image34.png', 'B14:L20'),
    ('image35.png', 'B21:L27'),
    ('image36.png', 'B28:L34'),
]

for fn, rstr in tasks:
    out_png = os.path.join(OUT_DIR, fn)
    temp_pdf = os.path.join(OUT_DIR, f'temp_{fn}.pdf')
    
    xl = win32com.client.Dispatch('Excel.Application')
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
            pix1 = doc[0].get_pixmap(dpi=200)
            im1 = Image.frombytes('RGB', [pix1.width, pix1.height], pix1.samples)
            inv1 = ImageOps.invert(im1)
            b1 = inv1.getbbox()
            c1 = im1.crop((b1[0]-3, b1[1]-3, b1[2]+1, b1[3]+3))
            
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
        print(f"SUCCESS: {fn} -> {Image.open(out_png).size}")
    else:
        print(f"FAILED: {fn}")

print("ALL SHEET 9 TABLES EXPORTED FROM FIXED EXCEL!")
