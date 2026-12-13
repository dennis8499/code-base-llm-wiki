# Codebase LLM Wiki

> 讓 GitHub Copilot 或 OpenAI Codex 為任意 codebase 增量建構、查詢並維護可追溯的 Markdown 知識庫。

[![GitHub Copilot](https://img.shields.io/badge/GitHub%20Copilot-Supported-blue?logo=github)](https://github.com/features/copilot)
[![OpenAI Codex](https://img.shields.io/badge/OpenAI%20Codex-Supported-111827?logo=openai)](https://openai.com/codex/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python)](https://www.python.org/)
[![Obsidian Compatible](https://img.shields.io/badge/Obsidian-Compatible-7C3AED?logo=obsidian)](https://obsidian.md/)
[![Latest Release](https://img.shields.io/github/v/release/dennis8499/code-base-llm-wiki?display_name=tag&sort=semver)](https://github.com/dennis8499/code-base-llm-wiki/releases/latest)

Codebase LLM Wiki 是一套給 coding agents 使用的持久知識框架。Agent 會把已理解的模組、實體、模式、決策與操作經驗整理到 `wiki/`；一般查詢先讀 Wiki，Codebase audit 則先從目前 Codebase 盤點入口與呼叫路徑，只有遇到業務規則語意缺口才回查 Wiki。

它不是 RAG：不建立向量資料庫、不複製完整原始碼，也不要求常駐本機搜尋服務。Windows x64
另可用隨 Skill 提供的 tgrep 加速 Ingest／Archaeology 的來源探索；知識仍以可閱讀、可版本控制、
可交叉引用的 Markdown 持續累積。

對話、進度及新增或更新文件採用
[輸出風格路由](.agents/skills/codebase-wiki/SKILL.md#output-style)：預設保留原 Concise 規則；只有使用者明確要求或選取 `output-style` 時，才載入該 Skill 與本次必要參考。兩者均保留必要章節、證據、缺口及錯誤資訊。

---

## 快速開始

### 前置需求

- Git
- Python 3.11+
- GitHub Copilot Chat 或 OpenAI Codex，依使用入口選擇

Windows x64 的 Skill 內含 tgrep 1.0.5；tgrep 是選用的來源探索加速器，不是必要的常駐服務。

### 十分鐘試用

先用 [Task Tracker](samples/task-tracker/README.md) 的暫存副本練習。從框架根目錄開啟 PowerShell，預覽 Codex 安裝。使用 Copilot 時，把 `$surface` 改成 `copilot`。

```powershell
$demo = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
Copy-Item -LiteralPath samples\task-tracker -Destination $demo -Recurse
git -C $demo init -q
$surface = 'codex'
$installer = '.agents\skills\codebase-wiki\scripts\install-framework.py'
python -B $installer install --target $demo --surface $surface --format json
```

確認 `changes` 只涉及預期檔案且 `conflicts` 為空，再套用並檢查。`doctor.py` 只讀取專案，回報版本、入口、守衛設定、Wiki 與選用工具狀態。

```powershell
python -B $installer install --target $demo --surface $surface --apply --format json
python -B .agents\skills\codebase-wiki\scripts\doctor.py --root $demo
Write-Output $demo
```

診斷會核對三個 Hook 的註冊、實際生效的寫入模式和升級指紋。請另行確認主機信任與 Hook 啟用狀態。設定守衛時，將 `mode` 寫在 `[wiki_guard]` 區段內。遇到錯誤可依[診斷說明](docs/operations/setup/README.md#唯讀診斷)排查。

用選定的 Agent 開啟輸出的暫存目錄，在同一段對話依序操作。

1. **預覽**　「請用 Interactive Ingest 分析 `src/task_tracker/` 的建立和完成流程，先摘要，等我確認再寫入。」
2. **確認**　核對空標題及重複完成分支後回覆「確認寫入並同步索引」。檢查 `wiki/index.md` 有新連結、`wiki/log.md` 只多一筆 ingest。
3. **查詢**　「先查 Wiki，任務已完成時再次完成會發生什麼事？附來源，不寫檔。」應能找到拒絕重複完成的規則。
4. **增量更新與檢查**　「只補充 `config/` 內的預設期限和上限，先預覽差異。」確認後再要求「執行唯讀 Lint，列出缺口與需人工確認事項」。

### 三種常見用法

| 情境 | 可直接使用的請求 |
| --- | --- |
| 大型專案 | 先列出目前入口，針對訂單模組做分批 Ingest，列出未讀檔案與剩餘範圍。 |
| 新成員上手 | 先讀 Wiki，說明建立訂單到出貨的呼叫順序，標出還缺證據的步驟。 |
| BA／SA 交接 | 依已確認的流程整理 BA，再從需求追到 SA 的介面與驗收條件，保留待確認問題。 |

### 安裝 GitHub Copilot surface

先預覽，再明確套用：

```powershell
python .agents\skills\codebase-wiki\scripts\install-framework.py install --target C:\path\to\your-repo --surface copilot --guard-mode wiki-only --format json
python .agents\skills\codebase-wiki\scripts\install-framework.py install --target C:\path\to\your-repo --surface copilot --guard-mode wiki-only --apply --format json
```

### 安裝 OpenAI Codex surface

```powershell
python .agents\skills\codebase-wiki\scripts\install-framework.py install --target C:\path\to\your-repo --surface codex --guard-mode wiki-only --format json
python .agents\skills\codebase-wiki\scripts\install-framework.py install --target C:\path\to\your-repo --surface codex --guard-mode wiki-only --apply --format json
```

安裝器將僅本機變更列為 `preserved`。有既有基準時，雙方變更若已一致，只推進基準。
結果相異才列為 `conflicts`。Root instructions 只更新 managed marker block。
完整安裝、升級與排錯說明請看 [安裝手冊](docs/operations/setup/README.md)。

Installer 只發佈 `.agents/skills/codebase-wiki/`；同一工作目錄中的其他 Skills
不會外帶。`upgrade` 只同步 framework surface，既有 `wiki/` 保持不變。

### Interactive Wiki visualizations

When a user explicitly requests a diagram, Codebase LLM Wiki uses the pinned Archify v3.2.0 bundle to create one of ten native diagram types. The shared workflow records editable JSON, evidence-to-element mappings, original validation receipts, and an immutable HTML run under `wiki/visualizations/`; a stable Synthesis page links the latest run. Publishing requires Archify validate, deliver, strict check, and browser-check to pass, followed by a snapshot-checked Wiki transaction. No package installation or update download is needed.

### tgrep 來源探索

Windows x64 的 Ingest 與 Code Archaeology 可使用共用 wrapper：

```powershell
python .agents\skills\codebase-wiki\scripts\tgrep-search.py `
  --root . --path src --fixed --files-only --pattern "PaymentService"
```

Wrapper 只執行搜尋，不建立 `index` 或 `serve`；有既有 tgrep index/server 時可直接使用，
否則由 tgrep full scan。索引可能落後於檔案變更，需使用 `--no-index` 並直接重新讀 source
才能確認最新證據。`Query` 不使用 tgrep，仍遵守 Wiki-first 與無 CLI fallback 契約。
手動建立 index/server 時，請將 `.tgrep/` 保持在 target repo 的 Git ignore 中。

---

## 資源與寫入一致性

本機 Git 證據使用 `offline-git.py`，預設 30 秒／8 MiB，缺物件保持缺口，不會 lazy fetch。
Scanner 保留完整安全來源列舉，輸入預算超限標為 blocked；NotebookLM 共用單輪讀取，提交前
重新核對全部來源、Wiki 與設定。Wiki 頁面、index 與日誌透過 `wiki-write.py` 的單一 writer／CAS
一起提交，保留人工內容與 append-only 日誌；tgrep 也有時間與輸出上限。細節與操作見
[資源及交易契約](.agents/skills/codebase-wiki/references/resource-safety.md)。

## 目錄

- [快速開始](#快速開始)
- [十分鐘試用](#十分鐘試用)
- [專案結構](#專案結構)
- [核心組成](#核心組成)
- [主要特色](#主要特色)
- [版本與下載](#版本與下載)
- [操作方式](#操作方式)
- [E2E 驗證樣例](#e2e-驗證樣例)
- [文件索引](#文件索引)
- [相容性與設計邊界](#相容性與設計邊界)

---

## 專案結構

```text
code-base-llm-wiki/
├── .agents/skills/codebase-wiki/  # Copilot/Codex 共用 Skill、規格、模板、腳本與 tgrep
├── .codex/                        # Codex hooks 與設定
├── .github/                       # Copilot VS Code prompts、hooks 與 instructions
├── docs/                          # 產品文件、操作文件與歷史材料
│   ├── README.md                  # 文件入口與建議閱讀順序
│   ├── product/                   # 架構與使用者工作流
│   │   ├── architecture/          # 元件、資料流與安全邊界
│   │   └── workflows/             # 使用者意圖與工作流契約
│   ├── operations/                # 安裝、驗證與發布
│   │   ├── setup/                 # 安裝、升級與平台設定
│   │   ├── validation/            # deterministic checks 與 E2E 驗收
│   │   └── releases/              # 版本、發布資產與更新契約
│   └── history/                   # 上游 attribution 與產品變更摘要
├── samples/task-tracker/          # 可操作的無第三方依賴 E2E 樣例
├── tests/                         # 依責任分組的 contract、installer、tgrep、Wiki 與產品測試
│   ├── contracts/                 # 公開 contract 與 repository shape
│   ├── installer/                 # Copilot／Codex installer surface
│   ├── notebooklm/                # NotebookLM exporter 與 acceptance
│   ├── release/                   # Release builder
│   ├── samples/                   # E2E sample contract
│   ├── tgrep/                      # pinned tgrep wrapper 與唯讀邊界
│   └── wiki/                      # Wiki quality、hooks 與 provenance
├── tools/release.py               # Release asset 與更新 manifest builder
├── wiki/                          # 持久 Markdown 知識庫與活動紀錄
├── .notebooklm/                   # 本地產生的 NotebookLM source pack（預設忽略）
├── AGENTS.md                      # Codex 專案規則與安全邊界
├── Codex.md                       # 可隨 Codex surface 安裝的獨立操作手冊
├── VERSION                        # 唯一產品版號來源
├── ChangeLog.md                   # 版本變更紀錄
└── README.md                      # 本頁：專案導覽與快速開始
```

Pinned wrapper regression tests are located at `tests/tgrep/test_tgrep_search.py`; the tree above abbreviates that path as `tgrep/`.

文件總覽請先參閱 [docs/README.md](docs/README.md)；詳細元件關係與資料流請參閱
[架構文件](docs/product/architecture/README.md)。

---

## 核心組成

### 三層模型

| 層 | 位置 | 責任 |
| --- | --- | --- |
| Raw Sources | 目標 codebase 的原始碼、設定與既有文件 | Wiki 任務中唯讀 |
| Wiki | `wiki/` | Agent 產生與維護的持久知識 |
| Schema | `.agents/`、`.github/`、`.codex/`、`AGENTS.md` | 工作流、規格、guard 與平台入口 |

```mermaid
flowchart LR
    Source[Raw Sources\n唯讀] -->|必要時查證| Agent[Copilot / Codex\nWiki workflows]
    Wiki[wiki/\n持久 Markdown] -->|Wiki-first| Agent
    Source -->|Codebase audit：入口與呼叫路徑優先| Agent
    Agent -->|Ingest / ADR / Synthesis / BA / SA / SD| Wiki
    Agent -->|NotebookLM export| Pack[.notebooklm/\nlocal source pack]
    Schema[Schema\nRules + Skills + Hooks] --> Agent
```

### 雙平台入口

| 能力 | GitHub Copilot | OpenAI Codex |
| --- | --- | --- |
| 全域規則 | `.github/copilot-instructions.md` | `AGENTS.md` |
| 共用流程 | `.agents/skills/codebase-wiki/` | `.agents/skills/codebase-wiki/` |
| 使用者入口 | VS Code：`.github/prompts/*.prompt.md`；其他 hosts：共用 Skill／自然語言 | `Codex.md` 自然語言 recipes |
| Hooks | `.github/hooks/` | `.codex/hooks.json` |
| 輸出 | `wiki/` | `wiki/` |

兩個入口維持十五個使用者意圖群組、十五個 machine operations 與相同安全邊界；
工作由目前 Agent 透過共用 Skill 與平台入口完成。

Copilot prompt files 是 VS Code 本機 Agent 入口，不是 GitHub Copilot coding agent
或其他 hosts 的通用入口；其他 hosts 直接使用 `.agents/skills/codebase-wiki/`。
雙平台的驗收範圍與實跑狀態見[驗證手冊](docs/operations/validation/README.md)。

---

## 主要特色

- **Wiki-first**：Query 與一般 Wiki 知識工作流先讀 `wiki/index.md` 與相關頁面，再按需回溯 sources；
  Codebase audit 先從目前 Codebase 盤點入口，Wiki 只補充業務規則缺口。
- **來源可追溯**：`sources` 保存 raw paths、`derived_from` 保存 Wiki 關係，
  `source_digest` 偵測同日內容變更。
- **來源探索加速**：Windows x64 以 Skill 內部 wrapper 使用固定版本 tgrep；只作 Ingest／
  Archaeology 的候選定位，索引不存在時安全 full scan，其他平台使用原有搜尋方式。
- **增量維護**：透過 `wiki/index.md`、wikilinks 與 append-only `wiki/log.md` 累積知識。
- **雙入口同權**：Copilot 與 Codex 共用 intent、規格、模板與驗收契約。
- **Codebase 健檢**：先用共用 `scan-project.py` 盤點指定 root 下的所有自有來源、CI/CD、IaC、scripts、tools、bin、巢狀 repository 與入口候選，再追查呼叫路徑，交叉核對 transaction、設定引用、邏輯／狀態與定向 Git history；Wiki 只補充業務規則語意缺口。把有可達性與來源證據的 BUG、技術風險和需業務確認的疑點分列，保留逐檔與逐入口覆蓋，不執行目標程式或測試。
- **BA → SA → SD 標準對齊文件**：三份繁中 Markdown 可獨立產出，以穩定 ID
  建立追溯；證據不足仍保留章節與具體 Gap，不宣稱 ISO／IEEE conformance。
- **後續操作建議**：高價值 Query 與 Lint findings 會以有界文字選項提示 Synthesis、重新 Ingest 或 Lint；不會自動寫入或切換工作流。
- **安全邊界**：`wiki-only` 安全專用、`coexist` 一般開發共存、`framework`
  框架維護；舊 `target` 是 `wiki-only` alias。
- **BA 可行性驗證**。指定一份 Markdown 需求文件，由 Python 標準庫檢查有限規則、狀態和可重播反例，再唯讀比對目前程式。預設在對話回報問題與改善建議。 [BA 驗證流程](.agents/skills/codebase-wiki/references/ba-verification-workflow.md)
- **零第三方依賴 installer**：contract v8 提供 managed blocks、fingerprint
  manifest、動態 starter 日期與 staging/rollback。
- **單一 Hook 實作**：兩平台設定共用 Skill 下的 canonical hooks。
- **NotebookLM 現況 BA／SA 知識包**：每次重掃安全 Codebase，以程式碼優先處理來源衝突，
  為每個 capability 產生互連的 BA／SA；流程會沿入口追到呼叫鏈，保留條件、資料／狀態、
  結果與失敗分支；共用 scanner snapshot 與 schema-v2 逐檔 coverage 會記錄 hash、分類、功能流程關聯與理由，並在實際上傳 bytes 檢查規則正文是否存在。一次確認後自動完成 readiness，
  透過雙識別碼、DLP masking、容量檢查與 stable source mapping 保持可驗證；這不等於已驗證
  NotebookLM 生成式問答。
- **可驗證**：以 Python 3.11/3.14 在隔離 worktree 執行 unit、compile、parity、
  frontmatter、digest freshness、log/index 與唯讀 lint；推送版本 tag 後，
  `.github/workflows/release.yml` 會在相同矩陣重新驗證並發布 Codex／Copilot 精簡 Release assets。

---

## 版本與下載

產品版號唯一來源是根目錄的 `VERSION`。Installer 會把目前版本保存到目標 Repo 的
`.agents/skills/codebase-wiki/VERSION`。Installer contract 版本見
[capabilities.json](.agents/skills/codebase-wiki/capabilities.json)。

本 Repo 採用 MIT License。已公開版本請見 GitHub Releases；版本 tag 必須與根目錄
`VERSION` 完全相符，`.github/workflows/release.yml` 才會完成 validation、build 與
GitHub Release publish。這個 framework-only workflow 不會被 installer 安裝到 target repository。

最新版本與下載：

- [查看所有 GitHub Releases](https://github.com/dennis8499/code-base-llm-wiki/releases)
- [下載 Codex ZIP](https://github.com/dennis8499/code-base-llm-wiki/releases/latest/download/codebase-llm-wiki-codex.zip)
- [下載 GitHub Copilot ZIP](https://github.com/dennis8499/code-base-llm-wiki/releases/latest/download/codebase-llm-wiki-copilot.zip)
- [下載更新 manifest](https://github.com/dennis8499/code-base-llm-wiki/releases/latest/download/update-manifest.json)

兩個 ZIP 分別是精簡的 Codex 與 GitHub Copilot 安裝包，包含共用 Skill、installer、
Wiki starter、固定 tgrep／Archify bundles 與單一平台 adapter。解壓後使用對應的
`--surface codex` 或 `--surface copilot` 執行 installer；選錯平台包會在寫入前失敗。
未來 Extension 可讀取 update manifest、比較本地版本、驗證 SHA-256，再呼叫
`upgrade`；本 Repo 目前不包含 updater。

完整發佈流程請參閱 [版本、發佈與更新契約](docs/operations/releases/README.md)。

---

## 操作方式

### GitHub Copilot

1. 在 VS Code 開啟已安裝框架的目標 Repo。
2. 進入 Copilot Chat 的 Agent 模式。
3. 使用自然語言，或在 VS Code 選擇 `.github/prompts/` 提供的 prompt。
4. 例如輸入：`請先查 wiki，再必要時回溯 sources，說明訂單取消流程。`

在 GitHub Copilot coding agent 或其他不支援 VS Code prompt files 的 host，請直接
以自然語言觸發 `.agents/skills/codebase-wiki/`，不要假設 `.github/prompts/`
會被載入。

### OpenAI Codex

Codex 直接讀取 `AGENTS.md` 與 `$codebase-wiki`。例如：

```text
請依照 AGENTS.md 的 Interactive Ingest 流程分析 src/orders，
先摘要職責、相依性與風險，再更新 wiki/index.md 與 wiki/log.md。
```

Codex 的 hooks、recipes 與排錯方式保留在可獨立安裝的 [Codex.md](Codex.md)。

對目前程式做靜態健檢，可輸入「對訂單入口做程式健檢，只回報」。
要建立本機 NotebookLM 來源包，可輸入「預覽全專案的 NotebookLM 現況 BA／SA 匯出」。
PDF、Word 和 Excel 文件會列為未解析的資料，若要納入分析請提供 UTF-8 文字版本。必要文字來源無法讀取或超過掃描預算時，匯出會停止並保留原有來源包。
兩者的授權與產物見[工作流手冊](docs/product/workflows/README.md)。

---

## E2E 驗證樣例

`samples/task-tracker/` 是一個只使用 Python 標準函式庫的 Task Tracker。它包含 entity、repository abstraction、service 狀態轉換、設定載入、例外分支與 injected clock，可驗證 Interactive/Batch Ingest、Query、Lint 與 Archaeology 五項 active 流程。

`tests/fixtures/code-audit/` 提供靜態健檢驗收場景，涵蓋共用根因、多入口、交易／設定／邏輯矛盾、
Git commit 意圖與 diff、待確認技術條件與政策、上游防護及動態入口缺口；它是唯讀分析樣例，不執行
目標程式。持久化報告可用 `validate-code-audit.py` 檢查摘要計數、finding IDs、來源與 Git history
欄位是否一致，也會在 `audit_report_version: 4` 報告中依 `scan_profile` 重跑 shared scanner，驗證
scanner snapshot、完整逐檔處置、category／disposition、功能／入口關聯與重跑計數；它不執行 target
code，也不是外部分析器。沒有版本標記的既有報告維持 legacy 驗證相容性，v3、v4 都必須提供 `scan_profile`。
缺少設定時應核對原始範圍、重新掃描及驗證，重跑 Audit 時採用 v4。

為避免把框架檔案寫進版本化樣例，請先複製樣例到暫存目錄，再安裝任一 surface。完整步驟與預期結果請看 [samples/README.md](samples/README.md)。

---

## 文件索引

| 文件 | 說明 |
| --- | --- |
| [文件總覽](docs/README.md) | 文件分類、建議閱讀順序與框架 Repo 邊界 |
| [架構與資料流](docs/product/architecture/README.md) | 三層模型、雙入口、Hooks、Installer 與安全邊界 |
| [安裝與升級](docs/operations/setup/README.md) | 前置需求、兩種 surface、guard mode、相容性與排錯 |
| [工作流手冊](docs/product/workflows/README.md) | 十五類意圖、平台對照與輸出契約 |
| [驗證手冊](docs/operations/validation/README.md) | 本機 deterministic checks、E2E 驗收與發佈前清單 |
| [版本、發佈與更新契約](docs/operations/releases/README.md) | SemVer、GitHub Release、下載資產與 Extension manifest |
| [Codex.md](Codex.md) | Codex 安裝後仍可使用的獨立操作手冊 |
| [ChangeLog.md](ChangeLog.md) | 框架重要變更 |
| [歷史方法論](docs/history/llm-wiki.md) | 上游概念的 attribution、原創摘要與權威來源連結 |

---

## 相容性與設計邊界

| 環境 | 狀態 | 備註 |
| --- | --- | --- |
| Windows / PowerShell | 支援 | Installer 與 scripts 使用 Python 3.11+ |
| macOS / Linux | 支援 | 使用對應的路徑語法執行相同 Python commands |
| GitHub Copilot | `static-compatible / runtime-unverified` | VS Code 使用 prompts，其他 hosts 使用共用 Skill |
| OpenAI Codex | `static-compatible / runtime-unverified` | 支援自然語言與 `$codebase-wiki` |
| Obsidian | 相容 | Wiki 使用 `[[wikilink]]` |
| NotebookLM Enterprise | 支援完整 codebase 的現況 BA／SA 整理與離線匯出 | 一次確認、每功能 BA／SA、完整映射、DLP、schema v6 與 Google 官方治理清單；不含雲端 API |

本框架不提供 RAG、向量資料庫、必要的常駐搜尋服務、MCP 搜尋服務、NotebookLM 雲端上傳 API 或自動修改 raw sources。
隨 Skill 發佈的 Windows x64 tgrep 只供 Ingest／Archaeology 來源探索，並透過唯讀 wrapper 限制範圍。
NotebookLM export 產生的是本地 `.notebooklm/`；其中只有 `sources/*.md` 是可供 NotebookLM
手動上傳的 Markdown source，`query-index` 是 bounded router，不是常駐搜尋引擎。
Wiki Query 不連線即時資料庫，也不呼叫 tgrep、資料庫工具或 fallback；
Repo 內的 `.sql`、migration 與 schema 仍可作為唯讀 source evidence。

本 Repo 採用 MIT License，請參閱 [`LICENSE`](LICENSE)。
根目錄 `LICENSE` 對應本框架；隨 Skill 發佈的 tgrep 1.0.5 使用獨立 MIT 授權，完整聲明見
[`tgrep LICENSE`](.agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt)，並隨兩種平台安裝包一併安裝。
