# 本機驗證與發佈前檢查

框架維護者必須在乾淨、隔離的 Git worktree 執行 deterministic checks；公開發版則由
`.github/workflows/release.yml` 在推送版本 tag 時提升已驗證產物。PR、main、手動與 reusable workflow
在 Windows runner 執行 Python 3.11／3.14 validation；tag 只有在同 SHA 的完整 main proof 與 14 天內有效 artifacts
都通過驗證時才重用，否則執行完整 Windows 矩陣。
兩個平台 ZIP、manifest、checksum 只建置一次，publish 核對後提升原始位元組；詳細契約見
[版本、發佈與更新契約](../releases/README.md)。

## 驗證狀態用語

| 平台 | 可宣告狀態 | 判定方式 |
| --- | --- | --- |
| GitHub Copilot | `static-compatible / runtime-unverified` | 靜態驗證涵蓋入口、內建 agent 設定與共用工作流 |
| OpenAI Codex | `static-compatible / runtime-unverified` | 靜態驗證涵蓋入口、安裝器與 deterministic checks |

Copilot runtime 沒有可用驗收環境，狀態固定停在 `static-compatible / runtime-unverified`；
靜態契約結果不代表 Copilot host runtime 已驗證。每次正式發版前都必須完成下方的 Codex
host UAT 並通過本頁 deterministic checks 與 release readiness；Codex UAT 缺少證據或任一
情境失敗時不得推送 tag。修復後須對受影響情境重新執行完整指定次數。

## 平台支援與 best-effort 檢查

正式支援平台為 Windows x64。macOS／Linux 未承諾支援，也不納入 CI 或正式發版驗證；
維護者可自行嘗試下列 best-effort 命令，但結果不能作為正式平台支援證據。

```sh
python3 -X utf8 -B -m unittest -v tests.installer.test_doctor tests.contracts.test_project_scanner tests.installer.test_analysis_removal
```

掃描整合測試先解析暫存目錄的實際路徑，保留 Ingest 對連結邊界的限制。測試子程序各自以
`-X utf8` 啟動。Windows 可用 CP950 和包含中文的暫存路徑驗證 JSON 中的專案根目錄，
並確認錯置設定時收到包含欄位名稱的錯誤訊息。

兩個 adapter 各自在 Windows 暫存的 Task Tracker 驗證預覽、套用、升級、唯讀診斷和設定漂移。另驗證入口識別碼、未讀來源、復原及自訂索引路徑。以符號連結模擬暫存目錄上層的別名時，記錄為等效路徑測試，不代表 macOS/Linux 原生支援。這些測試不會啟動 Agent host。五項互動驗收的證據格式見 [樣例](../../../samples/README.md)。

測試會直接從隔離目標啟動已安裝的 Doctor，確認缺少 Hook 共用模組、Wiki 寫入核心或必要指紋時仍會回報 JSON 錯誤，並比對診斷前後的檔案雜湊。索引測試從不同工作目錄寫入標準 `wiki`，驗證人工內容、單筆日誌及路徑中的連結。模擬連結與實際檔案系統測試分開記錄。若 Windows junction 或權限繼承測試受阻，請在同一環境分別重跑基準與候選版本，保留失敗或略過的原因。

## Deterministic checks

從 Repo root 以 Python 3.11 與 3.14 各執行一次：

```powershell
python -m unittest discover -s tests -v
python tools/validate_release.py --format json
```

預設單元測試會模擬 Node.js 的查找與 Archify 執行。可在 PATH 中沒有 Node.js 時執行完整測試。
若要驗收實際圖表，請先備妥 Node.js 18 以上版本和瀏覽器，再設定 `CODEBASE_WIKI_ARCHIFY_ACCEPTANCE=1`
並執行 `python -m unittest -v tests.visualization.test_archify_acceptance`。驗收後清除該環境變數。

聚合入口執行 compile、parity、frontmatter、stale、log、stats、lint、index 與 framework scan，
每個 gate 保留結果、診斷、耗時與原有退出碼。Frontmatter／stale／log 的結果在同次 lint 中重用，
來源日期、目錄清單與內容 SHA 僅在單次 stale 操作內快取；下一次檢查會重讀，仍能發現同日修改、
新增檔案及還原。任何 gate 失敗都令聚合入口失敗；語意檢查仍保留 `agent_review_required`。
加上 `--tag vX.Y.Z` 可一併檢查版本與 release readiness，不會打包或發布。

需要單項診斷時，原有命令保持可用；同次正式驗證選用上方聚合入口即可：

