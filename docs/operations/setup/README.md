# 安裝、升級與平台設定

本文件涵蓋 Codebase LLM Wiki 的兩種安裝 surface、guard mode、升級與常見問題。架構背景請看 [架構文件](../../product/architecture/README.md)。

## 前置需求

- Git
- Python 3.11 或更新版本
- 欲使用 Copilot surface：VS Code 與 GitHub Copilot Chat
- 欲使用 Codex surface：OpenAI Codex CLI、IDE extension、App 或 Cloud task

Installer 不需要 PyYAML、Node.js、資料庫、向量模型或其他第三方套件。

Windows x64 的共用 Skill 另隨附固定版本的 tgrep 1.0.5，僅作 Ingest 與 Code
Archaeology 的選用來源定位器；macOS/Linux 或其他主機維持 host-native source
exploration。tgrep 不是安裝必要條件，也不是常駐服務。

目標專案的 `wiki/` 由共用 Skill 內的乾淨 starter 建立；框架 Repo 自己的 Wiki pages 與活動歷史不會被複製。
Installer allowlist 只包含 `.agents/skills/codebase-wiki/`，不會複製同一
工作目錄中的其他個人或 workspace Skills。

共用 Skill 會遞迴安裝 `scripts/tgrep-search.py`、`bin/tgrep-manifest.json`、
`bin/windows-x64/tgrep.exe` 與相鄰的 `bin/windows-x64/LICENSE.txt`；Copilot 與 Codex
兩個 surface 使用同一份 wrapper、manifest、binary 及 MIT 授權聲明。Installer 不會替
target repo 建立或管理 tgrep index/server。

### tgrep 來源探索

Windows x64 在 Ingest 與 Code Archaeology 中可透過共用 wrapper 找候選檔案、symbol、
import 或 export；搜尋結果只提供 locator，形成 evidence claim 前必須直接重新讀取目前
source。wrapper 只接受明列的固定字串、大小寫、檔名、glob、type、context、JSON 與
`--no-index` 參數，會以 `--` 隔離 pattern，並拒絕離開明確 `--root` 的路徑。

```powershell
python .agents\skills\codebase-wiki\scripts\tgrep-search.py `
  --root . --path src --fixed --files-only --pattern "PaymentService"
