---
title: 資源限制與 Wiki 提交
type: module
summary: 以 bounded offline evidence、單輪快照及單一 writer/CAS 保護來源完整性、資源與人工 Wiki 內容
sources:
  - .agents/skills/codebase-wiki/scripts/bounded_process.py
  - .agents/skills/codebase-wiki/scripts/frontmatter.py
  - .agents/skills/codebase-wiki/scripts/offline_git.py
  - .agents/skills/codebase-wiki/scripts/wiki_transaction.py
  - .agents/skills/codebase-wiki/scripts/wiki-write.py
  - .agents/skills/codebase-wiki/scripts/project_scanner.py
  - codebase-wiki.toml
  - .agents/skills/codebase-wiki/scripts/tgrep-search.py
  - tests/wiki/test_resource_bounds.py
  - tests/wiki/test_tree_traversal.py
  - tests/wiki/test_wiki_transaction.py
  - tests/contracts/test_project_scanner.py
  - tools/benchmark_resources.py
  - docs/operations/validation/resource-benchmark.json
  - .agents/skills/codebase-wiki/scripts/transaction_io.py
  - .agents/skills/codebase-wiki/scripts/rebuild-index.py
  - ".agents/skills/codebase-wiki/references/resource-safety.md"
  - "docs/operations/setup/README.md"
source_digest: "sha256:32a7159d7b3aac7b4e0de288ff6b64e8beb586d256077654c57af877ac8b1da0"
derived_from: ["[[system-architecture]]", "[[wiki-quality-and-provenance]]"]
last_updated: 2026-12-22
tags: [module, resource, concurrency, offline, provenance]
status: active
---

# 資源限制與 Wiki 提交

## 已實作的邊界

- 實際讀取頁面的走訪同樣傳播錯誤，避免預檢後目錄變得不可讀時靜默漏頁；工作階段摘要遇到盤點失敗會明確標示不完整。
- 目錄無法列舉或項目無法檢查時，Wiki 快照、索引、NotebookLM 輸出驗證及安裝來源盤點會明確停止；Windows 無法處理過長路徑時亦不靜默漏檔。可縮短工作路徑或啟用執行環境長路徑支援後重試。
- Git 證據只允許本機 read commands，強制 `GIT_NO_LAZY_FETCH=1`、`GIT_ALLOW_PROTOCOL=""`、停用互動提示、fsmonitor 及 external diff/textconv。預設 30 秒／8 MiB；缺物件及超限回報缺口。
- 離線 Git 呼叫忽略繼承的其他 Repo、工作樹、索引、物件目錄及淺層／graft 覆寫，證據固定取自選定的專案。
- Subprocess 並行讀取 stdout／stderr，限制共同 bytes，逾時或超量停止程序樹。Windows 使用 kill-on-close Job Object，POSIX 使用獨立 process group；失敗不交付截斷輸出作成功證據。
- Scanner 列舉 ignored、untracked、巢狀 Repo 與自有工具。排除目錄最多列舉 4096 筆加一筆預讀，不讀取排除的檔案內容。
- 來源從 8 KiB 起讀，完整 chunk 才倍增至最多 1 MiB；尾端使用小額 EOF probe，單輪 hash／UTF-8 decode 不重開檔。單檔／整輪預設 64／256 MiB；整輪計入 binary、無效 UTF-8、單檔超限與 I/O 失敗前已讀 bytes，不使用有隱藏 read-ahead 的 buffered stream。耗盡後繼續 discovery，但不再開啟後續來源並留下 total-budget gap。恰好用滿額度只在當下 regular-file position／size 證明 EOF 時接受；無法證明則保留 blocked。
- `wiki-write.py` 以全 Wiki snapshot、OS lock 及 compare-and-swap 提交頁面、index 與一筆 log。既有日誌正文保持原 bytes，僅更新 frontmatter date 並追加操作。備妥寫入時核對原始檔案雜湊，寫入 journal 前重查完整快照。索引採標準路徑，日誌經追加紀錄產生。提交或復原完成後先移除 journal，再清理暫存。
- `rebuild-index.py --stdout` 只渲染；預設寫入也透過 writer 並記錄 update。其他 Shell／編輯器寫入必須遵守共同流程；helper 不承諾未上鎖讀者的隔離。

`rebuild-index.py` 只允許寫入沒有連結別名的標準 `wiki` 目錄。索引寫入與 Doctor 共用 `checked_directory()`，會先取得保留 `..` 的絕對路徑，逐層檢查後才解析實際位置。從兄弟目錄執行 `../wiki` 可寫入，經過符號連結或 Windows junction 的 `link/../wiki` 則會在交易開始前被拒絕。自訂目錄保留 `--stdout` 和 `--check`。安裝器透過 `transaction_io.py` 取得鎖、比對雜湊與寫入交易日誌。Wiki 仍沿用完整快照交易。

## 掃描設定

一般掃描、全量 Ingest 和功能盤點優先使用明確指定的 `--profile`，省略時讀取專案的
`[scanner].scan_profile`，未設定則採用 `target`。本框架設為 `framework`，因此盤點包含框架腳本。
`codebase-wiki.toml` 的掃描欄位須直接放在 `[scanner]` 下。舊標頭或散落在其他區段的已知欄位
會讓掃描停止，避免遺漏排除路徑或讀取上限。只有新檔不存在時才會讀取舊設定檔。

## 檢查與結果

`tests/wiki/test_resource_bounds.py` 覆蓋本機 promisor 缺 blob 不觸發 fetch、時間／輸出限制、有界目錄列舉、短讀取下 UTF-8 與摘要一致、單檔／總量預算、invalid／binary／oversized／I/O 失敗的預算計費、耗盡後不再開檔，以及 EOF／成長邊界。測試檢查可觀察的文字、摘要、未完成狀態與預算上限，不固定讀取區塊大小或尾端探測策略。`tests/contracts/test_project_scanner.py` 核對新舊掃描設定的優先順序、範圍和快照。`tests/wiki/test_wiki_transaction.py` 覆蓋備妥寫入期間的頁面、日誌與其他檔案漂移、受保護路徑的別名、writer lock、失敗 rollback，以及清理中斷後重試。

`tools/benchmark_resources.py` 的歷史 scanner 測量使用 in-memory file doubles，未包含實體磁碟 I/O；Windows Python 3.14.7 三次中位數 8,000 files 為 3.988 → 1.655 秒。Log 則使用實體暫存頁面，201 pages／1,000 links 為 3.084 → 0.0267 秒。後續實體 8,000 個 10-byte 檔案曾暴露舊候選串流配置退步；保留該失敗實測後修正起讀大小。另以五組交替、各自 fresh process 的修正前後微測，舊候選 5.991 秒 → 修正後 1.195 秒，每輪 snapshot、1,512,963-byte inventory 與 8,000 次來源開檔完全一致，原始 rows 與實作 SHA 存於 `docs/operations/validation/resource-benchmark.json`。這些是本機局部測量；正式 HEAD 配對、端到端與服務容量各自驗收。

## 使用

依 Skill 的 `references/resource-safety.md` 執行本機 Git、設定 `codebase-wiki.toml` 的 `[scanner]` 預算，以及準備包含 snapshot、writes、deletes 與 log_append 的交易。兩平台驗收範圍見 [[platform-adapters-and-release]]。
