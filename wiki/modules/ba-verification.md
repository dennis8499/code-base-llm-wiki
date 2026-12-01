---
title: BA 邏輯驗證
type: module
summary: 將使用者提供的 Markdown BA 轉成有來源定位的有限模型，檢查決策規則和流程並核對現行程式碼
sources:
  - .agents/skills/codebase-wiki/capabilities.json
  - .agents/skills/codebase-wiki/references/ba-verification-workflow.md
  - .agents/skills/codebase-wiki/references/ba-model.md
  - .agents/skills/codebase-wiki/scripts/ba_verification.py
  - .agents/skills/codebase-wiki/scripts/verify-ba.py
  - .github/prompts/verify-ba.prompt.md
  - Codex.md
  - samples/task-tracker/docs/ba-create-task.md
  - tests/contracts/test_ba_verification.py
source_digest: "sha256:30d8b67515c959017c25cf803f9c74c92e7b684378d69e545ec648b5aecb8ad0"
derived_from: ["[[overview]]"]
notebooklm_group: function-ba-verification
notebooklm_role: traceability
last_updated: 2026-12-01
tags: [module, business-analysis, verification]
status: active
---

# BA 邏輯驗證

Codex 的 `$codebase-wiki` 與 Copilot 的 `/verify-ba` 讀取單一使用者指定的
UTF-8 Markdown。BA 可以沿用自己的標題和格式，模型透過條款 ID 或標題及行號
追溯預期行為。Agent 靜態追查選定 Repo 的入口、條件、狀態寫入及測試來源，
將業務語意不明的項目保留為待確認問題。

標準庫 helper 驗證有界整數、布林與列舉。對決策表檢查重疊、空缺和不可觸發
的分支，對流程以廣度優先搜尋檢查不變條件、死結和目標可達性。可將讀取與
寫入建模成獨立轉移，重現兩個請求各自讀到舊值的執行順序。報告記錄使用
的域與上限、反例步驟，以及因模型邊界或中止而未驗證的項目。

GitlabWorkSpace 工作台與相容 WorkflowKit 可用同一份模型取得 Z3、Hypothesis
與 CrossHair 的收據。一般 Codex 或 Copilot 執行共用的 Python 標準庫 helper。
報告預設在對話交付。明確要求保存時，Synthesis 頁、索引與一筆 `synthesis`
日誌一併提交，並保留人工註記。
