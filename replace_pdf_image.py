"""Rebuild brochure: keep page 0 from original, create page 1 from new image."""
import fitz
from PIL import Image
import io, os

BROCHURE = r"C:\Users\egor2\OneDrive\Desktop\brochure_cropped_300dpi.pdf"
NEW_IMAGE = r"C:\Users\egor2\OneDrive\Desktop\макет ред.jpg"
OUTPUT = r"C:\Users\egor2\OneDrive\Desktop\brochure_updated.pdf"

# Open original
orig = fitz.open(BROCHURE)

# Get page 1 dimensions (in points)
page1 = orig[1]
page1_rect = page1.rect
print(f"Page 1 rect: {page1_rect}")

# Create new document
new_doc = fitz.open()

# Copy page 0 as-is
new_doc.insert_pdf(orig, from_page=0, to_page=0)

# Create new page 1 with same dimensions
new_page = new_doc.new_page(width=page1_rect.width, height=page1_rect.height)

# Insert new image filling the entire page
new_page.insert_image(new_page.rect, filename=NEW_IMAGE)

orig.close()

new_doc.save(OUTPUT, garbage=4, deflate=True)
new_doc.close()

print(f"Done: {OUTPUT} ({os.path.getsize(OUTPUT)} bytes)")

# Verify by rendering pages
doc = fitz.open(OUTPUT)
for i in range(len(doc)):
    page = doc[i]
    pix = page.get_pixmap(dpi=150)
    out = f"C:\\Users\\egor2\\OneDrive\\Desktop\\preview_page{i}.png"
    pix.save(out)
    print(f"Preview page {i}: {pix.width}x{pix.height} -> {out}")
doc.close()
