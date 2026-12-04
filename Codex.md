# Codebase LLM Wiki for Codex

Ask for a Wiki deliverable in natural language, or invoke [`$codebase-wiki`](.agents/skills/codebase-wiki/SKILL.md) explicitly.
Read [Install and upgrade](.agents/skills/codebase-wiki/references/install-workflow.md) for the dry-run, explicit apply and target checks.
Use Python 3.11 or later.

```powershell
python .agents/skills/codebase-wiki/scripts/install-framework.py install --target 'C:/path/to/your-repo' --surface codex --format json
```

## Copilot prompt equivalents

The first column is the Copilot shortcut. The second gives a natural-language request for Codex and links to its workflow.

| Copilot prompt | Codex request |
| --- | --- |
| `/ingest-module` | 「分析 src/orders 並預覽 Wiki 更新」 · [Interactive Ingest](.agents/skills/codebase-wiki/references/ingest-workflow.md) |
| `/ingest-batch` | 「全量 Ingest 此專案」 · [Batch Ingest](.agents/skills/codebase-wiki/references/ingest-workflow.md) |
| `/query-wiki` | 「先查 Wiki，說明建立任務流程」 · [Query](.agents/skills/codebase-wiki/references/query-workflow.md) |
| `/lint-wiki` | 「檢查 Wiki 健康，先回報」 · [Lint](.agents/skills/codebase-wiki/references/lint-checklist.md) |
| `/functional-exploration` | 「盤點目前所有功能，只回報」 · [Functional exploration](.agents/skills/codebase-wiki/references/functional-exploration-workflow.md) |
| `/code-audit` | 「對訂單入口做程式健檢，只回報」 · [Codebase audit](.agents/skills/codebase-wiki/references/code-audit-workflow.md) |
| `/code-archaeology` | 「追查結帳流程與 Git 變更」 · [Archaeology](.agents/skills/codebase-wiki/references/code-archaeology-workflow.md) |
| `/new-adr` | 「保存資料庫選型決策」 · [ADR](.agents/skills/codebase-wiki/references/adr-workflow.md) |
| `/save-synthesis` | 「把這次分析保存到 Wiki」 · [Synthesis](.agents/skills/codebase-wiki/references/synthesis-workflow.md) |
| `/verify-ba` | 「驗證這份 Markdown 需求」 · [Requirements verification](.agents/skills/codebase-wiki/references/ba-verification-workflow.md) |
| `/business-analysis-doc` | 「建立訂單 BA 文件」 · [Business analysis](.agents/skills/codebase-wiki/references/business-analysis-workflow.md) |
| `/system-analysis-doc` | 「建立訂單 SA 文件」 · [System analysis](.agents/skills/codebase-wiki/references/system-analysis-workflow.md) |
| `/system-design-doc` | 「建立訂單 SD 文件」 · [System design](.agents/skills/codebase-wiki/references/system-design-workflow.md) |
| `/export-notebooklm` | 「預覽 NotebookLM 的現況 BA／SA 匯出」 · [NotebookLM export](.agents/skills/codebase-wiki/references/notebooklm-export-workflow.md) |
| `/visualize-wiki` | 「畫一張建立任務的互動流程圖」 · [Visualization](.agents/skills/codebase-wiki/references/visualization-workflow.md) |
| `/update-index` | 「重建 Wiki 索引並記錄更新」 · [Wiki transaction](.agents/skills/codebase-wiki/references/resource-safety.md) |

## Hooks and troubleshooting

Open `/hooks` in Codex CLI to review and trust project hooks. Confirm Python is available.
Start at the target root for non-Git installs. Git subdirectories resolve the repository root.
See the [hook configuration, events and logs](.agents/skills/codebase-wiki/references/hooks-specification.md) for troubleshooting.
Keep the `wiki-only` guard for dedicated Wiki work. For coding in the same target, install or upgrade with `--guard-mode coexist`.
If the Skill is unavailable, check its path under the target's `.agents/skills/` and open a new session.
