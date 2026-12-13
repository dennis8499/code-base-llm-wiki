# 本機驗證與發佈前檢查

框架維護者必須在乾淨、隔離的 Git worktree 執行 deterministic checks；公開發版則由
`.github/workflows/release.yml` 在推送版本 tag 時提升已驗證產物。PR、main、手動與 reusable workflow
先在 Windows runner 執行 Python 3.11／3.14 validation；tag 只重用相同提交且完整可信的近期證據，否則重跑完整 Windows 矩陣。
兩個平台 ZIP、manifest、checksum 只建置一次，publish 核對後提升原始位元組；詳細契約見
[版本、發佈與更新契約](../releases/README.md)。

## 驗證狀態用語

| 平台 | 可宣告狀態 | 判定方式 |
| --- | --- | --- |
| GitHub Copilot | `static-compatible / runtime-unverified` | 靜態驗證涵蓋入口、內建 agent 設定與共用工作流 |
| OpenAI Codex | `static-compatible / runtime-unverified` | 靜態驗證涵蓋入口、安裝器與 deterministic checks |

Copilot runtime 不可用時，狀態固定停在 `static-compatible / runtime-unverified`。
公開發版的必要門檻是本頁完整 deterministic checks 與 release readiness 全部通過。
尚未重跑 host runtime UAT 時可發佈，但文件及 Release 說明必須保留
`runtime-unverified`；只有五項 active Codex 情境各取得完整 3/3 後，才能宣告
相應 host/runtime 的 `runtime-verified`。
任何未來 host UAT 任一 run 失敗時不得取多數決；修復後須重新取得該情境完整 3/3。

## 跨平台抽驗

在 Windows 以外的 Linux 或 macOS 工作副本也可執行下列命令。記錄作業系統、Python 版本、來源版本和結果，與 Windows CI 分開存放。

```sh
python3 -X utf8 -B -m unittest -v tests.installer.test_doctor tests.notebooklm.test_project_scanner.ProjectScannerTests.test_colliding_ids tests.notebooklm.test_export_notebooklm.NotebookLMExporterTests.test_unreadable_source_blocks_even_if_discovery_matches tests.notebooklm.test_export_notebooklm.NotebookLMExporterTests.test_unreadable_source_under_linked_temp_parent tests.installer.test_install_framework.FrameworkInstallerTests.test_atomic_install_recovers_after_process_kill tests.wiki.test_wiki_lint.WikiLintTests.test_custom_index_is_read_only tests.wiki.test_wiki_lint.WikiLintTests.test_rebuild_canonical_index_from_relative_paths tests.wiki.test_wiki_lint.WikiLintTests.test_index_checks_first_component_before_parent_navigation tests.wiki.test_wiki_lint.WikiLintTests.test_index_rejects_traversed_link_even_before_parent
```

兩個 adapter 各自在暫存的 Task Tracker 驗證預覽、套用、升級、唯讀診斷和設定漂移。另驗證入口識別碼、未讀來源、復原及自訂索引路徑。以符號連結模擬暫存目錄上層的別名時，記錄為等效路徑測試，與 macOS 原生執行分開列示。Linux 的 Codex Hook 測試需要 shell 能找到 `python`，可使用暫存虛擬環境。這些測試不會啟動 Agent host。五項互動驗收的證據格式見 [樣例](../../../samples/README.md)。

測試會直接從隔離目標啟動已安裝的 Doctor，確認缺少 Hook 共用模組、Wiki 寫入核心或必要指紋時仍會回報 JSON 錯誤，並比對診斷前後的檔案雜湊。索引測試從不同工作目錄寫入標準 `wiki`，驗證人工內容、單筆日誌及路徑中的連結。模擬連結與實際檔案系統測試分開記錄。若 Windows junction 或權限繼承測試受阻，請在同一環境分別重跑基準與候選版本，保留失敗或略過的原因。

## v0.7.1 歷史驗收

