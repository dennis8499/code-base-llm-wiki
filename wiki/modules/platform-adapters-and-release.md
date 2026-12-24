---
title: 平台 Adapter 與 GitHub Release
type: module
summary: "共用 Skill 以 v9 契約對齊雙平台入口，tag 發佈受 Codex UAT manifest gate 與完整 Python 矩陣證明保護。"
sources:
  - ".agents/skills/codebase-wiki/SKILL.md"
  - ".agents/skills/codebase-wiki/references/intent-routing.md"
  - ".agents/skills/codebase-wiki/assets/target-agents-block.md"
  - "AGENTS.md"
  - ".github/copilot-instructions.md"
  - ".agents/skills/codebase-wiki/capabilities.json"
  - ".agents/skills/codebase-wiki/scripts/parity-check.py"
  - "tests/contracts/test_contracts.py"
  - "tests/contracts/test_code_audit.py"
  - "tests/installer/test_install_framework.py"
  - "tests/fixtures/code-audit/README.md"
  - "tests/fixtures/code-audit/expected-findings.md"
  - "tests/contracts/test_code_audit_validator.py"
  - "tests/fixtures/code-audit/history/README.md"
  - "tests/fixtures/code-audit/history/expected-findings.md"
  - "tools/release.py"
  - "tools/validate_release.py"
  - "tools/prepare_release.py"
  - "tests/release/test_prepare_release.py"
  - "scripts/release_ci.py"
  - "scripts/test_release_ci.py"
  - "tests/release/test_validation.py"
  - "docs/operations/releases/README.md"
  - "docs/operations/validation/README.md"
  - "LICENSE"
  - ".github/workflows/release.yml"
  - ".agents/skills/codebase-wiki/scripts/install-framework.py"
  - "tests/release/test_github_release_workflow.py"
  - "tests/release/features/github-release.feature"
  - "tests/release/scenario_runner.py"
  - "tests/release/test_release.py"
  - ".agents/skills/codebase-wiki/scripts/tgrep-search.py"
  - ".agents/skills/codebase-wiki/bin/tgrep-manifest.json"
  - "tests/tgrep/test_tgrep_search.py"
  - ".agents/skills/codebase-wiki/references/code-audit-workflow.md"
  - ".agents/skills/codebase-wiki/assets/code-audit-template.md"
  - ".agents/skills/codebase-wiki/scripts/validate-code-audit.py"
  - ".github/prompts/code-audit.prompt.md"
  - "Codex.md"
  - ".agents/skills/codebase-wiki/scripts/wiki-visualize.py"
  - ".agents/skills/codebase-wiki/references/visualization-workflow.md"
  - ".gitattributes"
  - ".agents/skills/codebase-wiki/vendor/archify-manifest.json"
  - ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
  - .agents/skills/codebase-wiki/scripts/doctor.py
  - ".agents/skills/codebase-wiki/scripts/check-stale.py"
  - "tests/contracts/test_project_scanner.py"
  - "tests/samples/test_sample_contract.py"
  - "tests/contracts/test_functional_exploration.py"
source_digest: "sha256:f760f5bdeed19036b92ae7b67e4177664f4b4ce091f4fbcf91146e42de8f229d"
derived_from: ["[[system-architecture]]"]
last_updated: 2026-12-24
tags: [module, adapters, validation, release, parity]
status: active
---

# 平台 Adapter 與 GitHub Release

## 安裝診斷與交付證據

獨立發版不要求 WorkflowKit 同時升版。Windows Python 3.14 的 push 驗證另存 `release-evidence-<SHA>-<attempt>`，保留 14 天。上傳步驟明確包含隱藏目錄 `.release-ci` 下的 `release-proof.json`，不重傳 ZIP。下游須核對成功執行、固定來源、套件雜湊與檢查範圍。缺少選用摘要時仍可自行驗證。

發布測試需在隔離目錄解壓兩個平台的套件，再分別啟動安裝器。精簡測試副本也須包含 `install_state.py`，避免誤用框架工作區的升級指紋模組。

`doctor.py` 在框架檢查雙平台，在目標專案依安裝狀態檢查單一入口、守衛、版本與 Wiki。退出碼 0、1、2 分別代表必要檢查正常、警告及錯誤。Node.js 與 tgrep 的確認範圍限於本機可用性或清單比對。

