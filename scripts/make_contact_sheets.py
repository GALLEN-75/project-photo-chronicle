#!/usr/bin/env python3
"""
make_contact_sheets.py — 把照片按拍摄时间排序，拼成带日期标注的拼图(contact sheet)，
供 AI 视觉模型逐批判断施工阶段，或供人快速翻阅。

用法:
    python3 make_contact_sheets.py <照片文件夹> -o sheets/ [--per-sheet 12] [--thumb 320]

配合 extract_exif.py 的 timeline.json 可精确按拍摄时间排序:
    python3 make_contact_sheets.py <照片文件夹> --timeline timeline.json -o sheets/
"""
import argparse, json, os, datetime
from PIL import Image, ImageDraw, ImageFont

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".tif", ".tiff", ".bmp"}

def load_font(size=16):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/dejavu/DejaVuSans.ttf",
              "/System/Library/Fonts/Helvetica.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("-o", "--out", default="sheets")
    ap.add_argument("--timeline", help="extract_exif.py 输出的 timeline.json(按拍摄时间排序)")
    ap.add_argument("--per-sheet", type=int, default=12)
    ap.add_argument("--thumb", type=int, default=320, help="缩略图宽度(默认320)")
    ap.add_argument("--cols", type=int, default=3)
    args = ap.parse_args()

    # 收集文件
    if args.timeline:
        tl = json.load(open(args.timeline, encoding="utf-8"))
        seq = [(os.path.join(args.folder, i["file"]), i["shot_at"]) for i in tl["items"]]
    else:
        seq = []
        for f in sorted(os.listdir(args.folder)):
            if os.path.splitext(f)[1].lower() in IMG_EXT:
                seq.append((os.path.join(args.folder, f), f))
    seq = [(f, t) for f, t in seq if os.path.exists(f)]

    os.makedirs(args.out, exist_ok=True)
    font = load_font(16)
    TH = int(args.thumb * 1.25)
    LB = 26
    per = args.per_sheet
    ns = (len(seq) + per - 1) // per
    if ns == 0:
        print("未找到照片"); return

    for si in range(ns):
        batch = seq[si * per:(si + 1) * per]
        rows = (len(batch) + args.cols - 1) // args.cols
        W = args.cols * (args.thumb + 10) + 20
        H = rows * (TH + LB) + 30
        sheet = Image.new("RGB", (W, H), (18, 18, 20))
        dr = ImageDraw.Draw(sheet)
        dr.text((12, 6), f"SHEET {si+1}/{ns}  (chronological)", fill=(200, 200, 200), font=font)
        for i, (path, ts) in enumerate(batch):
            r, c = divmod(i, args.cols)
            x0, y0 = 10 + c * (args.thumb + 10), 24 + r * (TH + LB)
            try:
                im = Image.open(path).convert("RGB")
                im.thumbnail((args.thumb - 8, TH - 8))
                sheet.paste(im, (x0 + 4, y0))
            except Exception:
                dr.text((x0 + 8, y0 + 20), "load fail", fill=(255, 80, 80), font=font)
            label = ts[:16].replace("T", " ") if ts and len(ts) >= 16 else os.path.basename(path)
            dr.text((x0 + 6, y0 + TH + 4), f"#{si*per+i+1}  {label}", fill=(120, 220, 255), font=font)
        outp = os.path.join(args.out, f"sheet_{si+1:02d}.jpg")
        sheet.save(outp, quality=82)
    print(f"[make_contact_sheets] {len(seq)} 张 → {ns} 张拼图 → {args.out}/")

if __name__ == "__main__":
    main()
