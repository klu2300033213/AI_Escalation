
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from pptx import Presentation

prs = Presentation('POWER4.pptx')
for i, slide in enumerate(prs.slides):
    print(f'\n===== SLIDE {i+1} =====')
    for shape in slide.shapes:
        if hasattr(shape, 'text') and shape.text.strip():
            print(f'[{shape.name}]: {shape.text}')
