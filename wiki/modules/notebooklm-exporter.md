---
title: NotebookLM 現況 BA／SA 匯出器
type: module
summary: 以全專案 scanner、schema v6、discovery/readiness identity、BA／SA 配對、DLP 與原子輸出建立單一 Notebook source pack
notebooklm_group: business-notebooklm-export
notebooklm_role: exclude
sources:
  - .agents/skills/codebase-wiki/scripts/notebooklm_exporter.py
  - .agents/skills/codebase-wiki/scripts/project_scanner.py
  - .agents/skills/codebase-wiki/scripts/scan-project.py
  - .agents/skills/codebase-wiki/scripts/check-stale.py
  - .agents/skills/codebase-wiki/references/notebooklm-export-workflow.md
  - .agents/skills/codebase-wiki/assets/notebooklm.toml
  - .github/prompts/export-notebooklm.prompt.md
  - tests/notebooklm/test_export_notebooklm.py
  - .agents/skills/codebase-wiki/scripts/notebooklm_analysis.py
  - .agents/skills/codebase-wiki/scripts/notebooklm_documents.py
  - .agents/skills/codebase-wiki/scripts/notebooklm_dlp.py
  - .agents/skills/codebase-wiki/scripts/notebooklm_settings.py
  - .agents/skills/codebase-wiki/scripts/notebooklm_models.py
  - .agents/skills/codebase-wiki/scripts/notebooklm_pack.py
  - .agents/skills/codebase-wiki/scripts/notebooklm_output.py
  - .agents/skills/codebase-wiki/scripts/notebooklm_identity.py
  - .agents/skills/codebase-wiki/scripts/notebooklm_inventory.py
  - .agents/skills/codebase-wiki/scripts/transaction_io.py
source_digest: "sha256:2607dfe2d9271627c24947660e8af58d69ece097a8ff2c4cafb12518e37d9b60"
derived_from: ["[[notebooklm-ba-knowledge-export]]", "[[system-architecture]]", "[[wiki-quality-and-provenance]]", "[[business-analysis]]"]
last_updated: 2026-12-13
tags: [module, notebooklm, exporter, ba-first, traceability]
status: active
---

# NotebookLM 現況 BA／SA 匯出器

Discovery identity 排除 generated Git metadata；相同來源在一般 clone 的 `.git/`
目錄與 worktree 的 `.git` 檔案之間維持相同 ID，實際來源內容變更仍會改變 ID。

## 職責

`notebooklm_exporter.py` 讀取完整安全 repo scope 驗證 coverage，再把已確認的每功能 BA／SA 編排成
離線 source pack。Audience 是 `business-and-system-analyst`，knowledge contract 是
`codebase-ba-sa-v1`，retrieval contract 是 `codebase-ba-sa-retrieval-v1`。它不呼叫
NotebookLM API、不修改 raw sources，也不 materialize raw evidence 或技術頁。

## 模組與失敗條件

`notebooklm_exporter.py` 保留匯入與 CLI 入口，預檢和套用共用同一次分析。`notebooklm_settings`、`notebooklm_models` 與 `notebooklm_identity` 管理設定、契約及兩個確認識別碼。`notebooklm_inventory` 委託 `project_scanner.py` 走訪及讀取來源。`notebooklm_analysis` 核對需求、流程和文件配對，`notebooklm_documents` 呈現文件及核對來源完整性。`notebooklm_dlp` 負責遮罩，`notebooklm_pack` 規劃容量與對應，`notebooklm_output` 管理交付檔和交易。

文字盤點在開檔前排除 PDF、Word 及 Excel。預檢會提示未解析文件，必要時應提供 UTF-8 文字版。一般盤點與指定來源共用此規則，排除項不計入讀取錯誤。匯出檢查頁面摘要時略過這類文件。獨立 Wiki 檢查保留原有摘要範圍，建議直接引用可分析文字或純文字目錄。若檔案清單改變，仍須核對最新的發現識別碼。

即使分析識別碼吻合，一般盤點和指定業務目錄的任何 `read_issues` 都會使覆蓋為 `partial`，保留舊 pack。修正讀取問題後重新預檢。已排除目錄的摘要截斷只提示統計限制。文字預檢與 JSON 均列出 Discovery ID 和 Preflight ID。

## 輸入分類

