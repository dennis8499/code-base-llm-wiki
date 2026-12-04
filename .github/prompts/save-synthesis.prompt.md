---
name: save-synthesis
description: >
  將當前對話中的分析結果存入 wiki/synthesis/——互動式引導命名、
  選擇分類，產出結構化 synthesis 頁面並更新索引。
agent: "agent"
argument-hint: "可選：補充分析主題名稱，例如：登入流程跨模組依賴分析"
---

保存 `${input:topicName:（若未提供，請從對話內容自動推導）}` 的跨領域分析。
依 [Synthesis 流程](../../.agents/skills/codebase-wiki/references/synthesis-workflow.md) 保存證據與結論。
