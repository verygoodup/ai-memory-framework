# AI Memory Framework

你的 AI 助手记性很好，但它记的配额、价格、机器状态上周就过期了，它还当真的用。这个框架解决的就是这件事：让 AI 的记忆带保质期。

## 特点

- **每条易变事实带收据**：说法、来源、核查日期、状态、复核期限、取代关系六个字段写在条目旁边。哪条过期了、哪条被新说法取代了，一眼看出来，不用靠人记性分辨。
- **体检脚本只报告、不擅改**：`tools/doctor.py` 扫描记忆文件，列出过期、冲突、悬空待办和收据缺字段，输出清单就停手。改不改、怎么改，人拍板。
- **五个现成配方**：`recipes/` 里每月体检、收据填写、冲突裁决、个人 FDE 四审、五岗位交接各一个文件，头部写清触发条件、只读还是可写、交付什么，正文有步骤和停止条件，复制过去就能照着跑。
- **个人 FDE 接入层**：新用户先把自己当第一个客户跑四审（流程/岗位/产出/资产），产出落私有区 `memory/` 并收敛出唯一本周行动；五岗位按最小读写权限分工交接，doctor 新增流程无主、资产悬空、行动过载、草稿滞留与规则老化检查。
- **不绑模型**：记忆就是自有 Markdown 文件，脚本是纯 Python 标准库，没有依赖。换哪个 AI，文件不动，直接接着用；记忆不进厂商黑盒。
- **带预埋错误的示例**：`examples/sample-memory.md` 里过期、冲突、悬空、缺字段各埋一处并附预期结果，跑一遍就知道体检抓不抓得住。

## 快速开始

```bash
git clone https://github.com/verygoodup/ai-memory-framework.git
cd ai-memory-framework
python3 tools/doctor.py examples/sample-memory.md --today 2026-12-13
python3 tools/doctor.py templates/memory/fde_bad_examples.md --today 2026-12-14
```

最后一条会对示例记忆做体检，应当逐项报出里面埋的过期、冲突、悬空和缺字段。换成你自己的记忆目录即可：

```bash
python3 tools/doctor.py <你的记忆目录>
```

## 目录

- `templates/`：记忆包模板、评测记录模板、FDE 预埋错例（`templates/memory/fde_bad_examples.md`）
- `docs/`：字段说明、脱敏清单、收据格式与每月体检
- `recipes/`：每月体检、收据填写、冲突裁决、个人 FDE 四审、五岗位交接五个配方
- `tools/doctor.py`：体检脚本
- `examples/`：预埋错误示例（全部虚构）
- `CHANGELOG.md`：版本变更记录

## 边界

本仓库只放通用框架与空模板。真实记忆包、客户资料、密钥、个人数据不进仓库，保存在本地私有目录。

## 版本更新

- **v7（2026-12-14）**：新增个人 FDE 接入与运营层——四审配方、五岗位分权交接配方、FDE 预埋错例，doctor.py 新增 missing_owner/missing_human_gate、dangling_asset、focus_overload、stale_inbox/stale_rule 检查（纯标准库，只报告不改写）。

- **v6（2026-12-14）**：README 按「先说痛点、特点写成具体好处、带快速开始」重写，版本更新收成一节；框架内容未变。
- **v5（2026-12-13）**：新增三个配方、体检脚本 `doctor.py` 和预埋错误示例；发现可借鉴的形式当天调整、当天发版。
- **v4（2026-12-13 首发）**：易变事实收据六字段加每月体检，MIT 许可公开。

## 许可

MIT。随便用，保留版权声明即可。