共用 scanner 執行分類與排除。匯出器使用通過 readiness 檢查的覆蓋清單與文件計畫，產出 NotebookLM 套件。

| 類別 | 來源 | Pack 行為 |
| --- | --- | --- |
| Capability documents | 專用 current-state profiles、`notebooklm_document: ba/sa`、相同 capability/group 的 pair | 產生本機 documents 與 upload sources |
| Analysis inputs | Safe runtime source/config/schema/docs/tests、`business_source_paths`、`extra_paths` | 本機讀取、DLP masking、coverage 驗證；不匯出 |
| Local governance | coverage ledger 與 `notebooklm_role: exclude` pages | readiness evidence；不匯出 |
| Safety exclusions | sensitive、binary/generated/dependency、Wiki/output、框架 adapter 等 | 不讀內容或不匯出 |

`business_source_paths` 只可覆蓋測試或工程 tooling 的 scope 分類，不能覆蓋 sensitive、
generated/dependency、configured exclusion、Wiki/output 或 symlink/reparse boundary。專案自有
CI/CD、IaC、scripts、tools、bin 與 examples 由共用 `scan-project.py` 納入並分類，避免只因目錄名稱而遺漏系統運作知識。
target profile 只排除已安裝的 framework adapter 路徑（包含 `.agents/skills/codebase-wiki`、
`.codex`、`.github/prompts`、`.github/hooks`、`.github/instructions` 與 managed Copilot instruction
檔案），不會排除專案自有的 `.github/workflows`。Standalone scanner 與 exporter 共用設定 parser；
symlink/reparse、malformed、mistyped 或越界的 `notebooklm.toml` 都會在 inventory 前 fail-closed。
未指定角色的舊 Wiki 頁不會自動成為 source，preflight 會列出 warning。Standalone
[[business-analysis]]、[[system-analysis]] 與 [[system-design]] 維持各自 profiles，均不會
因 role 自動進入 schema-v6 上傳內容。

## BA／SA 結構閘門

Preflight 的 `business_coverage` 驗證：

- overview、functional requirement catalog、business process/rule catalogs、glossary、gaps 與
  local coverage ledger 都存在、active；前六份 BA documents 是 `notebooklm_role: business`；
- coverage ledger 固定 `notebooklm_role: exclude`；
- 每個 active `cap-*` 必須有固定 path 的唯一 BA／SA、專用 profiles、相同 group、互連與 locators；
- 至少一個 active requirement/process，每個 requirement/process/rule ID 唯一；
- requirement/process/rule catalogs 實際連到對應頁；
- requirement 與 rule 的 `applies_to` 指向存在的 process；
- 每個 requirement 有 `## 驗收條件` 與至少一個 stable `AC-*`；
- business page 有穩定 `notebooklm_group` 與非空 `notebooklm_terms`；
- 規則證據狀態只使用 `business-confirmed`、`implementation-observed`、`inference` 或 `gap`。
- active process 另有 `analysis_status` 與 `gap_classification`；`analysis-gap`／`untraced` 會阻擋，
  `evidence-gap` 與 `business-confirmation` 分開列出且保留已知實作行為；嚴格頁面必須有具體
  逐步條件、資料／狀態、結果、例外與定位，四步摘要不算完成。

每個 safe included file 先由共用 `scan-project.py` 綁定 snapshot、hash、category 與入口候選，再由 ledger 分成 `functional-evidence`、`supporting-technical`、
`no-observable-behavior` 或 `analysis-gap`。Uncovered、analysis-gap、dangling requirement、
過時 hash/category、缺少結構或 required-document stale 都使
`ready_to_export=false`。

## Discovery/readiness identity 與一次確認

Discovery 與 readiness 使用同一個唯讀命令，但有不同身分。`discovery_id` 綁定 safe raw
inventory、設定、排除與語意契約，不含 Wiki bytes；
`preflight_id` 另綁 Wiki、coverage、DLP 與 exact pack plan。使用者確認 discovery preview
一次後，Wiki 重建、knowledge promotion 與 readiness/apply 自動完成；raw/config/scope
drift 才需要新 preview。

```text
export-notebooklm.py --root . --preflight --format json
export-notebooklm.py --root . --apply --discovery-id sha256:... --preflight-id sha256:... --output .notebooklm
```

## 打包與路由

固定 logical source IDs：

