---
title: "Codebase 健檢：all（進行中）"
type: synthesis
summary: "記錄 Wiki 框架的來源盤點、已修復缺陷與尚未逐入口追查的範圍"
audit_report_version: 4
scan_schema_version: 2
scan_profile: framework
scan_snapshot_id: "sha256:bdf6bd3cafb274ee2aa26b0cfccdfec4443bb2cacb652a8ebf72ecb440a725e1"
sources: [".agents/skills/codebase-wiki/scripts/bounded_process.py", ".agents/skills/codebase-wiki/scripts/check-dual-entry-sync.py", ".agents/skills/codebase-wiki/scripts/check-stale.py", ".agents/skills/codebase-wiki/scripts/frontmatter.py", ".agents/skills/codebase-wiki/scripts/hooks/common.py", ".agents/skills/codebase-wiki/scripts/hooks/wiki-write-guard.py", ".agents/skills/codebase-wiki/references/hooks-specification.md", ".agents/skills/codebase-wiki/scripts/offline_git.py", ".agents/skills/codebase-wiki/scripts/install-framework.py", ".agents/skills/codebase-wiki/scripts/notebooklm_exporter.py", ".agents/skills/codebase-wiki/scripts/rebuild-index.py", ".agents/skills/codebase-wiki/scripts/scan-project.py", ".agents/skills/codebase-wiki/scripts/validate-code-audit.py", ".agents/skills/codebase-wiki/scripts/wiki_transaction.py", "tests/wiki/test_resource_bounds.py", "tests/wiki/test_stale.py", "tests/wiki/test_tree_traversal.py", "tests/wiki/test_write_guard.py", "tests/contracts/test_code_audit_validator.py"]
derived_from: []
source_digest: "sha256:7b85da821b8df9ad910d8e5198b877aac6136818c4e4cc155a51f6869f15a9cd"
last_updated: 2026-12-12
tags: [synthesis, code-audit, static-review, git-history]
status: active
notebooklm_group: local-governance
notebooklm_role: exclude
---

# Codebase 健檢：all（進行中）

<!-- codebase-wiki:managed:start -->

## 結果摘要

- 範圍：Wiki 框架目前 source；報告仍在進行，入口清單是 scanner 候選，並非全面語意審查完成。
- 檢查日期：2026-12-12。先靜態追查，依使用者要求另實施修復並執行定向回歸測試。
- 功能覆蓋：checked 0、partial 13、not checked 26
- 入口覆蓋：checked 0、partial 29、not checked 65
- 確定缺陷：5；技術風險：0；待確認業務疑點：0。五項缺陷均於目前工作樹重測不再出現。
- finding 重跑狀態：new 0；still-present 0；rechecked-no-longer-observed 5；not-rechecked 0
- 歷史：available；目標 source 工作樹 dirty。下列未追查範圍不代表沒有缺陷。

## 檢查範圍與排除

- framework scanner snapshot：`sha256:bdf6bd3cafb274ee2aa26b0cfccdfec4443bb2cacb652a8ebf72ecb440a725e1`；231 個納入檔案、14 個逐檔排除；read issues 0。
- 排除項依 scanner 的原因列於下表；目錄排除摘要不擴張成虛構檔案。Scanner 僅提供入口候選，尚待逐項辨識和追查。
- 已針對離線 Git 環境、來源摘要與目錄走訪的例外處理、寫入 guard 搬移邊界、稽核報告與交易暫存檔、資源上限及兩個薄入口追查；其他設定、動態註冊、呼叫鏈與歷史均存在未檢查範圍。

## 功能 Review

