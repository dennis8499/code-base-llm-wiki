---
name: query-wiki
description: >
  查詢 Codebase Wiki——搜尋知識庫回答關於 codebase 的問題，
  必要時回溯原始碼驗證，並保持唯讀。
agent: "agent"
argument-hint: "你想問的 codebase 問題，例如：登入流程在哪裡實作？"
---

回答 `${input:question}`。
依 [Query 流程](../../.agents/skills/codebase-wiki/references/query-workflow.md) 從 Wiki 開始。使用者選定具體後續預覽前保持唯讀。