```

有既有 tgrep index/server 時可直接使用；沒有索引時由 tgrep full scan。索引可能過時時
使用 `--no-index`。wrapper 不會執行 `index` 或 `serve`，也不會建立 `.tgrep/`；若主機
不是 Windows x64 或 bundle 驗證失敗，回傳受控 unavailable 狀態並改用 host-native
read/search。tgrep 的 `0`、`1`、`2` 分別保留為命中、無命中、錯誤。

## Dry-run 優先

所有安裝與升級都先執行 dry-run。Contract v8 JSON 回應包含 `managed`、
`changes`、`preserved`、`conflicts`、`obsolete_paths` 與 `applied`；只有
`--apply` 且 `conflicts` 為空時才以 staged atomic write 套用。Installer 會留下
active/committed transaction journal；若程序在替換窗口終止，下一次 apply 會先恢復
原檔並清理暫存 stage/backup。同一 target 的並行 apply 會由 sibling transaction lock
序列化；若已有程序持鎖，後來的寫入會 fail closed，不會覆蓋前一個 journal。
Windows stage 會繼承 target parent ACL，避免 Python 3.13+ 的 owner-only temporary
directory DACL 被安裝檔保留，導致 Codex sandbox account 無法讀取已安裝 surface。

### GitHub Copilot surface

PowerShell：

```powershell
python .agents\skills\codebase-wiki\scripts\install-framework.py install --target C:\path\to\target --surface copilot --guard-mode wiki-only --format json
python .agents\skills\codebase-wiki\scripts\install-framework.py install --target C:\path\to\target --surface copilot --guard-mode wiki-only --apply --format json
```

macOS / Linux：

```bash
python3 .agents/skills/codebase-wiki/scripts/install-framework.py install --target /path/to/target --surface copilot --guard-mode wiki-only --format json
python3 .agents/skills/codebase-wiki/scripts/install-framework.py install --target /path/to/target --surface copilot --guard-mode wiki-only --apply --format json
```

Copilot surface 安裝 `AGENTS.md`、`.agents/`、`.github/` 與 `wiki/`，不安裝 `.codex/` 或 `Codex.md`。

### OpenAI Codex surface

PowerShell：

```powershell
python .agents\skills\codebase-wiki\scripts\install-framework.py install --target C:\path\to\target --surface codex --guard-mode wiki-only --format json
python .agents\skills\codebase-wiki\scripts\install-framework.py install --target C:\path\to\target --surface codex --guard-mode wiki-only --apply --format json
```

macOS / Linux：

```bash
python3 .agents/skills/codebase-wiki/scripts/install-framework.py install --target /path/to/target --surface codex --guard-mode wiki-only --format json
python3 .agents/skills/codebase-wiki/scripts/install-framework.py install --target /path/to/target --surface codex --guard-mode wiki-only --apply --format json
```

Codex surface 安裝 `AGENTS.md`、`Codex.md`、`.agents/`、`.codex/` 與 `wiki/`，不安裝 `.github/`。

## Guard mode

| Mode | 使用位置 | 允許的 Wiki 任務寫入 |
| --- | --- | --- |
| `wiki-only` | 安裝框架的安全預設 | 僅 `wiki/` |
| `coexist` | 一般 coding 與 Wiki 共存 | Repo 內明確 edit；非 Wiki path 回傳 audit context |
| `framework` | Codebase LLM Wiki 框架 Repo 本身 | Wiki、schema、adapters、docs、samples、tests、tools 與核准 root files |

Installer 預設把 framework 設定轉成 `wiki-only`；舊 `target` 值會相容映射至
`wiki-only`。需要同一工作階段進行正常 coding 時，安裝時明確選擇
`--guard-mode coexist`。任何 mode 都不會改變 Wiki task 的 raw-source 唯讀規則。

## 升級

將 `install` 改成 `upgrade`，仍先 dry-run：

```powershell
python .agents\skills\codebase-wiki\scripts\install-framework.py upgrade --target C:\path\to\target --surface codex --guard-mode wiki-only --format json
```

- `.agents/skills/codebase-wiki/install-state.json` 保存 upstream fingerprints。
- Upstream-only 變更自動更新；user-only 變更列為 `preserved`。
- 有原始基準時，雙方同時修改且結果相同只更新狀態檔，受管文件以 marker 內的指紋比較。結果不同列入 `conflicts`，整次 apply 停止。
- `AGENTS.md` 與 Copilot instructions 只更新 managed marker block，保留其餘內容。
- `upgrade` 只規劃 framework surface，既有 `wiki/` 不參與 conflict
  判斷且保持 byte-for-byte 不變。
- tgrep wrapper、manifest 與 binary 屬共用 Skill 的受管檔案；upgrade 會依 upstream
  fingerprint 更新它們，但不會建立 target 的 `.tgrep/` index/server 或改寫 Wiki。
- Installer 不提供 `--force`。中斷後下一次套用會先檢查 v2 交易日誌、備份、寫入前後的完整檔案雜湊。偵測到後續編輯或舊版 active v1 交易時停止，保留 journal、stage 與 backup。先另存現況和備份，再逐檔比對並解決衝突。勿直接刪除這些復原資料。已提交的 v1 交易可完成清理。
- `.codebase-wiki/` 只會出現在 `obsolete_paths`；確認沒有人工內容後由維護者另行處理。

## 唯讀診斷

在目標根目錄執行 `python -B .agents/skills/codebase-wiki/scripts/doctor.py --root . --format json`，文字版省略 `--format json`。退出碼 0 表示必要的機械檢查通過，1 表示有警告，2 表示錯誤。依每項 `action` 排查。若看見 `index` 警告，先用 `rebuild-index.py wiki --stdout` 預覽，實際寫入只接受標準 `wiki` 目錄。在子目錄執行時可用 `../wiki`。途中經過符號連結或 junction 時，即使後面接 `..` 也會拒絕寫入。`--check` 與 `--stdout` 可讀取其他目錄。

框架根目錄檢查兩個入口。安裝後按 `install-state.json` 核對所選入口、版本與 `wiki_guard.mode`。診斷會檢查 frontmatter、來源、日誌、連結與索引，另提示 Windows x64 的 tgrep、圖表用 Node.js 和 host 信任狀態。啟用權限及內容語意仍需人工核對。

### 診斷結果排查

- `installation` 會檢查 `files` 的結構、必要基準、類別與 SHA-256。升級後不要求起始 Wiki 的指紋。基準記錄的是上游內容，本機修改與受管區塊外的筆記可以保留。`wiki-write.py` 與 `wiki_transaction.py` 兩個檔案及其基準均須存在。若指紋遺失或損壞，先備份狀態檔及本機修改，核對原安裝版本，再預覽升級。診斷不會重建指紋。
- `codex` 和 `copilot` 會檢查工作階段開始、寫入前和寫入後的事件、匹配條件、平台命令與腳本檔案。診斷比對隨框架附帶的命令格式，允許另外註冊使用者的 Hook。自訂的等效命令可能需要人工核對。診斷不會執行目標的 Hook。請在 `[wiki_guard]` 區段明確設定 `mode = "wiki-only"` 或 `mode = "coexist"`。舊值 `target` 等同 `wiki-only`。點號寫法、重複鍵、缺少模式及無效 TOML 會回退至 `wiki-only` 並回報錯誤。
- 若安裝版 Doctor 回報 `hooks/common.py` 遺失或無法載入，JSON 仍會列出平台、錯誤與建議處置，退出碼為 2。請從完整套件預覽相同平台的升級，確認變更及衝突。從框架檢查外部目標時，只檢查目標檔案與設定，解析規則取自診斷工具本身。
- `git` 只在目標本身是 Git 工作樹根目錄時使用歷史。獨立目錄及位於其他儲存庫內的子專案改用檔案系統檢查。`--root tests/..` 可回到上層，路徑中有符號連結或 junction 時會拒絕。
- `frontmatter` 錯誤的 `detail.issues` 會列出頁面與欄位。請依照欄位規格修改，例如將空白的 `type` 改為單一有效的頁面類型，再重跑診斷。

## 平台啟用

### GitHub Copilot

1. 以 VS Code 開啟目標 Repo。
2. 確認 Copilot Chat 可使用 Agent mode 與 repository custom instructions。
3. 依 VS Code 信任流程允許專案 hooks。
4. 使用自然語言或 `.github/prompts/` 的 prompts。

`.github/prompts/` 只屬於 VS Code 本機 Agent host。GitHub Copilot coding agent
或其他 Copilot hosts 應以自然語言使用 `.agents/skills/codebase-wiki/`；不要把
prompt files 當成跨 host API。保留的 prompts 使用 VS Code built-in `agent`
metadata；框架不安裝 Repo-local Wiki agent profiles。

### OpenAI Codex

1. 以 Codex 開啟目標 Repo，確認 `AGENTS.md` 被讀取。
2. 確認 `.agents/skills/codebase-wiki/SKILL.md` 可被發現。
3. 在 `/hooks` 或產品對應介面信任 project-local hooks。
4. 需要完整 recipes 時閱讀根目錄 `Codex.md`。

## NotebookLM Enterprise source pack

NotebookLM export 是服務 BA 與 SA 的離線產出流程，不需要 API credentials，也不會由
installer 自動啟用或上傳檔案。從 Repo root 先執行唯讀 discovery preflight：

```powershell
python .agents\skills\codebase-wiki\scripts\export-notebooklm.py `
  --root . --preflight --format json
```

