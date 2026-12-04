---
name: code-audit
description: >-
  盤點全專案或指定範圍的程式入口，交叉檢查目前 source、設定與定向 Git 歷史，
  找出明顯 BUG、技術風險與業務邏輯疑點，產出有來源證據及覆蓋缺口的 Wiki 健檢報告。
agent: "agent"
argument-hint: "檢查範圍或 commit/range，例如 all、src/payments、退款 API、abc123..def456；省略代表全專案，可指定只回報"
---

對 `${input:scope}` 執行靜態健檢。省略範圍時檢查全專案。
讀取 [Codebase 健檢流程](../../.agents/skills/codebase-wiki/references/code-audit-workflow.md)，從目前入口盤點。使用者指定「只回報」時在聊天交付 findings。
