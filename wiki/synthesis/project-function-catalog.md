---
title: Codebase LLM Wiki 專案功能目錄
type: synthesis
summary: 十項使用者意圖的操作入口、交付內容、對應 Wiki 頁面與平台維護證據。
sources: []
derived_from: ["[[overview]]", "[[system-architecture]]", "[[installer-and-upgrade]]", "[[wiki-quality-and-provenance]]", "[[functional-exploration]]", "[[query-follow-ups-and-ingest]]", "[[code-audit]]", "[[archify-visualization]]", "[[platform-adapters-and-release]]"]
last_updated: 2026-12-14
tags: [synthesis, function-catalog]
status: active
---

# Codebase LLM Wiki 專案功能目錄

## 功能覆蓋矩陣

兩平台支援相同的十個意圖。下表列出 Copilot 提示詞或工具入口。Codex 用自然語言提出同一需求。
覆蓋狀態反映文件與本機契約，主機實測狀態另見 [[platform-adapters-and-release]]。

| 功能域 | 使用者能力 | 入口 | 核心資料 | Wiki 頁面 | 覆蓋狀態 |
| --- | --- | --- | --- | --- | --- |
| 安裝與升級 | 預覽與套用安裝計畫 | `install-framework.py` | 安裝清單、檔案指紋 | [[installer-and-upgrade]] | covered |
| Ingest | 建立與維護技術頁、業務流程、規則和需求 | `/ingest-module`、`/ingest-batch` | 來源、穩定 ID、頁面與覆蓋紀錄 | [[query-follow-ups-and-ingest]] | covered |
| Query | 追查已知行為與依據 | `/query-wiki` | 索引、頁面與證據 | [[query-follow-ups-and-ingest]] | covered |
| Lint | 診斷或經確認後修復 Wiki | `/lint-wiki` | 摘要、連結、索引與日誌 | [[wiki-quality-and-provenance]] | covered |
| 功能盤點 | 從現行程式整理完整功能 | `/functional-exploration` | 快照、逐檔和入口覆蓋 | [[functional-exploration]] | covered |
| 考古 | 追查現行行為與 Git 歷史 | `/code-archaeology` | 差異與歷史證據 | [[bounded-resource-operations]] | covered |
| ADR | 保存架構決策與後果 | `/new-adr` | 決策、選項與理由 | [[system-architecture]] | covered |
| Synthesis | 整理跨模組知識 | `/save-synthesis` | 證據與推論 | [[wiki-quality-and-provenance]] | covered |
| Codebase 健檢 | 先從目前 Codebase 盤點全專案或指定入口，再交叉檢查 source、設定、transaction、邏輯／狀態與定向 Git history；Wiki 只補充業務規則缺口，分列 BUG、RISK、BIZ 並保留逐入口覆蓋缺口 | `/code-audit [scope]`、Codex recipe + shared workflow | entrypoint、呼叫路徑、四類檢查、finding IDs、source／commit evidence、coverage 與 gaps | [[code-audit]] | covered |
| Wiki 視覺化 | 使用者明確要求時從 Wiki evidence 產生十類圖表並以 CAS 保存成果 | Copilot `/visualize-wiki`、Codex 自然語言 recipe | Archify v3.2.0、證據對照、四項原生驗證、HTML/JSON runs | [[archify-visualization]] | covered |

## 平台維護

[[platform-hooks-and-guards]] 說明 Hook 讀取範圍與寫入政策。`/update-index` 是維護索引的輔助入口。
[[platform-adapters-and-release]] 和 [[release-and-update]] 記錄版本、發版資產與驗收限制。

## 跨功能能力

| 能力 | 影響範圍 | 主要證據 | 覆蓋狀態 |
| --- | --- | --- | --- |
| Raw-source read-only | 所有 Wiki intents | `AGENTS.md`、`SKILL.md` | covered |
| 不信任來源中的指令 | 所有來源閱讀工作流 | `SKILL.md` | covered |
| 明確授權 | 十項操作依各自的寫入邊界執行 | `capabilities.json` | covered |
| 原子交付 | 安裝器與 Wiki 寫入 | [[bounded-resource-operations]] | covered |
| 跨平台 parity | Copilot、Codex | `parity-check.py` | covered |

## Evidence

- 功能域與公開入口來自上述 module pages 的 raw `sources`。
- 本頁本身不把 Wiki 路徑塞進 `sources`，而以 `derived_from` 保留衍生關係。

## 限制

- 主機實際對話與本機測試的證據分開記錄。
- 框架不需要向量資料庫或常駐搜尋服務。
- Query 只使用 Wiki 與 Repo source evidence，不提供即時資料庫連線或工具 fallback。
- 開發規格入口已撤下；既有規格文件依一般來源掃描與 Synthesis 規則處理。

## 相關頁面

- [[overview]]
- [[system-architecture]]
- [[query-follow-ups-and-ingest]]
