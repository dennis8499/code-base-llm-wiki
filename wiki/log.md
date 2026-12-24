---
title: Wiki Activity Log
type: log
sources: []
last_updated: 2026-12-24
tags: [log]
status: active
---

# Activity Log

> Append-only 時序紀錄。每次 Ingest / Query / Lint / 手動修改操作後追加條目。
> 格式：`## [YYYY-MM-DD] {operation} | {subject}`

---

## [2026-04-16] init | Wiki 初始化

- 建立 Wiki 目錄骨架
- 建立 index.md、log.md、overview.md
- 建立子目錄：architecture、modules、entities、patterns、decisions、dependencies、guides、synthesis

## [2026-05-14] ingest | 框架本身文件化

- 全面閱讀專案所有核心文件（README.md、AGENTS.md、Codex.md、llm-wiki.md、agents、hooks、skills、prompts）
- 更新 wiki/overview.md：從佔位符升級為詳細框架總覽（含三層架構圖、目錄結構、兩種入口對比）
- 建立 wiki/guides/framework-introduction.md：完整功能介紹（五大 agents、六大操作、hooks、頁面規格、slash prompts、輔助腳本、模板、安裝指南、工作流程範例、相容性）
- 更新 wiki/index.md：加入 framework-introduction 條目，補齊 frontmatter（sources、tags）
- 受影響頁面：overview.md、index.md、log.md、guides/framework-introduction.md

## [2026-06-01] update | Codex workflow 雙入口同權化

- 重建並優化 Codex 入口：`AGENTS.md`、`Codex.md`、`.codex/`，改用短 AGENTS.md + `$codebase-wiki` skill 的 token-friendly 流程
- README 與 Codex.md 補上 Copilot ↔ Codex 功能對照，明確 Codex 使用自然語言 recipe 而不是偽造 Copilot slash prompt files
- 更新 wiki/overview.md 與 wiki/guides/framework-introduction.md，記錄雙入口同權維護與 Codex recipe 對照

## [2026-07-01] update | 雙入口 workflow SSOT 與 hook 安全強化

- 新增鏡像 references：intent routing、log operations、SQL live evidence、hooks specification、ADR、guide、synthesis、code archaeology workflow
- 新增 `/code-archaeology`、`/save-guide`、`validate-frontmatter.py`、`check-dual-entry-sync.py`
- 將 write guard 改為 `target` / `framework` 設定檔模式，並同步 Copilot / Codex hook scripts
- 更新 README.md、Codex.md、AGENTS.md、ChangeLog.md、`.github/`、`.codex/`、`.agents/` 以維持雙入口獨立安裝與同步驗證

## [2026-07-13] update | 共用 FTS5／Tree-sitter Runtime 與入口 parity

- 新增 `.codebase-wiki/runtime/` 共用 CLI、SQLite FTS5 索引、Tree-sitter query packs、setup/doctor/index/search 與冪等安裝器
- 將 `.agents/skills/codebase-wiki/` 定為 Copilot/Codex 唯一共同 skill，移除手動 `.github/skills` 鏡像並加入 capability parity check
- 更新雙入口 instructions、README、Codex 使用手冊與 Wiki 導覽；Query 維持唯讀，索引快取可重建且不進版控
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]

## [2026-07-14] update | Runtime 健康檢查與文件一致性修復

- 修正索引 stale 判斷，忽略不會被索引的根目錄文件，並正確處理 renamed source
- `doctor` 純文字輸出新增 Tree-sitter 狀態；JSON contract version 維持 1
- 恢復 runtime 測試並補上非索引文件、rename 與 doctor 回歸測試
- 更新 README、overview 與 framework guide 的歷史文件標籤及 Python 3.11+ 基線
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]

## [2026-07-14] lint | Wiki 健康檢查與孤兒產物盤點

- 驗證 frontmatter、source 路徑、入口 parity、雙入口同步、索引查詢與 Tree-sitter 結構解析
- 清理範圍限定為未版本控制的空鏡像目錄、空 runtime 目錄與非 venv 的可重建 `__pycache__`
- 現有 README staged 變更仍可能使 stale checker 保守提示 warning；未發現缺失 source
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]

## [2026-07-15] update | 移除本機搜尋 Runtime 並抽離框架安裝器

- 移除 SQLite FTS5、Tree-sitter、受管 venv、索引快取、舊 CLI 與結構索引腳本
- 新增零第三方依賴的 `install-framework.py`，提供 contract v2、dry-run／apply、雙 surface 與 legacy path 回報
- Query 回歸直接讀取 Markdown Wiki，再按需回溯 raw sources；同步更新安裝手冊、write guard 與 parity contract
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]

## [2026-07-22] update | Repo 產品化分層與 E2E 樣例

- 依執行元件、產品文件、驗證樣例與持久 Wiki 分層重整 Repo；README 收斂為導覽入口，詳細內容移至 `docs/`
- 新增無第三方依賴的 `samples/task-tracker/`，用於驗證 Copilot/Codex 的 Ingest、Query、Lint 與 raw-source protection
- Framework write guard 新增 `docs/`、`samples/`、`tests/` 邊界；target mode 仍只允許 `wiki/`
- 將歷史方法論與早期 prompt 移至 `docs/history/`，同步更新 evidence paths
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]

## [2026-07-22] update | Target Wiki starter 與框架 Wiki 分離

- Installer 改由 `.agents/skills/codebase-wiki/assets/wiki-starter/` 建立目標 Wiki，避免複製框架自己的 pages、source references 與 log history
- 保留 `install|upgrade`、`copilot|codex`、contract version 2 與 target-mode 轉換介面
- 受影響頁面：[[overview]]、[[framework-introduction]]

## [2026-07-29] update | Predictability contract 與單一實作收斂

- Installer 改用 Skill allowlist，分離 install/upgrade 並保留既有 target Wiki
- 高頻 instructions 收斂為 router，workflows 加入 completion criteria，頁面類型改用唯一 template assets
- Copilot/Codex agents 對齊 explicit delegation；Query 移除自動 Hand-Off
- 兩平台 hooks 改用 canonical implementation，新增 bounded SessionStart、唯讀 Wiki lint、index check 與 predictability regressions
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]

## [2026-07-29] update | 版本化發佈與 Extension 更新契約

- 新增 `VERSION`、SemVer tag 驗證、GitHub Release workflow、下載資產、SHA-256 checksums 與 `update-manifest.json`
- Installer 回報 `framework_version`，並在目標 Repo 保存 `.agents/skills/codebase-wiki/VERSION`；release workflow 不會被安裝到目標 surface
- 更新 README、release 文件與版本 Wiki，補上未來 Extension 的 manifest 與 conflict-safe upgrade 契約
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]、[[release-and-update]]

## [2026-08-17] update | NotebookLM Enterprise 離線 source pack 與增量更新契約

- 新增 Wiki-first `notebooklm_export` operation、共用 exporter、NotebookLM workflow reference、設定模板與 Copilot/Codex 入口
- Exporter 依 Wiki pages 與 declared evidence 建立 stable source IDs、hash manifest、檔案切分、敏感/生成檔排除與 added/changed/deleted/unchanged upload plan
- NotebookLM 流程只寫本機 `.notebooklm/` 產物，不呼叫 API、不修改 raw sources，並把 Enterprise hard limits 與較低 safety limits 納入 deterministic checks
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]、[[notebooklm-export]]、[[release-and-update]]

## [2026-08-20] update | NotebookLM 全專案功能文件化與 documents-first source pack

- NotebookLM workflow 改為每次唯讀重掃安全的全專案範圍，先預覽納入/排除 inventory、Wiki coverage、功能文件計畫、容量與未驗證項目，確認後才更新 Wiki 與本機 pack
- 新增繁體中文功能目錄模板、`notebooklm_group`、schema v2 功能群組 stable IDs、舊 manifest 遷移與 documents-first 預算；完整文件優先，低優先 evidence 省略會透明記錄
- Enterprise hard/safety limits 對齊每 source 200/180 MB 與 500,000/450,000 words；仍維持單一 notebook、手動上傳、raw sources 唯讀與 atomic output preservation
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]、[[notebooklm-export]]、[[release-and-update]]

## [2026-08-20] update | Query／Lint 後續行動選項

- 新增共用 `follow-up-actions.md` 契約，讓高價值 Query 與 Lint findings 提供有界的保存、更新、重新 Ingest、Lint 或暫不處理選項
- Copilot/Codex 入口同步維持 Query 唯讀、Lint 先報告，以及更新／修復的既有確認邊界
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]

## [2026-08-21] update | Codex Hook Windows shell 相容性修正

- 三個 Codex Hook 改用 workspace-relative script path，Windows `commandWindows` 改為 `cmd.exe` 相容語法，移除會造成 `PostToolUse hook (failed)` 的 PowerShell `$()` 與巢狀引號
- 新增 parity validation 與 sample contract smoke tests，直接驗證 `SessionStart`、`PreToolUse`、`PostToolUse` 可由 Windows command runner 成功啟動
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]

## [2026-08-21] update | Codex 文件來源 freshness 同步

- `Codex.md` 更新後同步 `[[notebooklm-export]]` 的 `last_updated`，維持 frontmatter source freshness check 通過
- 受影響頁面：[[notebooklm-export]]

<!-- codebase-wiki:log-contract-v1 -->

## [2026-08-21] update | v0.2.0 可靠性、證據與安裝治理

- NotebookLM 改為強制 preflight/apply identity gate，新增 framework scan profile，並移除重複 exporter 實作
- Wiki 品質新增 source digest、raw/Wiki provenance 分離、真正 orphan、managed index、append-only log validation 與明確 deterministic/semantic lint 狀態
- Installer contract 升至 v3，加入 managed instruction blocks、fingerprint manifest、wiki-only/coexist guard、動態 starter 日期與 atomic rollback
- 補齊 framework architecture、五個功能 module、project function catalog、System Analysis、跨平台 CI、release licensing gate 與上游方法論 attribution
- 受影響頁面：[[index]]、[[overview]]、[[system-architecture]]、[[installer-and-upgrade]]、[[wiki-quality-and-provenance]]、[[notebooklm-exporter]]、[[platform-hooks-and-guards]]、[[platform-adapters-and-release]]、[[project-function-catalog]]、[[system-analysis]]、[[framework-introduction]]、[[notebooklm-export]]、[[release-and-update]]

## [2026-08-21] update | Codex hooks、sandbox、coverage 與跨平台驗證強化

- Codex SessionStart 覆蓋 `startup`、`resume`、`clear`、`compact`，並改用 canonical agent thread 設定；read-only agents 明確採用 sandbox
- 補上 apply-patch/nested hook output、symlink path escape、200-page lint 與 preflight coverage regression tests
- Windows Python 3.11 改跑完整 CI suite，所有 Skill scripts/hooks 改用 compileall 驗證
- 受影響頁面：[[index]]、[[overview]]、[[notebooklm-exporter]]、[[platform-hooks-and-guards]]、[[platform-adapters-and-release]]、[[system-analysis]]、[[framework-introduction]]、[[notebooklm-export]]、[[release-and-update]]

## [2026-08-21] update | Release Wiki source digest refresh

- `[[platform-adapters-and-release]]` 同步 CI 與 release regression source 變更後的 `source_digest`
- 受影響頁面：[[platform-adapters-and-release]]

## [2026-08-23] update | Release 與 NotebookLM path safety hardening

- Release builder 排除 Codex/Copilot fallback hook audit directories；NotebookLM previous manifest 的 source file path 必須留在 output pack 內，避免 path traversal 讀寫或刪除外部檔案
- 新增對應的 release 與 exporter regression tests，並同步更新受影響 Wiki evidence digest
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[platform-adapters-and-release]]、[[release-and-update]]、[[system-architecture]]、[[system-analysis]]

## [2026-08-23] update | Symlink boundary hardening

- Installer、release builder 與 stale checker 對跨 root 的 symlink path fail closed，避免外部檔案被寫入、打包或當作 Wiki raw source
- 新增 installer、release 與 stale checker 的 symlink regression tests；Windows 因 symlink privilege 限制會跳過該情境
- 受影響頁面：[[index]]、[[installer-and-upgrade]]、[[wiki-quality-and-provenance]]、[[platform-adapters-and-release]]、[[release-and-update]]、[[system-architecture]]、[[system-analysis]]、[[overview]]

## [2026-08-23] update | Verification evidence refresh

- System Analysis 同步本次雙版本 79-test suite、Windows symlink privilege skip，以及 506-page lint / 505-page preflight synthetic benchmark 的實際證據
- 將仍未完成的範圍收斂為 query 與完整 apply/export benchmark，保留 semantic review、host smoke 與 LICENSE gap
- 受影響頁面：[[index]]、[[system-analysis]]

## [2026-08-23] update | Pack and release input boundary hardening

- NotebookLM commit output keys 與既有 output tree、Installer framework source tree、release repository metadata 均加入 fail-closed 邊界驗證
- 新增 output path traversal/symlink、framework source symlink 與 repository URL input 的回歸測試
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[release-and-update]]、[[system-architecture]]、[[system-analysis]]

## [2026-08-23] update | Generated audit isolation

- NotebookLM framework scan 與 release builder 一致排除 `.codex-hook-logs/`、`.github-hook-logs/` fallback audit state
- 新增 preflight regression coverage，確認兩平台本機產生的 audit output 不會成為 evidence
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[platform-adapters-and-release]]、[[release-and-update]]、[[system-architecture]]、[[system-analysis]]

## [2026-08-23] update | Regression matrix expansion

- 回歸矩陣新增 NotebookLM output key/tree、Installer source symlink、release repository input 與 fallback audit exclusion cases；System Analysis 改以版本矩陣描述測試證據，避免固定測試數漂移
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[release-and-update]]、[[system-architecture]]、[[system-analysis]]

