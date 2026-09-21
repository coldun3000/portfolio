"""Analyze images in the brochure PDF."""
import fitz  # PyMuPDF

doc = fitz.open(r"C:\Users\egor2\OneDrive\Desktop\brochure_cropped_300dpi.pdf")

for page_num in range(len(doc)):
    page = doc[page_num]
    images = page.get_images(full=True)
    print(f"Page {page_num}: {len(images)} images")
    for i, img in enumerate(images):
        xref = img[0]
        pix = fitz.Pixmap(doc, xref)
        print(f"  Image {i}: xref={xref}, size={pix.width}x{pix.height}, colorspace={pix.colorspace}, bpc={img[7]}")
        pix = None

doc.close()
