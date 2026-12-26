import sys
from PIL import Image

path, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
im = Image.open(path)
w = min(w, im.width)
h = min(h, im.height)
out = im.crop((0, 0, w, h))
if out.mode in ("RGBA", "P"):
    out = out.convert("RGB")
out.save(path, "PNG")
print(f"{path.split(chr(92))[-1]} -> {out.width}x{out.height}")