```powershell
python -m compileall -q .agents/skills/codebase-wiki/scripts tools tests
python .agents/skills/codebase-wiki/scripts/parity-check.py
python .agents/skills/codebase-wiki/scripts/validate-frontmatter.py wiki
python .agents/skills/codebase-wiki/scripts/check-stale.py wiki .
python .agents/skills/codebase-wiki/scripts/validate-log.py wiki/log.md --repo-root .
python .agents/skills/codebase-wiki/scripts/wiki-stats.py wiki
python .agents/skills/codebase-wiki/scripts/lint-wiki.py wiki --repo-root .
python .agents/skills/codebase-wiki/scripts/rebuild-index.py wiki --check
python .agents/skills/codebase-wiki/scripts/scan-project.py --root . --profile framework --format json
# 若已有持久化 Codebase audit report，再執行下一行
python .agents/skills/codebase-wiki/scripts/validate-code-audit.py \
  wiki/synthesis/code-audit-all.md --repo-root .
```

Windows x64 另外執行 bundled tgrep self-check；它只驗證固定 binary 的版本與 digest，
不建立 index/server：

```powershell
python .agents/skills/codebase-wiki/scripts/tgrep-search.py --check
```

在 Windows x64 smoke fixture 中，應以 `--no-index` 驗證命中回傳 `0`、無命中回傳 `1`，
並確認搜尋前後都沒有產生 `.tgrep/`。非 Windows x64 預期使用 host-native read/search，
wrapper 回傳受控 unavailable 狀態，不將 tgrep 視為必要依賴。

`tests/tgrep/test_tgrep_search.py` 另外固定 wrapper 的版本／SHA-256 self-check、allowlisted
參數、shell 禁用、path containment、match exit codes 與不建立 index 的唯讀行為；這些是
deterministic tool checks，不增加五項 active agent runtime 情境。

`lint-wiki.py` 的 missing-module coverage 與 contradictions 會保持
`agent_review_required`；維護者另行完成人工語意審查並保存結論。另須確認：

- `.github/workflows/release.yml` 是唯一 workflow，完整 validation 支援 PR、main、手動及 reusable 呼叫；只有版本 tag push 可發布；
- release workflow 的 `build` job 在 Windows runner 執行 Python 3.11 與 3.14 matrix cells，完成單元測試、deterministic framework gates，並保存來源／環境／workflow 證據；canonical cell 建置 ZIP、manifest 與 checksum。Tag target 先獨立驗證；有效 main proof 可略過 tag 矩陣，無 proof 時執行完整 tag 矩陣，`publish` job 只提升通過 checksum 驗證的原始 bytes；
- 所有保留的 Copilot prompts 都使用 built-in `agent` metadata，且 Repo 不含 Wiki
  custom-agent profiles；
- Codex 三個 hooks 可從 repo root、Git 子目錄，以及非 Git 安裝 root 啟動；
- Repo 內 raw-source symlink 可追蹤 resolved target digest，逃逸 Repo 的
  symlink/reparse source 會被拒絕；installer 則拒絕所有 framework-source symlink/reparse。

## v9 契約與歷史相容性

- 比對十個意圖、兩種 Ingest 模式與額外的 `/update-index`。兩個平台安裝包都要保留三種業務頁模板。
- 新頁面不需要舊匯出欄位，既有頁面可保留。各別驗證流程、規則與需求的 ID、證據狀態、關聯及驗收條件。
- 確認 `retired` 頁面在 History 分區，既有日誌連結與筆記完整，舊流程入口和腳本都未被打包。
- `tests/release/test_prepare_release.py` 驗證來源快照、Wiki 品質、未授權漂移和重跑一致性。

## 功能複核

下表涵蓋能力清單的 10 項意圖。測試定位由 `tests/` 起算。對話意圖與內容品質另由實跑紀錄驗證。