Agent 掃描完整安全 UTF-8 repo text（包含 behavioral tests、README、規格與註解），盤點
FR/AC、actor、流程、規則、詞彙、證據狀態與 gaps。預覽必須列出 inventory、每功能 BA／SA
coverage、待分析內容、容量與未驗證事項；即使沒有警告也要等待一次確認。確認後補齊
catalogs、完整 file disposition ledger 與每個 `cap-*` 的 BA／SA 配對，記錄 analyzed discovery
ID，再自動執行 readiness `--preflight` 與 apply：

```powershell
python .agents\skills\codebase-wiki\scripts\export-notebooklm.py `
  --root . --apply --discovery-id <confirmed-discovery-id> `
  --preflight-id <readiness-id> --output .notebooklm --format json
```

Exporter 產生完整 `.notebooklm/documents/{cap}-ba.md`／`-sa.md`、只供上傳的
`.notebooklm/sources/*.md`（包含 `query-index.md`、`project-map.md` 與
`shared-business-context.md`）、schema v6 `.notebooklm/manifest.json`、
`.notebooklm/upload-plan.md`、`.notebooklm/README.md` 與 local-only
`.notebooklm/governance.md`。Raw source/config 不會直接進入 pack；documents 與 sources
的 DLP finding 先遮罩，residual 有命中才阻擋。
只把 `.notebooklm/sources/*.md` 手動加入企業版 Notebook；再次執行時仍會全量重掃專案與增量
更新 Wiki，再依 upload plan 處理新增、變更與刪除，`unchanged` 不需重新上傳。
`.notebooklm/` 預設被 Git 忽略；若需調整 Workspace tier 或 analysis scope，可將
`.agents/skills/codebase-wiki/assets/notebooklm.toml` 複製為 Repo root 的
`notebooklm.toml` 後修改。

## 常見問題

### 回報 conflicts

先閱讀 JSON 中的精確路徑。`preserved` 是安全保留的 user-only 變更；只有
`conflicts` 需要人工合併，完成後重新 dry-run。

### Hooks 沒有執行

- 確認 Python 可用。
- 確認平台已信任 project-local hooks。
- Codex 檢查 `.codex/config.toml` 的 hooks feature。
- Copilot 檢查 `.github/hooks/` 設定與 VS Code 支援版本。
- 修改設定後重啟平台工作階段。
- Codex 從 Git 子目錄啟動時，確認 `.codex/hooks.json` 能以
  `git rev-parse --show-toplevel` 找到 canonical scripts；非 Git 安裝 root 才回退
  session cwd。

### Write guard 阻擋變更

- `wiki-only` 的 Wiki 任務只能寫 `wiki/`，這通常是正確行為。
- 若一般 coding 與 Wiki 必須共存，重新安裝／升級並明確選擇 `coexist`。
- 框架 Repo 維護才使用 `framework` mode。
- 若需求是修改應用程式原始碼，請結束 Wiki 任務並改成一般 coding task。

### Skill 沒有觸發

- 確認 `.agents/skills/codebase-wiki/SKILL.md` 存在。
- Codex 可明確輸入 `$codebase-wiki`。
- Copilot 可使用自然語言，或在 VS Code 選擇對應的 prompt。
- 新增 skill 後重新開啟工作階段。

## 安裝後驗證

從目標 Repo 根目錄執行[共用安裝流程的唯讀檢查](../../../.agents/skills/codebase-wiki/references/install-workflow.md#verify-an-installed-target)，核對選定平台的入口與 Wiki。框架 Repo 的雙平台 parity 和其他發版檢查見[驗證手冊](../validation/README.md)。
