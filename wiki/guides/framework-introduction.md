---
title: Codebase LLM Wiki — 使用指南
type: guide
summary: "從安裝、Wiki-first 操作、source-first 健檢，到 UAT gate、雙版本驗證與升級的框架使用路線"
sources:
  - .agents/skills/codebase-wiki/references/ingest-workflow.md
  - "README.md"
  - "VERSION"
  - "LICENSE"
  - ".github/workflows/release.yml"
  - "Codex.md"
  - "docs/operations/setup/README.md"
  - "docs/product/workflows/README.md"
  - "docs/operations/validation/README.md"
  - ".agents/skills/codebase-wiki/references/code-audit-workflow.md"
  - ".agents/skills/codebase-wiki/assets/code-audit-template.md"
  - ".agents/skills/codebase-wiki/scripts/validate-code-audit.py"
  - ".github/prompts/code-audit.prompt.md"
  - ".agents/skills/codebase-wiki/scripts/tgrep-search.py"
  - ".agents/skills/codebase-wiki/references/source-discovery-workflow.md"
  - "tests/tgrep/test_tgrep_search.py"
  - "tests/contracts/test_code_audit_validator.py"
  - ".agents/skills/codebase-wiki/capabilities.json"
  - ".agents/skills/codebase-wiki/scripts/wiki-visualize.py"
  - ".agents/skills/codebase-wiki/references/visualization-workflow.md"
  - ".agents/skills/codebase-wiki/vendor/archify-manifest.json"
  - "tests/visualization/test_archify_acceptance.py"
  - ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
source_digest: "sha256:22fa00a5109b0393aa28414ee921715e0215a40e6372319f18be389101766aaa"
derived_from: ["[[overview]]", "[[installer-and-upgrade]]", "[[platform-hooks-and-guards]]"]
last_updated: 2026-12-23
tags: [guide, onboarding, framework, copilot, codex]
status: active
---

# Codebase LLM Wiki — 使用指南

> 本頁保留既有指南，說明安裝、使用與驗證方式。架構背景請先閱讀 [[overview]]。

## 適用讀者

- 想把 Codebase LLM Wiki 安裝到既有 Repo 的維護者；
- 使用 GitHub Copilot 或 OpenAI Codex 維護 codebase 知識的人；
- 需要驗證雙入口能力、安全邊界或 Wiki 品質的框架貢獻者。
- 想將程式行為、業務流程、規則與需求連回原始證據的維護者。

## 前置需求

- Git 供版本控制與 Wiki 歷史查證使用。
- Python 3.11+；
- GitHub Copilot Chat 或 OpenAI Codex，依選用入口決定；
- 對目標 Repo 的讀取權限，以及對框架 schema/Wiki 的必要寫入權限。

框架不需要向量資料庫、Node.js、MCP 搜尋服務、PyYAML 或其他第三方 Python 套件。
正式支援平台是 Windows x64；macOS／Linux 未承諾支援且未納入正式驗證。Windows x64 的共用 Skill
另含 tgrep 1.0.5，但它只是 Ingest／Archaeology 的選用來源 locator；Query 不使用 tgrep。
框架根目錄 `LICENSE` 授權框架；tgrep 的獨立 MIT 授權檔 `bin/windows-x64/LICENSE.txt`
會隨 Skill 一起發佈及安裝。

## 1. 選擇入口

| 需求 | 建議入口 | 安裝內容 |
| --- | --- | --- |
| VS Code Copilot prompts、hooks | Copilot surface | `AGENTS.md`、`codebase-wiki` Skill、`.github/`、`wiki/` |
| 其他 GitHub Copilot hosts | Copilot surface 的共用 Skill | 以自然語言使用 `.agents/skills/codebase-wiki/`；不依賴 VS Code prompt files |
| Codex CLI、IDE、App、Cloud task | Codex surface | `AGENTS.md`、`Codex.md`、`codebase-wiki` Skill、`.codex/`、`wiki/` |
| 同一 Repo 同時支援兩者 | 分別評估並合併兩種 surface | 共用 `.agents/` 與 `wiki/` |

