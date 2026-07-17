import os
from PIL import Image

src_dir = r"C:\Users\User\.gemini\antigravity-ide\brain\bc601b93-fd54-4777-b142-05e188977aca"
dst_dir = r"C:\Users\User\Desktop\EscalateAI_LinkedIn"

src_path = os.path.join(src_dir, "clean_landing_1784288773931.png")
dst_path = os.path.join(dst_dir, "1_Landing_Page.png")

if os.path.exists(src_path):
    try:
        with Image.open(src_path) as img:
            width, height = img.size
            crop_border = 12
            left = crop_border
            top = crop_border
            right = width - crop_border
            bottom = height - crop_border
            
            cropped = img.crop((left, top, right, bottom))
            cropped.save(dst_path)
            print("Successfully processed and copied: 1_Landing_Page.png")
    except Exception as e:
        print(f"Error: {e}")
else:
    print("Source not found")
