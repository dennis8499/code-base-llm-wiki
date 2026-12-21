---
title: Codebase LLM Wiki 系統架構
type: architecture
summary: 共用 Skill 定義雙平台工作流，串連來源盤點、靜態健檢、視覺化與 Markdown Wiki。
sources:
  - .agents/skills/codebase-wiki/scripts/project_scanner.py
  - .agents/skills/codebase-wiki/references/ingest-workflow.md
  - ".agents/skills/codebase-wiki/capabilities.json"
  - ".agents/skills/codebase-wiki/scripts/install-framework.py"
  - ".github/workflows/release.yml"
  - "LICENSE"
  - ".agents/skills/codebase-wiki/scripts/lint-wiki.py"
  - ".agents/skills/codebase-wiki/scripts/hooks/common.py"
  - ".agents/skills/codebase-wiki/scripts/tgrep-search.py"
  - ".agents/skills/codebase-wiki/bin/tgrep-manifest.json"
  - ".agents/skills/codebase-wiki/references/source-discovery-workflow.md"
  - ".agents/skills/codebase-wiki/references/code-audit-workflow.md"
  - ".agents/skills/codebase-wiki/assets/code-audit-template.md"
  - ".agents/skills/codebase-wiki/scripts/validate-code-audit.py"
  - ".agents/skills/codebase-wiki/scripts/wiki-visualize.py"
  - ".agents/skills/codebase-wiki/references/visualization-workflow.md"
  - ".agents/skills/codebase-wiki/vendor/archify-manifest.json"
  - ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
source_digest: "sha256:8b4147412a518e2edb22c0d9269861d0dbe77026bbc3d70d4640dbe87c7bb7cf"
derived_from: ["[[overview]]"]
last_updated: 2026-12-21
tags: [architecture, framework, data-flow, safety]
status: active
---

# Codebase LLM Wiki 系統架構

## Overview

系統採三層模型：目標專案原始來源是唯讀證據、`wiki/` 是可持續累積的知識層、
`.agents/skills/codebase-wiki/` 與平台 adapter 是行為規格。十項操作、對應的意圖群組與授權方式由
`.agents/skills/codebase-wiki/capabilities.json` 描述，詳細流程由 Skill references
按意圖載入。Windows x64 的 tgrep wrapper 是同一 Skill 內的選用唯讀來源定位層，
只由 Ingest／Archaeology 使用；[[installer-and-upgrade]] 負責把共用規格、wrapper、binary
及其獨立 MIT `LICENSE.txt` 與選定平台入口安裝到目標 Repo。

`code_audit` 使用原生唯讀搜尋從目前 Codebase 的目錄、manifest、設定與註冊處盤點專案入口，先
分析目前 source、設定與呼叫路徑；只有遇到業務規則語意缺口才查相關 Wiki，然後定向讀取 Git
`log`／`show`／`blame` 的完整 commit 內文與 diff。它將有可達性與來源證據的缺陷、缺少技術
條件的 `RISK-*` 與待確認業務政策分列，並保存逐入口 coverage 與四類交叉檢查狀態；明確健檢
請求授權 Synthesis report，使用者要求只回報時不寫 Wiki。它不執行目標程式或測試，也不擴大
tgrep 的 Ingest／Archaeology 使用範圍。

## Components

| 元件 | 職責 | 證據 |
| --- | --- | --- |
| Skill 與 references | 意圖路由、授權、不變量、完成條件 | `.agents/skills/codebase-wiki/SKILL.md` |
| Installer v9 | dry-run、managed block、fingerprint manifest、symlink/reparse-safe 原子套用 | `.agents/skills/codebase-wiki/scripts/install-framework.py` |
| 業務頁面 | 流程、規則與需求各自維護，依據來源、穩定 ID 和驗收條件建立關聯 | [[query-follow-ups-and-ingest]] |
| Wiki quality tools | frontmatter、digest freshness、links、index、log 與 lint 狀態 | [[wiki-quality-and-provenance]] |
| Codebase audit | 入口 inventory、transaction／設定／邏輯交叉檢查、定向 Git history、finding evidence、coverage gaps 與 Wiki report | [[code-audit]] |
| tgrep source discovery | 固定版本 Windows x64 binary、manifest、root/path containment 與 allowlisted read-only search | `.agents/skills/codebase-wiki/scripts/tgrep-search.py`、`.agents/skills/codebase-wiki/bin/tgrep-manifest.json` |
| Platform hooks | session context、寫入邊界、log reminder | [[platform-hooks-and-guards]] |
| 功能盤點 | 列出功能、入口、逐檔覆蓋和未解問題 | [[functional-exploration]] |
| Archify visualization | ten on-demand diagram types, immutable HTML/JSON artifacts, four validation gates and CAS publication | [[archify-visualization]] |
| Platform/release surface | Copilot 靜態契約、Codex UAT、本機 gates、版本與 tag-triggered GitHub Release | [[platform-adapters-and-release]] |

