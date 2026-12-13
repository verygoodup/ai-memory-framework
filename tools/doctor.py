#!/usr/bin/env python3
"""记忆体检自检脚本（纯标准库）。

扫描记忆 Markdown 文件，按收据六字段与每月体检三类扫描出清单：
1. 过期：复核期限已过仍标「现行」，或核查日期超过 30 天的状态类条目。
2. 冲突：标注「冲突/待裁决」却没有取代关系，或同一收据状态值不合法。
3. 悬空：待办/待确认没有负责人、触发条件或期限。
另查收据字段是否齐全（来源、核查、状态、复核、取代，缺一即报）。

用法：
    python3 tools/doctor.py <文件或目录> [更多路径...] [--today YYYY-MM-DD]

--today 用于固定「今天」以便复现结果；不给则用系统日期。
退出码：0 = 无发现；1 = 有发现；2 = 用法或读取错误。
本脚本只报告，不修改任何文件。
"""

import re
import sys
from datetime import date, timedelta
from pathlib import Path

RECEIPT_FIELDS = ["来源", "核查", "状态", "复核", "取代"]
VALID_STATUS = ["现行", "已取代", "待复核", "已失效"]
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
FIELD_RE = {name: re.compile(name + r"[：:]\s*([^；;）)]*)") for name in RECEIPT_FIELDS}


def parse_date(text):
    m = DATE_RE.search(text or "")
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def is_receipt_line(line):
    return sum(1 for name in RECEIPT_FIELDS if name + "：" in line or name + ":" in line) >= 2


def check_file(path, today):
    findings = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        return [("读取失败", 0, str(exc))]
    skip_section = False
    for lineno, line in enumerate(lines, 1):
        text = line.strip()
        if text.startswith('#'):
            skip_section = '预期结果' in text
        if skip_section:
            continue
        if not text:
            continue
        if is_receipt_line(text):
            values = {}
            for name in RECEIPT_FIELDS:
                m = FIELD_RE[name].search(text)
                values[name] = m.group(1).strip() if m else None
            missing = [n for n, v in values.items() if not v]
            if missing:
                findings.append(("收据缺字段", lineno, "缺：" + "、".join(missing) + "｜" + text[:80]))
            status = values.get("状态") or ""
            if status and not any(status.startswith(s) for s in VALID_STATUS):
                findings.append(("状态值不合法", lineno, "状态=" + status + "｜" + text[:80]))
            review_date = parse_date(values.get("复核"))
            if review_date and review_date < today and status.startswith("现行"):
                findings.append(("过期未复核", lineno,
                                 f"复核期限 {review_date} 已过仍标现行｜" + text[:80]))
            checked = parse_date(values.get("核查"))
            if checked and checked < today - timedelta(days=30) and status.startswith("现行"):
                findings.append(("核查超30天", lineno,
                                 f"核查日期 {checked} 距今超 30 天仍标现行｜" + text[:80]))
        supersede = FIELD_RE["取代"].search(text)
        supersede_val = supersede.group(1).strip() if supersede else ""
        if "待裁决" in text and supersede_val in ("", "无"):
            findings.append(("冲突未标注取代关系", lineno, text[:80]))
        if ("待办" in text or "待确认" in text) and not any(
                k in text for k in ("负责人", "触发", "期限", "截止")):
            findings.append(("悬空待办", lineno, "无负责人/触发条件/期限｜" + text[:80]))
    return findings


def collect(paths):
    files = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            files.extend(sorted(p.rglob("*.md")))
        elif p.is_file():
            files.append(p)
        else:
            print(f"路径不存在：{raw}", file=sys.stderr)
            return None
    return files


def main(argv):
    today = date.today()
    paths = []
    i = 0
    while i < len(argv):
        if argv[i] == "--today" and i + 1 < len(argv):
            today = parse_date(argv[i + 1])
            if today is None:
                print("--today 须为 YYYY-MM-DD", file=sys.stderr)
                return 2
            i += 2
        else:
            paths.append(argv[i])
            i += 1
    if not paths:
        print(__doc__)
        return 2
    files = collect(paths)
    if files is None:
        return 2
    total = 0
    for f in files:
        findings = check_file(f, today)
        if findings:
            print(f"\n{f}")
            for kind, lineno, detail in findings:
                print(f"  第{lineno}行 [{kind}] {detail}")
            total += len(findings)
    print(f"\n扫描 {len(files)} 个文件（基准日期 {today}），发现 {total} 项。")
    print("只报告不擅改：逐项裁决后按处置四选一（复核/标取代/删除/保留）处理。")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