| 功能 ID | 功能／使用情境 | 相關入口 | 狀態 | 已檢查情境 | Findings | 未完成原因／限制 |
| --- | --- | --- | --- | --- | --- | --- |
| `FUNC-agents-skills-codebase-wiki-scripts-ba-verification` | `.agents/skills/codebase-wiki/scripts/ba_verification.py` | `ENTRY-agents-skills-codebase-wiki-scripts-ba-verification-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-bounded-process` | `.agents/skills/codebase-wiki/scripts/bounded_process.py` | `ENTRY-agents-skills-codebase-wiki-scripts-bounded-process-public-api` | `partial` | 子程序時間、輸出上限及終止 | 無 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-check-dual-entry-sync` | `.agents/skills/codebase-wiki/scripts/check-dual-entry-sync.py` | `ENTRY-agents-skills-codebase-wiki-scripts-check-dual-entry-sync-process`；`ENTRY-agents-skills-codebase-wiki-scripts-check-dual-entry-sync-public-api` | `partial` | 相容入口轉交 parity 檢查 | 無 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-check-stale` | `.agents/skills/codebase-wiki/scripts/check-stale.py` | `ENTRY-agents-skills-codebase-wiki-scripts-check-stale-process`；`ENTRY-agents-skills-codebase-wiki-scripts-check-stale-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-check-stale-public-api` | `partial` | 來源讀取失敗與摘要 | BUG-002 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-explore-functions` | `.agents/skills/codebase-wiki/scripts/explore-functions.py` | `ENTRY-agents-skills-codebase-wiki-scripts-explore-functions-process`；`ENTRY-agents-skills-codebase-wiki-scripts-explore-functions-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-explore-functions-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-export-notebooklm` | `.agents/skills/codebase-wiki/scripts/export-notebooklm.py` | `ENTRY-agents-skills-codebase-wiki-scripts-export-notebooklm-process` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-frontmatter` | `.agents/skills/codebase-wiki/scripts/frontmatter.py` | `ENTRY-agents-skills-codebase-wiki-scripts-frontmatter-public-api` | `partial` | 目錄走訪與讀取錯誤 | BUG-005 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-functional-inventory` | `.agents/skills/codebase-wiki/scripts/functional_inventory.py` | `ENTRY-agents-skills-codebase-wiki-scripts-functional-inventory-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-common` | `.agents/skills/codebase-wiki/scripts/hooks/common.py` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-common-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-hooks-common-public-api` | `partial` | 補丁搬移來源與目的地擷取 | BUG-003 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-log-reminder` | `.agents/skills/codebase-wiki/scripts/hooks/wiki-log-reminder.py` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-log-reminder-process`；`ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-log-reminder-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-session-init` | `.agents/skills/codebase-wiki/scripts/hooks/wiki-session-init.py` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-session-init-process`；`ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-session-init-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-write-guard` | `.agents/skills/codebase-wiki/scripts/hooks/wiki-write-guard.py` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-write-guard-process`；`ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-write-guard-public-api` | `partial` | Codex 與 Copilot 寫入邊界 | BUG-003 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-ingest-coverage` | `.agents/skills/codebase-wiki/scripts/ingest-coverage.py` | `ENTRY-agents-skills-codebase-wiki-scripts-ingest-coverage-process`；`ENTRY-agents-skills-codebase-wiki-scripts-ingest-coverage-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-ingest-coverage-public-api`；`ENTRY-agents-skills-codebase-wiki-scripts-ingest-coverage-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-install-framework` | `.agents/skills/codebase-wiki/scripts/install-framework.py` | `ENTRY-agents-skills-codebase-wiki-scripts-install-framework-process`；`ENTRY-agents-skills-codebase-wiki-scripts-install-framework-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-install-framework-public-api` | `partial` | 安裝來源盤點讀取錯誤 | BUG-005 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-lint-wiki` | `.agents/skills/codebase-wiki/scripts/lint-wiki.py` | `ENTRY-agents-skills-codebase-wiki-scripts-lint-wiki-process`；`ENTRY-agents-skills-codebase-wiki-scripts-lint-wiki-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-lint-wiki-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-notebooklm-exporter` | `.agents/skills/codebase-wiki/scripts/notebooklm_exporter.py` | `ENTRY-agents-skills-codebase-wiki-scripts-notebooklm-exporter-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-notebooklm-exporter-public-api`；`ENTRY-agents-skills-codebase-wiki-scripts-notebooklm-exporter-process` | `partial` | 輸出樹讀取錯誤 | BUG-005 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-offline-git` | `.agents/skills/codebase-wiki/scripts/offline-git.py` | `ENTRY-agents-skills-codebase-wiki-scripts-offline-git-process`；`ENTRY-agents-skills-codebase-wiki-scripts-offline-git-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-offline-git-public-api`；`ENTRY-agents-skills-codebase-wiki-scripts-offline-git-public-api` | `partial` | Git 環境與離線歷史 | BUG-001 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-parity-check` | `.agents/skills/codebase-wiki/scripts/parity-check.py` | `ENTRY-agents-skills-codebase-wiki-scripts-parity-check-process`；`ENTRY-agents-skills-codebase-wiki-scripts-parity-check-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-project-scanner` | `.agents/skills/codebase-wiki/scripts/project_scanner.py` | `ENTRY-agents-skills-codebase-wiki-scripts-project-scanner-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-project-scanner-job`；`ENTRY-agents-skills-codebase-wiki-scripts-project-scanner-event`；`ENTRY-agents-skills-codebase-wiki-scripts-project-scanner-public-api`；`ENTRY-agents-skills-codebase-wiki-scripts-project-scanner-process` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-rebuild-index` | `.agents/skills/codebase-wiki/scripts/rebuild-index.py` | `ENTRY-agents-skills-codebase-wiki-scripts-rebuild-index-process`；`ENTRY-agents-skills-codebase-wiki-scripts-rebuild-index-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-rebuild-index-public-api` | `partial` | 索引來源盤點讀取錯誤 | BUG-005 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-scan-project` | `.agents/skills/codebase-wiki/scripts/scan-project.py` | `ENTRY-agents-skills-codebase-wiki-scripts-scan-project-process` | `partial` | 掃描入口轉交 project_scanner | 無 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-tgrep-search` | `.agents/skills/codebase-wiki/scripts/tgrep-search.py` | `ENTRY-agents-skills-codebase-wiki-scripts-tgrep-search-process`；`ENTRY-agents-skills-codebase-wiki-scripts-tgrep-search-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-tgrep-search-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-code-audit` | `.agents/skills/codebase-wiki/scripts/validate-code-audit.py` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-code-audit-process`；`ENTRY-agents-skills-codebase-wiki-scripts-validate-code-audit-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-validate-code-audit-public-api` | `partial` | 稽核報告與交易暫存檔生命週期 | BUG-004 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-frontmatter` | `.agents/skills/codebase-wiki/scripts/validate-frontmatter.py` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-frontmatter-process`；`ENTRY-agents-skills-codebase-wiki-scripts-validate-frontmatter-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-validate-frontmatter-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-log` | `.agents/skills/codebase-wiki/scripts/validate-log.py` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-log-process`；`ENTRY-agents-skills-codebase-wiki-scripts-validate-log-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-validate-log-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-verify-ba` | `.agents/skills/codebase-wiki/scripts/verify-ba.py` | `ENTRY-agents-skills-codebase-wiki-scripts-verify-ba-process`；`ENTRY-agents-skills-codebase-wiki-scripts-verify-ba-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-verify-ba-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-stats` | `.agents/skills/codebase-wiki/scripts/wiki-stats.py` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-stats-process`；`ENTRY-agents-skills-codebase-wiki-scripts-wiki-stats-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-wiki-stats-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-transaction` | `.agents/skills/codebase-wiki/scripts/wiki_transaction.py` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-transaction-public-api` | `partial` | Wiki 快照讀取錯誤 | BUG-005 | 其他呼叫鏈與所有適用情境尚未完整追查 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-visualize` | `.agents/skills/codebase-wiki/scripts/wiki-visualize.py` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-visualize-process`；`ENTRY-agents-skills-codebase-wiki-scripts-wiki-visualize-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-wiki-visualize-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-write` | `.agents/skills/codebase-wiki/scripts/wiki-write.py` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-write-process`；`ENTRY-agents-skills-codebase-wiki-scripts-wiki-write-cli`；`ENTRY-agents-skills-codebase-wiki-scripts-wiki-write-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-samples-task-tracker-src-task-tracker-config` | `samples/task-tracker/src/task_tracker/config.py` | `ENTRY-samples-task-tracker-src-task-tracker-config-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-samples-task-tracker-src-task-tracker-models` | `samples/task-tracker/src/task_tracker/models.py` | `ENTRY-samples-task-tracker-src-task-tracker-models-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-samples-task-tracker-src-task-tracker-repository` | `samples/task-tracker/src/task_tracker/repository.py` | `ENTRY-samples-task-tracker-src-task-tracker-repository-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-samples-task-tracker-src-task-tracker-service` | `samples/task-tracker/src/task_tracker/service.py` | `ENTRY-samples-task-tracker-src-task-tracker-service-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-scripts-release-ci` | `scripts/release_ci.py` | `ENTRY-scripts-release-ci-process`；`ENTRY-scripts-release-ci-cli`；`ENTRY-scripts-release-ci-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-tools-benchmark-resources` | `tools/benchmark_resources.py` | `ENTRY-tools-benchmark-resources-process`；`ENTRY-tools-benchmark-resources-cli`；`ENTRY-tools-benchmark-resources-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-tools-prepare-release` | `tools/prepare_release.py` | `ENTRY-tools-prepare-release-process`；`ENTRY-tools-prepare-release-cli`；`ENTRY-tools-prepare-release-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-tools-release` | `tools/release.py` | `ENTRY-tools-release-process`；`ENTRY-tools-release-cli`；`ENTRY-tools-release-public-api`；`ENTRY-tools-release-event` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |
| `FUNC-tools-validate-release` | `tools/validate_release.py` | `ENTRY-tools-validate-release-process`；`ENTRY-tools-validate-release-cli`；`ENTRY-tools-validate-release-public-api` | `not checked` | 尚未逐入口追查 | 無 | 只有 scanner 候選盤點，尚未分析行為 |