## [2026-08-23] update | Explicit exporter configuration validation

- NotebookLM exporter 對明確指定的 `--config` 路徑採 fail-closed 行為；缺少或無法解析的設定不會靜默回退到預設值
- 新增 missing-config CLI regression test，並同步更新 exporter guide/module contract
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]

## [2026-08-23] update | Cross-platform drive path validation

- Wiki source、hook guard 與 installer target state 統一拒絕 Windows drive-qualified path，避免在 Linux host 被誤判為 repo-relative
- 新增 frontmatter、stale、lint、guard 與 installer 的跨平台 path regression tests
- 受影響頁面：[[index]]、[[wiki-quality-and-provenance]]、[[platform-hooks-and-guards]]、[[installer-and-upgrade]]、[[system-architecture]]、[[system-analysis]]

## [2026-08-23] update | NotebookLM output identity binding

- CLI `--output` override 納入 NotebookLM preflight identity，並提前拒絕 repo root 或 repo 外輸出路徑
- 新增 output-directory validation 與 preflight ID binding regression tests，避免沿用不同輸出目錄的舊 ID
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-architecture]]、[[system-analysis]]、[[overview]]

## [2026-08-23] update | NotebookLM unsplittable limit enforcement

- Exporter 遇到單一 UTF-8 字元無法符合 byte limit 時 fail closed，避免產生超限 source chunk
- 新增最小 byte limit regression test，確認失敗發生在 atomic output commit 前
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-architecture]]、[[system-analysis]]、[[overview]]

## [2026-08-23] update | Sensitive path exclusion

- NotebookLM scan 由只檢查檔名改為檢查完整 path components，排除 `secrets/`、`credentials/` 等敏感目錄內容
- 新增 nested sensitive-directory regression coverage，確認敏感檔案不進入 inventory 或 source pack
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-architecture]]、[[system-analysis]]、[[overview]]

## [2026-08-23] update | Evidence digest synchronization

- 重新計算本輪程式與文件變更後的 evidence `source_digest`，使 stale check、lint 與 NotebookLM framework preflight 回到一致狀態
- 受影響頁面：[[system-architecture]]、[[notebooklm-export]]、[[notebooklm-exporter]]、[[overview]]、[[system-analysis]]

## [2026-08-23] update | Release artifact isolation

- Release builder 排除敏感 credentials/secrets/private-key path 與 repo 內自訂 output tree，避免公開 archive 帶入本機機密或重複封裝既有產物
- 新增 release fixture 回歸測試，確認重跑 build 的 archive members 保持一致
- 受影響頁面：[[index]]、[[platform-adapters-and-release]]、[[release-and-update]]

## [2026-08-23] update | Large Wiki full-pack verification

- 以 505-file synthetic project 完成 504 個 Wiki pages 的 NotebookLM preflight、documents-first pack materialization 與 atomic apply；`ready_to_export=true`，產出 4 個 sources
- 將大規模未驗證範圍收斂為 query/host 層 benchmark，保留 LICENSE、semantic review 與實際 host smoke gap
- 受影響頁面：[[index]]、[[system-analysis]]、[[notebooklm-exporter]]、[[notebooklm-export]]

## [2026-08-23] update | Delegated read-only tool boundary

- Copilot query profile 收斂為 `read/search`；lint 與 archaeology 移除直接 `edit/agent`，並保留 execute 僅供 read-only checks/history
- parity 與 contract tests 固定雙平台 delegated read-only roles 的工具邊界
- 受影響頁面：[[index]]、[[platform-hooks-and-guards]]、[[system-analysis]]

## [2026-08-23] update | Evidence digest synchronization

- 重新計算 `Codex.md`、validation 與 release surface 變更後的兩個 Wiki evidence digest，清除 stale source warnings
- 受影響頁面：[[framework-introduction]]、[[platform-adapters-and-release]]

## [2026-08-23] update | Copilot shell permission boundary

- 依平台 tool semantics 補充 `execute` 是 shell capability；Copilot lint/archaeology 的 instruction-only read-only 不能取代 host permission/sandbox
- 將實際 Copilot permission deny、trust、compact 與 audit smoke 保留為未驗證 gap
- 受影響頁面：[[index]]、[[framework-introduction]]、[[platform-hooks-and-guards]]、[[system-analysis]]

## [2026-08-23] update | Prompt workflow binding

- 將 Copilot workflow entrypoints 綁定到 authoritative references，並新增 contract regression 覆蓋 authorization、source schema、index/log 與 completion coupling
- 受影響頁面：[[platform-adapters-and-release]]、[[platform-hooks-and-guards]]

## [2026-08-23] update | Cross-platform source path normalization

- stale checker 與 source digest 對 repo-relative source 統一處理 `/` 與 `\\` separator，補上跨 host regression
- 受影響頁面：[[wiki-quality-and-provenance]]、[[system-analysis]]

## [2026-08-23] update | Installer target path normalization

- Installer target state path 在 host-independent validation 前正規化 `/` 與 `\\` separator，拒絕 traversal 與 drive-qualified path
- 受影響頁面：[[installer-and-upgrade]]、[[platform-adapters-and-release]]

## [2026-08-23] update | Evidence digest synchronization

- 重新計算 cross-platform source normalization 與 installer path validation 變更後的 architecture、overview、system-analysis evidence digests
- 受影響頁面：[[system-architecture]]、[[overview]]、[[system-analysis]]

## [2026-08-23] update | NotebookLM output symlink boundary

- Exporter 在 canonicalize output path 前拒絕 output root 與既有 parent components 的 symlink，並補上 regression test
- 受影響頁面：[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-architecture]]、[[overview]]、[[system-analysis]]

## [2026-08-23] update | Windows reparse-point boundary

- Exporter、Installer 與 release builder 改以 symlink/reparse-point detection 保護 output、target、framework source 與 release source，並補上 junction regression
- 受影響頁面：[[notebooklm-exporter]]、[[notebooklm-export]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[system-architecture]]、[[overview]]、[[system-analysis]]

## [2026-08-23] update | Reparse evidence digest synchronization

- 重新計算 exporter、installer、release 與其架構/guide/system-analysis Wiki pages 的 source digests
- 受影響頁面：[[system-architecture]]、[[notebooklm-export]]、[[release-and-update]]、[[installer-and-upgrade]]、[[notebooklm-exporter]]、[[platform-adapters-and-release]]、[[overview]]、[[system-analysis]]

## [2026-08-23] update | Reparse portability implementation

- 將 Windows reparse detection 改用 `os.stat(..., follow_symlinks=False)`，保持 Python 3.11 CI 的相容性
- 受影響頁面：[[notebooklm-exporter]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[system-architecture]]、[[overview]]、[[system-analysis]]

## [2026-08-23] update | Validation CLI help and no-Git fallback

- `check-stale.py`、`validate-frontmatter.py` 與 `wiki-stats.py` 補上標準 `--help` contract，並以 no-Git directory source regression 固定 filesystem fallback
- 受影響頁面：[[wiki-quality-and-provenance]]、[[framework-introduction]]

## [2026-08-23] update | Static analysis cleanup

- 移除 framework CLI、hook 與 index helper 的未使用 imports/locals 與無效 f-string；F-lint 現在無 findings
- 受影響頁面：[[wiki-quality-and-provenance]]、[[platform-hooks-and-guards]]、[[platform-adapters-and-release]]、[[notebooklm-exporter]]

## [2026-08-23] update | Type evidence digest synchronization

- 同步 type annotation、helper cleanup 與 exporter/index source 變更後的 Wiki evidence digests
- 受影響頁面：[[system-architecture]]、[[notebooklm-export]]、[[notebooklm-exporter]]、[[platform-adapters-and-release]]、[[wiki-quality-and-provenance]]、[[overview]]、[[system-analysis]]

## [2026-08-23] update | Installer target-root reparse guard

- Installer CLI 在安全檢查前保留 lexical target root，拒絕 target 本身的 symlink 或 Windows reparse point，並新增 portable regression coverage
- 受影響頁面：[[index]]、[[installer-and-upgrade]]、[[system-architecture]]、[[overview]]、[[system-analysis]]

## [2026-08-23] update | Stale severity documentation correction

- System Analysis 改正 stale source 嚴重度：全數 source 缺失是 deterministic Critical，部分缺失、digest mismatch 或 orphan 才是 Warning
- 受影響頁面：[[index]]、[[system-analysis]]、[[wiki-quality-and-provenance]]

## [2026-08-23] update | NotebookLM sensitive-path scope

- 敏感檔名判定改為只檢查 repo-relative path components，避免專案絕對父目錄名稱造成整體 evidence 誤排除，並補上 regression coverage
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-architecture]]、[[overview]]、[[system-analysis]]

## [2026-08-23] update | Installer managed-block idempotence

- 修正空白 target 初次安裝後 `AGENTS.md` managed block 的 canonical bytes，避免第二次 plan 永遠回報變更；補上 Codex/Copilot surface zero-change smoke 與 regression coverage
- 受影響頁面：[[index]]、[[installer-and-upgrade]]、[[system-architecture]]、[[overview]]、[[system-analysis]]

## [2026-08-23] update | Hook payload type safety

- PreToolUse 與 PostToolUse 對合法 JSON 但非 object 的 payload 分別 fail closed 與安全 no-op，補上兩個 canonical hook regression checks，並同步完整 hook lifecycle evidence sources
- 受影響頁面：[[index]]、[[platform-hooks-and-guards]]

## [2026-08-23] update | Hook audit path safety

- 共用 audit path boundary 會拒絕 repo 外、symlink 與 Windows reparse-point 目錄，SessionStart/PostToolUse 才會建立或追加安全的 audit state
- 受影響頁面：[[index]]、[[platform-hooks-and-guards]]

## [2026-08-23] update | Managed index write safety

- `rebuild-index.py` 在讀取或更新 managed index 前拒絕 Wiki tree 的 symlink/reparse point，並補上 structured error regression coverage
- 受影響頁面：[[index]]、[[wiki-quality-and-provenance]]

## [2026-08-23] update | Release output write safety

- release builder 保留 lexical output boundary，拒絕 output root、parent components 與既有 artifact symlink/reparse points，並補上 victim-preservation regression coverage
- 受影響頁面：[[index]]、[[platform-adapters-and-release]]、[[release-and-update]]

## [2026-08-23] update | Evidence digest synchronization

- 重新計算 shared hook boundary 變更後的 architecture evidence `source_digest`
- 受影響頁面：[[system-architecture]]

## [2026-08-23] update | Wiki read boundary and hook resilience

- Wiki stale/frontmatter/lint/stats tools 讀取前拒絕 symlink/reparse tree；SessionStart 對 unsafe 或非 UTF-8 Wiki/log 檔案安全跳過，避免讀取外部內容或拋出 traceback
- 新增 regular-tree 與 bounded session regression coverage，並同步更新 evidence digest
- 受影響頁面：[[index]]、[[wiki-quality-and-provenance]]、[[platform-hooks-and-guards]]、[[system-architecture]]、[[system-analysis]]

## [2026-08-23] update | Direct log boundary validation

- `validate-log.py` 直接執行時也會驗證 log parent tree 與 repo containment，遇到 symlink/reparse 或 repo 外 path fail closed
- 新增 direct validator regression coverage，維持各 Wiki quality CLI 的一致安全邊界
- 受影響頁面：[[index]]、[[wiki-quality-and-provenance]]

## [2026-08-23] update | Framework license path parity

- framework guard allowlist 補上 `LICENSE.txt`，與 release readiness 支援的 LICENSE、LICENSE.md、LICENSE.txt 一致
- 新增 framework-mode path regression coverage，避免合法授權檔案被 guard 誤阻擋
- 受影響頁面：[[index]]、[[platform-hooks-and-guards]]、[[platform-adapters-and-release]]、[[release-and-update]]

## [2026-08-23] update | NotebookLM scale regression evidence

- 新增 500 個 synthetic module 的 NotebookLM full preflight/apply regression，驗證大規模 Wiki 與 source-limit compaction
- 將 system analysis 的 scale evidence 改為可重跑測試來源，保留 500+ pages query benchmark gap
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[system-analysis]]、[[platform-adapters-and-release]]

## [2026-08-23] update | Hook and quality CLI contract coverage

- 補齊雙平台 hook payload、guard mode、malformed input 與 coexist context regression，並加入 stale/frontmatter CLI exit-path coverage
- 更新 Wiki evidence，明確區分 library checks 與實際使用者 CLI contract
- 受影響頁面：[[index]]、[[platform-hooks-and-guards]]、[[wiki-quality-and-provenance]]

## [2026-08-23] update | Release CLI UTF-8 output

- release validate/build CLI 強制 UTF-8 stdout/stderr，並以含非 ASCII workspace path 的 temporary fixture 驗證 JSON output
- 修正 Windows release automation 可能因 console encoding 造成的 decode failure；owner LICENSE gate 行為維持不變
- 受影響頁面：[[index]]、[[platform-adapters-and-release]]、[[release-and-update]]

## [2026-08-23] update | NotebookLM atomic replacement recovery

- 新增 output replacement fault-injection regression，驗證 NotebookLM commit 失敗後舊 pack、manifest/source 與暫存清理均維持正確
- 文件明確區分已驗證的 replacement rollback 與尚未執行的真正 process-kill recovery
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-analysis]]

## [2026-08-24] update | Crash recovery transaction journals

- installer 與 NotebookLM exporter 新增 active/committed transaction journal；子程序終止後，下一次 recovery 會恢復舊內容並清理 stage/backup
- 新增 installer/exporter process-kill regression，將 atomic recovery 從 exception rollback 擴展到程序終止窗口
- 受影響頁面：[[index]]、[[installer-and-upgrade]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-architecture]]、[[system-analysis]]

## [2026-08-24] update | CI and release workflow contract coverage