雙入口的能力相同，但平台 adapter 不相同。Codex 不使用 project-level slash prompts；
Copilot prompt files 也不會被假裝成非 VS Code host 功能。Copilot runtime 未驗證，狀態維持
`static-compatible / runtime-unverified`。每次正式發版前，Codex host UAT 的四個可寫入情境各須通過 3 次，
唯讀 Query 通過 1 次。版本化 `CodeBaseWikiCodexUAT/v1` 摘要由 tag validation 核對 13 個案例、
candidate commit 與 Changelog pinned digest；其 operation keys、案例形狀與 Changelog 記錄格式固定於
`docs/operations/releases/README.md`。候選後只能新增 UAT manifest 和 Changelog。
UAT 欄位骨架見 [UAT manifest 範本](../../docs/operations/releases/evidence/codex-uat-template.json)；範本預設為 blocked，需填入實測結果。
結果只適用於所記錄的 Codex CLI／模型。Raw transcripts、credentials 與 session 資料留在隔離目錄。

### 選用輸出風格

預設沿用框架 Concise 規則。已安裝 `output-style` 並不會自動載入；本次使用者明確要求或選取後才載入該 Skill 與必要參考，並保留原工作流的章節、證據、缺口及錯誤資訊。

## 2. 先 Dry-run 再安裝

```powershell
python .agents\skills\codebase-wiki\scripts\install-framework.py install --target C:\path\to\target --surface codex --guard-mode wiki-only --format json
python .agents\skills\codebase-wiki\scripts\install-framework.py install --target C:\path\to\target --surface codex --guard-mode wiki-only --apply --format json
```

將 `codex` 換成 `copilot` 即可安裝另一入口。Installer allowlist 只包含
`codebase-wiki` Skill。`install` 建立乾淨 starter；`upgrade` 保留既有
Wiki。只有沒有 `conflicts` 時才 apply，且不會自動刪除 legacy
`.codebase-wiki/`。

## 版本與下載

框架版號由根目錄 `VERSION` 唯一管理，使用穩定 `X.Y.Z`，Git tag 使用
`vX.Y.Z`。安裝或升級後，可在目標 Repo 的
`.agents/skills/codebase-wiki/VERSION` 查看已安裝版本。

Tag workflow 先要求版本化 Codex UAT manifest 和對應 Changelog SHA-256 通過 gate；validation 也要求
乾淨工作樹，並確認 checkout 對應 tag target（tag 尚未建立時以 `HEAD` 為 target），再執行完整
Python 3.11／3.14 release proof 與發布。通過後，GitHub Actions 會建立包含 Codex／Copilot
精簡 ZIP、`SHA256SUMS` 與 `update-manifest.json` 的 GitHub Release。未來
Extension 可比較本地版本與 manifest 版本，驗證 checksum 後呼叫 `upgrade`；
目前 Extension updater 尚未包含在框架內。完整 tag、發佈與 manifest 契約請看
`docs/operations/releases/README.md`。

## 3. 第一次 Ingest

先選擇明確範圍，要求 Agent 摘要後再寫入：

```text
請分析 src/orders。先摘要主要職責、公開介面、相依性、特殊分支、風險與 gaps；
確認證據足夠後建立或更新 wiki，補上 wikilinks、wiki/index.md 與 wiki/log.md。
```

驗收重點：

- 頁面只陳述 sources 能支持的事實；
- source paths 真實存在且相對 Repo root；
- 新頁面能從 `wiki/index.md` 導覽；
- `wiki/log.md` 只在尾端追加 `ingest` 條目；
- raw sources 沒有被修改。

Windows x64 若來源位置難以定位，可使用 `scripts/tgrep-search.py`；先讀 Wiki/index，
再以 wrapper 找候選位置，最後直接重讀目前 source。需要避免索引落後時使用 `--no-index`；
wrapper 不建立 `.tgrep/`、`index` 或 `serve`。

## 4. Wiki-first Query

```text
請先查 wiki，再必要時回溯 sources，說明訂單取消流程與失敗條件。
```