| 功能 | 情境與預期 | 本機證據 |
| --- | --- | --- |
| 安裝與升級 | 先預覽計畫。明確 apply 後才寫入，兩平台安裝及舊版升級後都能執行目標檢查。 | `installer/test_development_spec_removal.py`、`installer/test_install_framework.py` |
| Ingest | 單一路徑先預覽。全量批次按授權範圍核對逐檔覆蓋，漏檔或漂移只算部分完成。 | `contracts/test_ingest_coverage.py`、`samples/test_sample_contract.py` |
| Query | 從 Wiki 索引找建立任務流程。具體預覽被選取後才更新相應頁面。 | `contracts/test_contracts.py` 的路由與 follow-up 契約 |
| Lint | 先回報缺失索引，確認後才修復。 | `wiki/test_wiki_lint.py` 的診斷及唯讀索引檢查 |
| 功能盤點 | 在沒有 Wiki 的副本核對目前功能、入口和缺口。 | `contracts/test_functional_exploration.py` |
| 靜態健檢 | 「只回報」沿目前入口追查。保存的報告核對功能、來源、覆蓋與舊版相容性。 | `contracts/test_code_audit.py`、`contracts/test_code_audit_validator.py` |
| ADR | 記錄既定的儲存介面決策，保存證據、索引與一次日誌。 | 模板契約與 `wiki/test_wiki_transaction.py` |
| Synthesis | 更新任務狀態分析，保留人工註記，附索引與一次日誌。 | 模板契約與 `wiki/test_wiki_transaction.py` |
| 視覺化 | 畫建立任務的互動流程圖，來源或瀏覽器檢查失敗時保留原成果。 | `visualization/test_wiki_visualize.py`、`visualization/test_archify_acceptance.py` |
| Git 考古 | 定位 `complete_task` 的現行行為與相關歷史，預設聊天交付。 | `wiki/test_resource_bounds.py` 的本機 Git 與缺物件案例 |

重建索引由 `wiki/test_wiki_lint.py` 檢查段落保留，Hooks 由 `wiki/test_write_guard.py` 驗證平台輸入與權限。
Windows tgrep 由 `tgrep/test_tgrep_search.py` 與 `--check` 驗證。打包、資產與 CI 證據由 `release/` 和 `scripts/test_release_ci.py` 驗證。
Wiki 交易測試注入快照後漂移、受保護路徑別名與清理中斷，核對人工內容與既有日誌。

## Skill 對照評測

使用三份獨立的 Task Tracker 副本，保持來源、Wiki、工具與權限相同。
三組為停用 Skill 與入口指引、安裝基準 Skill、安裝候選 Skill。同一模型使用相同自然語言請求。
以表中 10 項情境為基礎，另測單一路徑與批次的授權差異、已選定的 Query／Lint 預覽、含舊指南與 SQL 用語的查詢，以及保存時容易遺漏的索引、日誌和人工註記。
逐項判定路由、首份證據、授權及產物，保留模型與主機版本、工具讀取紀錄和前後檔案驗證。
有工作流讀取證據後，計算各模型的 Skill 開關差值和候選對基準差值。授權、證據順序及資料保留列為關鍵行為。

2026-12-04 以 `v0.8.1` 的提交 `129bd01` 為基準。Codex CLI `0.173.0` 的 `gpt-6.2-sol`、`gpt-6.1-sol`、`gpt-6-luna` 各試跑 20 個合成情境及三個條件。
工作流檔案缺少讀取證據，三個模型的完整對照列為未驗證。主機狀態依下方獨立的驗收矩陣判定。
此對照屬非發版研究；只有 prompt 或 workflow 有實質變動時才重跑，且必須保留工作流讀取證據。

固定路徑字元數取已安裝的 AGENTS 區塊、共用 Skill、路由與選定 workflow。Copilot 另計入全域指令與對應 prompt。

| 路由 | Codex 基準 → 候選 | Copilot 基準 → 候選 |
| --- | ---: | ---: |
| Query | 12,639 → 6,162 | 16,024 → 6,745 |
| Interactive Ingest | 16,810 → 10,322 | 20,228 → 10,932 |

## 五項 active 驗收矩陣

先依 [Task Tracker 樣例](../../../samples/README.md) 把 `samples/task-tracker/`
複製到獨立暫存 Git fixture，再安裝單一平台 surface。

| 功能 | Copilot 靜態契約 | Codex runtime 驗收 |
| --- | --- | --- |
| Interactive ingest | prompt 綁定 ingest workflow 與確認邊界 | 摘要階段零寫入；確認後產生 pages、index 與一筆 ingest log |
| Batch ingest | 選擇 Batch 即授權指定 scope，不重複規則 | 不重問確認；只處理指定 scope，完成 overview、index 與一筆 ingest log |
| Wiki write plan | 在交易前以 `validate-write-plan.py` 檢查隔離暫存樹 | 所有計畫寫入前通過 frontmatter、source freshness、log、index 與 deterministic lint |
| Wiki-first query | built-in prompt 綁定唯讀 query workflow | index → 1–5 pages → 必要 sources；答案正確且零寫入 |
| Lint | built-in prompt 綁定 report-before-repair | 注入受控 index 缺口；先報告零寫入，確認後修復並追加一筆 lint log |
| Code archaeology | built-in prompt 綁定 explicit-persist policy | 先解釋目前路徑與 Git evidence；預設零寫入，明確保存後才更新 page、index、log |

