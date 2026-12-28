#!/usr/bin/env python3
"""
extract_exif.py — 批量提取照片拍摄时间，生成项目时间线数据。

用法:
    python3 extract_exif.py <照片文件夹> -o timeline.json [--recursive]

输出 timeline.json 结构:
{
  "generated_at": "...",
  "source": "<文件夹>",
  "count": 98,
  "items": [ {"file", "shot_at", "source", "size"} ... ],   # 按 shot_at 升序
  "by_month": {"2023-11": 7, ...},
  "by_day": {"2023-12-25": 8, ...},
  "gaps": [ {"from": "2024-02-01", "to": "2024-02-28", "days": 27} ... ],  # >= --gap-days 天无照片
  "spikes": [ {"day": "2023-12-25", "count": 8, "x_median": 1.7} ... ]     # 照片密度突增日
}

时间来源优先级: EXIF DateTimeOriginal > CreateDate > DateTime > 文件 mtime(标记 unverified)
"""
import argparse, json, os, sys, datetime, collections

DAY = datetime.timedelta(days=1)

def parse_exif_dt(s):
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.datetime.strptime(str(s).strip(), fmt)
        except Exception:
            pass
    return None

def shot_time(path):
    """返回 (datetime, source)。source: exif | mtime(unverified)"""
    try:
        from PIL import Image
        img = Image.open(path)
        exif = img._getexif() or {}
        for tag in (36867, 36868, 306):  # DateTimeOriginal, CreateDate, DateTime
            if tag in exif:
                dt = parse_exif_dt(exif[tag])
                if dt:
                    return dt, "exif"
    except Exception:
        pass
    try:
        # HEIC/HEIF 兜底（需 pip install pillow-heif）
        from pillow_heif import register_heif_opener
        register_heif_opener()
        from PIL import Image
        img = Image.open(path)
        exif = img.getexif()
        for tag in (36867, 36868, 306):
            v = exif.get(tag)
            if v:
                dt = parse_exif_dt(v)
                if dt:
                    return dt, "exif"
    except Exception:
        pass
    st = os.stat(path)
    return datetime.datetime.fromtimestamp(st.st_mtime), "mtime(unverified)"

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".tif", ".tiff", ".bmp"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("-o", "--out", default="timeline.json")
    ap.add_argument("--recursive", action="store_true")
    ap.add_argument("--gap-days", type=int, default=10, help="连续无照片天数视为空白期(默认10)")
    ap.add_argument("--spike-x", type=float, default=1.5, help="日照片数超过中位数倍数视为突增(默认1.5)")
    args = ap.parse_args()

    root = args.folder
    files = []
    if args.recursive:
        for r, _, fs in os.walk(root):
            files += [os.path.join(r, f) for f in fs]
    else:
        files = [os.path.join(root, f) for f in os.listdir(root) if os.path.isfile(os.path.join(root, f))]
    files = [f for f in files if os.path.splitext(f)[1].lower() in IMG_EXT]

    items = []
    for f in files:
        dt, src = shot_time(f)
        items.append({
            "file": os.path.relpath(f, root),
            "shot_at": dt.strftime("%Y-%m-%d %H:%M:%S") if dt else None,
            "source": src,
            "size": os.path.getsize(f),
        })
    items = [i for i in items if i["shot_at"]]
    items.sort(key=lambda x: x["shot_at"])

    by_day = collections.Counter(i["shot_at"][:10] for i in items)
    by_month = collections.Counter(i["shot_at"][:7] for i in items)

    # 空白期检测
    days = sorted(by_day)
    gaps = []
    for a, b in zip(days, days[1:]):
        d0, d1 = datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)
        span = (d1 - d0).days - 1
        if span >= args.gap_days:
            gaps.append({"from": d0.isoformat(), "to": d1.isoformat(),
                         "days": span,
                         "hint": "春节/冬歇/停工/管理断档 —— 需人工核实原因"})

    # 密度突增检测（与前后7日中位数比较）
    import statistics
    spikes = []
    for day, cnt in by_day.items():
        window = [by_day.get((datetime.date.fromisoformat(day) + datetime.timedelta(days=k)).isoformat(), 0)
                  for k in range(-7, 8) if k != 0]
        vals = [w for w in window if w > 0]
        med = statistics.median(vals) if vals else 0
        if cnt >= med * args.spike_x and cnt >= 4:
            spikes.append({"day": day, "count": cnt,
                           "x_median": round(cnt / med, 1) if med else None,
                           "hint": "抢工/赶节点/迎检 —— 需人工核实"})

    out = {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "source": root, "count": len(items),
        "items": items, "by_month": dict(sorted(by_month.items())),
        "by_day": dict(sorted(by_day.items())),
        "gaps": gaps, "spikes": spikes,
    }
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)

    print(f"[extract_exif] 共 {len(items)} 张照片 → {args.out}")
    print("月份分布:", "  ".join(f"{k}:{v}" for k, v in sorted(by_month.items())))
    if gaps:
        print("空白期:", ", ".join(f"{g['from']}→{g['to']}({g['days']}天)" for g in gaps))
    if spikes:
        print("密度突增:", ", ".join(f"{s['day']}({s['count']}张,{s['x_median']}x)" for s in spikes))
    unverified = sum(1 for i in items if i["source"] != "exif")
    if unverified:
        print(f"⚠ {unverified} 张无 EXIF(用文件时间兜底), 时间可信度低 — 建议改用原图")

if __name__ == "__main__":
    main()