- 新增 contract regression，固定 Linux Python 3.11/3.14、Windows Python 3.11 matrix，以及 release validate/build/publish gate 宣告
- 明確標示 workflow contract test 不取代實際 GitHub runner 執行
- 受影響頁面：[[index]]、[[platform-adapters-and-release]]、[[release-and-update]]

## [2026-08-24] update | Concurrent transaction protection

- installer 與 NotebookLM exporter 以跨平台 sibling transaction lock 防止同一 target/output 的並行 writer 互相覆蓋 journal
- 新增跨程序 lock regression，並將 exporter lock artifact 與 journal 一起排除在 evidence inventory 外
- 受影響頁面：[[index]]、[[installer-and-upgrade]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-architecture]]、[[system-analysis]]

## [2026-08-24] update | Recovery metadata release exclusion

- release builder 與 framework `.gitignore` 排除 NotebookLM transaction journal/lock sibling artifacts，避免 crash state 進入 Git 或 release archive
- 受影響頁面：[[index]]、[[platform-adapters-and-release]]、[[release-and-update]]、[[notebooklm-exporter]]

## [2026-08-24] update | NotebookLM config boundary

- 明確指定的 `--config` 在讀取前限制於 Repo root 內，並拒絕 symlink/reparse path
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]

## [2026-08-24] update | Recovery artifact boundaries

- installer/exporter 的 stage、backup 與 journal temporary artifacts 不進 evidence inventory 或 release archive，並同步 Git ignore
- 受影響頁面：[[index]]、[[installer-and-upgrade]]、[[notebooklm-exporter]]、[[platform-adapters-and-release]]、[[notebooklm-export]]、[[release-and-update]]

## [2026-08-24] update | Copilot hook adapter execution coverage

- sample contract 現在會在安裝後實際執行 Copilot JSON hooks，驗證 sessionStart、Wiki allow、raw-source deny 與 postToolUse output；同時確認 sample raw source hashes 未變更
- 受影響頁面：[[index]]、[[platform-hooks-and-guards]]、[[platform-adapters-and-release]]

## [2026-08-24] update | NotebookLM Wiki pre-read boundary

- exporter 在讀取任何 Wiki page 前先驗證 regular tree，拒絕 symlink/reparse point，並以 invalid external junction regression 固定 fail-closed 邊界
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-architecture]]、[[system-analysis]]

## [2026-08-24] update | CLI root boundary parity

- lint 與 NotebookLM CLI 在 canonicalization 前拒絕 caller-provided symlink/reparse root，避免命令列入口繞過 regular-tree safety guard
- 受影響頁面：[[index]]、[[wiki-quality-and-provenance]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-analysis]]

## [2026-08-24] update | Log CLI boundary parity

- validate-log CLI 保留 lexical log path 到 regular-tree 驗證完成，避免 symlink/reparse parent 繞過 append-only guard，並新增直接 CLI regression
- 受影響頁面：[[index]]、[[wiki-quality-and-provenance]]、[[platform-hooks-and-guards]]、[[system-analysis]]

## [2026-08-24] update | Exporter library root boundary

- NotebookLM page collection API 也拒絕 symlink/reparse project root，讓直接 library 呼叫與 CLI repository boundary 一致
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-analysis]]

## [2026-08-24] update | Malformed state fail-closed handling

- exporter、installer、Wiki validators 與 release CLI 對非 UTF-8 state 或 filesystem failure 回傳受控錯誤，並新增 exporter malformed-state regression
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[installer-and-upgrade]]、[[wiki-quality-and-provenance]]、[[platform-adapters-and-release]]、[[system-analysis]]

## [2026-08-24] update | Generated cache and Windows path parity

- `.mypy_cache/` 與 `.ruff_cache/` 現在由 Git、release builder 與 NotebookLM inventory 一致排除；exporter 同時接受 Windows Unicode 長短路徑別名並維持 symlink/reparse boundary guard
- 新增 cache exclusion、canonical path 與 malformed config regression；清理現有可重建 cache/log artifacts，但保留 `.notebooklm/` source pack
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[platform-adapters-and-release]]、[[release-and-update]]

## [2026-08-25] update | NotebookLM mixed-language word estimation

- exporter 將 source 字數估算由 CJK/token 的 `max()` 改為 `han_characters_plus_non_han_tokens` 加總，並以 regression test 固定混合繁中與程式碼不再低估
- preflight 與 manifest 的 `limits` 現在記錄 `word_count_model`；同步 NotebookLM workflow、設定模板與相關 Wiki provenance
- 受影響頁面：[[index]]、[[overview]]、[[system-architecture]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-analysis]]

## [2026-08-25] update | NotebookLM local Basic DLP gate

- exporter 新增離線 Basic DLP 檢核、精確 allowlist 與 safe findings；未 allowlist 命中會阻擋 apply 並保留既有 pack
- manifest 升級至 schema v3，preflight contract 升級至 v2；同步 exporter workflow、設定、測試與使用文件
- 受影響頁面：[[index]]、[[overview]]、[[system-architecture]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[project-function-catalog]]、[[system-analysis]]、[[framework-introduction]]

## [2026-08-25] update | NotebookLM Wiki-first direct lookup

- exporter 新增 `query-index` source，將 Wiki-first Query 的問題路由、最多五個主要來源群組、直接回答、文件優先 evidence 查核與 gap 標示帶入 NotebookLM；`project-map` 同步改為 direct lookup 導覽
- manifest/preflight 暴露 `wiki-first-direct-lookup-v1` retrieval contract，README 提供 Custom instructions 與同一本 Notebook 清空舊 static sources 後重建的操作說明
- 受影響頁面：[[index]]、[[overview]]、[[system-architecture]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[project-function-catalog]]、[[system-analysis]]

## [2026-08-26] update | NotebookLM filesystem-root inventory

- exporter 改以明確 `--root` 的檔案系統內容作為 NotebookLM inventory，不要求 `.git` 或 clean working tree，也不因 nested repository 阻擋；nested `.git` metadata 仍依 generated 排除規則處理
- NotebookLM preflight 的 Wiki lint 停用 Git dirty-path、commit-date 與 log-baseline lookup，維持結構檢查、內容 hash、DLP 與 preflight identity；新增無 Git/nested repository regression
- 受影響頁面：[[index]]、[[overview]]、[[system-architecture]]、[[wiki-quality-and-provenance]]、[[framework-introduction]]、[[release-and-update]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-analysis]]

## [2026-08-26] update | NotebookLM exclusion-aware fallback traversal

- exporter 與 Wiki stale digest fallback 改用 top-down 剪枝 walker，保留 ignored、untracked 與 nested repository runtime source，避免大型排除樹造成無界 fallback 掃描
- manifest/preflight inventory 新增 directory-level `excluded_roots` bounded metadata summary；不讀取或 hash 排除內容，並對 truncation/metadata error 發出 warning；directory evidence 與 inventory 共用 exclusion-aware walker
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]

## [2026-08-26] update | NotebookLM BA-first business knowledge contract

- NotebookLM exporter 升級為 schema v4 `business-first-ba-v1`：固定 BA audience，以流程、規則、詞彙、evidence state 與 knowledge gaps 為主，指定 business evidence 必須保留，技術內容改為獨立可選 traceability
- 新增 business-process/business-rule schema、catalogs、兩階段 discovery/readiness 確認、舊 retrieval contract full rebuild 與固定 BA UAT；框架 Wiki 完成自身 BA knowledge set 並刷新來源摘要
- 受影響頁面：[[index]]、[[overview]]、[[notebooklm-ba-knowledge-export]]、[[ba-knowledge-precedes-traceability]]、[[readiness-preflight-required]]、[[business-process-catalog]]、[[business-rule-catalog]]、[[business-glossary]]、[[business-knowledge-gaps]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-architecture]]、[[project-function-catalog]]、[[system-analysis]]、[[wiki-quality-and-provenance]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[platform-hooks-and-guards]]、[[framework-introduction]]、[[release-and-update]]

## [2026-08-26] update | GitHub Repo 文件導覽整理

- 新增 `docs/README.md` 作為架構、安裝、工作流、驗證、發布、歷史、樣例與測試的集中導覽；根目錄 README 同步整理專案結構圖與文件索引。
- 保留既有 `.agents/`、`.github/`、`.codex/`、`samples/`、`tests/`、`tools/` 與 `wiki/` 路徑契約；尚未選定的 LICENSE 與公開 release gate 維持不變。
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]、[[release-and-update]]、[[system-analysis]]

## [2026-08-26] update | NotebookLM schema v5 BA-only 功能需求匯出

- Exporter 改為 `business-functional-requirements-v2`／`business-only-ba-v2`：全量分析安全 codebase、預設納入 behavioral tests、要求每個 included file 有 non-gap disposition，並只 materialize BA Wiki。
- 新增 business-requirement、functional requirement catalog、stable FR/capability/AC IDs 與 managed/user-notes/local-only markers；DLP 改為 mask-and-residual-block，Enterprise byte limits 更新為 500/450 MB。
- 受影響頁面：[[index]]、[[overview]]、[[notebooklm-ba-functional-export]]、[[functional-requirement-catalog]]、[[codebase-functional-coverage]]、[[notebooklm-ba-knowledge-export]]、[[ba-knowledge-precedes-traceability]]、[[readiness-preflight-required]]、[[business-process-catalog]]、[[business-rule-catalog]]、[[business-glossary]]、[[business-knowledge-gaps]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-architecture]]、[[system-analysis]]、[[wiki-quality-and-provenance]]、[[framework-introduction]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[release-and-update]]

## [2026-09-03] update | Copilot/Codex 六流程、本機驗證與手動發版

- Copilot agents 固定為使用者可選但禁止模型自動委派，六個 prompts 收斂為 authoritative workflow adapters；Copilot 狀態明確標示 `static-compatible / runtime-unverified`。
- Codex hooks 從 session cwd 解析 Git root 並提供非 Git root fallback；跨平台 source symlink、8.3/full path、installer 錯誤契約與六流程 3/3 驗收門檻同步固化。
- 移除 GitHub Actions，改以 Python 3.11/3.14 本機 gates 與明列四個資產的手動 GitHub Release；LICENSE readiness gate 保持不變。
- 受影響頁面：[[index]]、[[overview]]、[[system-architecture]]、[[framework-introduction]]、[[notebooklm-export]]、[[release-and-update]]、[[installer-and-upgrade]]、[[notebooklm-exporter]]、[[platform-adapters-and-release]]、[[platform-hooks-and-guards]]、[[wiki-quality-and-provenance]]、[[project-function-catalog]]、[[system-analysis]]

## [2026-09-04] update | 移除即時 SQL／資料庫查詢能力

- Wiki Query 不再連線即時資料庫或呼叫 SQL Server／MSSQL 工具、MCP、app 與 CLI fallback；需要目前資料庫狀態的問題改列為未驗證 gap。
- 新安裝不再包含舊規則檔，升級透過 `obsolete_paths` 回報並保留既有檔案；靜態 `.sql`、migration 與 schema source evidence 維持支援。
- 受影響頁面：[[index]]、[[framework-introduction]]、[[project-function-catalog]]、[[system-analysis]]

## [2026-09-04] update | BA／SA／SD 標準對齊文件工作流

- 新增獨立 BA 與 SD workflows/templates/adapters，將既有 SA 收斂為 solution-neutral 分析；三層以 versioned standards profiles、stable IDs、coverage、Gap 與 evidence-gated Mermaid 建立追溯。
- Capability／installer contract 升級至 v4（13 operations／12 intent groups），frontmatter 新欄位維持 legacy 相容；standalone BA 是可選 NotebookLM business source，SA／SD 不上傳且 schema v5 required documents 不變。
- 框架 Wiki 實際建立 BA、重整並保存 legacy SA 原正文、建立 SD，同步功能需求、共用流程、規則、catalog、glossary、coverage ledger、架構／操作指南與來源摘要。
- 受影響頁面：[[index]]、[[overview]]、[[business-analysis-document]]、[[system-analysis-document]]、[[system-design-document]]、[[generate-analysis-document]]、[[standards-alignment-not-conformance]]、[[missing-evidence-remains-gap]]、[[business-analysis]]、[[system-analysis]]、[[system-design]]、[[functional-requirement-catalog]]、[[business-process-catalog]]、[[business-rule-catalog]]、[[business-glossary]]、[[business-knowledge-gaps]]、[[codebase-functional-coverage]]、[[project-function-catalog]]、[[system-architecture]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[wiki-quality-and-provenance]]、[[framework-introduction]]、[[notebooklm-ba-functional-export]]、[[notebooklm-ba-knowledge-export]]、[[ba-knowledge-precedes-traceability]]、[[readiness-preflight-required]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[release-and-update]]

## [2026-09-04] update | 移除 Guide 與 Delegation active capabilities

- Capability／installer contract 升級至 v5（11 operations／11 intent groups）；移除 Guide creator resources、兩平台 Wiki custom-agent profiles 與 Codex fan-out 設定，保留 prompts 改用 built-in `agent`。
- Fresh install 不再帶入 14 個舊路徑；upgrade 只列為 `obsolete_paths` 並保留原 bytes。既有 `type: guide`、Guides index、歷史 `guide` log 與 NotebookLM `project-guides` mapping 保持可讀。
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]、[[system-architecture]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[platform-hooks-and-guards]]、[[business-analysis]]、[[system-analysis]]、[[system-design]]、[[codebase-functional-coverage]]

## [2026-09-07] update | 新工作區帶入已核准 NotebookLM BA／SA 需求草案

- 在使用者核准的獨立 worktree 中原樣保存 `docs/requirements/2026-09-07-notebooklm-ba-sa-export.md`；主工作區草案與 log 原樣保留。
- Work ID：`work-20260907-notebooklm-ba-sa-export-18b38958`；正式需求 Candidate 僅封存於 host temp，尚未套用或進入實作。
- 受影響頁面：[[log]]；未新增或重大更新 Wiki 知識頁面，索引不需更新。

