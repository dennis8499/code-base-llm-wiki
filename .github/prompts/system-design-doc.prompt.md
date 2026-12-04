---
name: system-design-doc
description: >
  基於 Codebase LLM Wiki 產生 ISO/IEC/IEEE 42010 對齊的 SD 系統設計文件與可追溯 views。
agent: "agent"
argument-hint: "可選：範圍，例如：整體系統、認證子系統、匯出流程"
---

為 `${input:scopeName:整體系統}` 產出系統設計。
依 [SD 流程](../../.agents/skills/codebase-wiki/references/system-design-workflow.md) 建立架構視圖、設計決策與品質策略。