兩個 ZIP 從根版本產生相同的 Skill 版號，詳見 [[release-and-update]]。正式支援與 CI 驗證範圍是 Windows x64；macOS／Linux 不承諾支援，也不納入正式驗證。Codex host UAT 與 Copilot 靜態契約分開記錄；發布說明保留 `static-compatible / runtime-unverified`，避免將單一 host 實測外推。

## 查詢與功能盤點

兩個入口按意圖選擇流程。查詢先讀 Wiki 索引，完整功能盤點則從指定專案的目前原始碼開始。

## Skill 分流與完成條件

Skill 入口保留共用邊界、輸出及完成條件；各意圖的 workflow 統一由
`references/intent-routing.md` 維護，只載入目前分支的參考文件。Query 先查 Wiki；
功能探索與 Codebase audit 先讀目前來源。
明確的合併／上版分支審查保持其原流程，不轉成 Wiki 健檢。

查詢後的具體預覽只需一次範圍授權；完整 Ingest／探索／audit 保留逐檔及入口覆蓋、
未讀項與漂移缺口。平台指引從請求連到共用 workflow，parity 核對每個 prompt 和 recipe 的目標。

## 共用輸出風格

預設沿用本 Skill 的 Concise 呈現規則；只有使用者明確要求或選取 `output-style`，
才載入該 Skill 與本次必要參考。安裝本身不代表選用。Wiki 的必要文件結構、
來源證據、授權及完成條件維持原契約。

Codex、Copilot 與安裝後入口共用 `.agents/skills/codebase-wiki/SKILL.md` 的
Concise 規則，涵蓋進度、問答及新增或更新文件。首句直接給答案或目前結果，省略開場、
逐步旁白及收尾重述；簡單問答預設一至三句，要求詳解時完整說明。

正式文件在既有摘要或首個敘述段落交代重點，不限制句數。必要章節、識別碼、問題、
覆蓋缺口、限制、錯誤、失敗測試輸出及原始證據完整保留。既有授權與工作流契約維持原規則。

## 職責


- 維持 Copilot prompts/hooks 與 Codex recipes/hooks 的共同 intent、
  authorization 與 completion contract。
- `capabilities.json` 定義十項意圖與授權。Copilot 有十個工作流提示詞，另提供 `/update-index` 維護索引。
- 將 Copilot `.github/prompts/` 限定為 VS Code 本機 Agent 入口；其他 Copilot
  hosts 直接使用 `.agents/skills/codebase-wiki/`。
- 所有保留的 Copilot prompts 使用 built-in `agent` metadata；框架不發佈
  Repo-local Wiki agent profiles。
- 共用 Query workflow 與雙平台代理只接受 Wiki／Repo source evidence；即時資料庫存取、
  資料庫工具及 fallback 由 parity 與 contract regression 明確禁止。
- tgrep source-discovery integration 只開放給 Interactive/Batch Ingest 與 Code Archaeology；
  Query 保持 Wiki-first，不呼叫 tgrep 或 CLI fallback。Windows x64 wrapper 只回傳候選
  locator，形成 evidence 前必須直接重讀目前 source。
- `code_audit` 先以唯讀原生搜尋從目前 Codebase 盤點入口，再交叉核對 transaction／side effects、
  設定引用、邏輯／狀態契約與變更完整性；只有遇到業務規則語意缺口才查 Wiki，之後定向使用
  `git log`／`git show`／`git blame` 讀取 commit 完整內文與 diff。不呼叫 tgrep、不執行目標程式或
  測試，並將 `BUG-*`、`RISK-*` 與 `BIZ-*` 分列。明確健檢要求預設保存 synthesis 報告，使用者
  指定只回報時維持零寫入，持久化後通過 `validate-code-audit.py`。
- 每次正式發版前，Codex host UAT 的 Interactive Ingest、Batch Ingest、Lint、Code Archaeology 各須 3 次通過，
  唯讀 Query 須 1 次通過。版本化摘要使用 `CodeBaseWikiCodexUAT/v1`；operation keys 固定為
  `Interactive Ingest`、`Batch Ingest`、`Lint`、`Code Archaeology`、`Read-only Query`。Tag validation
  檢查 13 個唯一且全通過的 cases、CLI／模型、candidate commit、VERSION、候選後變更範圍與 Changelog pinned
  digest；任一不符都阻擋 tag。
  UAT 填寫可從 [manifest 範本](../../docs/operations/releases/evidence/codex-uat-template.json) 開始；範本初始狀態會阻擋 tag。
  UAT 結果只適用紀錄中的 Codex CLI／模型。Copilot runtime 維持 `static-compatible / runtime-unverified`；
  2026-09-03 的 Codex v4 evidence 是歷史基線，不外推到目前 contract。