## [2026-09-07] update | 正式保存 NotebookLM BA／SA 匯出需求

- 依使用者核准套用 `docs/work/work-20260907-notebooklm-ba-sa-export-18b38958/requirements.md` 與配套 knowledge promotion，post-apply lint 通過，交付進入 planning/active。
- 受影響頁面：[[log]]；產品行為與 Wiki 知識頁未變更，索引不需更新。

## [2026-09-07] update | NotebookLM schema v6 現況 BA／SA 單一 Notebook 匯出

- Exporter 每次重新盤點當下完整安全 Codebase；使用者確認一次 discovery 預覽後，系統以相符 `discovery_id`／`preflight_id` 自動完成 readiness 與原子本機交付。
- 每個 active capability 新增互連、可定位的 current-state BA／SA，schema v6 產生本機 `documents/`、upload-only `sources/`、完整 mapping、migration plan 與 Google 官方產品限制／安全控制治理清單。
- 受影響頁面：[[index]]、[[overview]]、[[notebooklm-ba-functional-export]]、[[notebooklm-ba-knowledge-export]]、[[ba-knowledge-precedes-traceability]]、[[readiness-preflight-required]]、[[functional-requirement-catalog]]、[[business-process-catalog]]、[[business-rule-catalog]]、[[business-glossary]]、[[business-knowledge-gaps]]、[[codebase-functional-coverage]]、[[cap-notebooklm-ba-functional-export-ba]]、[[cap-notebooklm-ba-functional-export-sa]]、[[cap-analysis-document-generation-ba]]、[[cap-analysis-document-generation-sa]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[system-architecture]]、[[framework-introduction]]、[[business-analysis]]、[[system-analysis]]、[[system-design]]

## [2026-09-07] update | NotebookLM 最終審查修正

- Upload sources 新增 `shared-business-context`，實際收錄共用詞彙、流程目錄及 active evidence-backed 跨功能流程；query index 同步提供查詢路由。
- Delivery Outcome 在完整 inventory 中明列為 `delivery_execution_evidence`，但不參與業務 discovery identity，以避免含產品 hashes 的 Outcome 形成自我參照；requirements 與 plans 仍照常納入。
- Codex Windows hooks 在 Git root 探測前固定 UTF-8 console encoding；全量測試 runner 明列環境 skips。
- 受影響頁面：[[notebooklm-exporter]]、[[notebooklm-export]]、[[ba-knowledge-precedes-traceability]]、[[system-architecture]]、[[system-analysis]]、[[log]]

## [2026-09-07] update | 同步目前 installer contract v6 文件

- 將 README、release 說明、[[release-and-update]] 與 [[installer-and-upgrade]] 的現行 installer/capability contract 宣告同步為 v6，並加入回歸檢查避免公開版本再次落後於 manifest。
- 受影響頁面：[[release-and-update]]、[[installer-and-upgrade]]、[[log]]；未新增、刪除或更名 Wiki 頁面，索引不需更新。

## [2026-09-07] update | 保存 NotebookLM BA／SA 匯出需求草案

- 依使用者對完整版本及精確路徑的確認，新增 `docs/requirements/2026-09-07-notebooklm-ba-sa-export.md`，維持 Draft—Not ready，記錄全量盤點、一次確認、每功能 BA／SA 配對、程式碼優先、單一 Notebook 與 Google 官方治理基準。
- 本次只保存需求，未變更現行匯出器行為；既有交付紀錄 `INVALID_RECORD` 仍待處理，未宣告 Ready 或實作完成。
- 受影響頁面：[[log]]；未新增或重大更新 Wiki 知識頁面，`wiki/index.md` 不需更新。

## [2026-09-07] update | 修正 knowledge promotion 後的 NotebookLM discovery

- `docs/knowledge/` 現在以 `canonical_knowledge_layer` 剪枝並退出 raw discovery identity，避免 promotion 將已確認的 coverage ID 變成 stale。
- Knowledge index renderer 改用相對於 `docs/knowledge/index.md` 的連結，確保 Markdown 導覽可解析；新增 promotion 後 discovery 與 index link 回歸測試。
- 受影響頁面：[[notebooklm-exporter]]、[[cap-notebooklm-ba-functional-export-sa]]、[[log]]；未新增、刪除或更名 Wiki 頁面，索引不需更新。

## [2026-09-08] update | 同步索引連結後的 portability oracle

- 更新 project-knowledge portability 的固定 functional oracle，讓 deterministic benchmark 反映 `docs/knowledge/index.md` 的相對連結契約。
- 同步 `codebase-functional-coverage` 的 analyzed discovery ID；raw sources、Wiki 與 canonical knowledge layer 的邊界保持不變。
- 受影響頁面：[[codebase-functional-coverage]]、[[notebooklm-exporter]]、[[log]]；未新增、刪除或更名 Wiki 頁面，索引不需更新。

## [2026-09-08] update | Codebase LLM Wiki-only 目錄重整

- 移除 AI SDLC skills、專用 records 與 benchmark 產物，只保留 Codebase LLM Wiki 的共用 Skill、installer surface v6 與既有 Wiki。
- 重新整理產品文件與測試責任目錄，更新 Markdown links、測試 import、NotebookLM acceptance runner 與 exporter discovery 邊界；`wiki/` 維持唯一持久知識層。
- 受影響頁面：[[index]]、[[overview]]、[[framework-introduction]]、[[notebooklm-export]]、[[notebooklm-exporter]]、[[notebooklm-ba-knowledge-export]]、[[notebooklm-ba-functional-export]]、[[system-architecture]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[platform-hooks-and-guards]]、[[wiki-quality-and-provenance]]、[[codebase-functional-coverage]]、[[log]]；未新增、刪除或更名 Wiki 頁面，索引不需更新。

## [2026-09-09] update | 整合 tgrep 來源探索流程

- 共用 Skill 新增 pinned Windows x64 tgrep 1.0.5、SHA-256 manifest 與唯讀 allowlisted wrapper；Interactive/Batch Ingest 與 Code Archaeology 可用它定位候選 source，結果仍須直接重讀目前 source。
- wrapper 優先使用既有 tgrep index/server，沒有索引時由 tgrep full scan；不自動執行 `index`／`serve`，不建立 `.tgrep/`，Query 維持 Wiki-first 且無 CLI fallback。
- Installer、Codex/Copilot adapters、release `bundled_tools` metadata、binary hash 驗證、README／操作文件與相關 Wiki 已同步；`wiki/index.md` 已更新，未改變十一個 machine operations。
- 受影響頁面：[[index]]、[[overview]]、[[system-architecture]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[framework-introduction]]、[[release-and-update]]、[[codebase-functional-coverage]]

## [2026-09-09] update | 同步 README 與公開文件契約

- 公開文件補齊 `tests/tgrep/` 測試面，統一 12 個操作情境、NotebookLM schema-v6 輸出路徑與只上傳 `sources/*.md` 的邊界。
- 回歸契約固定 tgrep 的文件可見範圍與 Query 不使用 tgrep 的規則；本次未改變 API、CLI、installer 行為或產品版號。
- 受影響頁面：[[overview]]、[[framework-introduction]]、[[notebooklm-export]]、[[release-and-update]]、[[platform-adapters-and-release]]、[[codebase-functional-coverage]]、[[cap-analysis-document-generation-sa]]、[[system-analysis]]

## [2026-09-09] update | 改善 NotebookLM 匯出流程知識深度

- 更新 NotebookLM exporter、分析工作流、BA／SA 與業務頁模板，要求從入口沿呼叫鏈保留逐步條件、資料／狀態變更、結果、失敗去向與來源定位；`analysis-gap`、`evidence-gap`、`business-confirmation` 分開記錄，未完成追查阻擋匯出。
- shared business context 現在把 active 流程的適用 requirement／rule 正文帶入實際 upload source；新增遮罩／分割後的 flow-integrity 檢查與虛構關帳反例測試，拒絕只有標題、四步摘要、缺分支或只有規則連結的內容。
- 同步框架 README、Codex／Copilot adapters、工作流／驗收文件、ChangeLog 與相關 Wiki；結構檢查只宣稱內容與追溯完整，NotebookLM tenant 問答仍標示未驗證。
- 受影響頁面：[[index]]、[[notebooklm-exporter]]、[[notebooklm-export]]、[[notebooklm-ba-functional-export]]、[[notebooklm-ba-knowledge-export]]、[[generate-analysis-document]]、[[cap-notebooklm-ba-functional-export-ba]]、[[cap-notebooklm-ba-functional-export-sa]]、[[cap-analysis-document-generation-ba]]、[[cap-analysis-document-generation-sa]]、[[codebase-functional-coverage]]、[[log]]

## [2026-09-16] update | 新增 Codebase 靜態健檢功能

- 新增 `code_audit`、共用靜態入口追查工作流與報告模板（含 `source_digest`）、Copilot prompt 及 Codex recipe；明確缺陷與待確認業務疑點分列，保留入口覆蓋與分析缺口，目標程式和測試維持唯讀。
- 新增含多入口共用根因、明確規則、業務疑點、上游驗證及動態入口的 acceptance fixture；installer、parity、routing、公開文件與框架 Wiki 已同步，contract 維持 v6。
- 重新盤點 153 個安全來源，確認新增檔案均落在既有 disposition 範圍且沒有未覆蓋項目；更新 analyzed discovery ID、受影響頁面的 `source_digest`，並保留 BA／SA 文件內容與 reviewer notes。
- `wiki/index.md` 已加入健檢模組頁；本次未新增、刪除或更名其他頁面。
- 受影響頁面：[[index]]、[[overview]]、[[system-architecture]]、[[code-audit]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[framework-introduction]]、[[notebooklm-export]]、[[release-and-update]]、[[generate-analysis-document]]、[[business-analysis]]、[[cap-analysis-document-generation-sa]]、[[cap-notebooklm-ba-functional-export-sa]]、[[system-analysis]]、[[system-design]]、[[project-function-catalog]]、[[codebase-functional-coverage]]、[[log]]

## [2026-09-17] update | 強化 Codebase 健檢的一致性與 Git 歷史證據

- Codebase audit 現在以目前 source 為主，定向讀取 Git `log`／`show`／`blame` 的完整 commit 內文與 diff，明確交叉檢查 transaction／side effects、設定引用、邏輯／狀態契約與變更完整性；新增 `RISK-*` 技術疑點分類。
- 新增 `validate-code-audit.py`，檢查報告 frontmatter、目前 sources、finding IDs、入口關聯、coverage 與摘要計數、Git HEAD／歷史狀態及完整 SHA／diff 位置；新增隔離 Git history fixture 與刪除設定、transaction、介面回歸、改名、後續修正、dirty worktree 及完整性限制驗收案例。
- 受影響頁面：[[index]]、[[overview]]、[[system-architecture]]、[[code-audit]]、[[installer-and-upgrade]]、[[platform-adapters-and-release]]、[[framework-introduction]]、[[release-and-update]]、[[project-function-catalog]]、[[log]]

## [2026-09-17] update | Codebase 健檢改為從目前入口主動探索

- Audit 現在先從目前 Codebase 的目錄、manifest、設定與註冊處盤點入口，再沿呼叫路徑進行靜態檢查；Wiki 只在業務規則或政策語意缺口時提供補充 context，不再限制掃描範圍。
- 共享 Skill、Codebase audit workflow、Copilot/Codex adapters、報告模板、parity 與 fixture 契約同步加入無 Wiki、Wiki 遺漏／過時及既有報告缺少新入口時仍持續探索的驗收。
- Framework Wiki coverage ledger 已依目前安全來源重新整理 analyzed discovery ID，並保留既有 BA／SA 內容與 reviewer notes。
- 受影響頁面：[[index]]、[[overview]]、[[system-architecture]]、[[code-audit]]、[[platform-adapters-and-release]]、[[framework-introduction]]、[[notebooklm-export]]、[[release-and-update]]、[[installer-and-upgrade]]、[[system-analysis]]、[[project-function-catalog]]、[[codebase-functional-coverage]]、[[log]]

## [2026-09-18] update | Codebase 健檢加入逐功能 Review 與重跑追蹤

- Audit report v2 以 `FUNC-*` 功能／使用情境呈現結果，再用入口表核對每個 API、UI、CLI、job、event 與公開介面的 coverage；未能可靠歸類的入口使用 `FUNC-UNCLASSIFIED-{slug}`。
- 每個功能要求記錄正常／邊界、驗證／授權、狀態、transaction／副作用、重試／冪等、設定／相容性、效能與錯誤可觀測性情境；finding 同時引用受影響功能與入口。
- 同範圍重跑沿用 finding ID 並記錄 `new`、`still-present`、`rechecked-no-longer-observed`、`not-rechecked`；validator 檢查功能／入口關聯與摘要計數，沒有版本標記的 legacy 報告維持相容。
- 受影響頁面：[[index]]、[[overview]]、[[code-audit]]、[[log]]

## [2026-09-18] update | 修正 Codebase audit validator 功能／入口配對

- v2 validator 合併重複入口列的功能 ID，並拒絕 `功能 Review` 與 `入口覆蓋` 之間存在錯配的功能／入口組合；新增共享入口通過與錯配失敗的 contract tests。
- 受影響頁面：[[index]]、[[overview]]、[[code-audit]]、[[log]]

## [2026-09-18] update | 統一 Code Audit 與 NotebookLM 全專案 source-first 掃描

