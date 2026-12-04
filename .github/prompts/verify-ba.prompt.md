---
name: verify-ba
description: 驗證指定 Markdown 需求文件的業務規則與流程，並比對目前程式。
agent: "agent"
argument-hint: "Markdown 需求文件路徑"
---

驗證使用者提供的 Markdown 或 `${input:baPath}`，並比對目前程式。
依 [需求驗證流程](../../.agents/skills/codebase-wiki/references/ba-verification-workflow.md) 執行標準庫驗證器，預設在聊天交付。