- 以根 `VERSION` 作為產品版號唯一來源；`.github/workflows/release.yml` 在 PR、main、手動及 reusable
  呼叫時以 Python 3.11／3.14 完成 validation；只有版本 tag push 可發布，明列
  `codebase-llm-wiki-codex.zip`、`codebase-llm-wiki-copilot.zip`、
  `update-manifest.json` 與 `SHA256SUMS` 四個 assets 建立 GitHub Release。
- 本 Repo 採用 MIT License；workflow 使用 job-level `contents: write` 發布，installer
  將 framework-only release workflow 排除在 target surface 之外。

## On-demand Wiki visualizations

The `visualize` intent is shared by both hosts and runs only after an explicit diagram request. Copilot exposes `/visualize-wiki`; Codex uses the natural-language recipe. The pinned Archify workflow records evidence per element, Gaps, four native validation gates, and immutable HTML/JSON runs in one CAS transaction. See [[archify-visualization]].

## Evidence

- 查詢具體預覽的一次授權及全量 Ingest 逐檔完成性見 [[query-follow-ups-and-ingest]]；
  Codex 與 Copilot 共用相同 reference。
- `parity-check.py` 驗證 contract 9、十個 operation mapping、Codebase audit 的四類檢查／Git history／
  validator contract、靜態邊界、prompt coupling、built-in
  prompt metadata、已移除資源保持不存在、即時資料庫能力保持移除、Codex
  root-resolved hooks，並驗證唯一 release workflow 的 trigger、權限、版本驗證、資產
  清單與 publish 命令；installer parity 同時保證它不流入 target。
- Copilot 提示詞連到對應工作流，避免複製整份規則。
  Interactive/Batch authorization 與 Query/Lint/Archaeology completion coupling
  都由 `tests/contracts/test_contracts.py` 固定。
- `tests/tgrep/test_tgrep_search.py` 固定 bundled tgrep 的版本／digest、allowlisted
  flags、shell 禁用、path containment、exit codes 與不建立 index 的唯讀邊界。
- `test_code_audit.py` 與 `tests/fixtures/code-audit/` 固定 audit authorization、平台入口、靜態證據分類、
  共享根因、transaction／設定／介面變更、上游防護、技術風險、業務疑點與動態入口 coverage gap；
  `test_code_audit_validator.py` 另外以隔離 Git fixture 驗證刪除、commit 內文／diff、來源與報告計數；
  不執行 fixture 程式碼。
- Codex v4 的 18 個歷史 Task Tracker fixture runs 保存 JSONL tool events、前後 hashes、
  Git 狀態、情境 assertions 與 deterministic outputs；受修復影響的情境皆捨棄首輪
  結果後重新取得完整 3/3，證據只留在隔離且不提交的本機驗收目錄。
- Windows x64 CI 以 Python 3.11 與 3.14 執行 unit、compile、parity、frontmatter、stale、
  log、stats、lint 與 index check；`tools/validate_release.py` 共用同次 component 結果，
  保留獨立 gate 的診斷與退出碼。Lint 的兩項語意檢查另由人工完成。
- Tag 先通過獨立 tag-target check。若同一 SHA 的 main push／手動 run 完成整個 Windows Python
  3.11／3.14 矩陣，workflow、repository、main ref 相符且 14 天內 proof artifacts 仍有效，tag Publish
  可重用該 proof 與 canonical assets；缺 proof、過期或無法驗證時執行完整 tag 矩陣。Publish
  核對來源提交、矩陣、workflow、artifact provenance、tag ref 與 SHA-256，再提升同一份已驗證 bytes。
- `scripts/test_release_ci.py` 以 mocked GitHub API 讓 `verified_run` 同時驗證 Windows Python 3.11／3.14
  jobs、artifact provenance、proof ZIP 與完整清單；Python 3.11 artifact 不含正式資產，canonical Python 3.14
  artifact 提供發佈 bytes。缺少或失敗 cell、proof environment 不符均由整合測試固定為阻擋結果。
- `scripts/release_ci.py` 驗證固定提交及附件 SHA，重試時保留相同附件、補缺漏，
  拒絕同名不同內容，完成後重新下載正式資產核對；PR 驗證不能作為可信發布證據。
- 發版檢查與套件建置使用乾淨 Git checkout 的 canonical LF bytes；來源摘要與
  掃描快照須對應相同來源。每次發版須同時通過 deterministic gates 與本次 Codex host UAT；
  Copilot runtime 仍標示 `static-compatible / runtime-unverified`，Codex UAT 不代表其他 host／模型已驗證。