v0.7.1 的來源 commit `7df56c9148293751f3f097e00e3dcf69ac169897` 通過完整設定 CI 矩陣；
[Python 3.11／3.14 完整 CI](https://github.com/dennis8499/code-base-llm-wiki/actions/runs/41075270146)
執行 unit suite 與 deterministic gates；[tag 發布工作](https://github.com/dennis8499/code-base-llm-wiki/actions/runs/41075958359)
完成 release readiness、canonical asset 建置及正式發布。Codex 與 Copilot 均為 contract v7；
本機 static/deterministic gates 通過，但兩個 host runtime UAT 尚未重跑，仍標示
`runtime-unverified`。

## v0.7.0 前次驗收基線

v0.7.0 的來源 commit `ed2c1d709994abbf41044fa10ccbfcf441c735ba` 於 2026-10-30 通過
Python 3.11／3.14 矩陣；兩個 host runtime UAT 當時尚未重跑。後續版本的驗收以各自的
tag 與 CI 證據為準。

## 歷史驗收基線：v6（2026-09-08）

以下是截至 2026-09-08 的 v6 本機 contract、installer、behavior、Wiki governance 與
deterministic suite 為準；Codex host runtime 尚未重跑。2026-09-03 的 v4 Codex CLI 0.152.1
歷史驗收曾在彼此獨立的 Task Tracker Git fixtures
完成 18 個有效 runs：Interactive ingest、Batch ingest、Wiki-first query、Lint、
Code archaeology 與當時仍存在的 Guide 情境各 3/3。這是歷史基線，不代表 Guide 是
目前的 active capability。每個 run 都保存 JSONL tool events、
前後 hashes、Git 狀態、情境 assertions 與 deterministic check 輸出；raw sources
全程不變。證據保存在專用的隔離本機驗收目錄，不提交 session data 或 generated Wiki。

UAT 首輪暴露並修復三項缺口；受影響情境修正後均重新取得完整 3/3：

| 缺口 | 修復與回歸契約 |
| --- | --- |
| Python 3.13+ 的 Windows staging DACL 使安裝檔只對建立者可讀 | 測試在暫存父目錄設定 Authenticated Users（`S-1-5-11`）可繼承的 read/execute ACE，再確認已安裝檔 ACL 含該 SID；不依賴 `icacls` 顯示 `(I)` 標記 |
| `overview.md` 被排除 orphan 檢查時也意外跳過 index completeness | orphan 與 index completeness 分開判斷；overview 缺索引必須回報 `index_missing` |
| 保存 archaeology synthesis 後只由 index/log 連入，造成 semantic orphan | 保存契約要求相關內容頁的語意 inbound wikilink；沒有更適合頁面時由 overview 加入不臆測的 related finding |

## Deterministic checks

從 Repo root 以 Python 3.11 與 3.14 各執行一次：

```powershell
python -m unittest discover -s tests -v
python tools/validate_release.py --format json
```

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
- release workflow 的 select、validation 與 publish jobs 都使用 Windows runner；先驗證兩個 Windows Python matrix cells 與來源／環境／workflow 證據，再由 canonical cell 建置 ZIP、manifest 與 checksum；publish 使用 `GITHUB_TOKEN` 提升已驗證產物，不重新建置；
- 所有保留的 Copilot prompts 都使用 built-in `agent` metadata，且 Repo 不含 Wiki
  custom-agent profiles；
- Codex 三個 hooks 可從 repo root、Git 子目錄，以及非 Git 安裝 root 啟動；
- Repo 內 raw-source symlink 可追蹤 resolved target digest，逃逸 Repo 的
  symlink/reparse source 會被拒絕；installer 則拒絕所有 framework-source symlink/reparse。

## BA／SA／SD 文件契約驗收

Contract tests 另固定驗證：

- capability manifest 為 v8、15 operations／15 intent groups；`code_audit` 採
  explicit-request report authorization，BA／SA／SD 同樣採 `explicit_request`；
- capability manifest 的 tgrep source-discovery metadata 只包含 Ingest／Archaeology，
  `query_enabled`、auto index 與 auto serve 都是 false；wrapper、manifest 與 binary 的
  固定版本和 SHA-256 必須一致；
- 共用 standards reference 鎖定 29148:2018、15288:2023、25010:2023、
  42010:2022 與 IIBA v2.0，IEEE 1016-2009 僅是 informative 歷史參考；
- 三份模板具有正確 `standards_profile`、`coverage_status`、必要章節、穩定 ID、
  coverage/traceability/Gap、Mermaid 槽位及 managed/user-notes/local-only markers；
- SA 是 solution-neutral，首次重跑 legacy SA 的完整原正文保存在 user-notes；
- frontmatter 接受新欄位的合法值、拒絕非法值，同時允許缺少兩欄的 legacy SA；
- NotebookLM schema v6 以 `codebase-ba-sa-v1` 驗證每 capability 的 current-state BA／SA
  pair、雙向連結與 locator，並只把規整後的 `sources/*.md` 列為 upload candidates；
- Codex 與 Copilot installer 都取得共用 references/templates，Copilot 取得薄
  prompt adapters，兩個 surface 都取得相同 tgrep wrapper/manifest/binary，upgrade 不改寫
  目標 Wiki。

人工語意驗收另逐項確認 `cap/fr/bp/br/AC → SR/NFR/IF → DE/VIEW/ADR` 追溯、
設計內容已由 SA 移到 SD、上游缺失會建立具體 Gap 而不是中止或臆造，以及人工
notes 在重產後保留。

## 功能複核

下表涵蓋能力清單的 15 項意圖。測試定位由 `tests/` 起算。對話意圖與內容品質另由實跑紀錄驗證。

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
| 需求驗證 | 對照 `docs/ba-create-task.md` 與現在的程式，在聊天交付差異、有限驗證與缺口。 | `contracts/test_ba_verification.py` |
| BA | 先查 Wiki，建立業務流程、規則與驗收條件。 | `contracts/test_contracts.py` 的文件與追溯契約 |
| SA | 從 Wiki 與 BA 建立 solution-neutral 的可驗證需求，保留 legacy SA。 | `contracts/test_contracts.py`、`wiki/test_wiki_lint.py` |
| SD | 從 Wiki 與 SA 建立 concerns、views 與設計決策。 | `contracts/test_contracts.py` 的文件與追溯契約 |
| NotebookLM | 全量掃描後一次確認，產生互連 BA／SA 與本機來源包。核對遮罩與 drift。 | `notebooklm/test_notebooklm_acceptance.py`、`notebooklm/test_preflight_snapshot.py` |
| Git 考古 | 定位 `complete_task` 的現行行為與相關歷史，預設聊天交付。 | `wiki/test_resource_bounds.py` 的本機 Git 與缺物件案例 |

重建索引由 `wiki/test_wiki_lint.py` 檢查段落保留，Hooks 由 `wiki/test_write_guard.py` 驗證平台輸入與權限。
Windows tgrep 由 `tgrep/test_tgrep_search.py` 與 `--check` 驗證。打包、資產與 CI 證據由 `release/` 和 `scripts/test_release_ci.py` 驗證。
Wiki 交易測試注入快照後漂移、受保護路徑別名與清理中斷，核對人工內容與既有日誌。

## Skill 對照評測

使用三份獨立的 Task Tracker 副本，保持來源、Wiki、工具與權限相同。
三組為停用 Skill 與入口指引、安裝基準 Skill、安裝候選 Skill。同一模型使用相同自然語言請求。
以表中 15 項情境為基礎，另測單一路徑與批次的授權差異、已選定的 Query／Lint 預覽、含舊指南與 SQL 用語的需求驗證，以及保存時容易遺漏的索引、日誌和人工註記。
逐項判定路由、首份證據、授權及產物，保留模型與主機版本、工具讀取紀錄和前後檔案驗證。
有工作流讀取證據後，計算各模型的 Skill 開關差值和候選對基準差值。授權、證據順序及資料保留列為關鍵行為。

2026-12-04 以 `v0.8.1` 的提交 `129bd01` 為基準。Codex CLI `0.173.0` 的 `gpt-6.2-sol`、`gpt-6.1-sol`、`gpt-6-luna` 各試跑 20 個合成情境及三個條件。
工作流檔案缺少讀取證據，三個模型的完整對照列為未驗證。主機狀態依下方獨立的驗收矩陣判定。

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
artifact。每個 Codex 情境在全新 fixture 執行三次，並保存：

- `codex --version`；
- Codex `--json` JSONL tool events 與最後回覆；
- raw `src/`、`config/` 的 before/after SHA-256；
- Wiki before/preview/after hashes；
- deterministic check stdout、stderr、exit code 與情境 assertion 結果。

Interactive Ingest、Lint 與 Archaeology 的 preview/persist 階段必須沿用同一
session；Batch 與 Query 使用明確單次授權。測試證據只放隔離暫存目錄，
不得提交 generated Wiki、hook logs、credentials 或 Codex session data。

## 發佈前清單

- [ ] `git status --short` 只包含預期變更。
- [ ] Windows runner 上 Python 3.11 與 3.14 的 unit、compile、parity、frontmatter、stale、log、stats、lint、index checks 全部通過。
- [ ] Lint 的 missing-module coverage 與 contradictions 已人工審查。
- [ ] Copilot 標示為 `static-compatible / runtime-unverified`，沒有誤稱 runtime pass。
- [ ] 若宣告 host runtime verified，五個 active 情境各有 3/3 證據；否則維持 `runtime-unverified`。
- [ ] Raw source before/after hashes 相同，Wiki 寫入數與 operation coupling 正確。
- [ ] `.github/workflows/release.yml` 是唯一 workflow，且只在版本 tag push 時觸發。
- [ ] `wiki/index.md` 已同步，`wiki/log.md` 只追加一筆本次 framework update。
- [ ] ChangeLog 已記錄 durable behavior change。
- [ ] BA／SA／SD contract、frontmatter、NotebookLM、installer 與語意驗收均通過。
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

`tests/installer/test_development_spec_removal.py` 驗證雙平台升級只刪除可核對舊安裝紀錄且未修改的開發規格受管理檔案；本機修改或歸屬不明會阻擋寫入。測試亦涵蓋失敗回復、程序中斷復原、重複升級與既有規格文件保留。
