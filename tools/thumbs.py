"""Labelled thumbnail sheets of decoded images (alpha composited on mid grey), for the graphics survey.

    python -X utf8 tools/thumbs.py OUT_PREFIX COLS SCALE PNG..   -> OUT_PREFIX_00.png ... (COLS x 6 per sheet)
"""
import os
import sys

from PIL import Image, ImageDraw


def main():
    prefix, cols, scale = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
    files = sys.argv[4:]
    rows = 6
    per = cols * rows
    cw, ch = int(512 * scale), int(272 * scale) + 12
    for k in range(0, len(files), per):
        sheet = Image.new('RGB', (cols * cw, rows * ch), (40, 0, 40))
        dr = ImageDraw.Draw(sheet)
        for j, p in enumerate(files[k:k + per]):
            im = Image.open(p).convert('RGBA')
            bg = Image.new('RGBA', im.size, (128, 128, 128, 255))
            bg.alpha_composite(im)
            im = bg.convert('RGB')
            im.thumbnail((cw - 2, ch - 14))
            x, y = j % cols * cw, j // cols * ch
            sheet.paste(im, (x, y + 12))
            dr.text((x + 2, y), os.path.splitext(os.path.basename(p))[0], fill=(255, 255, 0))
        out = '%s_%02d.png' % (prefix, k // per)
        os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
        sheet.save(out)
        print(out)


if __name__ == '__main__':
    main()