- `tools/release.py validate --tag` 驗證版本、tag、Codex UAT manifest 與摘要 digest，再檢查框架 root `LICENSE`、
  bundled tgrep MIT 授權檔、repository name、surface package allowlist、資產邊界與 checksum；`build` 仍驗證
  readiness 與套件內容。UAT validation 要求乾淨工作樹，且 checkout 須對應 tag target（tag 尚未建立時以
  `HEAD` 為 target）；Tag workflow 的 `tag_check` 呼叫該 validation，失敗時 select／publish 不會執行。
- 掃描整合測試解析暫存目錄的實際路徑。掃描、功能盤點與雙平台範例的測試子程序明確使用
  `-X utf8`，讓含中文路徑的 JSON 可以在 Windows CP950 環境中正確讀回。
- `tools/prepare_release.py` 核對基準提交的來源和 Wiki，再檢查版本變更與來源快照。
  VERSION／README 以外的來源變更、人工 Wiki 改動及新增檔案都會阻擋寫入。
  `./README.md`、`./VERSION` 和 `./` 都經由 `check-stale.py` 的檔案清單解析。
  只有來源包含本次版本變更的頁面才更新摘要和日期，舊頁面缺少的摘要會補在頁首。
  完成後再次確認快照和 Wiki 品質，檢查失敗時還原寫入前的頁面及日誌。重跑時核對既有結果。
- Release builder 排除 cache、hook state、舊版產物、transaction artifacts 與敏感
  paths，並拒絕非排除路徑的 symlink/reparse source 或不安全 output entry；它只從
  明確的共用 Skill、root `LICENSE`、VERSION、target AGENTS template 與選定 adapter 收集檔案，
  驗證 `bundled_tools` 中 tgrep 1.0.5 的固定 path、platform 與 SHA-256；同時驗證
  `tgrep-manifest.json` 的 MIT 授權檔路徑與 SHA-256，且排除 `.tgrep/`。
- 兩個精簡 ZIP 與兩種安裝目標都包含 tgrep binary 旁的獨立 `LICENSE.txt`；root `LICENSE`
  仍代表框架授權。`update-manifest.json` schema v2 及 `bundled_tools` 欄位維持不變，仍以
  每個 asset 的 `surface` 描述兩個 ZIP，並記錄 bundled binary metadata；installer contract
  version 為 9。

發行工具以本庫的矩陣及附件清單驗證 CI 證據。發布工作流斷言集中在 `scripts/test_release_ci.py`，從重新命名的 checkout 也會執行。

- 解壓後的精簡 package README 提供 install／upgrade 預覽與套用指令。Installer 會
  識別 package marker，在任何 target 寫入前檢查共用 Skill、Wiki starter 與所選 adapter
  的完整性；把 Copilot package 選成 Codex surface（或反向）會 fail closed。

## Contradictions

- 靜態 contract 相容不能代替 host runtime 驗收；v4 的驗證對應當時的 host 與版本。

## Published releases

### v0.7.2 歷史發版紀錄

