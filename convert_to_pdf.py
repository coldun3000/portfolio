"""Convert attached image to PDF at 300 DPI."""
from PIL import Image
import sys
import os

def convert_image_to_pdf(input_path, output_path, dpi=300):
    img = Image.open(input_path)
    
    # Convert to RGB if necessary (PDF doesn't support RGBA)
    if img.mode in ('RGBA', 'P', 'LA'):
        img = img.convert('RGB')
    
    # Resample to improve quality if image is low-res
    # Calculate target size at 300 DPI based on current physical dimensions
    current_dpi = img.info.get('dpi', (72, 72))
    if isinstance(current_dpi, tuple):
        cdpi_x, cdpi_y = current_dpi
    else:
        cdpi_x = cdpi_y = current_dpi
    
    # Scale factor to reach 300 DPI
    scale_x = dpi / cdpi_x if cdpi_x > 0 else dpi / 72
    scale_y = dpi / cdpi_y if cdpi_y > 0 else dpi / 72
    
    if scale_x > 1.0 or scale_y > 1.0:
        new_width = int(img.width * scale_x)
        new_height = int(img.height * scale_y)
        img = img.resize((new_width, new_height), Image.LANCZOS)
    
    # Save as PDF at 300 DPI
    img.save(output_path, 'PDF', resolution=dpi)
    print(f"OK: {output_path} ({os.path.getsize(output_path)} bytes, {dpi} DPI)")

if __name__ == '__main__':
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else input_file.rsplit('.', 1)[0] + '.pdf'
    convert_image_to_pdf(input_file, output_file)