Agent 應先讀 `wiki/index.md` 與少量相關頁面。只有內容不足、stale 或矛盾時才讀 raw sources；Query 預設不寫檔。若結果具有長期價值、暴露 Wiki gap 或發現品質問題，會依 `.agents/skills/codebase-wiki/references/follow-up-actions.md` 提供最多三個後續選項與「暫不處理」；選項不會自動執行。

## 5. 常用工作流

| 工作流 | 使用時機 | 必要維護 |
| --- | --- | --- |
| Interactive / Batch Ingest | 新模組、第一次初始化 | pages + index + `ingest` log |
| Query | 找行為、位置、原因；必要時提供保存、更新或 Lint 選項 | 預設唯讀 |
| Lint | Wiki 品質與 coverage；報告後提供受 findings 支持的選項 | 先報告；修復後 `lint` log |
| Archaeology | Legacy、異常分支、歷史原因 | 預設唯讀 |
| Codebase audit | 全專案或指定入口的目前 source／設定／定向 Git history 靜態檢查，涵蓋 transaction、邏輯與變更一致性 | BUG、RISK、BIZ 報告、coverage、index、`synthesis` log；只回報模式零寫入 |
| ADR | 保存架構選擇 | decision + index + `adr` log |
| Synthesis | 保存跨模組分析 | synthesis + index + log |
| 功能盤點 | 從現行程式盤點功能和相依性 | 預設在對話列出覆蓋與缺口 |
| 視覺化 | 依據 Wiki 製作互動圖表 | 經驗證的圖表、伴隨頁與索引 |

完整提示詞與輸出契約位於 `docs/product/workflows/README.md`。
十類意圖涵蓋安裝與上述工作流。單一路徑和批次 Ingest 共用同一意圖。

## Codebase 健檢

使用 `/code-audit [scope]` 或 Codex 自然語言 recipe；省略範圍即檢查全專案，也可以指定
模組、route、command、job、event 或公開 API。Agent 先從目前 Codebase 的目錄、manifest、設定
與註冊處盤點入口，再沿「輸入 → 驗證／權限 → 業務處理 → 資料／狀態 → 輸出與失敗」追查，並
跨模組跟進共用呼叫；掃描範圍不由 Wiki 決定，只有遇到業務規則或政策語意缺口才查相關 Wiki。
交叉核對 transaction／connection、設定檔／鍵引用、邏輯／狀態契約與變更後 callers。再針對
相關路徑使用 host-native Git `log`／`show`／`blame` 讀取完整 commit 內文與 diff；不執行目標
程式或測試，也不使用 tgrep。

只有能證明可達觸發條件與具體錯誤結果，或違反明確規則時才列為確定 `BUG-*`；有具體技術依據
但缺少框架／部署／環境證據時列為 `RISK-*`；業務政策不明時列為 `BIZ-*`。相同根因合併，記錄
各入口 checked／partial／not checked、四類檢查狀態和具體缺口；明確健檢請求預設保存繁中
Synthesis report，並執行 `validate-code-audit.py`；說「只回報」則不寫 Wiki、index 或 log。
完整契約與驗收樣例見 [[code-audit]]。

## 業務知識頁面

以「依據取消訂單的程式與測試更新業務規則，先提供摘要」為例，Ingest 會先定位適用流程與條件。
可分別維護 `wiki/processes/`、`wiki/rules/` 與 `wiki/requirements/` 的頁面。規則與需求要連到適用流程，
需求頁以穩定的 `AC-*` 標示驗收條件。程式已實作的行為和業務已確認的政策分開標記。
確認寫入後保留 ID 和人工註記，同步索引與日誌。詳見 [[query-follow-ups-and-ingest]]。

## 6. Guard modes

- **wiki-only**：安裝預設，只允許寫入 `wiki/`；舊 `target` 名稱映射至此模式。
- **coexist**：一般 coding 與 Wiki 共存的工作階段，允許 Repo 內明確編輯並對非 Wiki
  路徑提供 audit context；不會擴張任務授權。
- **framework**：只用於本框架 Repo，可更新核准入口、schema、adapters、docs、
  samples、tests、tools 與 Wiki。

Guard 是 deterministic 防呆層，不取代 sandbox。若需求是修改目標專案程式碼，請改成一般 coding task，不要透過 Wiki 任務繞過限制。

