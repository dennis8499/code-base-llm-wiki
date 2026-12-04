---
name: system-analysis-doc
description: >
  基於 Codebase LLM Wiki 產生 solution-neutral、standard-aligned SA 系統分析文件，
  建立可驗證需求並明列 Gap。
agent: "agent"
argument-hint: "可選：補充範圍，例如：整體系統、src/auth/、結帳流程"
---

為 `${input:scopeName:整體系統}` 產出 solution-neutral 系統分析。
依 [SA 流程](../../.agents/skills/codebase-wiki/references/system-analysis-workflow.md) 建立可驗證的系統需求與追溯。
