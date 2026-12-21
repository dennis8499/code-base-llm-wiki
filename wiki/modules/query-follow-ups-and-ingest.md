---
title: 查詢後續處理與全量 Ingest
type: module
summary: 查詢先提供具體預覽，選擇一次後完成更新或保存；全量 Ingest 用安全快照與逐檔處置驗證完成性
sources:
  - .agents/skills/codebase-wiki/references/page-types.md
  - .agents/skills/codebase-wiki/references/follow-up-actions.md
  - .agents/skills/codebase-wiki/references/ingest-workflow.md
  - .agents/skills/codebase-wiki/scripts/ingest_coverage.py
  - .agents/skills/codebase-wiki/scripts/ingest-coverage.py
  - tests/contracts/test_ingest_coverage.py
source_digest: "sha256:60598a9896e78a09d27c5ed474b3d381e0b507ebf2bddc15eaf573331496c674"
last_updated: 2026-12-21
tags: [module, query, ingest, coverage, authorization]
status: active
---

# 查詢後續處理與全量 Ingest

查詢先完成 Wiki-first 的有據回答。過時、缺漏或矛盾的內容先回查來源再提出更新；
可重用分析提出保存，同主題優先更新既有 Synthesis；兩者同時需要則提供合併選項。
每個選項列出理由、來源證據、目標頁面及具體變更預覽，最多三個動作另加暫不處理。
單純查詢、未選擇或暫不處理均零寫入，包括 index、log 與處置清單。

選擇已預覽動作即授權該範圍。Ingest 或 Synthesis 不再重複確認，並在同一回合完成
來源摘要、頁面、索引、單筆日誌與品質檢查；新增／重大更新頁面的 `source_digest` 使用
`check-stale.py --source-digest` 產生。必要決策未答、範圍擴大或來源實質改變使
預覽失效時才再詢問；來源本身永遠唯讀。這是 Agent 工作流程契約，並非自動執行器。

Interactive Ingest 的單一路徑限制 raw source 探索範圍，不會限縮必要的 Wiki cross-reference。
新增頂層模組時，將 overview、模組、index 與關聯頁面一起預覽及更新；一個 Ingest 操作
只用一份 writer/CAS transaction 提交，並只追加一筆 `ingest` log，不可另加 `update` log。
發生 snapshot conflict 時重建完整計畫再提交，不得分次寫入或略過 overview 連結。

## 個別建立與維護業務頁面

Ingest 可根據目前來源、測試和業務文件分別建立流程、規則或需求頁。流程頁記錄角色、觸發與結果，
規則頁記錄條件及例外，需求頁以穩定的 `AC-*` 記錄驗收條件。規則和需求的 `applies_to` 至少要有一筆連結，
每一筆都須指向未退役的業務流程。驗證方式見 [[wiki-quality-and-provenance]]。
流程尚未成頁時，將有證據的流程一起列入預覽，或明列缺口。確認後保留 ID、來源和人工筆記。

## 全量 Ingest

單一路徑沿用 Interactive／Batch；全部專案使用 `ingest-coverage.py inventory` 的
共用 scanner 快照，涵蓋設定、schema、文件、測試、部署與工具，以及未追蹤、ignored、
巢狀 Repo 安全來源。獲授權後保存 `wiki/ingest-coverage.json`，逐檔記錄 hash、分類、
已處理／受阻、頁面或不需成頁理由，另記錄 scanner 的排除檔案與目錄邊界。敏感排除
不讀內容，因此不計 hash。`exports/` 依一般來源規則處理。

validate 依原請求 scope 重掃；遺漏、重複、映射不存在、受阻或快照改變，均只能回報
部分完成。Group 擴充以全部合法直屬本機 Repo 為預設，明確清單才限縮；原生模式只
涵蓋目前專案。完成性驗證只證明處置與來源快照完整，來源理解與頁面品質仍由 Agent
核對。相關邊界見 [[wiki-quality-and-provenance]]。

v1 清單記錄實際的 `scan_profile`。Group 會先讀取選定專案的設定，模式不一致時列出差異並停止。
可指定統一的 `--profile`，或用 `--repo` 按模式分批執行。驗證時沿用相同選項，依目前設定重掃。
各專案保留自己的排除路徑及讀取上限，全量 Ingest 一律納入測試。

## 0.6.3 全量讀取與寫入

來源仍全量列舉 ignored／untracked／巢狀 Repo；dictionary 去重及 exact coverage lookup 不縮小清冊。64 MiB 單檔與 256 MiB 操作總量預算超限時保留 blocked，逐檔 ledger 不得偽報 complete。獲授權的 Wiki 頁面、index 與 log 透過 [[bounded-resource-operations]] 的單一 writer／全 Wiki CAS 一起提交，原有一次授權及人工 notes 保留規則不變。