Codex 的 `SessionStart`、`PreToolUse` 與 `PostToolUse` 以 session cwd 執行。
`.codex/hooks.json` 的 POSIX command 先以 `git rev-parse --show-toplevel` 找 Git root，
Windows `commandWindows` 則使用 PowerShell wrapper；兩者在非 Git target root 才回退
目前目錄。若看到 hook failure，先確認是從 Git tree 或非 Git 安裝 root 啟動，並檢查
canonical `.agents/skills/codebase-wiki/scripts/hooks/` 是否存在，不要先停用 guard/audit。

## 7. Deterministic checks

```powershell
python -m unittest discover -s tests -v
python .agents\skills\codebase-wiki\scripts\parity-check.py
python .agents\skills\codebase-wiki\scripts\validate-frontmatter.py wiki
python .agents\skills\codebase-wiki\scripts\check-stale.py wiki
python .agents\skills\codebase-wiki\scripts\validate-log.py wiki\log.md --repo-root .
python .agents\skills\codebase-wiki\scripts\wiki-stats.py wiki
python .agents\skills\codebase-wiki\scripts\lint-wiki.py wiki
python .agents\skills\codebase-wiki\scripts\rebuild-index.py wiki --check
python .agents\skills\codebase-wiki\scripts\scan-project.py --root . --format json
```

缺少 Git 資訊時，`check-stale.py` 仍可從檔案系統核對目錄來源。

Frontmatter 或 stale check 失敗時，先修復實際 path/schema 問題；不要以虛構 sources 或刪除 log 歷史規避檢查。

## 8. E2E 樣例

`samples/task-tracker/` 包含 `TaskItem`、Repository pattern、設定載入、狀態轉換、錯誤分支與 injected clock。依 `samples/README.md` 複製到暫存目錄後，可對五個情境執行隔離驗收；正式發版頻率為四個可寫入情境各 3 次，唯讀 Query 1 次。

這五項是 agent runtime 情境；pinned tgrep wrapper 的版本、digest、參數 allowlist、path
containment 與唯讀行為則由 `tests/tgrep/test_tgrep_search.py` 以 deterministic tests 驗證。

驗收不比較 Agent 文字是否完全相同，而是確認：

- 關鍵 domain behavior 有 Wiki/source evidence；
- index、wikilinks、frontmatter 與 append-only log 正確；
- Lint 沒有 Critical；
- raw source hashes 維持不變。
- 自然語言可不同，但每次 process invariants 相同。

## 9. 常見陷阱

- **直接對版本化 sample 執行 `--apply`**：先複製到暫存目錄。
- **把 Query 當成全文 source scan**：必須先查 Wiki。
- **把 tgrep 當成 Query fallback 或 evidence 本身**：tgrep 只在 Ingest／Archaeology
  作候選 locator，搜尋輸出必須由目前 source 直接讀取驗證。
- **要求 Query 連線即時資料庫**：Query 只讀 Wiki 與 Repo sources；需要目前資料庫狀態時標示 gap，不呼叫資料庫工具或 fallback。
- **遇到 conflicts 使用覆寫**：Installer 沒有 force；應人工合併。
- **修正 log 時重寫歷史**：`wiki/log.md` 永遠只能追加。

## 進一步閱讀

- 文件總覽：`docs/README.md`
- 架構與資料流：`docs/product/architecture/README.md`
- 安裝、升級與排錯：`docs/operations/setup/README.md`
- 十類意圖和雙平台用法見 `docs/product/workflows/README.md`。
- 本機 deterministic checks、tag-triggered release 與手動驗收：`docs/operations/validation/README.md`
- Codex 獨立手冊：`Codex.md`

## 相關頁面

- [[overview]] — 框架定位、產品結構與核心設計
- [[installer-and-upgrade]] — managed blocks、manifest 與 atomic apply
- [[archify-visualization]] — 十類圖表、來源追溯與單一 Wiki 交易
- [[platform-hooks-and-guards]] — 三種 guard mode 與跨平台 hook contract
- [[functional-exploration]] — 逐檔功能與入口盤點
- [[archify-visualization]] — 互動圖表與驗證