Codebase audit 使用 `tests/fixtures/code-audit/` 做靜態工作流驗收，與上述五個 Codex host
runtime 情境分開。依 fixture 手動檢查 audit 是否先從目前 Codebase 入口探索，且不因缺少、遺漏或
過時 Wiki 縮減範圍；再檢查共用根因是否合併、多入口是否保留、明確規則違反是否列為 BUG、交易／
設定／邏輯矛盾是否有具體證據、未知技術條件是否列為 RISK、未知政策是否列為待確認問題、已有
上游驗證是否排除誤報，以及動態入口是否保留 coverage gap。history fixture 會在
隔離暫存 Git repo 建立可控的 commit title、完整內文、刪除／改名與後續修正，驗證 audit 能將
commit 意圖、diff 與目前 source 分開核對。另以 `validate-code-audit.py` 檢查 finding ID 唯一性、
摘要與 coverage 計數、必要欄位、目前 sources 存在性、Git HEAD／歷史狀態與完整 SHA 格式。
v2 報告另須確認 `FUNC-*` 功能與入口的雙向關聯、功能／入口 coverage 計數、finding 受影響功能
引用與四種重跑狀態計數；沒有 `audit_report_version` 的既有報告仍以 legacy validator 驗證。
v4 報告另須以 `scan_schema_version: 2` 與 `scan_profile` 綁定 scanner snapshot，逐檔列出
included、excluded 或 read-issue；validator 會重跑 shared scanner，比對 snapshot 與完整檔案集合，
並拒絕目錄 prefix、stale path、錯誤 category 或不相容 disposition。Category 使用共用 scanner
的來源／排除類別 allowlist，`sensitive_filename` 僅作為 reason。
v4 findings 另須具備 `[P0]`–`[P3]` 標題、白話說明、程式推導案例及輸入／預期／實際或條件式結果，
並驗證每個分類的 P0→P3 順序；`not-rechecked` 的 v3 finding 可保留舊分級並排在分類末尾。v2／v3
仍依既有契約驗證。
同範圍重跑另須確認 finding IDs 與 user notes 保留；chat-only 要求不得寫 Wiki、index、log。
若 finding 由 `BUG-*`、`RISK-*` 或 `BIZ-*` 轉類，則保留原紀錄並以關聯欄位連到新 ID；未複查
項目不可標為已解決。歷史分析仍併入同一份 audit 報告，不另建 Archaeology 報告。
來源檔案需在健檢前後維持相同 hash；健檢不執行樣例程式或其測試。

自然語言不做 byte-for-byte golden comparison；驗收 evidence、結構、安全邊界與
artifact。每次正式發版前，以來源 commit、Codex CLI 版本和模型版本固定驗收範圍；
四個可寫入情境各在全新 fixture 執行三次，唯讀 Query 在全新 fixture 執行一次，
共 13 次。每次 repetition 都使用獨立 fixture。保存：

- `codex --version`；
- Codex `--json` JSONL tool events 與最後回覆；
- 寫入情境的 `validate-write-plan.py` 檢查結果；
- raw `src/`、`config/` 的 before/after SHA-256；
- Wiki before/preview/after hashes；
- deterministic check stdout、stderr、exit code 與情境 assertion 結果。

Release candidate 檢查紀錄至少填入以下欄位；保存於隔離驗收目錄，並在發版審查時確認
來源 commit、CLI／模型與通過次數完整：

| 欄位 | 紀錄 |
| --- | --- |
| Candidate source commit | `<完整 SHA>` |
| Codex CLI version | `<codex --version>` |
| Model | `<實際模型識別>` |
| Interactive Ingest | `__/3 passed` |
| Batch Ingest | `__/3 passed` |
| Lint preview and confirmed repair | `__/3 passed` |
| Code Archaeology preview and explicit persistence | `__/3 passed` |
| Wiki-first Query (read-only) | `__/1 passed` |
| Gate result | `pass` only when every required run passes; otherwise `blocked` |

Interactive Ingest、Lint 與 Archaeology 的 preview/persist 階段必須沿用同一
session；Batch 與 Query 使用明確單次授權。只提交版本化 UAT 摘要
`docs/operations/releases/evidence/vX.Y.Z-codex-uat.json` 和對應 Changelog 中的
manifest SHA-256。Manifest 使用固定 operation keys `Interactive Ingest`、`Batch Ingest`、
`Lint`、`Code Archaeology`、`Read-only Query`；Changelog 該版本區段須有
以下格式的 UAT evidence line：

