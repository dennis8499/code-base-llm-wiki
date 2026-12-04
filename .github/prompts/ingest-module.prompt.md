---
name: ingest-module
description: >
  互動式攝入單一模組到 wiki——讀取指定模組的原始碼，
  摘要討論後寫入結構化 wiki 頁面。
agent: "agent"
argument-hint: "模組路徑，例如：src/auth 或 app/services/user"
---

針對 `${input:modulePath}` 執行單一路徑 Ingest。
讀取 [Ingest 流程](../../.agents/skills/codebase-wiki/references/ingest-workflow.md) 的 Interactive 分支。先提供預覽，取得確認後再更新 Wiki。
