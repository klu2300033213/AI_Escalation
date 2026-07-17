import os
from PIL import Image

folder = r"C:\Users\User\Desktop\EscalateAI_LinkedIn"
if not os.path.exists(folder):
    print("Folder does not exist")
    exit(1)

for filename in os.listdir(folder):
    if filename.endswith(".png"):
        filepath = os.path.join(folder, filename)
        try:
            with Image.open(filepath) as img:
                width, height = img.size
                # Crop 12 pixels from left, top, right, bottom to strip the blue recording frame
                crop_border = 12
                left = crop_border
                top = crop_border
                right = width - crop_border
                bottom = height - crop_border
                
                cropped = img.crop((left, top, right, bottom))
                cropped.save(filepath)
                print(f"Successfully cropped border from: {filename}")
        except Exception as e:
            print(f"Error processing {filename}: {e}")