- [Codebase LLM Wiki v0.7.2](https://github.com/dennis8499/code-base-llm-wiki/releases/tag/v0.7.2) 於 2026-11-01 公開發布，tag 指向 commit `2e413f873a9bd7f770b01d6e702123b11b1ae363`。
- [Python 3.11／3.14 完整 CI 與 tag 發布工作](https://github.com/dennis8499/code-base-llm-wiki/actions/runs/41272847622) 全數通過，正式工作提升與 CI 驗證相同的資產位元組。
- 四項已驗證附件為 [Codex ZIP](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.2/codebase-llm-wiki-codex.zip)（`95d6f451f5885e4bea3d01ac994217910f161e58286bd65f739ee073aa05c70a`）、[Copilot ZIP](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.2/codebase-llm-wiki-copilot.zip)（`adae5005dfd51cb558f643d72d331c07cbebe5b69e5fa19ad280713e0d1b9693`）、[SHA256SUMS](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.2/SHA256SUMS)（`45edf0280352411d6ce51ff1db903074548b13b626c52d52f6d89608dc36394e`）與 [update-manifest.json](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.2/update-manifest.json)（`5a1fd79b686eaff1c4d78bb2ac7ee37293b4ad5c7377db7ddabaea01ea3d47da`）。兩種 ZIP 的 tgrep 授權檔均為 MIT，SHA-256 `968a3f0abba37c91bc9d62164072c706d07db794e38b804cf1fa519d90d3547c`。
- Codex 與 Copilot host runtime UAT 尚未執行，狀態維持 `static-compatible / runtime-unverified`。

### v0.7.1 歷史發版紀錄

- [Codebase LLM Wiki v0.7.1](https://github.com/dennis8499/code-base-llm-wiki/releases/tag/v0.7.1) 於 2026-10-30 公開發布，tag 指向 commit `7df56c9148293751f3f097e00e3dcf69ac169897`。
- [Python 3.11／3.14 完整 CI](https://github.com/dennis8499/code-base-llm-wiki/actions/runs/41075270146) 通過完整 unit suite 與 deterministic gates；[tag 發布工作](https://github.com/dennis8499/code-base-llm-wiki/actions/runs/41075958359) 驗證固定提交與證據後提升同一組已驗證資產。
- 四項已驗證附件為 [Codex ZIP](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.1/codebase-llm-wiki-codex.zip)、[Copilot ZIP](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.1/codebase-llm-wiki-copilot.zip)、[SHA256SUMS](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.1/SHA256SUMS) 與 [update-manifest.json](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.1/update-manifest.json)；下載後 SHA-256 與 manifest URL 均核對通過。
- Codex 與 Copilot host runtime UAT 尚未執行，狀態維持 `static-compatible / runtime-unverified`。

### v0.7.0 前次發版紀錄

- [Codebase LLM Wiki v0.7.0](https://github.com/dennis8499/code-base-llm-wiki/releases/tag/v0.7.0) 於 2026-10-30 公開發布，tag 指向 commit `ed2c1d709994abbf41044fa10ccbfcf441c735ba`。
- [發版 CI](https://github.com/dennis8499/code-base-llm-wiki/actions/runs/41012321968) 通過 Python 3.11/3.14 完整矩陣，並產出四項正式資產：[Codex ZIP](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.0/codebase-llm-wiki-codex.zip)、[Copilot ZIP](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.0/codebase-llm-wiki-copilot.zip)、[SHA256SUMS](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.0/SHA256SUMS) 與 [update-manifest.json](https://github.com/dennis8499/code-base-llm-wiki/releases/download/v0.7.0/update-manifest.json)。
- Codex 與 Copilot host runtime UAT 尚未執行，狀態維持 `static-compatible / runtime-unverified`。

### v0.3.0 歷史發版紀錄

- [Codebase LLM Wiki v0.3.0](https://github.com/dennis8499/code-base-llm-wiki/releases/tag/v0.3.0) 於 2026-10-03 發布，tag 指向 commit `538712f553457d53b8e451d1733fe97a01c6aff6`。
- [發版 CI](https://github.com/dennis8499/code-base-llm-wiki/actions/runs/37133823578) 已成功；該版包含 Codex/Copilot ZIP、`SHA256SUMS` 與 `update-manifest.json`。

## Inferences

- 發版責任分成兩層：維護者完成 review、合併並推送版本 tag；GitHub Actions 選取符合
  固定來源及政策的完整證據，必要時重新驗證，再提升已驗證 assets 建立 Release。

## Gaps

- Copilot host runtime 尚未執行，因此維持 `runtime-unverified`。
- Codex 與 Copilot 的現行 host UAT 仍為 `runtime-unverified`。

## 相關頁面

- [[release-and-update]]
- [[platform-hooks-and-guards]]
- [[wiki-quality-and-provenance]]
- [[project-function-catalog]]

## 0.6.3 跨入口一致性

Skill 的 Runtime bounds pointer 讓兩個平台共用 `resource-safety.md`，將離線 Git、來源預算與 Wiki writer／CAS 收斂到相同腳本。Root 與 Skill 版號更新為本機候選 0.6.3；封裝仍由原生 release builder 產生，沒有直接改寫既有正式附件或擴大外部發布授權。參見 [[bounded-resource-operations]]。

## 0.6.4 發布附件修正

`scripts/release_ci.py` 依 URL 與方法選擇 Accept：Actions artifact ZIP 使用 GitHub JSON API 媒體類型，只有 Release asset 的 raw GET 使用 octet-stream。`scripts/test_release_ci.py` 驗證 artifact、相對及絕對 asset URL；固定來源、完整矩陣、證據期限、重導向憑證移除及附件摘要 gate 均維持原規則。v0.6.3 的 tag 發布因 HTTP 415 失敗且未形成正式 Release；保留 tag，修正版本為 0.6.4。
