#!/usr/bin/env python3
"""记忆体检自检脚本（纯标准库）。

扫描记忆 Markdown 文件，按收据六字段与每月体检三类扫描出清单：
1. 过期：复核期限已过仍标「现行」，或核查日期超过 30 天的状态类条目。
2. 冲突：标注「冲突/待裁决」却没有取代关系，或同一收据状态值不合法。
3. 悬空：待办/待确认没有负责人、触发条件或期限。
另查收据字段是否齐全（来源、核查、状态、复核、取代，缺一即报）。
个人 FDE 运营层四项检查（只报告不改写）：
4. 流程无主/无门禁：workflows/*.md 缺「负责岗位」报 missing_owner，缺「须人把关」报 missing_human_gate。
5. 资产悬空：assets/index.md 索引的相对路径不存在报 dangling_asset。
6. 行动过载：inbox/weekly_action.md 中 status: active 超过 1 条报 focus_overload。
7. 草稿滞留/规则老化：inbox 草稿超 7 天报 stale_inbox；quality_rules.md 规则缺样本来源或过复核期限报 stale_rule。
templates/memory/fde_bad_examples.md 用「## <路径>」分节模拟上述文件，可直接自测。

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
    rel = path.as_posix()
    numbered = list(enumerate(lines, 1))
    if path.name == "fde_bad_examples.md":
        for vpath, buf in _sections(lines):
            findings.extend(fde_checks(vpath, buf, today, path.parent))
    else:
        findings.extend(fde_checks(rel, numbered, today, path.parent))
        # real inbox draft without explicit date: fall back to mtime
        if "/inbox/" in "/" + rel and not rel.endswith("weekly_action.md") \
                and not any(k == "stale_inbox" for k, _, _ in findings) and "日期" not in "\n".join(lines):
            import datetime as _dt
            mtime = _dt.date.fromtimestamp(path.stat().st_mtime)
            if mtime < today - timedelta(days=7):
                findings.append(("stale_inbox", 0, f"草稿修改日期 {mtime} 超 7 天未转正/清理｜" + rel))
    return findings


ASSET_PATH_RE = re.compile(r"`([^`]+\.(?:py|md|txt|json|ya?ml|sh))`")
ACTIVE_RE = re.compile(r"status\s*[:：]\s*active|状态\s*[:：]\s*active", re.I)


def _sections(lines):
    """Yield (virtual_path, [(lineno, text), ...]) for ## <path> sections."""
    current, buf = None, []
    for lineno, line in enumerate(lines, 1):
        m = re.match(r"##\s+(\S+/\S+\.md)\s*$", line.strip())
        if m:
            if current:
                yield current, buf
            current, buf = m.group(1), []
        elif current:
            buf.append((lineno, line))
    if current:
        yield current, buf


def fde_checks(rel, numbered_lines, today, base_dir):
    """FDE checks for one real or virtual file. rel uses forward slashes."""
    findings = []
    text = "\n".join(t for _, t in numbered_lines)
    first = numbered_lines[0][0] if numbered_lines else 0
    if "/workflows/" in "/" + rel or rel.startswith("workflows/"):
        if "负责岗位" not in text:
            findings.append(("missing_owner", first, "流程缺负责岗位｜" + rel))
        if "须人把关" not in text:
            findings.append(("missing_human_gate", first, "流程缺须人把关标记｜" + rel))
    if rel.endswith("assets/index.md"):
        for lineno, line in numbered_lines:
            for cand in ASSET_PATH_RE.findall(line):
                if "://" in cand or cand.startswith("/"):
                    continue
                if not (base_dir / cand).exists() and not (Path.cwd() / cand).exists():
                    findings.append(("dangling_asset", lineno, "索引路径不存在：" + cand))
    if rel.endswith("inbox/weekly_action.md"):
        actives = [(n, t) for n, t in numbered_lines if ACTIVE_RE.search(t)]
        if len(actives) > 1:
            findings.append(("focus_overload", actives[1][0],
                             f"活跃行动 {len(actives)} 条，超过 1 条｜" + rel))
    if "/inbox/" in "/" + rel and not rel.endswith("weekly_action.md"):
        dated = parse_date(text.split("日期", 1)[1][:20]) if "日期" in text else None
        if dated and dated < today - timedelta(days=7):
            findings.append(("stale_inbox", first, f"草稿日期 {dated} 超 7 天未转正/清理｜" + rel))
    if rel.endswith("checklists/quality_rules.md"):
        for lineno, line in numbered_lines:
            t = line.strip()
            if not t.startswith("- ") or "规则" not in t:
                continue
            review = parse_date(t.split("复核", 1)[1][:20]) if "复核" in t else None
            if "来源" not in t and "样本" not in t:
                findings.append(("stale_rule", lineno, "规则缺样本来源｜" + t[:80]))
            elif review and review < today:
                findings.append(("stale_rule", lineno, f"规则复核期限 {review} 已过｜" + t[:80]))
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
