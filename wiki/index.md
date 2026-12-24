---
title: Wiki Index
type: index
sources: []
last_updated: 2026-12-24
tags: [index]
status: active
---

# Codebase Wiki — 索引

> Query 先讀本頁與少量相關頁面；Codebase audit 先讀目前 source 盤點入口，
> 只有遇到業務規則語意缺口才查 Wiki。純 Query 與唯讀 Lint 不修改索引。標記內清單由 `rebuild-index.py` 維護，
> 標記外可保留人工導覽。

## 使用方式

- 安裝或升級後先讀 [[installer-and-upgrade]]，使用 `doctor.py` 核對 Wiki 寫入核心、升級指紋和 [[platform-hooks-and-guards]] 的設定，再依 [[platform-adapters-and-release]] 區分工具檢查與主機驗收。

- 查詢既有行為先讀 [[overview]] 與 [[project-function-catalog]]。盤點現行功能請讀 [[functional-exploration]]。
- 個別維護業務流程、規則或需求請讀 [[query-follow-ups-and-ingest]]。證據與缺口的標示見 [[wiki-quality-and-provenance]]。
- History 區保留已退役功能的舊連結與人工筆記。

<!-- codebase-wiki:index:start -->

## Overview

| 頁面 | 摘要 |
|------|------|
| [[overview]] | 將程式與業務知識整理成可追溯的 Wiki，支援查詢、功能盤點、靜態健檢、決策與互動圖表。 |

## Business Requirements

_（尚無頁面）_

## Business Processes

_（尚無頁面）_

## Business Rules

_（尚無頁面）_

## Architecture

| 頁面 | 摘要 |
|------|------|
| [[system-architecture]] | 共用 Skill 定義雙平台工作流，串連來源盤點、靜態健檢、視覺化與 Markdown Wiki。 |

## Modules

| 頁面 | 摘要 |
|------|------|
| [[archify-visualization]] | 以固定版本 Archify 產生可編輯 JSON、來源對照與可驗證的 Wiki HTML 圖表。 |
| [[bounded-resource-operations]] | 以 bounded offline evidence、單輪快照及單一 writer/CAS 保護來源完整性、資源與人工 Wiki 內容 |
| [[code-audit]] | 先用共用 scanner 盤點目前 Codebase 的功能與入口，再以完整呼叫路徑和定向 Git 歷史追查可證明缺陷，並保留逐功能、逐檔重跑狀態與覆蓋限制 |
| [[development-specification]] | 保留歷史 Wiki 連結，記錄開發規格入口已移除及既有文件的保留方式 |
| [[functional-exploration]] | 依當前來源逐檔與逐入口盤點功能、流程、依賴及缺口 |
| [[installer-and-upgrade]] | Installer v9 以預覽、安裝清單、檔案指紋與原子交易部署雙平台框架，升級時保留使用者的 Wiki。 |
| [[platform-adapters-and-release]] | 共用 Skill 以 v9 契約對齊雙平台入口，tag 發佈受 Codex UAT manifest gate 與完整 Python 矩陣證明保護。 |
| [[platform-hooks-and-guards]] | 共用 canonical hooks 以 Git-root 定位與三種 guard modes 維持跨 cwd 寫入邊界 |
| [[query-follow-ups-and-ingest]] | 查詢先提供具體預覽，選擇一次後完成更新或保存；全量 Ingest 用安全快照與逐檔處置驗證完成性 |
| [[wiki-quality-and-provenance]] | 以安全來源解析、內容摘要、受管索引與 append-only log 建立可稽核的 Markdown 知識層 |

## Entities

_（尚無頁面）_

## Patterns

_（尚無頁面）_

## Decisions

_（尚無頁面）_

## Dependencies

_（尚無頁面）_

## Guides

| 頁面 | 摘要 |
|------|------|
| [[framework-introduction]] | 從安裝、Wiki-first 操作、source-first 健檢，到 UAT gate、雙版本驗證與升級的框架使用路線 |
| [[release-and-update]] | 以 VERSION、本機驗證、Codex UAT manifest gate、雙版本 tag CI 與 surface-specific ZIP 管理框架發佈 |

## Synthesis

| 頁面 | 摘要 |
|------|------|
| [[code-audit-all]] | 2026-12-12 的框架稽核紀錄，合併後來源已變更，需重新健檢 |
| [[project-function-catalog]] | 十項使用者意圖的操作入口、交付內容、對應 Wiki 頁面與平台維護證據。 |

## History

| 頁面 | 摘要 |
|------|------|
| [[notebooklm-export]] | 已退役 · NotebookLM 現況 BA／SA 匯出指南 |
| [[ba-verification]] | 已退役 · BA 邏輯驗證 |
| [[notebooklm-exporter]] | 已退役 · NotebookLM 現況 BA／SA 匯出器 |
| [[generate-analysis-document]] | 已退役 · 產出 BA／SA／SD 分析與設計文件 |
| [[notebooklm-ba-knowledge-export]] | 已退役 · 建立 NotebookLM 現況 BA／SA 知識包 |
| [[business-analysis-document]] | 已退役 · 標準對齊 Business Analysis 文件 |
| [[notebooklm-ba-functional-export]] | 已退役 · NotebookLM 現況 BA／SA 匯出 |
| [[system-analysis-document]] | 已退役 · Solution-neutral System Analysis 文件 |
| [[system-design-document]] | 已退役 · 標準對齊 System Design 文件 |
| [[ba-knowledge-precedes-traceability]] | 已退役 · NotebookLM 只接收 Codebase 現況 BA／SA 知識 |
| [[missing-evidence-remains-gap]] | 已退役 · 缺少證據必須保留為 Gap |
| [[readiness-preflight-required]] | 已退役 · Readiness preflight 與雙識別碼是匯出前置條件 |
| [[standards-alignment-not-conformance]] | 已退役 · 標準對齊不等同符合性聲明 |
| [[business-analysis]] | 已退役 · Codebase LLM Wiki Business Analysis |
| [[business-glossary]] | 已退役 · 業務詞彙表 |
| [[business-knowledge-gaps]] | 已退役 · 業務知識缺口 |
| [[business-process-catalog]] | 已退役 · 業務流程目錄 |
| [[business-rule-catalog]] | 已退役 · 業務規則目錄 |
| [[cap-analysis-document-generation-ba]] | 已退役 · 分析文件產生 BA |
| [[cap-analysis-document-generation-sa]] | 已退役 · 分析文件產生 SA |
| [[cap-notebooklm-ba-functional-export-ba]] | 已退役 · NotebookLM 現況 BA／SA 匯出 BA |
| [[cap-notebooklm-ba-functional-export-sa]] | 已退役 · NotebookLM 現況 BA／SA 匯出 SA |
| [[codebase-functional-coverage]] | 已退役 · Codebase Functional Coverage |
| [[functional-requirement-catalog]] | 已退役 · 功能需求目錄 |
| [[system-analysis]] | 已退役 · Codebase LLM Wiki System Analysis |
| [[system-design]] | 已退役 · Codebase LLM Wiki System Design |

<!-- codebase-wiki:index:end -->