- 新增共用 `scan-project.py` inventory：依指定 root 盤點檔案雜湊、分類、入口候選、排除原因、讀取缺口與 snapshot，保留巢狀 repository、ignored／untracked 及自有 CI/CD、IaC、scripts、tools、bin。
- NotebookLM exporter 改用同一份掃描結果，discovery schema 升為 2；v2 coverage ledger 以逐檔 disposition 為完成條件。
- Code Audit 報告模板與 validator 升為 v3，綁定 scan snapshot 與逐檔處置表，legacy v2 報告仍可驗證。
- 受影響頁面：[[index]]、[[overview]]、[[code-audit]]、[[notebooklm-exporter]]、[[codebase-functional-coverage]]、[[log]]

## [2026-09-19] update | 完成全專案掃描邊界與快照同步

- 共用 scanner 拒絕 symlink／reparse project root，並只以型別 stat 辨識連結目錄，不追蹤連結目標；更新框架 Wiki 的逐檔雜湊與 analyzed discovery ID。
- 重新核對 Code Audit／NotebookLM 的來源 digest 與 v2 coverage ledger；目前 preflight 的 analysis gap、uncovered path 與 ledger issue 均為零。
- 受影響頁面：[[code-audit]]、[[notebooklm-exporter]]、[[cap-notebooklm-ba-functional-export-ba]]、[[cap-notebooklm-ba-functional-export-sa]]、[[codebase-functional-coverage]]、[[log]]

## [2026-09-19] update | 阻擋 scanner 設定來源越界

- `project_scanner.py` 對 root、business source 與連結邊界採 lexical fail-closed 檢查，`..` 設定來源會記錄 `path_escape` 並略過；新增越界回歸測試。
- 同步逐檔 coverage hash、analyzed discovery ID 與受影響頁面 `source_digest`；preflight 仍維持完整 coverage 與可匯出狀態。
- 受影響頁面：[[codebase-functional-coverage]]、[[log]]

## [2026-09-19] update | 強化 scanner symlink 邊界與 Audit v3 類別契約

- 修正 linked regular file 的 boundary 記錄，standalone scanner 在讀取前拒絕 symlink/reparse `notebooklm.toml`，target profile 也排除 `.github/instructions` framework adapter。
- Audit v3 validator、template 與 workflow 文件共用來源／排除 category allowlist，並新增 linked file、設定檔邊界、target adapter 與 exclusion category 回歸測試。
- 受影響頁面：[[index]]、[[code-audit]]、[[notebooklm-exporter]]、[[codebase-functional-coverage]]、[[log]]

## [2026-09-19] update | 綁定 scanner 設定與 Audit v3 完整快照

- standalone scanner 與 NotebookLM exporter 共用嚴格 scanner 設定解析；TOML 讀取、型別或路徑錯誤一律 fail-closed，target profile 的直接 evidence expansion 也沿用 `.github/instructions` framework boundary。
- v3 Audit 報告新增 `scan_profile`；validator 依 profile 重跑 shared scanner，拒絕 snapshot 不一致、缺列／多列、目錄 prefix、stale path、錯誤 category 與不相容 disposition。
- 受影響頁面：[[index]]、[[overview]]、[[code-audit]]、[[notebooklm-exporter]]、[[codebase-functional-coverage]]、[[log]]

## [2026-09-21] update | Code Audit v4 review contract

- Added MergeReviewer-style plain-language findings, derived cases, P0-P3 severity, and merge-parent checks; v4 validator retains legacy/v2/v3 compatibility.
- Affected pages: [[code-audit]], [[overview]], [[platform-adapters-and-release]], [[index]], [[log]]

## [2026-09-22] update | Tag-triggered GitHub Release automation

- 新增 MIT License 與 tag-triggered `.github/workflows/release.yml`，以 `VERSION` 嚴格驗證 tag，建置 ZIP、TAR.GZ、manifest 與 checksums。
- installer 排除 framework-only release workflow；parity、release、contract、BDD scenario tests 與 framework coverage ledger 同步覆蓋自動發版契約。
- 受影響頁面：[[index]]、[[platform-adapters-and-release]]、[[release-and-update]]、[[project-function-catalog]]、[[codebase-functional-coverage]]、[[log]]

## [2026-09-22] update | Cross-platform release validation readiness

- 以 Git canonical LF bytes 重新校正 framework coverage ledger 的 14 個跨平台 SHA-256 與 analyzed discovery ID，修正 Ubuntu GitHub Actions 將 Windows CRLF ledger 判定為 stale 的 release gate failure；保留既有 release workflow 與四項資產契約。
- 同步更新 `wiki/modules/code-audit.md` 的 `source_digest`，清除 release validation 既有的 stale-source gate warning。
- Affected pages: [[codebase-functional-coverage]], [[platform-adapters-and-release]], [[release-and-update]], [[code-audit]], [[log]]

## [2026-09-22] update | Surface-specific Codex and Copilot release packages

- Release builder、workflow、manifest schema v2、installer package boundary 與測試現在共同交付 `codebase-llm-wiki-codex.zip` 和 `codebase-llm-wiki-copilot.zip`；每包只含對應 adapter、共用 Skill、installer、Wiki starter 與 pinned tgrep bundle。
- 更新 README、Release／validation 文件、Changelog、surface Wiki、coverage ledger hash 與 analyzed discovery ID；舊的完整 Repo ZIP、TAR.GZ 與舊檔名不再由 builder 產生。
- 受影響頁面：[[index]]、[[platform-adapters-and-release]]、[[release-and-update]]、[[installer-and-upgrade]]、[[codebase-functional-coverage]]、[[log]]

## [2026-09-22] update | Release package boundary hardening

- Release allowlist now excludes an output tree nested under an allowed Skill path, and package validation rejects empty required roots while accepting the supported LICENSE filename variants; refreshed source digests and the coverage discovery ID after the final implementation.
- Affected pages: [[platform-adapters-and-release]], [[installer-and-upgrade]], [[codebase-functional-coverage]], [[log]]

## [2026-09-22] update | Prepare v0.2.1 release

- Promoted the surface-specific package work to product version  .2.1; refreshed current release instructions, manifest examples, validation notes, and current-version Wiki statements while preserving the historical v0.2.0 record.
- Affected pages: [[platform-adapters-and-release]], [[release-and-update]], [[system-architecture]], [[system-analysis]], [[project-function-catalog]], [[codebase-functional-coverage]], [[log]]

## [2026-09-22] update | Release gate digest refresh

- Refresh the Wiki source digests and coverage ledger hashes after the final v0.2.1 release documentation changes, and bind the analyzed discovery ID to the current deterministic framework scan so Python 3.11／3.14 release validation remains green.
- Affected pages: [[framework-introduction]], [[release-and-update]], [[platform-adapters-and-release]], [[overview]], [[system-analysis]], [[codebase-functional-coverage]], [[log]]

## [2026-10-02] update | Group development specification v0.3.0

- 新增 development_spec 獨立路由、五部分規格、SCN、逐題釐清與 draft／ready 驗證；同步 Codex／Copilot parity、版本、文件及來源紀錄。保留 BA／SA／SD 與 NotebookLM，Issue 由使用者建立。
- 同步來源摘要與 coverage ledger；受影響頁面：[[development-specification]]、[[platform-adapters-and-release]]、[[release-and-update]]、[[system-architecture]]、[[project-function-catalog]]、[[index]]、[[codebase-functional-coverage]]。

## [2026-10-03] update | Canonical LF release readiness for v0.3.0

- 以乾淨 Git checkout 的 canonical LF bytes 重新核對來源摘要與 coverage ledger，修正跨平台發版預檢的雜湊差異。
- 統一發版與驗證文件：完整 deterministic gates 為發版門檻，未重跑的 host runtime 保留 runtime-unverified；UAT 3/3 是宣告 runtime-verified 的條件。
- Affected pages: [[release-and-update]], [[platform-adapters-and-release]], [[codebase-functional-coverage]], [[overview]], [[index]], [[log]]

## [2026-10-03] update | Portable discovery identity release regression

- Discovery identity 與 scanner snapshot 一致排除 generated Git metadata，讓 clone 的 .git 目錄與 worktree 的 .git 檔案維持相同 ID；實際來源變更仍使 ID 更新。
- 新增跨 clone/worktree 的回歸測試，重新同步來源摘要與 coverage identity。
- Affected pages: [[notebooklm-exporter]], [[notebooklm-export]], [[codebase-functional-coverage]], [[index]], [[log]]

## [2026-10-04] update | Synchronize v0.3.0 release documentation

- ?? Wiki ? MIT ??? v0.3.0 ?????????? SHA?Python 3.11?3.14 CI ??????????Codex v6 host runtime ??? runtime-unverified?
- ???? development specification source-first ?????? 13 ????14 ??????????????????????
- ? canonical LF bytes ???????196 ? coverage ledger ??? analyzed discovery ID?
- Affected pages: [[index]], [[framework-introduction]], [[release-and-update]], [[platform-adapters-and-release]], [[system-architecture]], [[project-function-catalog]], [[overview]], [[notebooklm-export]], [[codebase-functional-coverage]], [[log]]

## [2026-10-06] update | Make development specifications standalone

- 開發規格改為以目前單一 Codebase 為範圍，使用通用專案欄位，並移除對 Group 與 GitLab Issue 的強制相依。
- 受影響頁面：[[development-specification]]、[[system-architecture]]、[[framework-introduction]]、[[index]]、[[log]]

## [2026-10-06] update | Refresh source and coverage evidence fingerprints

- Reconcile the 14 changed development-specification, release, and test source hashes against the current inventory while retaining their existing supporting-technical dispositions; refresh the overview digest and append-only log date.
- Affected pages: [[overview]], [[codebase-functional-coverage]], [[log]]

## [2026-10-06] update | Align v0.4.0 examples and installer evidence

- Align release examples, installer expectations, and the coverage ledger with the new native Wiki 0.4.0 package.
- Affected pages: [[release-and-update]], [[codebase-functional-coverage]], [[log]]

## [2026-10-06] update | Refresh Wiki sources after the standalone workflow split

- Recompute current source fingerprints for 8 Wiki pages that cite the changed framework, release, and test files; the reviewed page content and existing coverage dispositions remain intact.
- Affected pages: [[code-audit]], [[development-specification]], [[framework-introduction]], [[installer-and-upgrade]], [[notebooklm-export]], [[platform-adapters-and-release]], [[release-and-update]], [[system-analysis]], [[log]]

## [2026-10-11] update | Add source-first functional exploration

- Add read-only functional inventory, source snapshot validation and explicit coverage/gap reconciliation; synchronize version, platform adapters and reviewed source fingerprints.
- Affected pages: [[functional-exploration]], [[overview]], [[codebase-functional-coverage]], [[platform-adapters-and-release]], [[log]]

## [2026-10-12] update | Canonical and reproducible v0.5.0 release

- Normalize release sources to canonical Git LF and use fixed ZIP metadata without compressor dependencies; refresh source and coverage hashes without changing the reviewed functional contracts.
- Affected pages: [[business-analysis]], [[cap-analysis-document-generation-sa]], [[cap-notebooklm-ba-functional-export-sa]], [[code-audit]], [[codebase-functional-coverage]], [[development-specification]], [[framework-introduction]], [[functional-exploration]], [[generate-analysis-document]], [[index]], [[installer-and-upgrade]], [[log]], [[overview]], [[platform-adapters-and-release]], [[release-and-update]], [[system-analysis]], [[system-architecture]], [[system-design]]

## [2026-10-13] update | Complete query follow-ups, full Ingest and self-contained specifications

- Add concrete Query update/save/combined previews with one bounded confirmation; preserve notes and finish mapped workflow checks. Add scanner-backed full-Ingest dispositions and source-drift checks, recorded self-contained specification review and portable downstream export checks. Synchronize platform instructions, v0.6.0 release metadata, reviewed source fingerprints and coverage identity.
- Affected pages: [[business-analysis]], [[cap-notebooklm-ba-functional-export-ba]], [[cap-notebooklm-ba-functional-export-sa]], [[code-audit]], [[codebase-functional-coverage]], [[development-specification]], [[framework-introduction]], [[functional-exploration]], [[generate-analysis-document]], [[index]], [[installer-and-upgrade]], [[log]], [[notebooklm-export]], [[notebooklm-exporter]], [[overview]], [[platform-adapters-and-release]], [[query-follow-ups-and-ingest]], [[release-and-update]], [[system-analysis]], [[system-architecture]], [[system-design]], [[wiki-quality-and-provenance]]

## [2026-10-15] update | 統一 Concise 輸出風格

- Codex、Copilot 與安裝後入口共用結果先行的輸出規則，涵蓋對話、進度及新增或更新文件；必要章節、證據、缺口及錯誤資訊完整保留。
- 同步平台說明、索引、已核對來源摘要及完整性清單，保留既有人工內容與歷史紀錄。
- Affected pages: [[code-audit]], [[codebase-functional-coverage]], [[framework-introduction]], [[index]], [[installer-and-upgrade]], [[log]], [[overview]], [[platform-adapters-and-release]], [[release-and-update]]

## [2026-10-15] update | Skill 分流、載入與完成條件優化

- 將十四個意圖的路由集中至單一索引，精簡 Skill 入口並明列來源順序、授權與完成條件；補充整合情境，維持原 capability 及副作用契約。
- 同步平台知識、索引、受影響來源摘要及逐檔 coverage；保留既有人工內容與歷史紀錄。
- Affected pages: [[platform-adapters-and-release]], [[codebase-functional-coverage]], [[index]], [[log]], [[code-audit]]

## [2026-10-15] update | Release Skills patch v0.6.1

- 發布 0.6.1，納入雙平台 Concise 輸出、集中式路由及完成條件；同步版本文件、來源摘要與 coverage。
- Host runtime 保留 runtime-unverified。
- Affected pages: [[codebase-functional-coverage]], [[framework-introduction]], [[index]], [[log]], [[overview]], [[release-and-update]]

## [2026-10-16] update | 固定產物提升與驗證效能優化

