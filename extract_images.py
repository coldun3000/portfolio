"""Extract images from brochure PDF to identify which one to replace."""
import fitz

doc = fitz.open(r"C:\Users\egor2\OneDrive\Desktop\brochure_cropped_300dpi.pdf")

for page_num in range(len(doc)):
    page = doc[page_num]
    images = page.get_images(full=True)
    for i, img_info in enumerate(images):
        xref = img_info[0]
        pix = fitz.Pixmap(doc, xref)
        out = f"C:\\Users\\egor2\\OneDrive\\Desktop\\extracted_page{page_num}_xref{xref}.png"
        pix.save(out)
        print(f"Page {page_num}, xref={xref}: {pix.width}x{pix.height} -> {out}")
        pix = None

doc.close()
