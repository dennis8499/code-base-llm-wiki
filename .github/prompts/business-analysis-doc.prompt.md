---
name: business-analysis-doc
description: >
  基於 Codebase LLM Wiki 產生 standard-aligned BA 業務分析文件，保留人工註記並明列 Gap。
agent: "agent"
argument-hint: "可選：範圍，例如：整體系統、訂單取消、會員管理"
---

為 `${input:scopeName:整體系統}` 建立業務分析文件。
依 [BA 流程](../../.agents/skills/codebase-wiki/references/business-analysis-workflow.md) 產出與驗證。