- 完整 PR／main 矩陣先驗證，tag 僅重用固定提交、完整可信近期證據，失效則重跑；發布提升相同資產，驗證正式下載並支援同內容重試。
- 聚合 deterministic checks 共用 frontmatter／stale／log 結果；來源日期、列舉及 hash 僅在單次操作內快取，保留原有退出碼、診斷與語意審查要求。
- 同步框架來源摘要、逐檔 coverage、索引及維護文件，保留 host runtime-unverified。
- 下一版 metadata 準備只重用已完整分析候選提交，僅刷新 VERSION／README 對應證據；拒絕未分析來源與人工 Wiki 變更，保留可重試的精確產物與既有 disposition。
- Affected pages: [[codebase-functional-coverage]], [[framework-introduction]], [[index]], [[installer-and-upgrade]], [[log]], [[notebooklm-export]], [[notebooklm-exporter]], [[platform-adapters-and-release]], [[release-and-update]], [[system-analysis]], [[system-architecture]], [[wiki-quality-and-provenance]]

## [2026-10-16] update | 可選 Output Style 與原有輸出的相容路由

- 已安裝 Output Style 時，以其自動或使用者指定的模式取代通用呈現；缺少該 Skill 時保留原 Concise，獨立套件不新增必要相依。
- 保留 Wiki 必要欄位、來源證據、缺口、授權與完成條件；同步框架說明、平台知識、索引與已核對來源摘要。
- Affected pages: [[platform-adapters-and-release]], [[codebase-functional-coverage]], [[index]], [[log]]

## [2026-10-16] update | Refresh Output Style and local version evidence

- 核對可選 Output Style 優先、原 Concise fallback 與正式欄位保留；版本更新為本機候選 0.6.2。更新四筆已知來源（Skill 入口、README、ChangeLog、VERSION）的 coverage hash，以及引用這些來源的頁面摘要；未新增功能覆蓋或宣稱正式發布。
- Affected pages: [[platform-adapters-and-release]], [[codebase-functional-coverage]], [[framework-introduction]], [[release-and-update]], [[code-audit]], [[overview]]

## [2026-10-17] update | Remove development specification integration

- 移除開發規格路由、模板、驗證器與平台提示詞，既有文件保留；來源掃描改用一般 exports 規則。
- 升級驗證舊安裝歸屬與內容後交易式移除舊入口，衝突保留原檔，補齊失敗與中斷復原測試。
- 同步現行功能說明、框架來源覆蓋及摘要；歷史頁保留停用紀錄以維持既有 log 連結。
- Affected pages: [[development-specification]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[codebase-functional-coverage]], [[index]]

## [2026-10-20] update | Bounded offline evidence and coordinated Wiki writes

- 本機候選更新為 0.6.3：離線 Git／程序樹與輸出限制、scanner 與 log 熱點、NotebookLM 單輪快照及最後漂移驗證。
- 新增 Wiki writer／全 Wiki CAS、append-only log、失敗及中斷恢復，保留人工內容與未完成缺口；Windows 路徑及 framework scripts 維護修正。
- 同步已核對來源、逐檔 ledger、索引與資源策略；保存本機 synthetic microbenchmark，未發布、未連 GitLab 壓測或宣稱 host 真人驗收。
- Affected pages: [[bounded-resource-operations]], [[wiki-quality-and-provenance]], [[notebooklm-exporter]], [[platform-hooks-and-guards]], [[codebase-functional-coverage]], [[system-architecture]], [[overview]], [[index]]

## [2026-10-20] update | Finalize resource provenance and local writer state

- 強內容摘要直接判斷來源新鮮度，避免對每個來源再啟動 Git log；legacy 頁面仍保留日期 fallback。
- 本機 writer artifacts 保持 generated／ignored；Wiki 操作不改目標專案的 ignore 規則。
- 以原 scope 重掃 217 個安全來源，更新已核對頁面摘要、逐檔 ledger、discovery ID 與 index；日誌正文及人工 notes 保留。
- Affected pages: [[codebase-functional-coverage]], [[wiki-quality-and-provenance]], [[bounded-resource-operations]], [[index]]

## [2026-10-21] update | 小檔串流配置與整輪 I/O 預算修正

- Affected pages: [[bounded-resource-operations]], [[notebooklm-exporter]], [[cap-notebooklm-ba-functional-export-sa]], [[codebase-functional-coverage]], [[index]]
- 以實體 8,000 檔五組交替微測保留修正前後 rows／SHA；修正 1 MiB 小檔配置，並把失敗讀取納入嚴格累計 I/O 額度。同步來源 digest、精確 ledger、discovery identity 與索引；保留原始退步測量及既有日誌正文。

## [2026-10-21] update | Fix release artifact media types for v0.6.4

- Reviewed the artifact/asset Accept selection, regression cases, Root/Skill VERSION, README, ChangeLog and release guide. Only these seven source hashes and their existing coverage identity were refreshed; existing dispositions remain unchanged.
- Preserve the failed v0.6.3 tag and unpublished state; v0.6.4 repeats the complete CI and fixed-byte publication gates.
- Affected pages: [[framework-introduction]], [[release-and-update]], [[index]], [[platform-adapters-and-release]], [[overview]], [[codebase-functional-coverage]], [[system-analysis]]

## [2026-10-29] update | Remove retired release references

- Remove obsolete release, package, and migration references from the historical work log while preserving unrelated records.
- Affected pages: [[log]]

## [2026-10-29] update | Refresh Wiki source fingerprints

- Refresh source digests after removing retired release references from release tooling and the Ingest contract fixture.
- Affected pages: [[release-and-update]], [[platform-adapters-and-release]], [[query-follow-ups-and-ingest]]

## [2026-10-30] update | Integrate pinned Archify visualizations

- Affected pages: [[archify-visualization]] [[framework-introduction]] [[installer-and-upgrade]] [[platform-adapters-and-release]] [[release-and-update]] [[system-architecture]].
- Updated framework architecture, installer/release guidance, and visualization provenance.

## [2026-10-30] update | Refresh framework evidence coverage after Archify integration

- Refreshed the scanner-backed source ledger and dependent Wiki evidence digests after framework changes.
- Affected pages: [[codebase-functional-coverage]], [[overview]], [[cap-analysis-document-generation-sa]], [[cap-notebooklm-ba-functional-export-sa]]

## [2026-10-30] update | Align visualization coverage with active system-design requirement

- Linked the supplemental diagram evidence to an active requirement while retaining its Archify module association.
- Affected pages: [[codebase-functional-coverage]]

## [2026-10-30] update | Refresh evidence after contract test alignment

- Refreshed scanner hashes, discovery identity, and the dependent NotebookLM SA source digest after updating v7 contract coverage.
- Affected pages: [[codebase-functional-coverage]], [[cap-notebooklm-ba-functional-export-sa]]

## [2026-10-30] update | Refresh NotebookLM evidence after contract test updates

- Refreshed the framework coverage hash and NotebookLM BA evidence digest after aligning contract tests.
- Affected pages: [[codebase-functional-coverage]], [[cap-notebooklm-ba-functional-export-ba]]

## [2026-10-30] update | Reconcile stale evidence after Archify integration

- Refreshed source fingerprints for framework pages and aligned current BA/SD references with capability contract v7; historical snapshots remain intact.
- Affected pages: [[notebooklm-export]], [[release-and-update]], [[code-audit]], [[development-specification]], [[functional-exploration]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[generate-analysis-document]], [[business-analysis]], [[system-analysis]], [[system-design]]

## [2026-10-30] update | Prepare v0.7.0 release evidence

- Refresh release documentation digests and record the v7 runtime limitations.
- Affected pages: [[release-and-update]], [[platform-adapters-and-release]], [[system-analysis]], [[index]]

## [2026-10-30] update | Finalize v0.7.0 release note

- Record Archify scope and current host validation limits against release sources.
- Affected pages: [[release-and-update]], [[platform-adapters-and-release]], [[system-analysis]], [[index]]

## [2026-10-30] update | Refresh v0.7.0 coverage snapshot

- Reconcile three source hashes and the analyzed discovery ID after preserving the pinned Archify bytes.
- Affected pages: [[codebase-functional-coverage]], [[index]]

## [2026-10-30] update | Refresh v0.7.0 coverage after release note

- Refresh the ChangeLog source hash and analyzed discovery ID after documenting the Archify bundle byte-preservation fix.
- Affected pages: [[codebase-functional-coverage]], [[index]]

## [2026-10-30] update | Refresh v0.7.0 coverage after Windows test fix

- Reconcile the release-note and Windows installer test source hashes with the analyzed discovery ID.
- Affected pages: [[codebase-functional-coverage]], [[index]]

## [2026-10-30] update | Refresh release evidence digests after Windows CI fix

- Refresh installer and release evidence digests after documenting the Windows ACL test correction.
- Affected pages: [[installer-and-upgrade]], [[platform-adapters-and-release]], [[index]]

## [2026-10-30] update | 全面核對現行文件與實作

Affected pages: [[installer-and-upgrade]], [[platform-adapters-and-release]], [[project-function-catalog]], [[system-architecture]], [[system-design]], [[framework-introduction]], [[release-and-update]], [[overview]], [[system-analysis]]

- 更正現行契約、發版資訊、功能目錄與來源摘要。
- 記錄 Archify 換行保護與 Windows ACL regression 測試的現行證據邊界。

## [2026-10-30] update | 刷新功能覆蓋 scanner 快照

Affected pages: [[codebase-functional-coverage]], [[index]]

- 核對完整 222 個納入檔案與 90 個 entrypoint candidates；路徑、分類、覆蓋與 analysis-gap 狀態相符。
- 更新七筆文件摘要與 analyzed discovery ID，保留原有處置、連結與 reviewer notes。

## [2026-10-30] update | 刷新 ChangeLog 覆蓋證據

- 更新 `ChangeLog.md` source hash 與 analyzed discovery ID，保留既有 disposition。
- Affected pages: [[codebase-functional-coverage]]

## [2026-10-30] update | Prepare release v0.7.1 metadata

- Reuse the complete analysis at `2523fb1da0dcae73ac2e07c637f4f7db61969f77`; update only VERSION/README fingerprints and the existing coverage identity. No source reanalysis or new dispositions.
- Affected pages: [[codebase-functional-coverage]], [[release-and-update]]

## [2026-10-30] update | 記錄 v0.7.1 發布與附件校驗

- 記錄 v0.7.1 tag commit、Python 3.11／3.14 CI、GitHub Release 與四項附件 SHA-256；同步現行版本說明、來源摘要與 coverage fingerprints。
- Affected pages: [[release-and-update]], [[platform-adapters-and-release]], [[framework-introduction]], [[system-architecture]], [[project-function-catalog]], [[codebase-functional-coverage]], [[index]]

## [2026-11-01] update | 補齊 tgrep 第三方 MIT 授權

- Release ZIP 與兩平台安裝目標隨附 tgrep 獨立 MIT 授權檔；manifest、release builder、installer 與 coverage ledger 已同步驗證及記錄。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[archify-visualization]], [[code-audit]], [[development-specification]], [[functional-exploration]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[overview]], [[generate-analysis-document]], [[business-analysis]], [[cap-analysis-document-generation-sa]], [[cap-notebooklm-ba-functional-export-sa]], [[system-analysis]], [[system-design]], [[codebase-functional-coverage]], [[index]]

## [2026-11-01] update | Reconcile release evidence metadata

- Preserve existing file dispositions; synchronize scanner-backed source hashes and refresh affected Wiki source digests for the tgrep license and v0.7.2 release changes.
- Affected pages: [[codebase-functional-coverage]], [[framework-introduction]], [[overview]], [[platform-adapters-and-release]], [[release-and-update]], [[system-analysis]]

## [2026-11-01] update | Record v0.7.2 release evidence

- Record the published tag, passing CI, verified asset hashes and tgrep MIT license distribution in the release guides; preserve prior release evidence.
- Affected pages: [[codebase-functional-coverage]], [[framework-introduction]], [[platform-adapters-and-release]], [[release-and-update]], [[system-analysis]]

## [2026-11-01] update | Align release coverage identity

- Align the existing coverage identity with the current source snapshot after recording v0.7.2 release evidence; preserve all file dispositions.
- Affected pages: [[codebase-functional-coverage]]

## [2026-11-01] update | Prepare release v0.7.3 metadata

- Reuse the complete analysis at `11bb7ce5a9c83b3b5e1c46b79d5ff6aa3b9543a6`; update only VERSION/README fingerprints and the existing coverage identity. No source reanalysis or new dispositions.
- Affected pages: [[codebase-functional-coverage]], [[framework-introduction]], [[release-and-update]]

## [2026-11-14] update | Make optional Output Style explicitly selected

- Default Wiki work keeps its standalone presentation; load the optional Skill only for an explicit user request or selection. Preserve artifact, evidence and completion contracts.
- Affected pages: [[platform-adapters-and-release]], [[index]]

## [2026-11-14] update | Reconcile reviewed optional-style evidence

- Compare the ready clean HEAD with the current 223-file scanner inventory: recheck the four changed Skill/README/ChangeLog/contract-test diffs; retain all 219 unchanged source identities, existing dispositions, user notes and unresolved gaps. Refresh the six directly affected source digests and the scoped coverage identity; this is incremental framework evidence maintenance, not a new whole-codebase analysis or host runtime claim.
- Affected pages: [[overview]], [[framework-introduction]], [[release-and-update]], [[code-audit]], [[cap-analysis-document-generation-sa]], [[system-analysis]], [[codebase-functional-coverage]], [[index]]

## [2026-11-15] update | Finalize v0.7.4 maintenance evidence

- Finalize the opt-in Output Style release notes and read the current product version from VERSION; preserve historical Release evidence and all existing Wiki content. Refresh the three reviewed source identities, affected digests and coverage discovery ID before the separate release metadata step.
- Affected pages: [[codebase-functional-coverage]], [[framework-introduction]], [[index]], [[overview]], [[platform-adapters-and-release]], [[release-and-update]], [[system-analysis]]

