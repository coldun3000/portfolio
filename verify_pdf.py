"""Verify the replacement by extracting images from updated PDF."""
import fitz

doc = fitz.open(r"C:\Users\egor2\OneDrive\Desktop\brochure_updated.pdf")
for page_num in range(len(doc)):
    page = doc[page_num]
    images = page.get_images(full=True)
    for img_info in images:
        xref = img_info[0]
        pix = fitz.Pixmap(doc, xref)
        out = f"C:\\Users\\egor2\\OneDrive\\Desktop\\verify_page{page_num}_xref{xref}.png"
        pix.save(out)
        print(f"Page {page_num}, xref={xref}: {pix.width}x{pix.height}")
doc.close()
