---
title: Functional exploration
type: module
summary: 依當前來源逐檔與逐入口盤點功能、流程、依賴及缺口
notebooklm_group: local-governance
notebooklm_role: exclude
sources:
  - .agents/skills/codebase-wiki/references/functional-exploration-workflow.md
  - .agents/skills/codebase-wiki/scripts/functional_inventory.py
  - .agents/skills/codebase-wiki/scripts/explore-functions.py
  - .agents/skills/codebase-wiki/capabilities.json
  - .agents/skills/codebase-wiki/scripts/project_scanner.py
source_digest: "sha256:06ed9f081e4d7a8913ceb9fb14e75614c611493dae0bdee2d9946c4f2ebf54c8"
last_updated: 2026-12-13
tags: [functional-exploration, coverage]
status: active
---

# 功能探索

`functional_exploration` 先盤點當前 source，依功能說明入口、輸入、流程、
依賴、狀態與輸出。報告綁定 scanner snapshot，逐檔與逐入口對帳；未讀、
部分覆蓋、排除及業務問題都保持可見。靜態盤點無法證明執行期行為。

預設不寫檔。明確要求保存才產生授權文件；一般 Query 維持 Wiki-first。
與 [[code-audit]] 共用來源 scanner，功能探索負責現況能力盤點，audit 再追查缺陷。

純盤點回傳 `coverage_evaluated=false`，無法推論有無 Wiki 覆蓋。匯出提供頁面清單後才核對 ledger。若標點、非拉丁字元或副檔名產生相同的入口 ID，該組全部加上含副檔名的相對路徑 SHA-256。其他入口保留原 ID。快照改變時要重新檢視功能報告、稽核、Ingest 和匯出確認範圍。
