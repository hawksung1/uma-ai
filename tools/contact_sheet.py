"""Stitch many scan images into contact sheets (offline; does not touch the game).
  python tools/contact_sheet.py "shots/scan/c*.png" --cols 2 --out shots/sheet --per 10 --crop 0 190
Output: <out>0.png, <out>1.png, ... (--per images per sheet, 0 = all in one file <out>.png).
--crop Y0 Y1 crops each image vertically (default: no crop). Never commit shots/."""
import argparse, glob
import cv2
import numpy as np


def build_sheet(ims, cols):
    while len(ims) % cols:
        ims.append(np.zeros_like(ims[0]))
    rows = [np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]
    return np.vstack(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pattern")
    ap.add_argument("--cols", type=int, default=1)
    ap.add_argument("--out", default="shots/sheet")
    ap.add_argument("--per", type=int, default=0)
    ap.add_argument("--crop", type=int, nargs=2, metavar=("Y0", "Y1"))
    a = ap.parse_args()
    fs = sorted(glob.glob(a.pattern))
    if not fs:
        raise SystemExit("no files match " + a.pattern)
    ims = [cv2.imread(f) for f in fs]
    if a.crop:
        ims = [im[a.crop[0]:a.crop[1], :] for im in ims]
    per = a.per or len(ims)
    for s in range(0, len(ims), per):
        name = f"{a.out}{s // per}.png" if a.per else f"{a.out}.png"
        cv2.imwrite(name, build_sheet(ims[s:s + per], a.cols))
        print("wrote", name)


if __name__ == "__main__":
    main()
