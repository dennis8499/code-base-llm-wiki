---
name: update-index
description: >
  重新掃描 wiki/ 目錄，重建 index.md 索引頁——確保索引
  與實際 wiki 頁面完全同步。
agent: "agent"
argument-hint: "可選：補充這次重建索引的原因或範圍"
---

依 [Wiki 交易規則](../../.agents/skills/codebase-wiki/references/resource-safety.md) 從目標 Repo 根目錄執行
`python .agents/skills/codebase-wiki/scripts/rebuild-index.py wiki/`。
該命令同步索引並追加一筆 `wiki/log.md` 操作。
