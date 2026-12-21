---
title: Codebase LLM Wiki — 業務總覽
type: overview
summary: 將程式與業務知識整理成可追溯的 Wiki，支援查詢、功能盤點、靜態健檢、決策與互動圖表。
sources:
  - README.md
  - AGENTS.md
  - .agents/skills/codebase-wiki/capabilities.json
  - .agents/skills/codebase-wiki/scripts/tgrep-search.py
  - .agents/skills/codebase-wiki/references/source-discovery-workflow.md
  - .agents/skills/codebase-wiki/references/ingest-workflow.md
  - .agents/skills/codebase-wiki/references/page-types.md
  - .agents/skills/codebase-wiki/references/code-audit-workflow.md
  - .agents/skills/codebase-wiki/scripts/validate-code-audit.py
  - tests/tgrep/test_tgrep_search.py
  - ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
source_digest: "sha256:d3993233e0b332966ce0ef1cd0358b44b453ef683495d503cc0dfc56da33f12c"
derived_from: []
last_updated: 2026-12-21
tags: [framework, business-knowledge, wiki]
status: active
---

# Codebase LLM Wiki — 業務總覽

<!-- codebase-wiki:managed:start -->

## 業務目的

Codebase LLM Wiki 協助團隊把程式、設定、文件和人工筆記整理成可查詢、可追溯且可版本控制的 Markdown Wiki。
想查既有行為，先從 [[index]] 和 [[project-function-catalog]] 找到相關頁面。初次使用可讀 [[framework-introduction]]。
若要從現行程式盤點全部功能，請用 [[functional-exploration]]，並核對它列出的來源和缺口。

## 維護業務知識

可透過 Ingest 分別建立和更新業務流程、業務規則與業務需求。以取消訂單為例，
流程頁記錄誰可以發起、如何處理與失敗結果，規則頁說明何時允許取消，需求頁則列出可驗收的行為。
規則與需求都連回適用流程。保留既有 ID、來源、驗收條件和人工註記，缺少證據時列出待確認事項。

| 狀態 | 證據的意義 |
| --- | --- |
| `business-confirmed` | 明確產品／流程契約，已有業務來源或授權文件支持 |
| `implementation-observed` | 程式、設定或 schema 顯示目前如此運作，但不代表已核准政策 |
| `inference` | 由多項證據合理推得，仍需標示推論 |
| `gap` | 證據不足、互相矛盾，或需要外部角色確認 |

## 主要業務能力

查詢可依 [[query-follow-ups-and-ingest]] 提供具體更新／保存預覽，選擇一次後完成
所選工作流程與驗證；未選擇維持零寫入。全量 Ingest 以安全來源快照與逐檔處置清單
檢查完整性。

Codebase 健檢流程 [[code-audit]] 先從目前 Codebase 的目錄、manifest、設定與註冊處盤點 API、UI、
CLI、排程、事件與公開介面入口，再以穩定 `FUNC-*` 功能／使用情境整理結果，沿呼叫路徑追查目前
行為；一個功能可涵蓋多個入口，共用服務也要連結回所有受影響功能。Wiki 不決定 audit 的掃描範圍；
只有 source trace 遇到業務規則或政策語意缺口時才查相關頁面。每個功能逐一檢查正常／邊界、驗證／
授權、狀態、transaction／side effects、重試／冪等、設定／相容性、效能與錯誤可觀測性，再以定向
Git `log`／`show`／`blame` 核對 commit 意圖、diff 與目前 source。明確缺陷、技術風險與待確認業務
疑點分開記錄，相同根因合併，動態或外部邊界保留為 coverage gap；同範圍重跑沿用 finding ID 並
標示 `new`、`still-present`、`rechecked-no-longer-observed` 或 `not-rechecked`。
框架也支援一般 Ingest、Query、Lint、Archaeology、ADR 與 Synthesis；這些
能力的工程入口與治理細節保留在 [[project-function-catalog]] 與
[[framework-introduction]]。Query
只使用 Wiki 與 Repo source evidence，不連線即時資料庫或呼叫資料庫工具 fallback，也不
使用 tgrep。Windows x64 的 Interactive/Batch Ingest 與 Code Archaeology 可選用共用
tgrep wrapper 定位候選 source；結果必須重新讀取目前 source 才能成為 evidence。
固定版本、digest、allowlisted flags、path containment 與不建立 index 的唯讀契約由
`tests/tgrep/test_tgrep_search.py` 覆蓋；這不會把 tgrep 擴展成 Query fallback。框架根目錄
`LICENSE` 與 tgrep 1.0.5 的 MIT `bin/windows-x64/LICENSE.txt` 分別授權框架與 tgrep；兩種 ZIP 和安裝目標都保留 tgrep 授權檔。

## 範圍與邊界

正式支援平台為 Windows x64。macOS／Linux 未承諾支援，也未納入 CI 或正式發版驗證。

[[installer-and-upgrade]] 說明安裝與升級如何保留目標專案知識。[[platform-hooks-and-guards]] 說明寫入邊界。
[[wiki-quality-and-provenance]] 核對來源摘要、連結、索引與日誌。
[[archify-visualization]] 可在明確要求時建立互動圖表。歷史頁保留原有連結，集中列於索引的 History 區。

## 呈現方式

預設採用框架內建 Concise 規則；只有使用者明確要求或選取 `output-style` 時，才載入該 Skill 與必要參考。選用風格仍須保留文件結構、證據、缺口與完成記錄。

## 資源及並行維護

[[bounded-resource-operations]] 說明離線 Git、掃描與搜尋預算及 Wiki 寫入交易。超限、來源漂移與並行衝突會留下可見缺口，保留人工內容和既有日誌。

<!-- codebase-wiki:managed:end -->

<!-- codebase-wiki:user-notes:start -->
## BA 補充註記

目前無人工補充。
<!-- codebase-wiki:user-notes:end -->

## 延伸閱讀

- [[system-architecture]] 說明框架的共用規格與平台分工。
- [[platform-adapters-and-release]] 和 [[release-and-update]] 說明雙平台驗收與版本管理。
- [[code-audit-all]] 保留 2026-12-12 的框架稽核紀錄。合併後來源已變更，需重新健檢。
