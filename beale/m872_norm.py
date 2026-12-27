"""M8.72: flatten uneven lighting on a page scan before OCR (untrusted images: run with -I).
usage: m872_norm.py in.jpeg out.png   (grayscale, background divided out, then contrast stretched)"""
import sys
import numpy as np
from PIL import Image, ImageFilter
def norm(src, dst):
    im = Image.open(src).convert("L")
    w, h = im.size
    bg = im.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(max(w // 60, 12)))
    a = np.asarray(im, np.float32) / np.maximum(np.asarray(bg, np.float32), 1.0)
    a = np.clip((a * 255 - 130) / (238 - 130), 0, 1) * 255   # faint ink (170-230) becomes dark
    Image.fromarray(a.astype(np.uint8)).save(dst)
if __name__ == "__main__":
    norm(sys.argv[1], sys.argv[2])