## [2026-11-15] update | Prepare release v0.7.4 metadata

- Reuse the complete analysis at `7b83f555256894010ae06ceb8b3aaccbff968553`; update only VERSION/README fingerprints and the existing coverage identity. No source reanalysis or new dispositions.
- Affected pages: [[codebase-functional-coverage]], [[framework-introduction]], [[release-and-update]]

## [2026-11-17] update | 精簡 NotebookLM exporter 與本機產物

- 移除未使用的私有 helpers 與專用常數；共用 scanner、公開匯出介面與 coverage 契約維持原樣。
- 補上本機 .tmp/ 忽略規則，保留固定來源、第三方 bundle 與相容性測試資料。
- 依相同介面與原始來源核對相關頁面，刷新來源摘要及索引；保留既有內容與歷史限制。
- Affected pages: [[system-architecture]], [[notebooklm-export]], [[bounded-resource-operations]], [[notebooklm-exporter]], [[notebooklm-ba-functional-export]], [[cap-notebooklm-ba-functional-export-ba]], [[cap-notebooklm-ba-functional-export-sa]], [[system-design]], [[index]]

## [2026-11-17] update | 同步精簡後的功能覆蓋清單與來源行號

- 已核對的變更僅為移除未使用 helpers、忽略本機暫存及新增維護紀錄；保留既有功能分類與分析限制。
- 更新三筆逐檔 SHA-256 與 analyzed discovery ID；來源行號由保留的相同程式行映射到目前位置。
- 既有完整回歸偵測到 readiness 清單過期；同步後重新執行，保留原始失敗紀錄。
- Affected pages: [[codebase-functional-coverage]], [[notebooklm-ba-knowledge-export]], [[cap-notebooklm-ba-functional-export-ba]], [[cap-notebooklm-ba-functional-export-sa]], [[index]]

## [2026-11-19] update | 精簡 NotebookLM 匯出器的舊流程

- 移除無呼叫者的舊 DLP 包裝、覆蓋清單解析與文件編排輔助程式。
- 核對現行 readiness 與匯出入口，更新 Wiki 引用、來源摘要與完整覆蓋清單的快照識別碼。
- Affected pages: [[system-architecture]], [[notebooklm-export]], [[bounded-resource-operations]], [[notebooklm-exporter]], [[notebooklm-ba-knowledge-export]], [[notebooklm-ba-functional-export]], [[cap-notebooklm-ba-functional-export-ba]], [[cap-notebooklm-ba-functional-export-sa]], [[codebase-functional-coverage]], [[system-design]], [[index]]

## [2026-11-19] update | 移除舊覆蓋清單常數

- 補齊已退役解析器的常數清理，刷新來源摘要、覆蓋快照與程式引用。
- Affected pages: [[system-architecture]], [[notebooklm-export]], [[bounded-resource-operations]], [[notebooklm-exporter]], [[notebooklm-ba-knowledge-export]], [[notebooklm-ba-functional-export]], [[cap-notebooklm-ba-functional-export-ba]], [[cap-notebooklm-ba-functional-export-sa]], [[codebase-functional-coverage]], [[system-design]], [[index]]

## [2026-11-19] update | 彙整 0.7.5 發行變更

- 確認變更紀錄的發行條目並同步來源摘要及覆蓋快照。
- Affected pages: [[index]], [[codebase-functional-coverage]]

## [2026-11-19] update | Prepare release v0.7.5 metadata

- Reuse the complete analysis at `8d685ceb7a56de2d9d8d0b5cd2e32f9cec11cb72`; update only VERSION/README fingerprints and the existing coverage identity. No source reanalysis or new dispositions.
- Affected pages: [[codebase-functional-coverage]], [[framework-introduction]], [[release-and-update]]

## [2026-11-30] update | BA verification and capability contract v8

- Affected pages: [[overview]], [[ba-verification]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[system-architecture]], [[release-and-update]]
- Sources: .agents/skills/codebase-wiki/capabilities.json, .agents/skills/codebase-wiki/scripts/verify-ba.py, Codex.md

## [2026-12-01] update | Requirement verification entrypoints

- Affected pages: [[ba-verification]], [[index]]

## [2026-12-01] update | Refresh source digests after requirements entrypoint changes

- Affected pages: [[framework-introduction]], [[notebooklm-export]], [[release-and-update]], [[code-audit]], [[platform-adapters-and-release]], [[overview]]

## [2026-12-01] update | Synchronize the analyzed requirements-verification sources

- Affected pages: [[codebase-functional-coverage]], [[index]]

## [2026-12-03] update | Align Wiki workflow entrypoints and evidence order

- 對齊查詢、來源盤點與需求驗證的入口，核對受影響頁面的來源摘要。
- Affected pages: [[platform-adapters-and-release]], [[code-audit]], [[installer-and-upgrade]], [[overview]], [[index]], [[codebase-functional-coverage]]

## [2026-12-03] update | Prepare release v0.8.1 metadata

- Reuse the complete analysis at `ee11becb26bd22e22f71607c166be919647a78c9`; update only VERSION/README fingerprints and the existing coverage identity. No source reanalysis or new dispositions.
- Affected pages: [[codebase-functional-coverage]], [[framework-introduction]], [[release-and-update]]

## [2026-12-04] update | 精簡 Skill 與保護既有 Wiki 內容

- 讓兩平台從共用工作流取得授權及驗收條件，移除重複的歷史摘要。
- 加強寫入準備期的快照核對、保護索引及日誌路徑，並修正中斷的清理。
- Affected pages: [[platform-adapters-and-release]], [[installer-and-upgrade]], [[bounded-resource-operations]], [[codebase-functional-coverage]], [[index]]

## [2026-12-04] update | Prepare release v0.8.2 metadata

- Reuse the complete analysis at `ff0ee3ff8e5a7359cbd7d6086d63d914a8fda292`; update only VERSION/README fingerprints and the existing coverage identity. No source reanalysis or new dispositions.
- Affected pages: [[codebase-functional-coverage]], [[framework-introduction]], [[release-and-update]]

## [2026-12-10] update | 共用連結目錄回歸測試資料

- 合併四組測試的符號連結與 Windows Junction 建立程式，更新來源摘要及覆蓋紀錄。
- Affected pages: [[codebase-functional-coverage]], [[release-and-update]], [[notebooklm-exporter]], [[platform-adapters-and-release]], [[wiki-quality-and-provenance]], [[notebooklm-ba-functional-export]], [[system-analysis]], [[index]]

## [2026-12-11] update | 精簡獨立發布驗證

- 將發布規格限定在本庫，集中工作流斷言，並核對受影響來源的摘要。
- Affected pages: [[cap-analysis-document-generation-sa]], [[codebase-functional-coverage]], [[index]], [[platform-adapters-and-release]], [[release-and-update]], [[system-analysis]]

## [2026-12-12] update | 來源摘要讀取失敗處理

- 來源目錄或項目無法讀取時保留錯誤，更新回歸證據及合併後的來源摘要。
- Affected pages: [[notebooklm-export]], [[release-and-update]], [[notebooklm-exporter]], [[wiki-quality-and-provenance]], [[codebase-functional-coverage]], [[index]]

## [2026-12-12] update | 固定離線 Git 證據來源

- 忽略繼承的其他 Repo、索引與物件目錄設定，更新回歸證據及來源摘要。
- Affected pages: [[framework-introduction]], [[release-and-update]], [[bounded-resource-operations]], [[overview]], [[codebase-functional-coverage]], [[index]]

## [2026-12-12] update | 固定離線 Git 證據來源

- 排除繼承的淺層／graft 歷史覆寫，更新回歸證據及來源摘要。
- Affected pages: [[framework-introduction]], [[release-and-update]], [[bounded-resource-operations]], [[overview]], [[codebase-functional-coverage]], [[index]]

## [2026-12-12] update | Prepare release v0.8.3 metadata

- Reuse the complete analysis at `e7cca0c938b40d5deb2458464c517583380420cd`; update only VERSION/README fingerprints and the existing coverage identity. No source reanalysis or new dispositions.
- Affected pages: [[codebase-functional-coverage]], [[framework-introduction]], [[release-and-update]]

## [2026-12-12] synthesis | 框架稽核進度與功能探索摘要修復

- 記錄目前來源盤點、已修復缺陷及未完成的逐入口追查；修正功能探索頁與索引的問號摘要。
- Affected pages: [[code-audit-all]], [[functional-exploration]], [[overview]], [[index]]

## [2026-12-12] synthesis | 更新稽核工作樹紀錄

- 核對報告的工作樹狀態與未提交頁面，保留使用者筆記。
- Affected pages: [[code-audit-all]], [[index]]

## [2026-12-12] update | 修正補丁搬移寫入邊界

- 記錄兩平台 guard 的搬移來源與目的地驗證，更新稽核和發布版本的來源快照。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[platform-hooks-and-guards]], [[codebase-functional-coverage]], [[code-audit-all]], [[index]]

## [2026-12-12] synthesis | 更新稽核工作樹紀錄

- 核對報告的工作樹狀態與未提交頁面，保留使用者筆記。
- Affected pages: [[code-audit-all]], [[index]]

## [2026-12-12] update | 修正稽核報告對交易暫存檔的驗證

- 記錄 writer 鎖檔建立與清理時的排除處置，更新稽核及來源快照。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[code-audit]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[overview]], [[codebase-functional-coverage]], [[code-audit-all]], [[index]]

## [2026-12-12] update | 保護目錄盤點完整性

- 記錄目錄與檔案讀取失敗時明確停止，更新定向回歸、來源摘要與稽核。
- Affected pages: [[system-architecture]], [[notebooklm-export]], [[release-and-update]], [[index]], [[archify-visualization]], [[bounded-resource-operations]], [[development-specification]], [[installer-and-upgrade]], [[notebooklm-exporter]], [[platform-adapters-and-release]], [[notebooklm-ba-functional-export]], [[cap-notebooklm-ba-functional-export-ba]], [[cap-notebooklm-ba-functional-export-sa]], [[code-audit-all]], [[codebase-functional-coverage]], [[system-design]]

## [2026-12-12] synthesis | 補正稽核案例證據格式

- 明列長路徑缺陷的程式推導與實測依據，保留使用者筆記。
- Affected pages: [[code-audit-all]], [[index]]

## [2026-12-12] update | 固定 0.8.5 來源快照

- 核對版號與串流目錄走訪，更新來源摘要與既有稽核記錄。
- Affected pages: [[framework-introduction]], [[release-and-update]], [[bounded-resource-operations]], [[codebase-functional-coverage]], [[code-audit-all]], [[index]]

## [2026-12-12] update | 防止實際走訪靜默漏檔

- 記錄目錄在預檢後變得不可讀的處理與回歸，更新來源摘要和稽核。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[notebooklm-export]], [[release-and-update]], [[index]], [[archify-visualization]], [[bounded-resource-operations]], [[development-specification]], [[installer-and-upgrade]], [[notebooklm-exporter]], [[platform-adapters-and-release]], [[platform-hooks-and-guards]], [[wiki-quality-and-provenance]], [[notebooklm-ba-functional-export]], [[cap-analysis-document-generation-sa]], [[cap-notebooklm-ba-functional-export-ba]], [[cap-notebooklm-ba-functional-export-sa]], [[code-audit-all]], [[codebase-functional-coverage]], [[system-design]]

## [2026-12-12] update | 對齊日誌走訪回歸

- 測試改以安全走訪介面確認長日誌只建立一次頁面清單。
- Affected pages: [[bounded-resource-operations]], [[codebase-functional-coverage]], [[code-audit-all]], [[index]]

## [2026-12-13] update | 修正框架資料保護、掃描與交付驗證

- 核對掃描入口、覆蓋狀態、未讀來源與第一次儲存稽核報告的規則。同步安裝復原、索引路徑、匯出模組、診斷及發行說明。
- 複核逐檔需求歸屬、更新來源位置和摘要，保留使用者筆記與先前日誌。
- Affected pages: [[archify-visualization]], [[ba-knowledge-precedes-traceability]], [[bounded-resource-operations]], [[cap-analysis-document-generation-sa]], [[cap-notebooklm-ba-functional-export-ba]], [[cap-notebooklm-ba-functional-export-sa]], [[code-audit]], [[codebase-functional-coverage]], [[development-specification]], [[framework-introduction]], [[functional-exploration]], [[index]], [[installer-and-upgrade]], [[notebooklm-ba-functional-export]], [[notebooklm-ba-knowledge-export]], [[notebooklm-export]], [[notebooklm-exporter]], [[overview]], [[platform-adapters-and-release]], [[readiness-preflight-required]], [[release-and-update]], [[system-analysis]], [[system-architecture]], [[system-design]], [[wiki-quality-and-provenance]]

## [2026-12-13] update | 核對匯出排除規則、守衛及唯讀診斷

- 更新 Hook 註冊、守衛有效模式、安裝基準、Wiki 欄位錯誤與專案根目錄的檢查說明。同步文件排除規則、來源摘要、需求歸屬與索引。
- Affected pages: [[archify-visualization]], [[ba-knowledge-precedes-traceability]], [[bounded-resource-operations]], [[cap-analysis-document-generation-sa]], [[cap-notebooklm-ba-functional-export-ba]], [[cap-notebooklm-ba-functional-export-sa]], [[code-audit]], [[codebase-functional-coverage]], [[development-specification]], [[framework-introduction]], [[functional-exploration]], [[index]], [[installer-and-upgrade]], [[notebooklm-ba-functional-export]], [[notebooklm-ba-knowledge-export]], [[notebooklm-export]], [[notebooklm-exporter]], [[overview]], [[platform-adapters-and-release]], [[platform-hooks-and-guards]], [[readiness-preflight-required]], [[release-and-update]], [[system-architecture]], [[system-design]], [[wiki-quality-and-provenance]]