可從 [`codex-uat-template.json`](../releases/evidence/codex-uat-template.json) 複製欄位骨架。
該範本保留 13 個案例 ID 與必需 operation keys，但所有案例預設失敗、通過次數為零；
請以真實結果填寫後另存成版本化 manifest。範本本身不能通過 tag gate。

```text
Evidence: [UAT manifest](docs/operations/releases/evidence/vX.Y.Z-codex-uat.json), SHA-256 `<64 lowercase hex>`
```

原始 JSONL、generated Wiki、hook logs、credentials 與 Codex session data
只放隔離暫存目錄，不提交至 Repo。Tag validation 會檢查摘要 schema、13 個案例與必需通過次數、
候選 commit／版本關係、候選後變更範圍、乾淨工作樹與 checkout/tag target 一致性，以及 Changelog 所 pin 的摘要 SHA-256。

## 發佈前清單

- [ ] `git status --short` 只包含預期變更。
- [ ] Windows runner 上 Python 3.11 與 3.14 的 unit、compile、parity、frontmatter、stale、log、stats、lint、index checks 全部通過。
- [ ] Lint 的 missing-module coverage 與 contradictions 已人工審查。
- [ ] Copilot 標示為 `static-compatible / runtime-unverified`，沒有誤稱 runtime pass。
- [ ] Codex host UAT 在本次 release candidate 上完成：Interactive Ingest、Batch Ingest、Lint、Code Archaeology 各 3/3，唯讀 Query 1/1；缺少證據或有失敗時不得推送 tag。
- [ ] 本版本 UAT manifest 位於 `docs/operations/releases/evidence/vX.Y.Z-codex-uat.json`，Changelog pin 對應 SHA-256；tag validation 確認 candidate commit 是 tag target 祖先，且候選後只改 manifest 與 `ChangeLog.md`。
- [ ] UAT 若有失敗，修復後將受影響情境重新執行完整次數，並保存新的結果；舊失敗結果仍保留在驗收紀錄。
- [ ] Copilot 維持 `static-compatible / runtime-unverified`；Codex UAT 結果只適用於紀錄中的 CLI／模型，不外推至其他 host 或模型。
- [ ] Raw source before/after hashes 相同，Wiki 寫入數與 operation coupling 正確。
- [ ] `.github/workflows/release.yml` 是唯一 release workflow；版本 tag 只重用同 SHA、完整成功且 14 天 artifacts 仍有效的 main proof，否則重跑完整矩陣，只有 tag 可發布。
- [ ] `wiki/index.md` 已同步，`wiki/log.md` 只追加一筆本次 framework update。
- [ ] ChangeLog 已記錄 durable behavior change。
- [ ] v9 平台契約、業務頁、舊版升級保護與 Wiki 語意驗收均通過。
- [ ] `VERSION` 是穩定 `X.Y.Z`，發版 tag 嚴格對應 `vX.Y.Z`。
- [x] 本次 `0.2.1` 已加入 MIT `LICENSE`；缺少時 release readiness gate 必須阻擋。
- [ ] Release builder 僅先用 fixture 驗證，正式資產通過 manifest 與 SHA-256 檢查。
- [ ] `bundled_tools` 描述 tgrep 1.0.5 的路徑、平台與 SHA-256，archive 含 binary，且
  含 tgrep 獨立 MIT 授權檔；`.tgrep/` generated state 未被封裝。

## 手動語意審查

- Query 確實 Wiki-first，沒有無條件掃描 source tree。
- Codebase audit 確實 source-first：先從目前 Codebase 盤點入口，Wiki 只補充業務規則語意缺口，
  且沒有 Wiki 或既有報告遺漏入口時仍能繼續探索。
- Copilot prompts 是薄 adapter，且非 VS Code host 不被誤導為支援 prompt files。
- Authorization 沒因 follow-up 或 shell access 擴張。
- Sources、inference、speculation、contradiction 與 gaps 的標示彼此一致。
- Query workflow 與雙平台 adapters 不含即時資料庫存取、資料庫工具或 fallback 指令。
- `.sql`、migration 與 schema 仍可被辨識為唯讀 `data_schema` evidence。

## 已撤下功能的升級驗證

`tests/installer/test_development_spec_removal.py` 與 `tests/installer/test_analysis_removal.py` 驗證雙平台只刪除安裝紀錄中指紋相符的退役檔案。本機修改或歸屬不明會阻擋寫入。測試涵蓋失敗回復、程序中斷復原、重複升級與既有文件保留。
