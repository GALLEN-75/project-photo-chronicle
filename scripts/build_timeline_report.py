#!/usr/bin/env python3
"""
build_timeline_report.py — 从 timeline.json 生成《项目时间线报告》Markdown 骨架，
AI/人再往里填"阶段判断、管理信号、经验教训"。

用法:
    python3 build_timeline_report.py timeline.json -o report.md --project "示例大厦" --role "项目经理"

报告结构（复盘向）:
  一、项目概况  二、时间线  三、进度管理复盘  四、质量安全复盘
  五、协调与变更  六、经验教训(发现→原因→对策)  七、可复用清单  附录:照片证据索引
"""
import argparse, json, datetime

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("timeline")
    ap.add_argument("-o", "--out", default="report.md")
    ap.add_argument("--project", default="未命名项目")
    ap.add_argument("--role", default="项目经理")
    args = ap.parse_args()

    tl = json.load(open(args.timeline, encoding="utf-8"))
    items = tl["items"]
    first, last = items[0]["shot_at"][:10], items[-1]["shot_at"][:10]
    unverified = [i for i in items if i["source"] != "exif"]

    L = []
    A = L.append
    A(f"# {args.project} 工程项目管理总结（照片证据版）")
    A("")
    A(f"> 生成时间: {tl['generated_at']} ｜ 复盘视角: {args.role} ｜ 照片证据: {tl['count']} 张")
    A(f"> 照片覆盖: {first} → {last}")
    A("")
    A("## 一、项目概况")
    A("")
    A("- 项目名称: " + args.project)
    A("- 建筑规模/结构形式: （待填）")
    A("- 合同工期 vs 实际工期: （待填）")
    A("- 我的角色与职责范围: " + args.role)
    A("")
    A("## 二、项目全生命周期时间线")
    A("")
    A("| 月份 | 照片数 | 推断阶段 | 关键事件 |")
    A("|---|---|---|---|")
    for m, c in tl["by_month"].items():
        A(f"| {m} | {c} | （AI/人工填：基坑/主体/砌筑/机电/装修/竣工…） | （待填） |")
    A("")
    A("### 照片密度信号（自动检测，需人工核实原因）")
    A("")
    if tl.get("spikes"):
        A("**密度突增日（疑似抢工/赶节点/迎检）:**")
        A("")
        for s in tl["spikes"]:
            A(f"- {s['day']}: {s['count']} 张（中位数 {s['x_median']}x）→ 当时发生了什么？（待填）")
        A("")
    if tl.get("gaps"):
        A("**空白期（疑似春节/冬歇/停工/断档）:**")
        A("")
        for g in tl["gaps"]:
            A(f"- {g['from']} → {g['to']}（{g['days']} 天无照片）→ 当时发生了什么？（待填）")
        A("")
    A("## 三、进度管理复盘")
    A("")
    A("（节点达成情况、滞后原因、赶工措施与代价 —— 每条挂照片日期证据）")
    A("")
    A("## 四、质量安全管理复盘")
    A("")
    A("（隐患照片清单 + 整改闭环情况；验收类照片对应的关键节点）")
    A("")
    A("## 五、协调与变更管理")
    A("")
    A("（签证/变更节点、各方协调事件 —— 建议与微信群记录对照）")
    A("")
    A("## 六、经验与教训")
    A("")
    A("> 铁律：每条 = 发现了什么 → 为什么会这样 → 下个项目怎么防")
    A("")
    A("| # | 发现了什么 | 为什么 | 下个项目怎么防 | 证据日期 |")
    A("|---|---|---|---|---|")
    A("| 1 | （待填） | （待填） | （待填） | （日期） |")
    A("")
    A("## 七、可复用的管理清单（给下一个项目）")
    A("")
    A("- [ ] （待填）")
    A("")
    A("## 附录：照片证据索引")
    A("")
    A("| 日期 | 时间 | 文件 | 时间可信度 | 阶段/事件 |")
    A("|---|---|---|---|---|")
    for i in items:
        ok = "EXIF ✓" if i["source"] == "exif" else "⚠文件时间(待核实)"
        A(f"| {i['shot_at'][:10]} | {i['shot_at'][11:16]} | {i['file']} | {ok} | （待填） |")

    if unverified:
        A("")
        A(f"> ⚠ 共 {len(unverified)} 张照片无 EXIF，时间用文件修改时间兜底，复盘引用时请先核实。")

    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))
    print(f"[build_timeline_report] {args.out} 已生成（骨架，待填阶段判断与经验教训）")

if __name__ == "__main__":
    main()
