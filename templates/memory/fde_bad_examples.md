# FDE 预埋错例（全部虚构）

本文件把私有区 `memory/` 的四类典型缺陷各埋一处，用 `## <路径>` 分节模拟对应文件，供 `tools/doctor.py` 自测。基准日期 2026-12-14 运行：

```bash
python3 tools/doctor.py templates/memory/fde_bad_examples.md --today 2026-12-14
```

## memory/workflows/example-task.md

- 步骤一：收集材料（可交 AI）
- 步骤二：生成初稿（可交 AI）
- 本节故意不写负责人与人工门禁。

## memory/assets/index.md

- 示例脚本：`scripts/does-not-exist.py`
- 本节故意索引一个不存在的相对路径。

## memory/inbox/weekly_action.md

- 示例行动甲 status: active
- 示例行动乙 status: active
- 本节故意放两条活跃行动。

## memory/inbox/stale-draft.md

- 日期：2026-11-20
- 示例草稿，故意超过 7 天未转正未清理。

## memory/checklists/quality_rules.md

- 示例规则甲：数字必须带出处（复核：2027-01-14）
- 示例规则乙：引用前先核对原文（样本2；复核：2026-11-01）
- 规则甲故意缺样本来源，规则乙故意过复核期限。

## 预期结果（基准日期 2026-12-14）

应逐项报出：`missing_owner`、`missing_human_gate`、`dangling_asset`、`focus_overload`、`stale_inbox`、`stale_rule`（两条）。