## [2026-12-13] update | 補齊發布測試副本的安裝依賴

- 精簡測試副本納入升級指紋模組，更新發布文件的來源摘要和驗收測試的逐檔追溯。
- Affected pages: [[codebase-functional-coverage]], [[index]], [[platform-adapters-and-release]], [[release-and-update]]

## [2026-12-13] update | 修正安裝依賴診斷與索引相對路徑

- 缺少 Hook 共用模組時保留結構化診斷，補查 Wiki 交易核心與升級指紋。索引重建接受一般上層路徑，逐層拒絕連結。
- Affected pages: [[bounded-resource-operations]], [[codebase-functional-coverage]], [[framework-introduction]], [[index]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[platform-hooks-and-guards]], [[release-and-update]], [[system-analysis]], [[wiki-quality-and-provenance]]

## [2026-12-14] update | 退役分析文件與知識匯出，保留一般業務頁面

- 移除 BA、SA、SD 文件建立、BA 可行性驗證和 NotebookLM 匯出。Codex 和 Copilot 的 v9 契約保留十項意圖。
- Ingest 可獨立維護業務流程、規則和需求。掃描器改用 `codebase-wiki.toml`，發版準備核對來源快照與 Wiki 品質。
- 26 頁歷史說明保留原路徑和人工註記，集中於 History。升級只清除原安裝紀錄內指紋相符的退役檔案。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[notebooklm-export]], [[release-and-update]], [[index]], [[archify-visualization]], [[ba-verification]], [[bounded-resource-operations]], [[code-audit]], [[development-specification]], [[functional-exploration]], [[installer-and-upgrade]], [[notebooklm-exporter]], [[platform-adapters-and-release]], [[platform-hooks-and-guards]], [[query-follow-ups-and-ingest]], [[wiki-quality-and-provenance]], [[overview]], [[generate-analysis-document]], [[notebooklm-ba-knowledge-export]], [[business-analysis-document]], [[notebooklm-ba-functional-export]], [[system-analysis-document]], [[system-design-document]], [[ba-knowledge-precedes-traceability]], [[missing-evidence-remains-gap]], [[readiness-preflight-required]], [[standards-alignment-not-conformance]], [[business-analysis]], [[business-glossary]], [[business-knowledge-gaps]], [[business-process-catalog]], [[business-rule-catalog]], [[cap-analysis-document-generation-ba]], [[cap-analysis-document-generation-sa]], [[cap-notebooklm-ba-functional-export-ba]], [[cap-notebooklm-ba-functional-export-sa]], [[codebase-functional-coverage]], [[functional-requirement-catalog]], [[project-function-catalog]], [[system-analysis]], [[system-design]]

## [2026-12-14] lint | 校正視覺化與交易說明

- 依產生伴隨頁的程式與安裝器核對欄位及鎖定範圍，移除三處已失效的匯出說明。
- Affected pages: [[archify-visualization]], [[bounded-resource-operations]], [[installer-and-upgrade]], [[index]]

## [2026-12-14] update | 統一掃描模式並修正發版來源核對與視覺化測試

- 盤點與驗證使用實際掃描模式。Group 在盤點前核對各專案設定，新設定檔若有錯置的掃描欄位會報錯。
- 發版準備依來源清單解析相對路徑，同步更新操作手冊與發版指南。預設視覺化測試可在沒有 Node.js 的環境執行。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[index]], [[archify-visualization]], [[bounded-resource-operations]], [[code-audit]], [[functional-exploration]], [[platform-adapters-and-release]], [[query-follow-ups-and-ingest]], [[overview]]

## [2026-12-14] update | 檢查適用流程與發版必要頁面，修正掃描測試的路徑和編碼

- 逐筆核對規則與需求連結的業務流程。退役頁面保留原有歷史連結與人工筆記。
- 發版準備先確認索引、總覽及日誌齊全。掃描整合測試使用實際路徑並在子程序啟用 UTF-8。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[index]], [[bounded-resource-operations]], [[code-audit]], [[functional-exploration]], [[platform-adapters-and-release]], [[query-follow-ups-and-ingest]], [[wiki-quality-and-provenance]], [[overview]]

## [2026-12-14] update | 核對 Wiki 路徑、發版來源與安裝測試清理

- 流程、一般連結、索引與日誌依實際頁面核對目錄與帶點的頁名。受管索引以第一欄為準。
- 發版準備依實際變更的檔案更新舊頁面摘要，保留正文與人工筆記。退役測試將交易鎖定檔納入暫存目錄清理。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[index]], [[bounded-resource-operations]], [[code-audit]], [[development-specification]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[query-follow-ups-and-ingest]], [[wiki-quality-and-provenance]], [[overview]]

## [2026-12-14] update | 保留受管索引的重複連結警告

- 核對兩平台的安裝健檢，修正第一欄內重複連結未觸發警告的情況。別名及完整路徑指向同一頁時也會計入重複。
- Affected pages: [[index]], [[bounded-resource-operations]], [[wiki-quality-and-provenance]]


## [2026-12-14] update | 整合遠端目錄走訪與既有 Wiki 紀錄

- 保留遠端與本地 Wiki 日誌、人工筆記及已退役頁面，整合目錄走訪和連結檢查。
- 2026-12-12 的稽核報告保留原始內容與來源清單，標記為 stale，需重新健檢才能代表合併後現況。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[index]], [[archify-visualization]], [[bounded-resource-operations]], [[code-audit]], [[development-specification]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[platform-hooks-and-guards]], [[wiki-quality-and-provenance]], [[overview]], [[code-audit-all]]


## [2026-12-14] update | 整合交易暫存檔與稽核驗證

- 稽核允許實際交易檔在掃描後建立或清理，已清理的檔案須符合寫入器產生的名稱，並保留對虛構來源的檢查。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[index]], [[bounded-resource-operations]], [[code-audit]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[wiki-quality-and-provenance]], [[overview]]


## [2026-12-15] update | Prepare release v0.9.0 metadata

- Checked `697145e10882956ba2891192e18cacff3b17ca59` and refreshed only VERSION/README fingerprints.
- Affected pages: [[framework-introduction]], [[release-and-update]]


## [2026-12-18] update | Remove obsolete release snapshots

- Affected pages: [[framework-introduction]], [[release-and-update]], [[index]]


## [2026-12-18] update | Refresh release-module source evidence

- Affected pages: [[platform-adapters-and-release]], [[index]]


## [2026-12-18] update | Finalize release documentation cleanup

- Affected pages: [[framework-introduction]], [[release-and-update]], [[index]]


## [2026-12-18] update | Align release and host validation gates

- 每次版本 tag 都重新執行完整 Windows Python 3.11／3.14 矩陣，發布只接受當次 tag run 的證據。
- Codex 發版前驗收為四個可寫入情境各 3 次、唯讀 Query 1 次；缺少證據或失敗會阻擋 tag，結果只適用於記錄的 CLI／模型。
- 正式支援平台限定為 Windows x64；macOS／Linux 不承諾支援或正式驗證。
- Affected pages: [[framework-introduction]], [[release-and-update]], [[platform-adapters-and-release]], [[index]]


## [2026-12-18] update | Refresh source-linked release and resource evidence

- 同步受 release workflow、README、setup 文件與 scanner regression coverage 變更影響的來源摘要。
- 更新 Wiki 對 Windows x64 支援範圍與 scanner 可觀察測試行為的說明。
- Affected pages: [[overview]], [[system-architecture]], [[release-and-update]], [[installer-and-upgrade]], [[bounded-resource-operations]], [[platform-adapters-and-release]], [[index]]


## [2026-12-18] update | Refresh release policy source fingerprints

- 對齊正式發版必須通過 deterministic checks 與本次 Codex host UAT 的門檻，刷新對應 Wiki 來源摘要。
- Affected pages: [[release-and-update]], [[platform-adapters-and-release]], [[index]]


## [2026-12-19] update | Prepare release v0.9.1 metadata

- Checked `a934d9950f5ace9dc0832ffea77a821e9d5a69a9` and refreshed only VERSION/README fingerprints.
- Affected pages: [[framework-introduction]], [[release-and-update]]


## [2026-12-21] update | Reuse validated main CI proofs

- 修正發版文件中 tag 矩陣與 main proof 的條件，記錄 14 天 artifact 有效期與完整矩陣 fallback。
- 刷新三頁 source digest，讓 prepare_release preflight 可到達預期的回歸檢查。
- Affected pages: [[framework-introduction]], [[release-and-update]], [[platform-adapters-and-release]], [[index]]


## [2026-12-21] update | Finalize release proof source fingerprints

- 依最終 workflow 與 regression contract 更新 release Wiki source digest。
- Affected pages: [[framework-introduction]], [[release-and-update]], [[platform-adapters-and-release]], [[index]]


## [2026-12-21] update | Refresh final release source evidence

- 同步 main proof workflow 與 parity contract 變更影響的來源摘要，解除 prepare_release preflight stale/lint 阻擋。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[overview]], [[index]]


## [2026-12-21] update | Refresh sample contract source fingerprint

- 更新平台 adapter Wiki 對 Copilot sample contract 測試的 source digest。
- Affected pages: [[platform-adapters-and-release]], [[index]]


## [2026-12-21] update | 發布 ZIP 校驗共用結果

- 建置時每份 ZIP 計算一次 SHA-256。更新清單與校驗檔使用同一結果。
- 同步發版測試及移除未使用匯入後的來源摘要。
- Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[archify-visualization]], [[code-audit]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[query-follow-ups-and-ingest]], [[wiki-quality-and-provenance]], [[overview]], [[index]]


## [2026-12-21] update | Refresh release source digests

- Refreshed the fingerprints for current release guidance and adapter release evidence.
- Affected pages: [[release-and-update]], [[platform-adapters-and-release]]


## [2026-12-21] update | Refresh Ingest source digest guidance

- Added an exact source digest CLI and same-turn completion guidance for confirmed Ingest previews.
- Refreshed source fingerprints for pages that cite the changed workflow, checker, and test evidence.
- Affected pages: [[system-architecture]], [[framework-introduction]], [[platform-adapters-and-release]], [[query-follow-ups-and-ingest]], [[wiki-quality-and-provenance]], [[overview]]


## [2026-12-21] update | Clarify Ingest cross-reference completion

- Clarified that single-path Ingest constrains raw-source scope while required overview and Wiki cross-references remain in the preview and transaction.
- Refreshed evidence fingerprints for pages citing the Ingest workflow.
- Affected pages: [[system-architecture]], [[framework-introduction]], [[query-follow-ups-and-ingest]], [[overview]]


## [2026-12-22] update | Enforce single Ingest transaction

- Required one writer/CAS transaction and exactly one ingest log for every confirmed Ingest operation.
- Clarified full-plan retry after a snapshot conflict and prohibited a second update log for the same operation.
- Affected pages: [[system-architecture]], [[framework-introduction]], [[query-follow-ups-and-ingest]], [[overview]]


## [2026-12-22] update | Refresh Wiki source fingerprints

- Affected pages: [[architecture/system-architecture]], [[guides/framework-introduction]], [[guides/release-and-update]], [[modules/bounded-resource-operations]], [[modules/code-audit]], [[modules/platform-adapters-and-release]], [[modules/query-follow-ups-and-ingest]], [[modules/wiki-quality-and-provenance]], [[overview]], [[index]]


## [2026-12-22] update | Refresh Wiki source fingerprints

- Affected pages: [[modules/wiki-quality-and-provenance]], [[index]]


## [2026-12-22] update | Prepare release v0.9.2 metadata

- Checked `58183c91dff2f07b2010d42c7acc1728bcd5f8eb` and refreshed only VERSION/README fingerprints.
- Affected pages: [[framework-introduction]], [[release-and-update]]


## [2026-12-23] update | Enforce Codex UAT release gate and matrix proof

- Added the versioned Codex UAT manifest gate, candidate-source checks and Changelog digest verification.
- Added offline integration coverage for both Windows Python release matrix cells.
- Affected pages: [[framework-introduction]], [[release-and-update]], [[platform-adapters-and-release]], [[index]]


## [2026-12-23] update | Require clean UAT release checkout

- Require a clean worktree and an exact checked-out release target when validating UAT evidence.
- Refreshed release Wiki source digests after finalizing the tag gate contract.
- Affected pages: [[framework-introduction]], [[release-and-update]], [[platform-adapters-and-release]], [[index]]


## [2026-12-23] update | Specify UAT manifest record format

- Documented the exact UAT operation keys, case pass fields and Changelog digest reference format.
- Refreshed Wiki source digests for the release contract documentation.
- Affected pages: [[framework-introduction]], [[release-and-update]], [[platform-adapters-and-release]], [[index]]


## [2026-12-23] update | UAT manifest template

Affected pages: [[release-and-update]], [[framework-introduction]], [[platform-adapters-and-release]], [[index]]

- Added a reusable 13-case UAT manifest template in blocked state and documented its release workflow use.


## [2026-12-23] update | Expand UAT manifest template fields

Affected pages: [[release-and-update]], [[index]]

- Expanded the per-case JSON fields to make the reusable UAT template easier to fill in.


## [2026-12-24] update | 單庫發版與驗證摘要

Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[index]]

- 核對單庫發版、框架驗證與整合端的責任範圍，更新來源摘要及索引。


## [2026-12-24] update | 發版附件與文件範例檢查

Affected pages: [[system-architecture]], [[framework-introduction]], [[release-and-update]], [[installer-and-upgrade]], [[platform-adapters-and-release]], [[index]]

- 核對隱藏目錄中的發版摘要上傳路徑，確認 UAT 文件範例與可點擊連結的驗證範圍。