- `query-index`：BA／SA 問題與最多五個 capability sources 的 router；
- `project-map`：capability 與 document/source mapping 導覽；
- `shared-business-context`：共用詞彙、流程目錄與 active 且具 sources／derived
  evidence 的跨功能流程，並嵌入適用 requirement／rule 正文供獨立閱讀；
- `capability:<cap>`：完整 BA／SA pair；
- slot 壓力下才使用 `capability:combined`，安全分割時加 `#part-###`。

輸出分成完整 `documents/{cap}-ba.md`／`-sa.md` 與只供上傳的 sources，manifest 保存雙向
mapping。Schema v6 拒絕 `ba_only`、`include_traceability`、`include_evidence` 與
`dlp_allowlist`。必要 BA／SA 內容不能因 `source_budget` 靜默消失。

在遮罩與安全分割後，`process_source_integrity` 會直接檢查即將寫入 `sources/*.md` 的 bytes：
每個 active evidence-backed process 的正文、具體步驟與適用規則正文都必須存在。這是內容與
追溯完整性檢查，不是 NotebookLM 生成式問答保證；實際 tenant 問答仍依固定 UAT 題組驗證。

## Schema v6 與 migration

Manifest 記錄 audience、knowledge/retrieval contract、functional/business coverage、file
dispositions、source policy、input/output hashes、limits、DLP phases 與 upload diff。Exporter
可讀 schema v1–v5 previous manifest，但非 `codebase-ba-sa-retrieval-v1` contract 一律設定
`migration.requires_full_rebuild=true`，要求先移除同一本 Notebook 的舊 static sources。

## 安全、容量與原子性

- Top-down walker 在進入排除樹前剪枝，只回報 bounded metadata summary，不讀取其內容。
- Wiki 是唯一持久知識層，明確排除且不進 raw discovery 或 upload source。
- Product requirements、歷史變更摘要與其他專案文件都是正常 documentation evidence；
  不再依賴已移除的工作紀錄或 delivery outcome 特殊路徑。
- 只解析 UTF-8 text；非 UTF-8 或 malformed config/manifest/journal 回傳受控錯誤。
- 本機 `notebooklm-enterprise-ba-sa-mask-v1` 在 analysis copy、documents 與 sources
  檢查高信心金融、GCP credential/API key 與明文 password patterns；先遮罩，final residual
  才阻擋，report 不保存命中值。
- 預設 Enterprise hard limits 為 300 sources、500 MB、500,000 words；safety limits 為
  450 MB、450,000 words，字數採 `han_characters_plus_non_han_tokens`。
- Output 使用 containment checks、transaction lock、journal、stage/backup 與 `os.replace()`；
  失敗或程序中止時保留／恢復上一份有效 pack。

## 驗證證據

- `tests/notebooklm/test_export_notebooklm.py` 與 acceptance/contract runner 覆蓋 schema v6、discovery、
  BA／SA pairing/mapping、完整 disposition、legacy migration、DLP、容量、path safety、
  process-kill recovery、並行 writer 與 500-page compaction。
- `tests/contracts/test_contracts.py::test_framework_notebooklm_preflight_is_ready` 固定本框架 Wiki 本身
  必須通過 BA readiness gate。
- 固定答案品質驗收見 `docs/operations/validation/notebooklm-ba-uat.md`；這是手動 tenant UAT，不由
  exporter 假裝驗證生成式回答。

## 相關頁面

- [[notebooklm-ba-knowledge-export]]
- [[notebooklm-ba-functional-export]]
- [[functional-requirement-catalog]]
- [[ba-knowledge-precedes-traceability]]
- [[readiness-preflight-required]]
- [[notebooklm-export]]
- [[business-knowledge-gaps]]
- [[business-analysis]]
- [[system-analysis]]
- [[system-design]]

## 0.6.3 共用快照

Shared scanner 以同一個 bounded UTF-8 byte stream 產生文字與 SHA，analysis DLP 直接重用該文字；lint 重用 Wiki 文字／frontmatter 及已知來源 SHA。Apply 的最後檢查重新列舉並核對完整來源及 Wiki identity，來源或設定有變就保留舊 pack；相同輸入重用先前 deterministic lint、DLP 及 BA／SA plan。這是操作內快取，不跨操作沿用舊證據。輸入預算與 failure 邊界見 [[bounded-resource-operations]]。
