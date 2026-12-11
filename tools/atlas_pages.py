"""Cut a tall decoded atlas into side-by-side pages on grey, for reading its text.

    python -X utf8 tools/atlas_pages.py PNG OUT.png [PAGE_H=544] [COLS=4]
"""
import sys

from PIL import Image

src, out = sys.argv[1], sys.argv[2]
ph = int(sys.argv[3]) if len(sys.argv) > 3 else 544
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 4
im = Image.open(src).convert('RGBA')
bg = Image.new('RGBA', im.size, (110, 110, 110, 255))
bg.alpha_composite(im)
im = bg.convert('RGB')
n = (im.size[1] + ph - 1) // ph
rows = (n + cols - 1) // cols
sheet = Image.new('RGB', (cols * (im.size[0] + 6), rows * ph), (60, 0, 60))
for k in range(n):
    part = im.crop((0, k * ph, im.size[0], min(im.size[1], (k + 1) * ph)))
    sheet.paste(part, (k % cols * (im.size[0] + 6), k // cols * ph))
sheet.save(out)
print(out, sheet.size)
