---
name: ingest-batch
description: >
  批次攝入整個目錄到 wiki——掃描指定路徑下所有模組，
  按依賴順序批次產出 wiki 頁面，最終產出完整摘要報告。
agent: "agent"
argument-hint: "目標路徑，例如：src/、services/ 或 packages/core"
---

針對 `${input:targetPath}` 執行 Batch Ingest。
選擇此 prompt 即授權指定範圍。讀取 [Ingest 流程](../../.agents/skills/codebase-wiki/references/ingest-workflow.md) 的 Batch 分支。指定全量專案時核對逐檔 coverage。