## 檔案處置

| Path | Category | Disposition | Function／process／reason |
| --- | --- | --- | --- |
| `.agents/skills/codebase-wiki/SKILL.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/VERSION` | `runtime_source` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/agents/openai.yaml` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/adr-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/architecture-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/business-analysis-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/business-glossary-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/business-knowledge-gaps-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/business-process-catalog-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/business-process-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/business-requirement-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/business-rule-catalog-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/business-rule-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/code-audit-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/codebase-functional-coverage-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/dependency-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/entity-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/functional-requirement-catalog-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/index-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/log-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/module-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/notebooklm-ba-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/notebooklm-sa-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/notebooklm.toml` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/overview-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/pattern-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/project-function-catalog-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/synthesis-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/system-analysis-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/system-design-template.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/target-agents-block.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/index.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/log.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/overview.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/bin/tgrep-manifest.json` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/capabilities.json` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/adr-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/analysis-document-standards.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/ba-model.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/ba-verification-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/business-analysis-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/code-archaeology-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/code-audit-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/follow-up-actions.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/framework-maintenance.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/frontmatter-spec.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/functional-exploration-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/hooks-specification.md` | `documentation` | `included` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/ingest-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/install-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/intent-routing.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/lint-checklist.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/log-operations.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/notebooklm-export-workflow.md` | `business_documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/page-types.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/query-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/resource-safety.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/source-discovery-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/synthesis-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/system-analysis-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/system-design-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/references/visualization-workflow.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.agents/skills/codebase-wiki/scripts/ba_verification.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-ba-verification` |
| `.agents/skills/codebase-wiki/scripts/bounded_process.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-bounded-process` |
| `.agents/skills/codebase-wiki/scripts/check-dual-entry-sync.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-check-dual-entry-sync` |
| `.agents/skills/codebase-wiki/scripts/check-stale.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-check-stale` |
| `.agents/skills/codebase-wiki/scripts/explore-functions.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-explore-functions` |
| `.agents/skills/codebase-wiki/scripts/export-notebooklm.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-export-notebooklm` |
| `.agents/skills/codebase-wiki/scripts/frontmatter.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-frontmatter` |
| `.agents/skills/codebase-wiki/scripts/functional_inventory.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-functional-inventory` |
| `.agents/skills/codebase-wiki/scripts/hooks/common.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-hooks-common` |
| `.agents/skills/codebase-wiki/scripts/hooks/wiki-log-reminder.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-log-reminder` |
| `.agents/skills/codebase-wiki/scripts/hooks/wiki-session-init.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-session-init` |
| `.agents/skills/codebase-wiki/scripts/hooks/wiki-write-guard.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-write-guard` |
| `.agents/skills/codebase-wiki/scripts/ingest-coverage.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-ingest-coverage` |
| `.agents/skills/codebase-wiki/scripts/ingest_coverage.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-ingest-coverage` |
| `.agents/skills/codebase-wiki/scripts/install-framework.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-install-framework` |
| `.agents/skills/codebase-wiki/scripts/lint-wiki.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-lint-wiki` |
| `.agents/skills/codebase-wiki/scripts/notebooklm_exporter.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-notebooklm-exporter` |
| `.agents/skills/codebase-wiki/scripts/offline-git.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-offline-git` |
| `.agents/skills/codebase-wiki/scripts/offline_git.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-offline-git` |
| `.agents/skills/codebase-wiki/scripts/parity-check.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-parity-check` |
| `.agents/skills/codebase-wiki/scripts/project_scanner.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-project-scanner` |
| `.agents/skills/codebase-wiki/scripts/rebuild-index.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-rebuild-index` |
| `.agents/skills/codebase-wiki/scripts/scan-project.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-scan-project` |
| `.agents/skills/codebase-wiki/scripts/tgrep-search.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-tgrep-search` |
| `.agents/skills/codebase-wiki/scripts/validate-code-audit.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-validate-code-audit` |
| `.agents/skills/codebase-wiki/scripts/validate-frontmatter.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-validate-frontmatter` |
| `.agents/skills/codebase-wiki/scripts/validate-log.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-validate-log` |
| `.agents/skills/codebase-wiki/scripts/verify-ba.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-verify-ba` |
| `.agents/skills/codebase-wiki/scripts/wiki-stats.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-wiki-stats` |
| `.agents/skills/codebase-wiki/scripts/wiki-visualize.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-wiki-visualize` |
| `.agents/skills/codebase-wiki/scripts/wiki-write.py` | `runtime_source` | `not-reviewed` | `FUNC-agents-skills-codebase-wiki-scripts-wiki-write` |
| `.agents/skills/codebase-wiki/scripts/wiki_transaction.py` | `runtime_source` | `included` | `FUNC-agents-skills-codebase-wiki-scripts-wiki-transaction` |
| `.codex/config.toml` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `.codex/hooks.json` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `.gitattributes` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/copilot-instructions.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/hooks/config.toml` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/hooks/wiki-log-reminder.json` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/hooks/wiki-session-init.json` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/hooks/wiki-write-guard.json` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/instructions/wiki-pages.instructions.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/business-analysis-doc.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/code-archaeology.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/code-audit.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/export-notebooklm.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/functional-exploration.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/ingest-batch.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/ingest-module.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/lint-wiki.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/new-adr.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/query-wiki.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/save-synthesis.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/system-analysis-doc.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/system-design-doc.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/update-index.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/verify-ba.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/prompts/visualize-wiki.prompt.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `.github/workflows/release.yml` | `ci_cd` | `not-reviewed` | `unclassified: source inventory only` |
| `.gitignore` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `AGENTS.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `ChangeLog.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `Codex.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `LICENSE` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `README.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `VERSION` | `runtime_source` | `not-reviewed` | `unclassified: source inventory only` |
| `docs/README.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `docs/history/README.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `docs/history/llm-wiki.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `docs/history/original-prompt.txt` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `docs/operations/releases/README.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `docs/operations/setup/README.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `docs/operations/validation/README.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `docs/operations/validation/notebooklm-ba-uat.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `docs/operations/validation/resource-benchmark.json` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `docs/product/architecture/README.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `docs/product/workflows/README.md` | `documentation` | `not-reviewed` | `unclassified: source inventory only` |
| `notebooklm.toml` | `runtime_config` | `not-reviewed` | `unclassified: source inventory only` |
| `samples/README.md` | `engineering_tooling` | `not-reviewed` | `unclassified: source inventory only` |
| `samples/task-tracker/README.md` | `engineering_tooling` | `not-reviewed` | `unclassified: source inventory only` |
| `samples/task-tracker/config/task-tracker.json` | `engineering_tooling` | `not-reviewed` | `unclassified: source inventory only` |
| `samples/task-tracker/docs/ba-create-task.md` | `engineering_tooling` | `not-reviewed` | `unclassified: source inventory only` |
| `samples/task-tracker/src/task_tracker/__init__.py` | `engineering_tooling` | `not-reviewed` | `unclassified: source inventory only` |
| `samples/task-tracker/src/task_tracker/config.py` | `engineering_tooling` | `not-reviewed` | `FUNC-samples-task-tracker-src-task-tracker-config` |
| `samples/task-tracker/src/task_tracker/models.py` | `engineering_tooling` | `not-reviewed` | `FUNC-samples-task-tracker-src-task-tracker-models` |
| `samples/task-tracker/src/task_tracker/repository.py` | `engineering_tooling` | `not-reviewed` | `FUNC-samples-task-tracker-src-task-tracker-repository` |
| `samples/task-tracker/src/task_tracker/service.py` | `engineering_tooling` | `not-reviewed` | `FUNC-samples-task-tracker-src-task-tracker-service` |
| `samples/task-tracker/tests/test_service.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `scripts/release_ci.py` | `engineering_tooling` | `not-reviewed` | `FUNC-scripts-release-ci` |
| `scripts/test_release_ci.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/README.md` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/__init__.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/contracts/__init__.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/contracts/test_ba_verification.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/contracts/test_capability_removal.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/contracts/test_code_audit.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/contracts/test_code_audit_validator.py` | `behavioral_test` | `included` | `unclassified: source inventory only` |
| `tests/contracts/test_contracts.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/contracts/test_functional_exploration.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/contracts/test_ingest_coverage.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/contracts/test_repository_format.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/filesystem_fixtures.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/ba-verification/task-tracker.json` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/README.md` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/docs/business-rules.md` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/expected-findings.md` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/README.md` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/config/payment.yml` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/deploy/payment.env.example` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/docs/payment-rules.md` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/expected-findings.md` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/src/config_fallback.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/src/config_loader.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/src/framework_managed.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/src/legacy_settlement.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/src/payments.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/src/refund_cli.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/src/refunds.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/src/state_cases.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/src/transaction_cases.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/history/src/unknown_boundary.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/src/api/accounts.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/src/api/checkout.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/src/api/orders.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/src/api/returns.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/src/cli/orders.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/src/data/orders.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/src/plugins/loader.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/src/services/accounts.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/src/services/checkout.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/src/services/orders.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/fixtures/code-audit/src/services/returns.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/installer/__init__.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/installer/test_development_spec_removal.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/installer/test_install_framework.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/notebooklm/__init__.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/notebooklm/acceptance_runner.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/notebooklm/test_export_notebooklm.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/notebooklm/test_flow_depth.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/notebooklm/test_notebooklm_acceptance.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/notebooklm/test_notebooklm_contract.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/notebooklm/test_preflight_snapshot.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/notebooklm/test_project_scanner.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/release/__init__.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/release/features/github-release.feature` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/release/scenario_runner.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/release/test_github_release_workflow.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/release/test_prepare_release.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/release/test_release.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/release/test_validation.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/samples/__init__.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/samples/test_sample_contract.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/tgrep/__init__.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/tgrep/test_tgrep_search.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/visualization/test_archify_acceptance.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/visualization/test_wiki_visualize.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/wiki/__init__.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/wiki/test_log_integrity.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/wiki/test_resource_bounds.py` | `behavioral_test` | `included` | `unclassified: source inventory only` |
| `tests/wiki/test_stale.py` | `behavioral_test` | `included` | `unclassified: source inventory only` |
| `tests/wiki/test_tree_traversal.py` | `behavioral_test` | `included` | `unclassified: source inventory only` |
| `tests/wiki/test_wiki_lint.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/wiki/test_wiki_scale.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/wiki/test_wiki_transaction.py` | `behavioral_test` | `not-reviewed` | `unclassified: source inventory only` |
| `tests/wiki/test_write_guard.py` | `behavioral_test` | `included` | `unclassified: source inventory only` |
| `tools/benchmark_resources.py` | `engineering_tooling` | `not-reviewed` | `FUNC-tools-benchmark-resources` |
| `tools/prepare_release.py` | `engineering_tooling` | `not-reviewed` | `FUNC-tools-prepare-release` |
| `tools/release.py` | `engineering_tooling` | `not-reviewed` | `FUNC-tools-release` |
| `tools/validate_release.py` | `engineering_tooling` | `not-reviewed` | `FUNC-tools-validate-release` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/architecture/.gitkeep` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/decisions/.gitkeep` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/dependencies/.gitkeep` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/entities/.gitkeep` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/guides/.gitkeep` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/modules/.gitkeep` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/patterns/.gitkeep` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/processes/.gitkeep` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/requirements/.gitkeep` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/rules/.gitkeep` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `.agents/skills/codebase-wiki/assets/wiki-starter/synthesis/.gitkeep` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `.agents/skills/codebase-wiki/bin/windows-x64/tgrep.exe` | `binary_or_unsupported_encoding` | `excluded` | `excluded: binary_or_unsupported_encoding` |
| `.codebase-wiki-write.lock` | `binary_or_generated` | `excluded` | `excluded: binary_or_generated` |
| `tests/fixtures/development-spec-legacy.zip` | `binary_or_unsupported_encoding` | `excluded` | `excluded: binary_or_unsupported_encoding` |

