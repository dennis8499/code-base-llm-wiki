---
name: lint-wiki
description: >
  對 Wiki 執行完整健康檢查——找出陳舊頁面、孤島頁面、斷裂連結、
  缺失頁面、frontmatter 錯誤，產出健康報告與修復建議。
agent: "agent"
argument-hint: "可選：補充只報告問題，或報告後協助修復"
---

依 [Lint 檢查清單](../../.agents/skills/codebase-wiki/references/lint-checklist.md) 檢查 Wiki。
先交付 findings，取得確認後再修復。