## Data Flow

```text
User intent
  -> SKILL routing + selected workflow
  -> Query/一般知識工作流：Wiki-first evidence read
  -> Codebase audit：current Codebase entrypoint inventory
  -> Codebase audit：call-path trace -> optional Wiki business-rule context
  -> Ingest/Archaeology source gap -> optional Windows x64 tgrep locator
  -> direct re-read of current source before evidence claim
  -> authorized Wiki/framework write
  -> frontmatter + digest + index + append-only log checks
```

Installer 的資料流是 source framework → dry-run classification → staged writes →
transaction-journaled atomic replacement；Windows stage 繼承 target parent ACL，避免
owner-only temporary DACL 使安裝檔無法由 Codex sandbox account 讀取；遇到兩側同時
變更且內容相異時停止套用。升級會核對已退役檔案的安裝指紋。

## Deployment


框架沒有必須常駐的服務或資料庫。正式支援平台為 Windows x64；macOS／Linux 未承諾支援，也未納入正式 CI 或發版驗證。執行環境只需要 Python 標準函式庫，以及支援 Codex 或
GitHub Copilot 的專案入口；Windows x64 Skill 另帶 tgrep 1.0.5 及其獨立 MIT 授權檔，
只供 Ingest／Archaeology 候選定位，不會自動執行 `index` 或 `serve`。Git 僅供獨立 Wiki freshness/history
與發行證據使用。安裝後的 `.tgrep/` 與 hook logs 是本機產物，不進入 release。
框架不管理目標專案的 tgrep index 或 server。
框架以 `.github/workflows/release.yml` 在版本 tag push 時執行 Python 3.11／3.14
validation、固定資產建置與 GitHub Release；維護者仍須先完成 review、合併並推送 tag。

## Evidence

- `capabilities.json` 是跨平台 machine-readable contract。
- `capabilities.json` 的 `source_discovery` integration metadata 將 tgrep 限定為
  `ingest`／`archaeology`，並記錄 pinned version、platform、hash、exit codes 與
  no-auto-index/no-auto-serve policy；`tgrep-manifest.json` 固定 MIT 授權檔路徑與 SHA-256，
  發佈器及 installer 均驗證授權檔。
- `project_scanner.py` 提供來源快照，Ingest、健檢與功能盤點各自核對覆蓋。
- 安裝器、lint 與 hooks 皆位於共享 Skill，平台設定只負責呼叫。
- Codex CLI 0.152.1 於 2026-09-03 在獨立 fixtures 完成六項流程各 3/3，這是
  contract v4 的歷史基線。當前安裝與能力契約為 v9。

## Contradictions

- 舊文件將 guard 稱為 `target`；v0.2.0 將其保留為 `wiki-only` 相容 alias，公開名稱改為
  `wiki-only|coexist|framework`。

## Inferences

- tgrep 的 full scan／既有 index resolution 讓大型 source tree 有選用的快速 locator，
  但直接重讀 source 才能維持 evidence freshness。

## Gaps

- v0.7.1 已公開發布，版本、四項資產與 CI 證據見 [[platform-adapters-and-release]]；Codex 與 Copilot host runtime UAT 尚未執行。

## Related Pages

- [[overview]]
- [[project-function-catalog]]
- [[project-function-catalog]]
- [[framework-introduction]]

## 0.6.3 資源與提交邊界

[[bounded-resource-operations]] 說明本機 Git 的離線、時間與輸出限制、讀取預算和快照。頁面、索引與日誌使用同一筆 Wiki 交易，提交前核對完整快照。