## 入口覆蓋

| 功能 ID | 入口 | 類型 | 狀態 | 交易／一致性 | 設定／引用 | 邏輯／狀態 | 歷史交叉核對 | 追查路徑 | 未完成原因 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `FUNC-agents-skills-codebase-wiki-scripts-ba-verification` | `ENTRY-agents-skills-codebase-wiki-scripts-ba-verification-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/ba_verification.py:98 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-bounded-process` | `ENTRY-agents-skills-codebase-wiki-scripts-bounded-process-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/bounded_process.py:18 → 子程序時間、輸出上限及終止` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-check-dual-entry-sync` | `ENTRY-agents-skills-codebase-wiki-scripts-check-dual-entry-sync-process` | `process` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/check-dual-entry-sync.py:1 → 相容入口轉交 parity 檢查` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-check-dual-entry-sync` | `ENTRY-agents-skills-codebase-wiki-scripts-check-dual-entry-sync-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/check-dual-entry-sync.py:20 → 相容入口轉交 parity 檢查` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-check-stale` | `ENTRY-agents-skills-codebase-wiki-scripts-check-stale-process` | `process` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/check-stale.py:1 → 來源讀取失敗與摘要` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-check-stale` | `ENTRY-agents-skills-codebase-wiki-scripts-check-stale-cli` | `cli` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/check-stale.py:10 → 來源讀取失敗與摘要` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-check-stale` | `ENTRY-agents-skills-codebase-wiki-scripts-check-stale-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/check-stale.py:47 → 來源讀取失敗與摘要` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-explore-functions` | `ENTRY-agents-skills-codebase-wiki-scripts-explore-functions-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/explore-functions.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-explore-functions` | `ENTRY-agents-skills-codebase-wiki-scripts-explore-functions-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/explore-functions.py:5 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-explore-functions` | `ENTRY-agents-skills-codebase-wiki-scripts-explore-functions-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/explore-functions.py:12 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-export-notebooklm` | `ENTRY-agents-skills-codebase-wiki-scripts-export-notebooklm-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/export-notebooklm.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-frontmatter` | `ENTRY-agents-skills-codebase-wiki-scripts-frontmatter-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/frontmatter.py:20 → 目錄走訪與讀取錯誤` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-functional-inventory` | `ENTRY-agents-skills-codebase-wiki-scripts-functional-inventory-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/functional_inventory.py:16 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-common` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-common-cli` | `cli` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/hooks/common.py:5 → 補丁搬移來源與目的地擷取` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-common` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-common-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/hooks/common.py:34 → 補丁搬移來源與目的地擷取` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-log-reminder` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-log-reminder-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/hooks/wiki-log-reminder.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-log-reminder` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-log-reminder-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/hooks/wiki-log-reminder.py:21 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-session-init` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-session-init-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/hooks/wiki-session-init.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-session-init` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-session-init-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/hooks/wiki-session-init.py:26 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-write-guard` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-write-guard-process` | `process` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/hooks/wiki-write-guard.py:1 → Codex 與 Copilot 寫入邊界` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-write-guard` | `ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-write-guard-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/hooks/wiki-write-guard.py:44 → Codex 與 Copilot 寫入邊界` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-ingest-coverage` | `ENTRY-agents-skills-codebase-wiki-scripts-ingest-coverage-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/ingest-coverage.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-ingest-coverage` | `ENTRY-agents-skills-codebase-wiki-scripts-ingest-coverage-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/ingest-coverage.py:3 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-ingest-coverage` | `ENTRY-agents-skills-codebase-wiki-scripts-ingest-coverage-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/ingest-coverage.py:10 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-ingest-coverage` | `ENTRY-agents-skills-codebase-wiki-scripts-ingest-coverage-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/ingest_coverage.py:15 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-install-framework` | `ENTRY-agents-skills-codebase-wiki-scripts-install-framework-process` | `process` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/install-framework.py:1 → 安裝來源盤點讀取錯誤` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-install-framework` | `ENTRY-agents-skills-codebase-wiki-scripts-install-framework-cli` | `cli` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/install-framework.py:6 → 安裝來源盤點讀取錯誤` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-install-framework` | `ENTRY-agents-skills-codebase-wiki-scripts-install-framework-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/install-framework.py:78 → 安裝來源盤點讀取錯誤` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-lint-wiki` | `ENTRY-agents-skills-codebase-wiki-scripts-lint-wiki-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/lint-wiki.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-lint-wiki` | `ENTRY-agents-skills-codebase-wiki-scripts-lint-wiki-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/lint-wiki.py:6 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-lint-wiki` | `ENTRY-agents-skills-codebase-wiki-scripts-lint-wiki-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/lint-wiki.py:20 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-notebooklm-exporter` | `ENTRY-agents-skills-codebase-wiki-scripts-notebooklm-exporter-cli` | `cli` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/notebooklm_exporter.py:10 → 輸出樹讀取錯誤` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-notebooklm-exporter` | `ENTRY-agents-skills-codebase-wiki-scripts-notebooklm-exporter-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/notebooklm_exporter.py:290 → 輸出樹讀取錯誤` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-notebooklm-exporter` | `ENTRY-agents-skills-codebase-wiki-scripts-notebooklm-exporter-process` | `process` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/notebooklm_exporter.py:4761 → 輸出樹讀取錯誤` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-offline-git` | `ENTRY-agents-skills-codebase-wiki-scripts-offline-git-process` | `process` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/offline-git.py:1 → Git 環境與離線歷史` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-offline-git` | `ENTRY-agents-skills-codebase-wiki-scripts-offline-git-cli` | `cli` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/offline-git.py:3 → Git 環境與離線歷史` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-offline-git` | `ENTRY-agents-skills-codebase-wiki-scripts-offline-git-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/offline-git.py:8 → Git 環境與離線歷史` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-offline-git` | `ENTRY-agents-skills-codebase-wiki-scripts-offline-git-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/offline_git.py:10 → Git 環境與離線歷史` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-parity-check` | `ENTRY-agents-skills-codebase-wiki-scripts-parity-check-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/parity-check.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-parity-check` | `ENTRY-agents-skills-codebase-wiki-scripts-parity-check-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/parity-check.py:232 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-project-scanner` | `ENTRY-agents-skills-codebase-wiki-scripts-project-scanner-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/project_scanner.py:160 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-project-scanner` | `ENTRY-agents-skills-codebase-wiki-scripts-project-scanner-job` | `job` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/project_scanner.py:161 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-project-scanner` | `ENTRY-agents-skills-codebase-wiki-scripts-project-scanner-event` | `event` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/project_scanner.py:162 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-project-scanner` | `ENTRY-agents-skills-codebase-wiki-scripts-project-scanner-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/project_scanner.py:183 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-project-scanner` | `ENTRY-agents-skills-codebase-wiki-scripts-project-scanner-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/project_scanner.py:988 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-rebuild-index` | `ENTRY-agents-skills-codebase-wiki-scripts-rebuild-index-process` | `process` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/rebuild-index.py:1 → 索引來源盤點讀取錯誤` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-rebuild-index` | `ENTRY-agents-skills-codebase-wiki-scripts-rebuild-index-cli` | `cli` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/rebuild-index.py:11 → 索引來源盤點讀取錯誤` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-rebuild-index` | `ENTRY-agents-skills-codebase-wiki-scripts-rebuild-index-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/rebuild-index.py:21 → 索引來源盤點讀取錯誤` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-scan-project` | `ENTRY-agents-skills-codebase-wiki-scripts-scan-project-process` | `process` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/scan-project.py:1 → 掃描入口轉交 project_scanner` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-tgrep-search` | `ENTRY-agents-skills-codebase-wiki-scripts-tgrep-search-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/tgrep-search.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-tgrep-search` | `ENTRY-agents-skills-codebase-wiki-scripts-tgrep-search-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/tgrep-search.py:6 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-tgrep-search` | `ENTRY-agents-skills-codebase-wiki-scripts-tgrep-search-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/tgrep-search.py:57 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-code-audit` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-code-audit-process` | `process` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/validate-code-audit.py:1 → 稽核報告與交易暫存檔生命週期` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-code-audit` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-code-audit-cli` | `cli` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/validate-code-audit.py:20 → 稽核報告與交易暫存檔生命週期` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-code-audit` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-code-audit-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/validate-code-audit.py:195 → 稽核報告與交易暫存檔生命週期` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-frontmatter` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-frontmatter-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/validate-frontmatter.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-frontmatter` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-frontmatter-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/validate-frontmatter.py:14 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-frontmatter` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-frontmatter-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/validate-frontmatter.py:81 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-log` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-log-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/validate-log.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-log` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-log-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/validate-log.py:6 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-validate-log` | `ENTRY-agents-skills-codebase-wiki-scripts-validate-log-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/validate-log.py:39 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-verify-ba` | `ENTRY-agents-skills-codebase-wiki-scripts-verify-ba-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/verify-ba.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-verify-ba` | `ENTRY-agents-skills-codebase-wiki-scripts-verify-ba-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/verify-ba.py:3 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-verify-ba` | `ENTRY-agents-skills-codebase-wiki-scripts-verify-ba-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/verify-ba.py:8 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-stats` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-stats-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/wiki-stats.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-stats` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-stats-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/wiki-stats.py:10 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-stats` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-stats-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/wiki-stats.py:17 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-visualize` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-visualize-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/wiki-visualize.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-visualize` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-visualize-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/wiki-visualize.py:6 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-visualize` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-visualize-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/wiki-visualize.py:59 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-write` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-write-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/wiki-write.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-write` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-write-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/wiki-write.py:3 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-write` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-write-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/wiki-write.py:8 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-agents-skills-codebase-wiki-scripts-wiki-transaction` | `ENTRY-agents-skills-codebase-wiki-scripts-wiki-transaction-public-api` | `public-api` | `partial` | `evidence-gap` | `evidence-gap` | `partial` | `evidence-gap` | `.agents/skills/codebase-wiki/scripts/wiki_transaction.py:25 → Wiki 快照讀取錯誤` | 其他呼叫鏈及適用情境尚未完成 |
| `FUNC-samples-task-tracker-src-task-tracker-config` | `ENTRY-samples-task-tracker-src-task-tracker-config-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `samples/task-tracker/src/task_tracker/config.py:17 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-samples-task-tracker-src-task-tracker-models` | `ENTRY-samples-task-tracker-src-task-tracker-models-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `samples/task-tracker/src/task_tracker/models.py:27 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-samples-task-tracker-src-task-tracker-repository` | `ENTRY-samples-task-tracker-src-task-tracker-repository-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `samples/task-tracker/src/task_tracker/repository.py:12 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-samples-task-tracker-src-task-tracker-service` | `ENTRY-samples-task-tracker-src-task-tracker-service-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `samples/task-tracker/src/task_tracker/service.py:29 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-scripts-release-ci` | `ENTRY-scripts-release-ci-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `scripts/release_ci.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-scripts-release-ci` | `ENTRY-scripts-release-ci-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `scripts/release_ci.py:5 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-scripts-release-ci` | `ENTRY-scripts-release-ci-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `scripts/release_ci.py:33 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-benchmark-resources` | `ENTRY-tools-benchmark-resources-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/benchmark_resources.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-benchmark-resources` | `ENTRY-tools-benchmark-resources-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/benchmark_resources.py:5 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-benchmark-resources` | `ENTRY-tools-benchmark-resources-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/benchmark_resources.py:22 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-prepare-release` | `ENTRY-tools-prepare-release-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/prepare_release.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-prepare-release` | `ENTRY-tools-prepare-release-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/prepare_release.py:9 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-prepare-release` | `ENTRY-tools-prepare-release-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/prepare_release.py:28 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-release` | `ENTRY-tools-release-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/release.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-release` | `ENTRY-tools-release-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/release.py:10 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-release` | `ENTRY-tools-release-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/release.py:96 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-release` | `ENTRY-tools-release-event` | `event` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/release.py:452 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-validate-release` | `ENTRY-tools-validate-release-process` | `process` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/validate_release.py:1 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-validate-release` | `ENTRY-tools-validate-release-cli` | `cli` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/validate_release.py:8 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |
| `FUNC-tools-validate-release` | `ENTRY-tools-validate-release-public-api` | `public-api` | `not checked` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `evidence-gap` | `tools/validate_release.py:19 → 尚未追查` | 僅 scanner 候選，尚未確認註冊與行為 |

## 靜態交叉檢查

| 類別 | 檢查內容 | 結果 | 證據／限制 |
| --- | --- | --- | --- |
| Transactions and side effects | 子程序啟動、終止與清理 | `partial` | 已讀取 bounded_process；其他寫入與回滾尚未完整追查 |
| Configuration references | Git 環境覆寫 | `partial` | 已追查離線 Git；其他設定尚未完整追查 |
| Logic and state contracts | 來源讀取失敗 | `partial` | 已追查來源摘要；其他狀態尚未完整追查 |
| Change completeness | 現行行為與 Git 歷史 | `partial` | 僅針對離線 Git 與 Wiki log 合併查詢；未檢查完整歷史 |

## Git 歷史與變更線索

- HEAD：`76c2e9d162df349ede4862dddd54df09bbb93ed1`
- 工作樹：dirty；下列未提交變更檔案另列。
- 歷史可用性：available，非 shallow。
- 歷史查詢範圍：current-first-targeted；`offline_git.py` 與合併時的 `wiki/log.md`。
- 使用的唯讀命令：透過 offline-git 呼叫 `git rev-parse`、`git log`、`git show`、`git diff`、`git blame`。
- 深入閱讀的 commits：none
- 另核對 merge metadata 與 log 對各 parent 的 diff，未完整閱讀其他 commit diff。
- 歷史索引限制：路徑 log 僅提供候選；未逐筆檢查所有歷史。
- 未提交變更檔案：`M .agents/skills/codebase-wiki/references/resource-safety.md`；`M .agents/skills/codebase-wiki/scripts/frontmatter.py`；`M .agents/skills/codebase-wiki/scripts/install-framework.py`；`M .agents/skills/codebase-wiki/scripts/notebooklm_exporter.py`；`M .agents/skills/codebase-wiki/scripts/rebuild-index.py`；`M ChangeLog.md`；`M VERSION`；`M wiki/architecture/system-architecture.md`；`M wiki/guides/notebooklm-export.md`；`M wiki/guides/release-and-update.md`；`M wiki/log.md`；`M wiki/modules/archify-visualization.md`；`M wiki/modules/bounded-resource-operations.md`；`M wiki/modules/development-specification.md`；`M wiki/modules/installer-and-upgrade.md`；`M wiki/modules/notebooklm-exporter.md`；`M wiki/modules/platform-adapters-and-release.md`；`M wiki/requirements/notebooklm-ba-functional-export.md`；`M wiki/synthesis/cap-notebooklm-ba-functional-export-ba.md`；`M wiki/synthesis/cap-notebooklm-ba-functional-export-sa.md`；`M wiki/synthesis/code-audit-all.md`；`M wiki/synthesis/codebase-functional-coverage.md`；`M wiki/synthesis/system-design.md`；`?? tests/wiki/test_tree_traversal.py`

### Merge parent 核對

| Merge commit | Parent-1 | Parent-2 | 受影響路徑 | 各 parent 行為 | Merge 結果 | 目前 source 核對 |
| --- | --- | --- | --- | --- | --- | --- |
| `a1bacf4fa98af488675f9b28cb782fca3252dc27` | `3c9b09a0d70bda801bed0b6767e386e9cbd0824c` | `9aa274e1587242e9078f122a57b576320aebe50a` | `wiki/log.md` diff | parent-1 含 12-10、12-11 記錄；parent-2 含 12-04 release 記錄 | 三筆均保留 | 目前 log 保留三筆；其他 merge 路徑尚未完整追查 |

## 確定缺陷

### BUG-003 — [P1] 補丁搬移目的地繞過寫入防護

- 狀態：`rechecked-no-longer-observed`
- 重跑狀態：`rechecked-no-longer-observed`
- 證據確定度：`confirmed`
- 白話說明：先前防護只檢查補丁的來源檔案，未檢查搬移目的地。
- 具體案例（依程式推導；修復前與修復後均已實際執行）：
  - 操作／輸入：以 apply_patch 將 wiki 內檔案搬至 Repo 外或不允許的路徑。
  - 預期結果：兩個平台的寫入 guard 均拒絕越界目的地。
  - 實際結果：修復前 Codex 與 Copilot hook 都回傳允許；修復後目的地被擷取並拒絕。
- 影響程度：`P1`
- 受影響功能：`FUNC-agents-skills-codebase-wiki-scripts-hooks-wiki-write-guard`
- 受影響入口：`ENTRY-agents-skills-codebase-wiki-scripts-hooks-wiki-write-guard-process`
- 可達觸發條件：編輯工具的 apply_patch 更新包含 Move to 目的地。
- 呼叫路徑：PreToolUse → `wiki-write-guard.main` → `extract_paths` → `is_allowed_path`。
- 證據：`.agents/skills/codebase-wiki/scripts/hooks/common.py:29`；`tests/wiki/test_write_guard.py:335`。
- 已核對防護／反證：其他明示編輯路徑會驗證；host sandbox 仍是獨立邊界。
- 預期行為／明確規則：補丁涉及的來源與目的地都必須符合 guard mode。
- 實際行為與影響：原 hook 會遺漏搬移目的地；修復後跨界案例被拒絕，合法 Wiki 內搬移仍允許。
- 修正方向：將 Move to 路徑納入共用補丁路徑擷取。
- 建議驗證案例：以 Codex、Copilot 輸入各測試合法及越界來源、目的地。

### BUG-004 — [P2] 稽核報告因交易暫存檔生命週期誤判失效

- 狀態：`rechecked-no-longer-observed`
- 重跑狀態：`rechecked-no-longer-observed`
- 證據確定度：`confirmed`
- 白話說明：Wiki writer 的鎖檔建立或清理後，即使來源快照相同，報告仍會被誤判缺少或多出檔案。
- 具體案例（依程式推導；修復前與修復後均已實際執行）：
  - 操作／輸入：先建立含鎖檔排除列的報告，然後在乾淨 checkout 驗證。
  - 預期結果：只有交易暫存檔生命週期不同時，既有報告仍可驗證。
  - 實際結果：修復前回報 scanner 路徑不一致；修復後通過。
- 影響程度：`P2`
- 受影響功能：`FUNC-agents-skills-codebase-wiki-scripts-validate-code-audit`
- 受影響入口：`ENTRY-agents-skills-codebase-wiki-scripts-validate-code-audit-process`
- 可達觸發條件：報告與驗證時存在不同的 writer 交易暫存檔。
- 呼叫路徑：稽核報告驗證 → `_scanner_bound_errors` → 比較 scanner 檔案處置。
- 證據：`.agents/skills/codebase-wiki/scripts/validate-code-audit.py:740`；`tests/contracts/test_code_audit_validator.py:544`。
- 已核對防護／反證：僅允許 scanner 已定義的交易暫存檔以 excluded generated 類型缺席；虛構納入來源仍被拒絕。
- 預期行為／明確規則：穩定來源快照不應因交易鎖檔生命週期變動而失效。
- 實際行為與影響：修復前乾淨 checkout 驗證失敗；修復後鎖檔有無皆通過。
- 修正方向：對交易暫存檔的排除處置容忍出現及消失。
- 建議驗證案例：在報告建立前後建立及刪除鎖檔，並確認虛構納入來源被拒絕。

### BUG-005 — [P2] 目錄讀取錯誤或 Windows 長路徑使盤點漏檔

- 狀態：`rechecked-no-longer-observed`
- 重跑狀態：`rechecked-no-longer-observed`
- 證據確定度：`confirmed`
- 白話說明：舊版遞迴列舉可能吞掉無法進入的目錄，令 Wiki 快照、索引、輸出驗證或安裝來源盤點不完整。
- 具體案例（依程式推導；修復前與修復後均已實際執行）：
  - 操作／輸入：Windows 上在超出目前 Python 路徑上限的 Wiki 子目錄放置 Markdown。
  - 預期結果：納入該檔案或明確拒絕不完整快照。
  - 實際結果：修復前快照靜默忽略檔案；修復後若無法檢查路徑會回報錯誤。
- 影響程度：`P2`
- 受影響功能：`FUNC-agents-skills-codebase-wiki-scripts-wiki-transaction`
- 受影響入口：`ENTRY-agents-skills-codebase-wiki-scripts-wiki-transaction-public-api`
- 可達觸發條件：目錄無法列舉、項目屬性無法讀取，或 Windows 執行環境無法處理長路徑。
- 呼叫路徑：Wiki snapshot → `validate_regular_tree` → 目錄與檔案屬性走訪。
- 證據：`.agents/skills/codebase-wiki/scripts/frontmatter.py:41`；`tests/wiki/test_tree_traversal.py:26`。
- 已核對防護／反證：仍拒絕 symlink／reparse point；相容長路徑的執行環境可繼續讀取。
- 預期行為／明確規則：不得將不完整樹視為完整快照或安裝來源。
- 實際行為與影響：修復前深層檔案可從盤點消失；修復後失敗可見，避免默默繼續。
- 修正方向：共用走訪明確傳播列舉與 metadata 錯誤，並使用於索引、輸出與安裝來源盤點。
- 建議驗證案例：使用真實長路徑及模擬讀取失敗，確認完整納入或明確拒絕。

### BUG-001 — [P2] 離線 Git 繼承其他儲存庫或歷史覆寫

- 狀態：`rechecked-no-longer-observed`
- 重跑狀態：`rechecked-no-longer-observed`
- 證據確定度：`confirmed`
- 白話說明：父程序設定另一個 Git 目錄、淺層檔或 graft 時，離線歷史可能指向錯誤儲存庫或祖先。
- 具體案例（依程式推導；後續回歸測試已實際執行）：
  - 操作／輸入：父程序指向 Repo B，工具選取 Repo A。
  - 預期結果：僅讀取 Repo A 的 Git 歷史。
  - 實際結果：修復前可能讀到 Repo B 或被覆寫的歷史；目前修正版忽略繼承的覆寫。
- 影響程度：`P2`
- 受影響功能：`FUNC-agents-skills-codebase-wiki-scripts-offline-git`
- 受影響入口：`ENTRY-agents-skills-codebase-wiki-scripts-offline-git-process`
- 可達觸發條件：從帶有 Git repository 或歷史覆寫環境變數的程序呼叫離線 Git。
- 呼叫路徑：離線 Git 入口 → `run_git` → Git 子程序。
- 證據：`.agents/skills/codebase-wiki/scripts/offline_git.py:18`；`tests/wiki/test_resource_bounds.py:68`。
- 已核對防護／反證：既有禁止懶載入及外部 diff，但不足以隔離上述環境變數。
- 預期行為／明確規則：證據來自使用者選定的儲存庫與其歷史。
- 實際行為與影響：修復前可讀到錯誤來源；修復後定向測試通過。
- 修正方向：已清除繼承的 repo、index、object、shallow 及 graft 覆寫。
- 建議驗證案例：以兩個不同 Repo 與偽造 shallow/graft 環境重跑。

### BUG-002 — [P2] 摘要掃描吞掉來源讀取錯誤

- 狀態：`rechecked-no-longer-observed`
- 重跑狀態：`rechecked-no-longer-observed`
- 證據確定度：`confirmed`
- 白話說明：無法列出來源目錄或讀取項目時，舊程式可能以不完整檔案集合計算摘要。
- 具體案例（依程式推導；後續回歸測試已實際執行）：
  - 操作／輸入：無 Git fallback 掃描時，目錄列舉或檔案 lstat 回報權限錯誤。
  - 預期結果：回報讀取失敗，不宣稱已取得完整摘要。
  - 實際結果：修復前錯誤會被忽略；目前修正版會傳播錯誤。
- 影響程度：`P2`
- 受影響功能：`FUNC-agents-skills-codebase-wiki-scripts-check-stale`
- 受影響入口：`ENTRY-agents-skills-codebase-wiki-scripts-check-stale-process`
- 可達觸發條件：來源掃描發生目錄列舉或項目 metadata 的 OSError。
- 呼叫路徑：來源新鮮度檢查 → `compute_source_digest` → `_filesystem_source_files`。
- 證據：`.agents/skills/codebase-wiki/scripts/check-stale.py:92`；`tests/wiki/test_stale.py:201`。
- 已核對防護／反證：缺失檔案和 dangling link 仍可忽略；權限及其他 I/O 失敗現在傳播。
- 預期行為／明確規則：來源摘要須基於完整可讀來源。
- 實際行為與影響：修復前可能誤報新鮮；修復後定向測試通過。
- 修正方向：已明確傳播無法讀取來源的 OSError。
- 建議驗證案例：模擬目錄列舉與 lstat 權限錯誤，確認錯誤不被吞掉。

## 技術風險

已追查範圍內未發現需要技術風險確認的事項；尚未追查範圍仍有證據缺口。

## 待確認業務疑點

已追查範圍內未發現需要業務確認的事項；尚未追查範圍仍有證據缺口。

## 未完成工作與驗證建議

- 逐項確認其餘 scanner 候選入口、補全功能與共享呼叫路徑，追查驗證、狀態、副作用、設定、錯誤、效能及適用的 Git 歷史。
- 補查 merge 其他受影響路徑與兩側行為；本紀錄只確認 log 衝突的內容保留。
- 完整測試、打包與 Windows 權限相關驗收結果另以執行記錄為準；不可用本報告取代發布測試。

## 相關頁面

- [[overview]]：框架能力與治理入口。

<!-- codebase-wiki:managed:end -->

<!-- codebase-wiki:user-notes:start -->
## 使用者筆記

<!-- codebase-wiki:user-notes:end -->
