# Changelog

本檔案記錄 Codebase LLM Wiki 框架的所有重要變更。格式基於 [Keep a Changelog](https://keepachangelog.com/)。

---

## Unreleased

### Added

- 單庫發版工作流程提供有期限的框架驗證摘要，供整合端核對來源與附件。正式 UAT、雙平台安裝與 tag 驗證維持原要求。

- 新增 `validate-write-plan.py`，在隔離的暫存 Wiki 上先驗證 frontmatter、source freshness、log、index 與 deterministic lint，再允許套用寫入計畫。
- 新增 `check-stale.py --source-digest` CLI，讓 Ingest 以共用演算法產生可驗證的來源摘要。
- 明確要求 Ingest 以單一 writer/CAS transaction 更新 overview／cross-reference，恰好追加一筆 ingest log；snapshot conflict 重試完整交易。
- 新增 Codex UAT manifest 範本，預置 13 個案例欄位並以 blocked 狀態等待實測結果。

### Changed

- 文件連結檢查保留可點擊連結的檔案驗證，略過程式碼區塊中的 UAT 路徑範例。
- Tag validation now requires a versioned Codex UAT manifest with all 13 cases passing, a matching Changelog digest, and a release target that contains no post-UAT source changes. Release CI proof tests exercise both Windows Python 3.11 and 3.14 matrix cells through artifact verification.
- 發布建置重用兩份 ZIP 的 SHA-256，同步寫入更新清單與 SHA256SUMS。
- Tag 發布先核對 tag target；若同一 SHA 有完整成功且 14 天內 artifacts 有效的 main CI proof，則重用該證據與產物，否則照常執行完整 tag 矩陣。

### Fixed

- Refresh release Wiki source fingerprints so `prepare_release` preflight no longer masks its expected regression diagnostics.

## 0.9.1 - 2026-12-19

### Changed

- 每次版本 tag 都重新執行完整 Windows Python 3.11／3.14 CI 矩陣；發布只接受當次 tag run 的證據。
- 正式發版前要求 Codex host UAT：四個可寫入情境各 3 次、唯讀 Query 1 次；缺少證據或失敗會阻擋 tag。
- 將正式平台支援範圍明確限定為 Windows x64；macOS／Linux 僅列為未承諾、未驗證平台。
- 將掃描器資源測試聚焦於 UTF-8、摘要與預算等可觀察結果，移除對固定讀取區塊及 EOF 探測方式的實作假設。

### Removed

- Remove superseded release snapshots from current operational documentation while retaining formal release history and compatibility evidence.

### Verified

- Codex CLI 0.179.0 host UAT passed: Interactive Ingest 3/3, Batch Ingest 3/3, Lint 3/3, Code Archaeology 3/3, and read-only Query 1/1. Evidence: [UAT manifest](docs/operations/releases/evidence/v0.9.1-codex-uat.json), SHA-256 `a72901dae1f1e60b78a195382141564017ceae0c7fe785a77323fdb0f536af3f`.

## 0.9.0 - 2026-12-15

### Added

- 新增唯讀 `doctor.py`、Task Tracker 十分鐘導覽，以及兩個安裝入口的跨平台暫存專案驗收。

### Changed

- 安裝器與能力契約更新為 v9。兩平台保留十個意圖。升級以安裝清單與指紋核對退役檔案，保留專案 Wiki、舊設定和本機產物。
- 業務流程、規則和需求頁可經由 Ingest 獨立維護。框架 Wiki 將退役頁列於 History，保留原有連結與人工筆記。
- 共用掃描設定改讀 `codebase-wiki.toml` 的 `[scanner]`，新檔不存在時相容舊設定。發版準備改用來源快照與 Wiki 品質檢查。
- 純盤點明列尚未評估 Wiki 覆蓋。雙方受管變更一致時只推進安裝基準。兩個 ZIP 均從根目錄 VERSION 產生 Skill 版號，發行說明標示主機驗證範圍。

- 發行工具只載入本框架的發版設定，並合併重複的發布工作流檢查。

- 共用 Wiki 與發行回歸測試的連結目錄測試工具。
- 對齊 Codex 與 Copilot 的查詢和功能盤點入口，明列無 Wiki 時的證據順序與保存條件。
- 精簡共用 Skill 與 Codex／Copilot 入口。安裝後統一使用目標 Wiki 的唯讀檢查。

### Fixed

- 稽核驗證容許實際交易鎖和暫存檔在掃描後建立或清理，並繼續拒絕不符合寫入器命名的虛構來源。
- Wiki 連結、業務流程、索引和日誌會核對指定目錄與完整頁名，避免帶點的頁名或錯誤目錄誤指同名頁面。受管索引仍會回報第一欄內的重複連結，摘要中的引用不計入索引項目。
- 發版準備會替來源涵蓋版本變更的舊頁面補上 `source_digest`，保留正文與人工筆記。等效的相對路徑套用相同的來源檢查。
- 安裝器的退役測試將目標與交易鎖定檔放在同一個暫存目錄內，測試結束時一併清理。
- Wiki 檢查會逐筆核對規則與需求的適用流程，阻擋指向錯誤頁面類型或已退役流程的連結。發版準備要求索引、總覽和日誌齊全。
- 掃描整合測試會解析暫存目錄的實際路徑，並在子程序啟用 UTF-8，支援路徑別名及 Windows 中文目錄。
- 三種來源盤點與驗證會沿用專案掃描模式。Group 模式不一致時先列出差異，遷移時錯置的掃描欄位會報錯。
- 發版準備依來源摘要的實際檔案清單辨識 `./README.md` 和 `./` 等相對路徑。兩份發版清單同步說明來源快照檢查。
- 預設視覺化單元測試不再依賴本機 Node.js，實際瀏覽器驗收仍需另行啟用。
- 安裝版 Doctor 在 `hooks/common.py` 遺失或載入失敗時仍回報 JSON 錯誤，並檢查 `wiki_transaction.py` 及其安裝指紋。
- `rebuild-index.py` 可從子目錄以 `../wiki` 重建標準索引。途中經過符號連結或 Windows junction 仍會拒絕寫入。
- Doctor 檢查三個 Hook 的註冊、實際守衛模式及升級指紋。無效 TOML 回退至 `wiki-only`，舊設定 `target` 保持相容。
- Doctor 接受一般相對路徑，略過父層 Git 歷史。Wiki 列舉欄位格式錯誤會列出頁面與欄位，JSON 診斷以退出碼 2 結束。

- 消除同名入口 ID 碰撞。發生碰撞的既有專案應以新快照重跑盤點和分析。
- 索引寫入限定標準 Wiki 路徑。首次儲存稽核報告所建立的寫入鎖不再造成假缺列。安裝中斷後遇到後續編輯時保留復原資料。

- Wiki、索引與品質檢查使用實際走訪來傳播讀取錯誤，避免目錄在預檢後變為不可讀時仍靜默漏檔；工作階段摘要會標明盤點不完整。
- Wiki 快照、索引及安裝來源盤點遇到無法列舉或讀取的項目時明確停止，避免 Windows 過長路徑等錯誤造成靜默遺漏。
- 稽核報告驗證允許交易鎖檔與暫存檔的正常出現和清理，同時繼續拒絕虛構的納入來源。
- 寫入防護檢查 apply_patch 搬移的來源與目的地，避免搬移目的地繞過設定的路徑邊界。
- 離線 Git 證據忽略繼承的其他 Repo、暫存區、物件目錄及淺層／graft 歷史覆寫，固定使用選定專案的歷史。
- 來源目錄或項目無法讀取時，新鮮度檢查會回報錯誤，避免以不完整來源計算摘要並誤判為最新。
- Wiki 交易依預覽雜湊與完整快照拒絕備妥寫入期間的漂移，並封住索引及日誌的路徑別名。
- 已提交或復原的 Wiki 交易先結束交易紀錄，再清理暫存。清理中斷後仍可繼續寫入。

### Removed

- 移除 BA、SA、SD 文件建立、BA 可行性驗證和 NotebookLM 知識匯出，連同專用提示、模板、工具及驗收資料。
- 移除 README 的重複版本段落與已有本檔紀錄的兩份歷史摘要。

## 0.7.5 - 2026-11-19

### Removed

- 移除 NotebookLM 匯出器中未使用的舊分類、DLP 包裝、覆蓋清單解析、文件編排輔助程式及常數。現行匯出繼續使用掃描器與逐檔覆蓋清單。

### Changed

- 忽略本機 `.tmp/` 產物，保留固定來源、第三方 bundle 與相容性測試資料。

## 0.7.4 - 2026-11-15

### Changed

- Output Style 改為使用者明確要求或選取時才載入；預設沿用原 Concise 規則，保留 Wiki artifact、證據與完成契約。
- 目前版本指引統一引用根目錄 `VERSION`，保留歷史 Release 的驗證紀錄；同步契約測試與 Wiki 來源證據。

## 0.7.2 - 2026-11-01

### Added

- 隨 bundled tgrep 1.0.5 附上獨立 MIT License；tgrep manifest、release builder 與 installer 驗證授權檔路徑和 SHA-256，並確保兩種平台包都包含它。
- README 與 release/setup/validation 文件說明根目錄專案授權和 tgrep 第三方授權的界線；`update-manifest.json` schema 維持 v2。

## 0.7.0 - 2026-10-30

### Added

- Bundle pinned Archify v3.2.0 as an on-demand Wiki visualization capability with ten diagram types, evidence maps, immutable HTML runs, manifest verification, and a single CAS publication transaction.
- Add the `visualize` intent and Copilot `/visualize-wiki` entrypoint; Codex follows the shared natural-language recipe. Upgrade the installer capability contract to v7.

### Removed

- 移除開發規格路由、模板、驗證器及 Copilot 入口；既有規格保留為一般 synthesis 文件。

### Changed

- 將 GitHub Actions 的證據選取、Windows-only Python 驗證矩陣與發布工作統一移至 Windows runner；canonical 發佈產物改由 Windows 矩陣產生。

- 目前 Skills root 已安裝 `output-style` 時，優先依其自動或明確指定模式呈現進度、回答與文件；獨立安裝缺少該 Skill 時保留既有 Concise 輸出，Wiki 的必要結構、來源證據與授權流程維持原契約。
- 正式發版改用 PR／main 預先驗證與固定產物提升；相同提交、完整矩陣與近期可信證據才可重用，缺漏或失效時重跑全部 gates，發布支援同內容附件的安全重試。
- 新增 `tools/validate_release.py` 聚合 deterministic checks，frontmatter／stale／log 與 lint 共用同次結果；來源日期、列舉及 SHA 使用操作內快取，保留各關卡診斷、耗時、退出碼與語意審查要求。
- 下一版準備使用 `tools/prepare_release.py`，只對已完整分析候選提交的 VERSION／README metadata 刷新既有證據，拒絕未分析來源及人工 Wiki 變更；支援內容精確且可重試的 metadata 更新，不宣稱新分析。
- Preserve the pinned Archify bundle bytes across Git line-ending conversion so the manifest hash remains valid on Windows checkouts.
- Verify installer ACL inheritance with an explicit parent-only ACE so the Windows test does not depend on `icacls` display markers.
- 開發規格改為依目前單一 Codebase 寫出來源相對、可交接給任意實作流程的文件，不再要求 Group 或 Repo 清單。
- 將原生開發規格入口、範本與驗證器限定為單一 Codebase；GitlabWorkSpace 的 Group 清冊、共用 Wiki 與交接流程改由獨立覆層提供。


## 0.7.1 - 2026-10-30

### Changed

- Align active framework documentation with product v0.7.0 and installer/capability contract v7; clarify the Archify byte-preservation rule and Windows ACL regression setup.
- Reconcile framework guidance with current release, validation, platform-runtime, installation, and Wiki evidence; refresh the existing source digests and functional-coverage hashes without changing runtime behavior.

## 0.6.4 - 2026-10-21

- 修正 Actions artifact 下載的 Accept 標頭，避免 HTTP 415 阻擋固定 CI 證據及正式附件發布；Release asset 下載仍使用 octet-stream，來源、矩陣與 SHA 驗證維持完整。
- 同步下載媒體類型回歸、版本及 Wiki 證據；0.6.3 的失敗 tag 保留，不改寫既有 tag 或發布未完成的產物。

## 0.6.3 - 2026-10-20

- Git 證據改用 bounded offline runner，禁止 lazy fetch、互動提示及外部 diff/textconv；缺物件、逾時或輸出超限維持可見缺口。
- Scanner 以 dictionary 加速逐檔去重及 exact coverage；排除目錄摘要限量列舉，來源採 chunk hash／UTF-8 decode，輸入預算超限保留 blocked。
- 修正 Windows 小檔串流的過量配置，以 8 KiB 起讀並按完整 chunk 倍增；整輪 I/O 預算納入 binary、無效 UTF-8 與單檔超限的已讀 bytes，耗盡後繼續 discovery 但不再開啟新來源。
- NotebookLM preflight 共用同輪來源文字／SHA、Wiki 文字及解析；apply 保留來源、Wiki 與設定的最後漂移檢查，重用已驗證的 DLP 與文件規劃。
- Wiki 日誌連結一次建立頁面索引；新增單一 writer、全 Wiki CAS、append-only log、失敗回復與中斷復原。rebuild-index 提供唯讀 --stdout 並以 writer 提交更新。
- tgrep 搜尋限制時間、輸出及程序樹；Windows guard 支援 Repo 內絕對路徑及 framework scripts 維護。

## 0.6.1 - 2026-10-15

- 精簡 Skill 入口，將十四個意圖的分流集中至單一索引，明列 source-first 例外、一次授權與逐分支完成條件；新增整合情境，保留既有 capability、驗證及副作用契約。
- Codex、Copilot 與安裝後入口共用 Concise 輸出規則，涵蓋對話、進度及新增或更新文件；保留完整證據、必要結構及錯誤資訊。

## 0.6.0 - 2026-10-13

- 查詢後提供有來源、目標與內容預覽的更新／保存／合併建議；選擇一次後完成所選流程及驗證，同範圍不重複確認。
- 全量 Ingest 使用共用 scanner 快照與逐檔 hash／處置清單，缺漏、受阻與來源漂移不得判定完成。
- 規格驗證攔下空白 SCN、佔位決策與以文件連結取代正文；ready 必須有綁定正文與版次的 Agent 自足性檢查紀錄。
- Workspace exports remain in source scanning and directory source summaries; workspace-specific delivery tools are provided by the extension.

## 0.5.0 - 2026-10-12

- 新增 source-first、預設零寫入的 functional_exploration 路由與雙平台入口。
- 功能報告綁定來源快照，強制對帳所有納入檔案與入口，保留排除、讀取失敗及缺口。
- 發行使用 canonical LF、固定 ZIP 中繼資料與無壓縮儲存，讓不同平台產生相同來源雜湊。

## [0.3.0] - 2026-10-03

### Added


### Fixed

- Refresh Wiki source digests and the coverage discovery identity from a clean Git checkout with canonical LF bytes so release validation is consistent across platforms.
- Align the release and validation guides: complete deterministic checks gate publication; untested host runtimes remain explicitly `runtime-unverified`.
- Keep discovery identities stable across Git clones and worktrees by excluding generated Git metadata while retaining changes to real source files.

## [0.2.1] ? 2026-09-22

### Added

- **Codex／GitHub Copilot surface release packages**：Release builder 現在建立
  `codebase-llm-wiki-codex.zip` 與 `codebase-llm-wiki-copilot.zip` 兩個精簡安裝包，
  各自只包含對應 adapter 與共用 Skill；manifest schema v2、surface metadata、
  checksums、workflow、installer package boundary 與回歸測試同步更新。

- **0.2.0 GitHub Release automation**：新增 MIT License、tag-triggered GitHub Release
  workflow、framework-only installer exclusion，以及 release／contract／installer／BDD
  regression coverage；workflow 會驗證 `VERSION`、建置四項固定資產並自動發布。

- **共用 source-first project scanner**：新增 `scan-project.py` 與掃描模組，依明確專案 root
  盤點所有自有 UTF-8 source、CI/CD、IaC、scripts、tools、bin、巢狀 repository、入口候選、
  雜湊、排除原因與 snapshot；NotebookLM exporter 與 Code Audit 共用同一份 inventory。

- **Codebase 靜態健檢**：新增 `code_audit` intent、共用入口追查工作流、繁中報告模板、
  Copilot prompt、Codex recipe 與多入口驗收 fixture。明確健檢請求預設保存含證據、finding IDs
  與逐入口 coverage 的 Wiki 報告；待確認業務規則分開標示，使用者指定只回報時零寫入。
- **Codebase audit 歷史與一致性檢查**：健檢現在以目前 source 為主，定向閱讀 `git log`、
  `git show`、`git blame` 的完整 commit 內文與 diff，交叉核對 transaction／side effects、
  設定引用、邏輯／狀態契約與變更完整性；新增 `RISK-*` 技術疑點分類、Git provenance 欄位、
  `validate-code-audit.py` 報告 validator，以及隔離 Git history 驗收 fixture。
- **tgrep 來源探索整合**：共用 Skill 內含 pinned Windows x64 tgrep 1.0.5、SHA-256
  manifest、唯讀 allowlisted wrapper 與共用 source-discovery reference；Interactive/Batch
  Ingest 與 Code Archaeology 可用它定位候選 source，Query 維持 Wiki-first 且不使用 tgrep。
- **NotebookLM 每功能現況 BA／SA**：新增 `codebase-business-analysis-v1` 與
  `codebase-system-analysis-v1` templates、BA／SA pair/locator gates、完整本機
  `documents/`、upload-only `sources/` mapping，以及 Google 官方產品限制與安全控制治理清單。
- **BA／SD standard-aligned 文件工作流**：新增獨立 Business Analysis 與 System
  Design workflows、templates、Copilot prompt adapters 與 Codex recipes；以版本化
  profiles 對齊 ISO/IEC/IEEE 29148:2018、42010:2022、ISO/IEC 25010:2023、
  IIBA Business Analysis Standard v2.0，並把 IEEE 1016-2009 限定為 informative
  歷史組織參考。
- **BA → SA → SD 追溯與 Gap 契約**：新增 standards/coverage/traceability matrices、
  穩定 `SR/NFR/IF`、`DE/VIEW/ADR` IDs、證據閘門 Mermaid 槽位，以及
  managed/user-notes/local-only markers；缺少上游或證據時仍產出並建立具體 Gap。
- **BA 功能需求與完整覆蓋 schema**：新增 `business-requirement` page type、`fr-*`／
  `cap-*`／stable `AC-*` 契約、functional requirement catalog、managed/user-notes/local-only
  markers，以及 local-only codebase functional coverage ledger。
- **文件總覽入口**：新增 `docs/README.md`，集中整理架構、安裝、工作流、驗證、發布、歷史、樣例與測試文件的閱讀路徑。

### Changed

- **Release validation cross-platform hash fix**：以 Git canonical LF bytes 校正 framework coverage ledger 的 14 個來源雜湊與 analyzed discovery ID，避免 Ubuntu GitHub Actions 將 Windows CRLF ledger 判定為 stale，導致 publish job 被跳過。

- **Code Audit v4 MergeReviewer-style review**：保留目前 source-first 與逐功能／逐入口覆蓋，新增 merge commit 的逐 parent 邏輯核對、白話 finding 說明、操作／輸入與預期／實際（或條件式）結果案例，以及 P0–P3 嚴重度排序。Validator 新增 v4 案例、分級、排序與 merge parent 欄位檢查；legacy、v2、v3 報告仍可相容驗證。

- **Scanner 設定與 Audit v3 綁定強化**：standalone scanner 與 NotebookLM exporter 共用嚴格的
  scanner-owned 設定解析與 framework-adapter boundary；target profile 的直接 evidence expansion
  也排除 `.github/instructions`。v3 報告新增必要 `scan_profile`，validator 會重跑 shared scanner，
  比對 snapshot、完整逐檔 path set、category 與 disposition；缺少欄位或舊 v3 報告需重建。

- **Scanner boundary and Audit v3 contract hardening**：修正 linked regular file 的 boundary 記錄，
  standalone scanner 拒絕 symlink/reparse `notebooklm.toml`，target profile 排除已安裝的
  `.github/instructions` adapter；Audit v3 validator 與 template 共用來源／排除 category allowlist，
  並補齊跨平台回歸測試。

- **Audit v3 與 NotebookLM discovery schema v2**：Code Audit 報告綁定 scanner snapshot，
  逐檔記錄處置並保留 MergeReviewer 式觸發條件、證據、影響與修正方向；NotebookLM 不再因
  目錄名稱排除專案自有 CI/CD、IaC 與工程 tooling，v2 coverage ledger 要求逐檔 disposition。

- **Codebase audit 逐功能 Review 與重跑追蹤**：audit 報告 v3 以 `FUNC-*` 功能／使用情境
  呈現結果、以 API／UI／CLI／job／event／公開介面入口核對 coverage，並要求正常／邊界、驗證／
  授權、狀態、transaction／副作用、重試／冪等、設定／相容性、效能與錯誤可觀測性等情境留有
  檢查證據。每個 finding 同時連結功能與入口；同範圍重跑沿用 ID 並標示 `new`、`still-present`、
  `rechecked-no-longer-observed` 或 `not-rechecked`。Validator 對新報告檢查功能／入口關聯與
  摘要計數，未帶版本標記的既有報告維持 legacy 相容。
- **Codebase audit validator 關聯修正**：v2 validator 現在合併重複入口列的功能 ID，並拒絕
  `功能 Review` 與 `入口覆蓋` 之間存在錯配的功能／入口組合；新增合法共享入口與錯配回歸測試。

- **Codebase audit 改為 source-first 入口探索**：audit 先從目前 Codebase 的目錄、manifest、設定與
  註冊處盤點所有入口，再沿呼叫路徑進行靜態檢查；Wiki 只在業務規則語意缺口時提供補充 context，
  不再限制掃描範圍。共享 Skill、Copilot/Codex adapters、報告模板、驗收 fixture 與 parity contract
  已同步更新，並保留無 Wiki、遺漏／過時頁面與舊報告缺少新入口時的覆蓋驗收。

- **NotebookLM 流程深度與來源完整性**：流程分析工作流、BA／SA 與業務頁模板現在要求從入口沿呼叫鏈記錄觸發條件、逐步行為、資料／狀態變更、結果、失敗去向與來源定位；`analysis-gap`、`evidence-gap`、`business-confirmation` 分開處理。Exporter 在遮罩與安全分割後檢查實際 `sources/*.md` 是否保留流程正文、分支及適用 requirement／rule 正文，並以反例測試拒絕標題或四步摘要；結構檢查不宣稱 NotebookLM 問答已驗證。

- **Installer 與 Release bundle metadata**：Copilot/Codex 共用 surface 同步安裝 tgrep
  wrapper、manifest 與 binary；release `update-manifest.json` 新增 `bundled_tools`，建置
  前驗證固定版本、路徑與 SHA-256，並排除 target 的 `.tgrep/` generated state。
- **Codebase LLM Wiki-only 目錄分層**：文件依 product／operations／history 分類，測試依
  contracts、installer、NotebookLM、release、samples、tgrep 與 Wiki 責任分組；所有公開路徑、
  Wiki sources 與驗證入口同步更新。
- **公開文件契約同步**：README、Codex、docs hub、工作流／安裝／驗證手冊與測試導覽同步
  `tests/tgrep/`、13 個操作情境、NotebookLM schema-v6 輸出路徑與 tgrep 來源探索邊界；
  Codebase audit 增列為第十二個 machine operation，維持 installer contract v6 與產品版號。
- **NotebookLM discovery 邊界收斂**：Wiki 是唯一持久知識層；一般產品文件照常納入安全
  discovery，不再依賴 `docs/knowledge`、`docs/work` 或 delivery outcome 的 AI SDLC 特殊排除。

- **NotebookLM Exporter schema v6**：每次以當下安全 Codebase 重新 discovery，包含
  README、規格、測試與註解，衝突時以程式碼為主；使用者確認一次後自動完成 BA／SA
  文件化、readiness 與原子本機交付。`discovery_id` 與 `preflight_id` 分離，單一 Notebook
  超限時 fail closed，schema v1–v5／BA-only packs 必須完整替換。Upload sources 包含
  共用詞彙、流程目錄與 active evidence-backed 跨功能流程；delivery Outcome 以明確
  exclusion 避免自我參照 discovery cycle。
- **SA 改為 solution-neutral 分析**：保留 `/system-analysis-doc` 與既有路徑，移除
  技術選型、元件配置與部署設計責任，改由 SD 承接；首次重跑無 markers 的 legacy
  SA 時，完整原正文會先保存在 user-notes legacy 區塊。
- **Capability／frontmatter contract v4**：能力面擴充為 13 operations／12 intent
  groups；`standards_profile` 與 `coverage_status` 為向後相容的選填 schema，新工作流
  強制填寫。BA 是可選 NotebookLM business source，SA／SD 維持 traceability，schema
  v5 與 required documents 不變。
- **Copilot/Codex 六流程契約與驗收邊界**：Copilot custom agents 新增
  `disable-model-invocation: true`／`user-invocable: true`，六個高頻 prompts 收斂為連結
  canonical workflow 的薄 adapter；parity 與 tests 固定 metadata、agent reference、
  最小 tools、authorization 與 completion coupling。文件明確限定 prompt files 為 VS Code
  本機入口，Copilot 標示 `static-compatible / runtime-unverified`；Codex CLI 0.152.1
  已於 2026-09-03 完成六項各 3/3，標示為 `runtime-verified`。
- **本機驗證與手動發版**：移除 `.github/workflows/ci.yml` 與 `release.yml`，刪除
  installer 的 workflow 特例；維護者改在隔離 worktree 以 Python 3.11/3.14 執行完整
  gates，再明列 ZIP、TAR.GZ、manifest、checksums 四個資產執行 `gh release create`。
- **NotebookLM Exporter schema v5 BA-only contract**：改用
  `business-functional-requirements-v2`／`business-only-ba-v2`，全量分析安全 codebase（預設包含
  behavioral tests），要求每個安全檔案具有 non-gap disposition，只 materialize BA Wiki。
  Raw code/config/business evidence/traceability 永不進入 upload sources；DLP 改為分析副本、
  managed Wiki 與 exact final payload 的 mask-then-residual-block，移除 allowlist。Enterprise
  hard/safety byte limits更新為 500/450 MB，舊 schema v1–v4 pack 要求 full rebuild。
- **GitHub Repo 導覽**：重整根目錄 README 的專案結構圖與文件索引，保留既有 `.agents/`、`.github/`、`.codex/`、`samples/`、`tests/`、`tools/` 與 `wiki/` 路徑契約。
- **NotebookLM Exporter 改為 BA-first knowledge contract**：manifest 升級至 schema v4 與
  `business-first-ba-v1`，以 business process、business rule、glossary、knowledge gaps 和
  明確 evidence state 作為必備來源；business evidence 必須保留，technical traceability
  改為獨立可選附錄。新增 `business_source_paths`、`include_traceability`、兩次 preflight
  workflow、舊 retrieval contract full-rebuild migration，以及固定 BA 驗收題組。

### Removed

- **AI SDLC 工作流本體**：移除 repo-local AI SDLC skills、canonical knowledge/work records、
  formal requirements records 與指定 benchmark scratch；保留兩份 Codebase LLM Wiki 產品變更摘要。

- **Durable Guide 與 Explicit Delegation active capabilities**：capability contract 升至
  v5，收斂為 11 operations／11 intent groups；移除 Guide workflow/template/prompts、
  兩平台 Repo-local Wiki agent profiles 與 Codex fan-out 設定。剩餘 Copilot prompts
  改用 built-in `agent`；fresh install 不再包含 14 個舊路徑，upgrade 只列為
  `obsolete_paths` 且不自動刪除。既有 `type: guide`、Guides index、`guide` log 與
  NotebookLM `project-guides` mapping 保持可讀相容。
- **即時 SQL／資料庫查詢能力**：移除 Wiki Query 的 SQL Server／MSSQL 規則、工具呼叫、
  schema／metadata discovery、`SELECT` 與 MCP／app／CLI fallback；需要目前資料庫狀態的問題
  改列為未驗證 gap。新安裝不再包含舊規則檔，升級僅以 `obsolete_paths` 回報並保留既有檔案；
  Repo 內的 `.sql`、migration 與 schema 仍維持唯讀 source evidence。

### Fixed

- **NotebookLM 最終 readiness 與 Windows UTF-8 hooks**：delivery Outcome 改列
  `delivery_execution_evidence`，不參與業務 discovery identity；Codex Windows hooks
  在 Git root 探測前固定 UTF-8 console encoding，全量 runner 逐項列出環境 skip。

- **六流程 Codex UAT 修復**：18 個有效 Task Tracker runs 保存 JSONL tool events、
  before/after hashes 與 deterministic checks；首輪發現的 Windows installer DACL、
  overview index completeness 漏報及 archaeology persisted-page orphan 均加入 regression，
  修正後對應情境重新取得完整 3/3。
- **Windows installer staging ACL**：Windows 不再使用 Python 3.13+ 會建立 owner-only
  DACL 的 `tempfile.mkdtemp()` 作為 stage；改以安全隨機 sibling 目錄繼承 target parent
  ACL，並用 `icacls` 驗證移入目標的 framework files 保留 inherited access。
- **Lint overview index completeness**：`overview.md` 仍免除 orphan warning，但不再跳過
  index completeness；未列於 `wiki/index.md` 時會穩定回報 `index_missing`。
- **Archaeology 持久化 inbound coupling**：保存 synthesis page 時除 page/index/log 外，
  必須由相關內容頁建立語意 wikilink，防止只被 index/log 連入的 orphan page。

- **Codex hook 跨 cwd 啟動**：POSIX/Windows commands 由 session cwd 先解析 Git root，
  非 Git 安裝 root 回退目前目錄；新增 repo root、Git 子目錄與非 Git root 的實際
  invocation regression。
- **Source symlink 與 Windows canonical path**：修正 escape fixture 使 target 真正在
  Repo 外，固定 Repo 內 symlink 追蹤 resolved digest、Repo 外 symlink/reparse 拒絕，
  並在 filesystem fallback 比較前 resolve 8.3/full paths；installer 測試改驗證穩定
  `symlink or reparse point` 錯誤契約。
- **NotebookLM exclusion-aware fallback traversal**：exporter 與 Wiki stale digest fallback
  改用 top-down 剪枝 walker；保留 ignored、untracked、nested repository 的 runtime source，
  在進入 `.git`、dependencies、generated/cache、tests、CI/IaC、tooling、Wiki/output 等
  排除目錄前停止遞迴，並以 bounded metadata-only root summary 回報排除範圍與 truncation，
  避免大型專案在全量 fallback 掃描時因無界 `rglob` 超過 timeout。
- **NotebookLM filesystem-root inventory**：exporter 改以明確 `--root` 的檔案系統內容作為
  inventory 邊界，不要求 `.git` 或 clean working tree，也不因 nested repository 阻擋；
  NotebookLM preflight 的 Wiki lint 停用 Git dirty-path、commit-date 與 log-baseline lookup，
  但保留安全排除、內容 hash、DLP 與 preflight identity。
- **NotebookLM Wiki-first direct lookup**：Exporter 新增 `query-index` Markdown router，
  將最多五個主要來源群組、文件優先/evidence 查核、直接回答、引用與 gap 契約帶入
  NotebookLM；manifest/preflight 暴露 retrieval contract，README 提供 Custom instructions
  與同一本 Notebook 的一次性清空重傳步驟。
- **NotebookLM mixed-language word estimation**：exporter 改用
  `han_characters_plus_non_han_tokens` 加總模型，修正繁中敘事與程式碼混合時以
  `max()` 估算造成的 source 字數低估，並在 manifest/preflight 暴露計數模型。
- **NotebookLM local Basic DLP gate**：exporter 新增離線 deterministic 檢核，涵蓋
  信用卡、金融帳號、GCP credentials、GCP API key 與明文密碼；未 allowlist 的 finding
  會阻擋 preflight/apply，安全報告不保存命中值，manifest 升級至 schema v3。
- **Generated cache boundaries**：將 `.mypy_cache/` 與 `.ruff_cache/` 納入 Git ignore、release archive 與 NotebookLM evidence exclusion，並補上回歸測試。
- **Windows path spelling parity**：NotebookLM exporter 接受同一 Repo 的 Unicode 長路徑與 8.3 短路徑表示，同時維持 symlink/reparse 與 repository boundary 的 fail-closed 檢查。
- **Hook payload type safety**：PreToolUse 與 PostToolUse 對合法 JSON 但非 object
  的 host payload 不再拋 `AttributeError`；write guard fail closed，log reminder
  安全 no-op，並補上 regression coverage。
- **Hook audit path safety**：SessionStart/PostToolUse audit writers 現在拒絕 repo
  外、symlink 與 Windows reparse-point path，避免 audit state 跟隨連結寫出 framework root。
- **Wiki read boundary and hook resilience**：Wiki stale/frontmatter/lint/stats tools
  在讀取前拒絕 symlink/reparse tree，validate-log 也獨立驗證 log containment；
  SessionStart 對 unsafe 或非 UTF-8 Wiki/log 檔案安全跳過並維持 bounded context，
  補上 regression coverage。
- **NotebookLM Wiki pre-read boundary**：exporter 在收集任何 Wiki page 前先驗證
  regular tree，拒絕 symlink/reparse point，避免安全檢查前讀取外部內容；補上 invalid
  external junction regression coverage。
- **CLI root boundary parity**：lint 與 NotebookLM CLI 在 canonicalization 前拒絕使用者
  提供的 symlink/reparse root，避免命令列入口繞過 regular-tree safety guard；補上兩個
  root-level regression cases。
- **Log CLI boundary parity**：validate-log CLI 保留 lexical log path 到 regular-tree
  驗證完成，避免 symlink/reparse parent 在 canonicalization 後繞過 append-only guard；
  補上直接 CLI regression。
- **Exporter library root boundary**：NotebookLM page collection 也拒絕 symlink/reparse
  project root，讓直接 library 呼叫與 CLI 的 repository boundary 保持一致。
- **Malformed state fail-closed handling**：exporter、installer、Wiki validators 與 release
  CLI 對非 UTF-8 config/manifest/journal/page state 回傳受控錯誤，不再讓 UnicodeDecodeError
  穿透成 traceback；補上 exporter malformed-state regression。
- **Framework license path parity**：framework guard allowlist 補上 `LICENSE.txt`，
  與 release readiness 支援的三種 LICENSE 檔名一致。
- **NotebookLM scale regression**：新增 500 個 synthetic module 的 full preflight/apply
  regression，將大規模 Wiki 證據從一次性手動檢查提升為可重跑測試。
- **Hook and quality CLI contract coverage**：補齊雙平台 hook payload/mode/error matrix
  與 stale/frontmatter CLI exit-path regression，讓安全邊界與使用者入口都有直接測試。
- **Release CLI encoding**：release validate/build CLI 強制 UTF-8 stdout/stderr，修正
  Windows 非 ASCII workspace path 造成 JSON output decode failure 的跨平台問題。
- **Atomic output recovery coverage**：補上 NotebookLM output replacement failure regression，
  驗證舊 pack、manifest 與 source 在 commit 失敗後恢復，並清理暫存 stage/backup。
- **Crash recovery journal**：installer 與 NotebookLM exporter 新增 active/committed
  transaction journal，並以子程序終止測試驗證下一次操作能恢復未完成的 atomic replacement。
- **Concurrent transaction protection**：installer 與 NotebookLM exporter 以 Windows
  `msvcrt` / POSIX `fcntl` sibling lock 序列化同一 target/output 的 apply/commit；並行 writer
  fail closed；release/export inventory、跨程序 regression 與 Git ignore 都排除 sibling recovery metadata。
- **NotebookLM config boundary**：明確指定的 `--config` 現在在讀取前必須位於 Repo root
  內，並拒絕 symlink/reparse path，避免設定檔讀取越過 exporter 的 repository boundary。
- **Recovery artifact boundaries**：installer/exporter 的 stage、backup 與 journal temporary
  artifacts 不再進入 NotebookLM evidence inventory 或 release archive，並加入 Git ignore
  與 crash-window regression coverage。
- **CI workflow contract coverage**：新增 regression 釘住 Linux/Windows Python matrix
  與 release validate/build/publish gate，避免 workflow 宣告與產品契約漂移。
- **Managed index write safety**：`rebuild-index.py` 在讀取或更新 index 前拒絕 Wiki
  tree 的 symlink/reparse point，並以 structured error 結束，不跟隨連結寫出 Wiki root。
- **Release output write safety**：release builder 保留 lexical output boundary，拒絕
  output root、parent components 與既有 artifact symlink/reparse points，避免覆寫外部檔案。
- **Installer managed-block idempotence**：修正空白 target 初次安裝後，`AGENTS.md`
  managed block 因前後空白 canonicalization 不一致而在每次 plan 重複回報變更；補上
  Codex/Copilot surface 的 zero-change regression coverage。
- **NotebookLM sensitive-path scope**：敏感檔名判定改為只檢查 repo-relative components，
  避免專案位於 `secrets` 或 `credentials` 父目錄時整體 evidence 被誤排除。
- **Wiki severity documentation**：修正 System Analysis 對 stale source 嚴重度的描述，
  與 check-stale/lint contract 一致區分全數缺失的 Critical 與部分缺失的 Warning。
- **Installer target-root boundary**：CLI 在 canonicalization 前保留 lexical target root，
  因此 target 本身是 symlink 或 Windows reparse point 時會 fail closed，不會繞過安全檢查。
- **Static analysis cleanup**：移除 framework CLI/hook 的未使用 imports/locals 與
  無效 f-string，保持 deterministic scripts 的 F-lint 為 clean。
- **CLI contract hardening**：`check-stale.py`、`validate-frontmatter.py` 與
  `wiki-stats.py` 現在支援標準 `--help`，並以 no-Git directory source fallback
  regression test 固定離線/乾淨目錄行為。
- **Release/export path safety**：release assets now exclude both platform hook
  fallback audit directories; NotebookLM apply rejects previous-manifest file
  paths that are absolute, traversal-based, or resolve outside the output pack.
- **Security regression coverage**：新增 release audit-log exclusion 與 malicious
  previous-manifest path 的回歸測試，確認失敗時不刪除輸出目錄外檔案。
- **Symlink boundary hardening**：Installer、release builder 與 stale checker 對跨 root
  的 symlink path fail closed，並加入對應的 regression coverage。
- **Windows reparse boundary hardening**：Exporter output、Installer target/source 與
  release source 也辨識 directory junction/reparse point，不讓 `Path.is_symlink()` 的
  Windows 差異繞過 path boundary。
- **Pack and release input validation**：NotebookLM commit output keys、既有 output tree
  與 Installer framework source symlink 均 fail closed；release repository owner/name
  只接受安全的 `OWNER/NAME` 元件。
- **Explicit exporter configuration**：明確指定不存在的 `--config` 檔案會 fail closed，
  不再靜默套用 exporter 預設值。
- **Cross-platform path validation**：Wiki source、hook guard 與 installer target state
  統一正規化 separator 並拒絕 Windows drive-qualified/traversal path，避免在 Linux host
  被誤判為 repo-relative。
- **Exporter identity binding**：CLI `--output` 會納入 NotebookLM preflight identity，
  並提前拒絕 repo root 本身或外部輸出路徑。
- **Exporter output symlink boundary**：在 canonicalize output path 前拒絕 output root
  或其既有 parent components 的 symlink，避免繞過 pack boundary。
- **Exporter limit enforcement**：無法在設定 byte/word limits 內安全切分的 UTF-8
  內容會在 commit 前 fail closed，不再產生超限 chunk。
- **Sensitive path exclusion**：NotebookLM scan 會檢查完整路徑元件，連同 `secrets/`、
  `credentials/` 等敏感目錄下的檔案一併排除。
- **Release artifact isolation**：release builder 排除 `.env`、credentials/secrets、private-key
  paths 與 repo 內自訂 output tree，避免敏感資料或既有產物被重複封裝。
- **Generated audit isolation**：NotebookLM scan 與 release builder 一致排除兩平台 fallback
  hook audit directories，避免本機產生狀態進入 evidence 或 release assets。
- **Codex lifecycle 與設定契約**：SessionStart now covers `clear`/`compact`，改用
  `max_concurrent_threads_per_session`，parity check 驗證 canonical 設定與 compact context。
- **唯讀 agent 邊界**：Codex query、lint、archaeology agents 明確設定
  `sandbox_mode = "read-only"`，並將修復交回父 agent 或 write-capable workflow。
- **Copilot delegated tool boundary**：query 不再暴露 shell/agent；lint 與 archaeology
  不再暴露直接 edit，並由 parity 與 contract tests 固定 read-only tool surface。
- **Copilot shell boundary documented**：明確記錄 `execute` 對應 shell，profile instruction
  不是技術 sandbox；實際唯讀保證仍需 host permission/sandbox smoke。
- **Prompt workflow binding**：Copilot ingest/query/lint/ADR/guide/synthesis/SA/export
  entrypoints 明確載入 authoritative references，並由 contract test 固定授權與 index/log coupling。
- **Cross-platform source paths**：stale checker 與 aggregate digest 會正規化 Windows-style
  repo-relative separators，避免在 Linux CI 將合法 Wiki sources 誤判為 missing。
- **Hook 與 exporter 回歸**：補上真實 apply-patch payload、nested hook output、symlink
  path escape、200-page lint regression，以及 NotebookLM preflight coverage status。
- **跨平台驗證**：CI 將 Windows Python 3.11 提升為完整 suite，並 compile 所有 Skill scripts/hooks。

## [0.2.0] — 2026-08-21

### 新增

- **強制 NotebookLM preflight/apply 契約**：preflight 回傳 inventory hash、
  `preflight_id`、必要文件與 lint readiness；apply 重新掃描並拒絕 stale ID、
  不完整文件或 Critical findings
- **Installer contract v3**：新增 managed instruction blocks、upstream fingerprint
  manifest、user-only preservation、two-sided conflicts、動態 starter 日期與
  staged atomic rollback
- **Wiki provenance v2**：新增 `summary`、`derived_from`、`source_digest`，並加入
  aggregate content freshness、append-only log validator 與 managed index region
- **三種 guard mode**：新增 `wiki-only`、`coexist`、`framework`，保留 `target`
  作為 `wiki-only` alias，並擴充 framework 的 `VERSION` / `tools/` 維護邊界
- **框架自我攝取與 CI**：新增 system architecture、五個功能 module、function
  catalog、System Analysis，以及 Linux Python 3.11/3.14 與 Windows smoke workflow
- **公開發布治理**：`VERSION` 升至 0.2.0；在擁有者選擇 LICENSE 前 release
  validate/build fail closed；上游方法論改為 attribution、原創摘要與來源連結

- **Query／Lint follow-up actions**：高價值 Query 與 Lint findings 會依共用契約提供有界的 Synthesis、Guide、重新 Ingest、Lint 或暫不處理選項；Query 維持唯讀，更新與修復仍遵守既有 preview/confirmation 與 index/log 規則。
- **NotebookLM 全專案功能文件化**：`--preflight` 每次唯讀掃描可分享的 runtime source、必要 config/manifests、schema/migrations 與既有文件，回報完整納入/排除 inventory、Wiki coverage、文件計畫、容量與未驗證項目；確認後由 Agent 依功能產生繁體中文分層 Wiki。
- **Documents-first source pack schema v2**：新增功能群組 `notebooklm_group`、project function catalog 模板、`docs:<group>` / `evidence:<group>` stable IDs、舊 manifest v1 遷移與透明 `source_budget` omission；Enterprise hard/safety limits 對齊 200/180 MB 與 500,000/450,000 words。
- **NotebookLM Enterprise 離線匯出**：新增 Wiki-first `notebooklm_export` operation、共用 `export-notebooklm.py`、穩定 source IDs、manifest、增量 upload plan、容量/字數上限與敏感/生成檔排除；Copilot/Codex 只產生本機 `.notebooklm/`，不自動呼叫或上傳 NotebookLM
- **版本化發佈契約**：新增 `VERSION`、穩定 SemVer tag 驗證、GitHub Release
  workflow、ZIP/TAR.GZ 下載資產、SHA-256 checksums 與供未來 Extension 使用的
  `update-manifest.json`；installer 同步保存 `framework_version`。
- **Predictability contract**：contract v2 新增九個 intent groups、十個
  machine operations、authorization policy 與完整 entrypoint mapping
- **唯讀 Wiki lint**：新增 `lint-wiki.py` 與 `rebuild-index.py --check`，
  deterministic 檢查 frontmatter、sources、links、orphans 與 index，並把
  contradictions／module coverage 標為 `agent_review_required`
- **完整 page templates**：補齊 overview、architecture、dependency、
  guide 與 synthesis assets，`page-types.md` 收斂為 template catalog
- **Predictability regression**：新增 installer allowlist、upgrade Wiki
  preservation、instruction budget、canonical hooks、SessionStart budget 與
  lint JSON regression tests
- **Repo 產品化文件分層**：新增 `docs/architecture/`、`docs/setup/`、`docs/workflows/`、`docs/validation/` 與 `docs/history/`，將架構、安裝、11 個工作流、驗證與歷史脈絡從單一 README 拆分為可導覽文件
- **Task Tracker E2E 樣例**：新增無第三方依賴的 `samples/task-tracker/`，涵蓋 entity、repository abstraction、設定驗證、狀態轉換、錯誤分支、injected clock 與 Copilot/Codex 手動驗收流程
- **Repo 格式、write guard 與 sample contract 測試**：驗證本機文件連結、framework/target guard boundary、雙 surface 安裝與 sample raw-source hashes
- **乾淨 Target Wiki starter**：Installer 改由 `.agents/skills/codebase-wiki/assets/wiki-starter/` 建立目標 Wiki，避免複製框架自身的文件 sources 與活動歷史

- **獨立框架安裝器與 parity manifest**：新增無第三方依賴的 `install-framework.py`、`install` / `upgrade` dry-run／apply 流程、legacy path 回報、`.agents/skills/codebase-wiki/capabilities.json` contract v2 與 `parity-check.py`

- **雙入口 SSOT references**：新增並鏡像 `intent-routing.md`、`log-operations.md`、`mssql-evidence-rules.md`、`hooks-specification.md`、`adr-workflow.md`、`code-archaeology-workflow.md`、`guide-workflow.md`、`synthesis-workflow.md`，讓 Copilot 與 Codex 入口各自獨立安裝但以同步檢查維持一致
- **新增 Copilot prompts**：加入 `/code-archaeology` 與通用 `/save-guide`，保留 `/onboarding-guide` 作為新人導覽專用入口
- **新增 deterministic validation scripts**：加入並鏡像 `validate-frontmatter.py` 與 `check-dual-entry-sync.py`，分別驗證 wiki frontmatter schema 與 `.agents` / `.github` skills、`.codex` / `.github` hook scripts 是否漂移
- **新增 hook guard mode config**：新增 `.github/hooks/config.toml`，並在 `.codex/config.toml` 加入 `[wiki_guard] mode`，支援 `target` 與 `framework` 兩種寫入邊界
- **Codex 版完整重建**：依 OpenAI Codex customization surface 重新落地 `AGENTS.md`、`Codex.md`、`.agents/skills/codebase-wiki/`、`.codex/config.toml`、`.codex/hooks.json` 與 `.codex/agents/*.toml`，讓 README 宣稱的 Codex 支援有實體檔案支撐
- **Codex hook 官方 schema 對齊**：Codex hooks 使用 `SessionStart`、`PreToolUse`、`PostToolUse` 事件與 `hookSpecificOutput` 輸出格式，並保留 `.codex/hooks/logs/` 到 `.codex-hook-logs/` 的 audit fallback
- **README 新增 Codex 版完整使用範例**：新增從安裝、初始化、增量維護、wiki-first query、synthesis 保存、SA 系統分析文件、SQL Server live evidence、lint 修復、custom agents delegation 到交付前檢查的端到端操作劇本
- **雙入口同權維護說明**：README 與 Codex.md 補上 Copilot ↔ Codex parity table，明確定義兩邊維持同一組 wiki 能力、邊界、安全規則與驗收結果，但各自使用平台原生入口
- **Codex 自然語言 recipe 對照**：Codex.md 新增 9 個 Copilot slash prompt 對應的 Codex recipe，包含 SA 系統分析文件產出，避免偽造 Codex project-level custom slash prompts
- **wiki-query SQL Server live evidence 同步支援**：GitHub Copilot 端 `wiki-query` 新增 VS Code Microsoft SQL Server extension tools 後，Codex 端同步在 `AGENTS.md` 與 `.codex/agents/wiki-query.toml` 補上資料庫證據規則，允許 schema discovery、metadata lookup 與有界線的唯讀 `SELECT`
- **新增 Codex 原生框架結構**：加入 `.codex/` 與 `.agents/skills/codebase-wiki/`，讓 OpenAI Codex 可使用 project-local hooks、custom agents 與 repo-local skill，而不必依賴 Copilot `.github/` 元件
- **新增 Codex custom agents**：將 `.github/agents/` 五個 Copilot agent 轉寫為 `.codex/agents/*.toml`，包含 `wiki-keeper`、`wiki-ingest`、`wiki-query`、`wiki-lint`、`wiki-archaeologist`
- **新增 Codex hooks**：加入 `.codex/hooks.json`，呼叫共用 Skill 下的 canonical hooks，提供 `SessionStart` 狀態摘要、`PreToolUse` 寫入保護與 `PostToolUse` log reminder
- **新增 Codex repo-local skill**：將 `codebase-wiki` skill 複製到 `.agents/skills/codebase-wiki/`，並加入 `agents/openai.yaml` 作為 Codex skill metadata
- **新增 SA 系統分析文件 workflow**：`$codebase-wiki` 現在可依 wiki-first 流程產生 Markdown SA 文件，使用 `wiki/synthesis/`、`type: synthesis` 與 `tags: [synthesis, system-analysis]`，並提供 coverage gap 標示規則與模板
- **新增 OpenAI Codex 版入口**：加入根目錄 `AGENTS.md`，將 Codebase LLM Wiki 的意圖路由、Ingest / Query / Lint / Archaeology / ADR 工作流程、frontmatter 規格與禁止事項整理成 Codex 可直接讀取的專案指令
- **README 新增雙版本使用說明**：補上 GitHub Copilot 版與 OpenAI Codex 版的支援矩陣、安裝方式、快速開始、自然語言工作流與相容性說明
- **新增無外部依賴的 frontmatter parser**：加入 `.github/skills/codebase-wiki/scripts/frontmatter.py`，讓 `check-stale.py`、`rebuild-index.py`、`wiki-stats.py` 在沒有 `PyYAML` 的環境也能執行
- **新增 hook 稽核輸出忽略規則**：根目錄 `.gitignore` 新增 `.github/hooks/logs/` 與 `__pycache__/`

### 變更

- **NotebookLM 匯出語意升級**：Wiki 從唯一掃描邊界改為可增量更新的知識基線；每次重跑仍重掃整個安全專案範圍，先保留完整功能文件，再以剩餘預算加入關鍵原始 evidence。
- **Installer allowlist 與 action 分離**：只發佈 `codebase-wiki` Skill；
  `install` 建立 starter Wiki，`upgrade` 永遠保留既有 Wiki，conflict-safe
  策略維持不變
- **Progressive disclosure**：`SKILL.md`、`AGENTS.md`、Copilot instructions
  與 Wiki file instructions 收斂為 router／不變量；各 branch 使用具
  completion criterion 的 reference
- **Explicit delegation 統一**：Copilot/Codex agent descriptions 都以前置
  marker 宣告 explicit-delegation only；Query 維持唯讀並只建議獨立後續
  操作
- **Canonical hooks**：移除兩平台鏡像 scripts，設定統一呼叫
  `.agents/skills/codebase-wiki/scripts/hooks/`；SessionStart 限制為 30 行／4 KB
- **README 收斂為產品入口**：根 README 改為專案定位、結構、核心元件、特色、快速開始、E2E 樣例與文件索引；詳細操作移至 `docs/`
- **Framework guard boundary 擴充**：framework mode 允許 `docs/`、`samples/`、`tests/`，target mode 維持只允許 `wiki/`；Copilot/Codex 設定共用 canonical hook scripts
- **歷史文件歸檔**：`llm-wiki.md` 與 `prompt.txt` 移至 `docs/history/`，不刪除原始內容，並同步更新 Wiki sources 與內部連結
- **框架 Wiki 同步**：更新 `wiki/overview.md`、`wiki/guides/framework-introduction.md` 與 index，並在 append-only log 追加產品化重整紀錄

- **移除手動 `.github/skills` 鏡像**：現代 Copilot 與 Codex 共用 `.agents/skills/codebase-wiki/`；VS Code prompt 仍保留為 IDE 入口糖衣，CLI 透過 agents、skills 與自然語言使用
- **統一寫入語意**：Query／Archaeology 預設唯讀，只有明確確認才持久化 Wiki；hook guard 明確定位為 edit-tool 防呆層，不取代 shell sandbox

- **入口內 DRY 收斂**：`AGENTS.md`、`.github/copilot-instructions.md`、`.github/instructions/wiki-pages.instructions.md`、`SKILL.md` 與 wiki agents 改為保留摘要並指向對應 references；frontmatter、log operation、SQL live evidence 與 workflow 細節不再多點展開
- **Intent routing 統一為 9 類**：Install / setup、Ingest、Query、Lint、ADR、Synthesis / Guide、System Analysis / SA、Archaeology、Delegation 在 Copilot keeper、Codex keeper、AGENTS、SKILL 與 Copilot instructions 中對齊
- **Log operation 清單統一**：`wiki/log.md` operation 統一為 `ingest|query|lint|update|init|adr|synthesis|guide|archaeology`
- **Hook scripts 跨平台共用**：`wiki-session-init.py`、`wiki-write-guard.py`、`wiki-log-reminder.py` 使用單一 canonical implementation，平台設定只提供 adapter 參數
- **README / Codex.md 更新**：補上新 prompts、guard mode 安裝提醒、frontmatter validation、雙入口 sync check 與 reference-first SQL 規則
- **README Codex Workflow 功能範例擴寫**：新增「Codex 版完整使用範例」與「Codex Workflow 功能範例（逐項）」章節，逐項覆蓋 Interactive Ingest、Batch Ingest、Query、Query+SQL Server live evidence、Lint、Archaeology、ADR、Synthesis、Guide、System Analysis / SA、Delegation，每項皆提供何時使用、可直接貼上的 prompt、預期產出與驗收重點
- **Codex project instructions token 最佳化**：AGENTS.md 收斂為短核心規則，長流程與模板維持在 `$codebase-wiki` skill 的 `.agents/skills/codebase-wiki/` 下，讓 Codex 透過 progressive disclosure 按需載入
- **Codex hooks feature key 更新**：`.codex/config.toml` 改用 `[features] hooks = true`，保留 `agents.max_threads = 6` 與 `agents.max_depth = 1`，避免遞迴 subagent fan-out 增加 token 與 latency
- **Codex hook audit fallback**：canonical hooks 在 `.codex/hooks/logs/` 因 Windows ACL 無法寫入時，會退到 root-level `.codex-hook-logs/`
- **Codex Query 流程加入 DB live evidence 契約**：Query 回答若使用 DB-derived result，必須標註 `connected_at`、`source_tool`、`server`、`database`、`query_scope`、`result_limit`、`row_count`、`freshness_note`；DB 證據不得寫入 wiki frontmatter `sources`
- **README 補上資料庫 Live Evidence 說明**：新增 Copilot / Codex 入口的 SQL Server live evidence 對照、唯讀限制、fallback 原則與查詢範例
- **AGENTS.md 對齊 Codex 原生路徑**：將 Codex skill 與輔助腳本路徑從 `.github/skills/codebase-wiki/` 更新為 `.agents/skills/codebase-wiki/`，並補充 `.codex/agents` 只在明確委派時使用
- **README 改為三層 Codex 說明**：Codex 版文件現在同時描述 `AGENTS.md`、`.codex/`、`.agents/skills/`，並新增 Codex Custom Agents 對照表與 Codex Hooks 說明
- **wiki-query 唯讀契約**：Query 可提出 re-ingest、lint 或 synthesis
  建議，但不直接寫入或自動 Hand-Off
- **統一 wiki agents 的 `tools` 宣告格式**：`wiki-keeper`、`wiki-query`、`wiki-ingest`、`wiki-lint`、`wiki-archaeologist` 全數改為 inline YAML array（例如 `tools: [read, edit, search]`），讓代理能力清單更精簡且更容易比對
- **Hook 設定對齊 GitHub Copilot hooks schema**：三個 hook 設定檔改為 `version: 1`，事件名稱改用 `preToolUse`、`postToolUse`、`sessionStart`，並改以 `bash` / `powershell` 與 `timeoutSec` 宣告執行方式
- **wiki agents manifest 移除非官方 frontmatter 欄位**：`wiki-keeper`、`wiki-query`、`wiki-ingest`、`wiki-lint`、`wiki-archaeologist` 不再在 frontmatter 中宣告 `hooks:` 或 `agents:`，避免讓維護者誤以為 Copilot 會自動載入這些非標準欄位
- **Hook 輸出策略調整為稽核工件**：`wiki-log-reminder.py` 與 `wiki-session-init.py` 不再嘗試輸出 `systemMessage` 注入 agent context，改為寫入 `.github/hooks/logs/` 下的稽核檔案
- **Index / Log frontmatter 規格正式化**：`index.md`、`log.md` 現在明確使用 `type: index` / `type: log`，並要求 `sources: []` 與 `tags`
- **ADR 規格統一**：ADR 的決策狀態改由 `decision_status` 表示，`status` 保留給頁面生命週期（`active` / `stale` / `placeholder`）

### 移除

- **移除本機搜尋 Runtime**：刪除 `.codebase-wiki/`、受管 venv、SQLite FTS5 索引、Tree-sitter parsers／query packs，以及 `setup`、`doctor`、`index`、`search`、`show` 命令
- **移除舊結構索引腳本與快取寫入例外**：刪除 `structure-index.py`、`tree-sitter-preflight.py` 和 runtime-only 測試；target mode write guard 回復為只允許 `wiki/`
- **Breaking migration**：舊 target repo 的 `.codebase-wiki/` 不會被 upgrade 自動刪除；新安裝器只透過 `obsolete_paths` 回報，必須確認沒有人工內容後手動清理

### 修正

- **修正 Copilot keeper 意圖缺漏**：`.github/agents/wiki-keeper.agent.md` 補齊 Synthesis / Guide、Install / setup、Delegation，並改指向 `intent-routing.md`
- **修正目標 repo write guard 過寬**：target mode 現在只允許 `wiki/` 寫入；framework mode 才允許框架 schema/docs 路徑
- **修正多處 log operation 不一致**：Copilot instructions、wiki page instructions、prompts 與 docs 對齊 `log-operations.md`
- **README / 實體檔案一致性修復**：恢復 README 中列出的 Codex 入口檔案，避免 `AGENTS.md`、`Codex.md`、`.codex/` 與 `.agents/skills/codebase-wiki/` 被文件引用但不存在
- **Codex write guard 對齊框架維護規則**：`.codex/hooks/scripts/wiki-write-guard.py` 現在允許明確的框架維護工作更新根目錄 `README.md`、`ChangeLog.md`、`Codex.md`、`llm-wiki.md`、`prompt.txt` 與 `AGENTS.md`
- **`wiki-write-guard.py` 改為真正可執行的寫入保護**：直接輸出 `permissionDecision` / `permissionDecisionReason`，並解析 `toolArgs`，現在會實際拒絕對 `wiki/`、`.github/` 以外路徑的寫入
- **三個輔助腳本移除 `PyYAML` 硬依賴**：`check-stale.py`、`rebuild-index.py`、`wiki-stats.py` 已改用內建 frontmatter parser
- **Windows 終端輸出相容性修正**：三個輔助腳本在執行前會切換為 UTF-8 stdio，避免 CP950 主控台因 emoji 或非 ASCII 字元輸出失敗
- **Codex Windows Hook 啟動修正**：三個 Codex Hook 改用 workspace-relative、`cmd.exe` 相容的命令，移除造成 `PostToolUse hook (failed)` 的 PowerShell `$()` 與巢狀引號
- **`rebuild-index.py` 產出的 `index.md` frontmatter 與規格同步**：自動補上 `sources: []` 與 `tags: [index]`

### 受影響的檔案

| 檔案                                                                  | 變更類型                                                                                                                    |
| --------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `AGENTS.md`                                                           | 新增 / 更新（OpenAI Codex 版專案指令；Query 流程新增 SQL Server live evidence 規則）                                        |
| `README.md`                                                           | 更新（新增 Copilot / Codex 雙版本說明、Codex custom agents、hooks、資料庫 Live Evidence，以及 Codex workflow 功能逐項範例） |
| `ChangeLog.md`                                                        | 更新（追加 README 的 Codex workflow 功能範例擴寫紀錄）                                                                      |
| `.agents/skills/codebase-wiki/references/system-analysis-workflow.md` | 新增（Codex SA 系統分析文件 workflow）                                                                                      |
| `.agents/skills/codebase-wiki/assets/system-analysis-template.md`     | 新增（Codex SA 文件模板）                                                                                                   |
| `.github/prompts/system-analysis-doc.prompt.md`                       | 新增（Copilot SA 文件 slash prompt）                                                                                        |
| `.github/skills/codebase-wiki/references/system-analysis-workflow.md` | 新增（Copilot SA 系統分析文件 workflow）                                                                                    |
| `.github/skills/codebase-wiki/assets/system-analysis-template.md`     | 新增（Copilot SA 文件模板）                                                                                                 |
| `.codex/config.toml`                                                  | 新增（Codex hooks 與 subagent defaults）                                                                                    |
| `.codex/hooks.json`                                                   | 新增（Codex hook 事件設定）                                                                                                 |
| `.codex/agents/wiki-keeper.toml`                                      | 新增（Codex wiki 路由 custom agent）                                                                                        |
| `.codex/agents/wiki-ingest.toml`                                      | 新增（Codex wiki 攝入 custom agent）                                                                                        |
| `.codex/agents/wiki-query.toml`                                       | 新增 / 更新（Codex wiki 查詢 custom agent；同步 SQL Server live evidence 規則）                                             |
| `.codex/agents/wiki-lint.toml`                                        | 新增（Codex wiki 健康檢查 custom agent）                                                                                    |
| `.codex/agents/wiki-archaeologist.toml`                               | 新增（Codex 程式碼考古 custom agent）                                                                                       |
| `.codex/hooks/scripts/wiki-write-guard.py`                            | 新增 / 更新（Codex 寫入保護 hook；允許明確框架維護文件）                                                                    |
| `.codex/hooks/scripts/wiki-log-reminder.py`                           | 新增（Codex log reminder hook）                                                                                             |
| `.codex/hooks/scripts/wiki-session-init.py`                           | 新增（Codex session state hook）                                                                                            |
| `.agents/skills/codebase-wiki/`                                       | 新增（Codex repo-local skill，含 templates、references、scripts）                                                           |
| `.github/agents/wiki-query.agent.md`                                  | 更新（Hand-Off 流程與 VS Code MSSQL tools）                                                                                 |
| `.github/prompts/query-wiki.prompt.md`                                | 更新（+11/-2）                                                                                                              |
| `.github/agents/wiki-keeper.agent.md`                                 | 格式整理（`tools` 改為 inline array）                                                                                       |
| `.github/agents/wiki-ingest.agent.md`                                 | 格式整理（`tools` 改為 inline array）                                                                                       |
| `.github/agents/wiki-lint.agent.md`                                   | 格式整理（`tools` 改為 inline array）                                                                                       |
| `.github/agents/wiki-archaeologist.agent.md`                          | 格式整理（`tools` 改為 inline array）                                                                                       |
| `.github/hooks/wiki-write-guard.json`                                 | Hook schema 對齊（`version: 1`、`preToolUse`、`bash` / `powershell`）                                                       |
| `.github/hooks/wiki-log-reminder.json`                                | Hook schema 對齊（`version: 1`、`postToolUse`、`bash` / `powershell`）                                                      |
| `.github/hooks/wiki-session-init.json`                                | Hook schema 對齊（`version: 1`、`sessionStart`、`bash` / `powershell`）                                                     |
| `.github/hooks/scripts/wiki-write-guard.py`                           | 寫入防護邏輯修正（改為直接回傳 `permissionDecision`）                                                                       |
| `.github/hooks/scripts/wiki-log-reminder.py`                          | 行為調整（改寫入 `.github/hooks/logs/wiki-log-reminder.jsonl`）                                                             |
| `.github/hooks/scripts/wiki-session-init.py`                          | 行為調整（改寫入 `.github/hooks/logs/wiki-session-state.md`）                                                               |
| `.github/copilot-instructions.md`                                     | Frontmatter 規格補強（加入 `index` / `log` 與 `sources: []` 說明）                                                          |
| `.github/instructions/wiki-pages.instructions.md`                     | Frontmatter 規格補強（加入 `index` / `log` 與 `sources: []` 說明）                                                          |
| `.github/skills/codebase-wiki/assets/index-template.md`               | 模板修正（補 `sources: []`、`tags: [index]`）                                                                               |
| `.github/skills/codebase-wiki/assets/log-template.md`                 | 模板修正（補 `sources: []`、`tags: [log]`）                                                                                 |
| `.github/skills/codebase-wiki/references/page-types.md`               | ADR 規格修正（加入 `decision_status`，釐清 `status` 語意）                                                                  |
| `.github/skills/codebase-wiki/references/lint-checklist.md`           | `type` 驗證規則補上 `index` / `log`                                                                                         |
| `.github/skills/codebase-wiki/scripts/frontmatter.py`                 | 新增（無外部依賴 frontmatter parser）                                                                                       |
| `.github/skills/codebase-wiki/scripts/check-stale.py`                 | 相依修正（移除 `PyYAML`）                                                                                                   |
| `.github/skills/codebase-wiki/scripts/rebuild-index.py`               | 相依與輸出修正（移除 `PyYAML`、補齊 index frontmatter）                                                                     |
| `.github/skills/codebase-wiki/scripts/wiki-stats.py`                  | 相依與輸出修正（移除 `PyYAML`、UTF-8 stdio）                                                                                |
| `.gitignore`                                                          | 新增忽略規則（hook logs、`__pycache__/`）                                                                                   |
