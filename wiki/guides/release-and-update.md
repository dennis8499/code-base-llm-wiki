---
title: Codebase LLM Wiki — 版本、發佈與更新
type: guide
summary: "以 VERSION、本機驗證、Codex UAT manifest gate、雙版本 tag CI 與 surface-specific ZIP 管理框架發佈"
sources:
  - "VERSION"
  - "LICENSE"
  - ".github/workflows/release.yml"
  - "tools/release.py"
  - "tools/validate_release.py"
  - "tools/prepare_release.py"
  - "tests/release/test_prepare_release.py"
  - "scripts/release_ci.py"
  - "scripts/test_release_ci.py"
  - "tests/release/test_validation.py"
  - "docs/operations/releases/README.md"
  - "docs/operations/validation/README.md"
  - "docs/operations/releases/evidence/codex-uat-template.json"
  - "README.md"
  - ".agents/skills/codebase-wiki/capabilities.json"
  - ".agents/skills/codebase-wiki/scripts/parity-check.py"
  - ".agents/skills/codebase-wiki/scripts/install-framework.py"
  - "tests/contracts/test_contracts.py"
  - "tests/release/test_github_release_workflow.py"
  - "tests/release/features/github-release.feature"
  - "tests/release/scenario_runner.py"
  - "tests/release/test_release.py"
  - ".agents/skills/codebase-wiki/scripts/validate-code-audit.py"
  - ".agents/skills/codebase-wiki/bin/tgrep-manifest.json"
  - ".agents/skills/codebase-wiki/scripts/tgrep-search.py"
  - ".agents/skills/codebase-wiki/scripts/wiki-visualize.py"
  - ".agents/skills/codebase-wiki/vendor/archify-manifest.json"
  - ".agents/skills/codebase-wiki/bin/windows-x64/LICENSE.txt"
source_digest: "sha256:5308c6a8a6f53ad7601ca9bfaddc35594808c1ac6321104d485ccd644107cae2"
derived_from: ["[[overview]]", "[[platform-adapters-and-release]]"]
last_updated: 2026-12-24
tags: [guide, release, version, extension]
status: active
---

# Codebase LLM Wiki — 版本、發佈與更新

> 本指南給框架維護者與未來 Extension 作者，說明版號來源、GitHub Release
> 資產與更新 manifest。相關安裝背景請先閱讀 [[framework-introduction]]。

## v9 安裝與發版契約

兩平台共用十個意圖和同一套掃描器。發版準備先驗證基準提交，再核對版本變更、來源快照與 Wiki 品質。
成功結果包含 `wiki_ready` 與 `snapshot_id`。升級時退役舊檔的條件見 [[installer-and-upgrade]]。

## 版本規則

本庫可單獨發版。跨庫可參照的 `wiki.framework-validation/v1` 只代表框架自動驗證，Codex UAT 仍須綁定本版候選，整合端改寫的檔案另行驗證。見 [[platform-adapters-and-release]]。

- `VERSION` 是唯一產品版號來源，格式為穩定 `X.Y.Z`。
- Git tag 必須是 `vX.Y.Z`，且必須與 `VERSION` 完全一致。
- `contract_version: 9` 是 installer/capability contract。產品版號由 `VERSION` 管理。
- Installer 將版號保存至 `.agents/skills/codebase-wiki/VERSION`。
- `.github/workflows/release.yml` 是 framework-only 的驗證與發版入口；PR、main、手動及 reusable
  呼叫先完整驗證，只有版本 tag push 可發布。Installer 不會把它安裝到 target repository。
- Framework workflow changes, including the shared Query/Lint follow-up action
  contract, must be reflected in the release documentation, ChangeLog, Wiki
  index, and append-only update log before publishing.
- Codebase audit changes must keep the source-first entrypoint inventory and
  transaction/configuration/logic/change-completeness checks, targeted Git history
  evidence, report validator, Copilot prompt, and Codex recipe aligned before
  publishing; Wiki pages provide business-rule context only when the source trace
  leaves a policy gap.
- Shared source-discovery changes must also keep the pinned tgrep manifest, wrapper and
  `bundled_tools` release metadata aligned; the integration is limited to Ingest／Archaeology
  and remains independent from other user-facing operations.

`tools/release.py` 直接從根目錄 `VERSION` 產生兩個 ZIP 內的 Skill 版本檔。驗收時核對封包根目錄、Skill、manifest 和安裝後的版號。來源庫不再保留第二個手動版號。

## 發佈流程

1. 在候選提交完成 `ChangeLog.md`、`LICENSE` 核對、來源分析與 Wiki 檢查。Release manager
   固定目前 HEAD 的完整 SHA，僅調整 `VERSION` 與 README 現行版本資訊，再執行
   `tools/prepare_release.py --baseline <candidate-SHA> --version X.Y.Z --format json`。
   基準與完成後的 `wiki/` 都須包含類型正確的 `index.md`、`overview.md` 和 `log.md`。
   檢查索引分區和業務流程連結。基準檢查失敗時，頁面和日誌保持原樣。
   v9 核對來源清單、分類與雜湊。來源涵蓋本次版本變更的頁面會更新 `source_digest` 和日期，
   舊頁面若缺少摘要就補在頁首。只改 `VERSION` 時，單獨引用 README 的頁面保持原樣。
   發版助手保留正文與人工筆記，並追加一筆日誌。其他來源變更或人工 Wiki 改動會阻擋寫入。
   確認寫入前後的來源快照相同，核對 `wiki_ready` 為 true，記錄 `snapshot_id` 並檢視
   `updated_paths`。相同輸入重跑時 `idempotent` 應為 true，且更新清單為空。
2. 在乾淨隔離 worktree，以 Python 3.11 與 3.14 執行 unit 與
   `python tools/validate_release.py --format json`，涵蓋 compile、parity、frontmatter、stale、
   log、stats、lint、index 及 scan，並完成人工 semantic review。
   來源摘要與快照以這份乾淨 checkout 的 LF 檔案內容為準。
   每次正式發版前都須完成 Codex host UAT：Interactive Ingest、Batch Ingest、Lint、
   Code Archaeology 各 3/3，唯讀 Query 1/1，共 13 個案例。將摘要存為
   `docs/operations/releases/evidence/vX.Y.Z-codex-uat.json`，使用
   `CodeBaseWikiCodexUAT/v1`，記錄候選 commit、Codex CLI／模型、案例結果及證據 SHA-256。
   先複製 [UAT manifest 範本](../../docs/operations/releases/evidence/codex-uat-template.json)，
   另存為本次版本的 manifest，再填入候選 SHA、實際 CLI／模型、13 個案例結果和 evidence hashes。
   範本預設 blocked：通過數為零、案例為 false、`all_passed` 為 false；不得將未實測欄位標為通過。
   `counts` operation keys 固定為 `Interactive Ingest`、`Batch Ingest`、`Lint`、
   `Code Archaeology`、`Read-only Query`；13 個 case ID 必須唯一且每項 `passed: true`。
   該版本 `ChangeLog.md` 區段須 pin manifest SHA-256，使用下列格式：

   ```text
   Evidence: [UAT manifest](docs/operations/releases/evidence/vX.Y.Z-codex-uat.json), SHA-256 `<64 lowercase hex>`
   ```

   Raw JSONL、generated Wiki、hook logs、
   credentials 與 Codex session data 留在隔離目錄。Tag validation 會檢查 13 個案例、候選
   commit／版本、候選後只改 UAT manifest 與 ChangeLog，以及 manifest digest。Validation 要求乾淨
   working tree；tag 尚未建立時以 `HEAD` 為 release target，已有 tag ref 時要求 checkout commit
   與 tag target 相同。程式或其他文件在 UAT 後變更時，須以新候選 commit 重跑；缺少證據或任一案例失敗都會阻擋 tag。
   此驗收只適用紀錄中的 Codex CLI／模型；Copilot runtime 維持
   `static-compatible / runtime-unverified`。
3. 執行 `python tools/release.py validate --tag vX.Y.Z`。此命令驗證 tag／VERSION、
   readiness 與版本化 Codex UAT gate；通過後再執行
   `python tools/release.py build --output dist --repository OWNER/NAME`，確認
   `codebase-llm-wiki-codex.zip`、`codebase-llm-wiki-copilot.zip`、
   `update-manifest.json`、`SHA256SUMS` 四個資產及 checksum。
   每份 ZIP 的 SHA-256 計算一次，由更新清單與校驗檔共用。
4. 將變更合併到 `main`，建立並推送對應 `vX.Y.Z` tag。
5. `.github/workflows/release.yml` 先驗證 tag target。若同 SHA 有完整成功、workflow/repository/ref 相符且
   14 天內 artifacts 仍有效的 main push 或手動 run，Publish 重用該 proof；否則 tag 執行完整 Python
   3.11／3.14 Windows 矩陣。Publish 核對 source SHA、workflow、所有矩陣 cell、artifact provenance、tag ref
   與 SHA-256 後提升已驗證資產，不重建；以下是首次發布的等價命令，正常由 helper 執行：

```yaml
# scripts/release_ci.py 首次發布的等價命令
run: |
  gh release create "${GITHUB_REF_NAME}" \
    dist/codebase-llm-wiki-codex.zip \
    dist/codebase-llm-wiki-copilot.zip \
    dist/update-manifest.json \
    dist/SHA256SUMS \
    --verify-tag \
    --title "Codebase LLM Wiki ${GITHUB_REF_NAME}" \
    --generate-notes
```

Workflow 不以 `dist/*` 取代四個明列 assets；只有版本 tag push 可發布，並將
`GITHUB_TOKEN` 的 `contents: write` 限於 publish job。重試只補缺漏或確認相同內容，
同名不同 SHA 即停止；完成後重新下載正式附件核對摘要並保存 publication 證據。

Release builder 會排除 `.git`、`logs`、`.codex-hook-logs`、`.github-hook-logs`、
`cache`、`.venv`、`__pycache__`、`.mypy_cache`、`.ruff_cache`、舊版產物與 `dist` 等目錄，也會排除
`.env`、credentials/secrets、private-key path 等敏感檔案。若 `--output` 位於 repo
內，該 output tree 也不會被封裝。安裝器的 transaction journal、lock、
stage、backup 與 temporary sibling files 也不會被封裝；非排除路徑若含 symlink 會 fail closed，避免把
release root 外的內容讀入資產。每個 ZIP 只包含一個 adapter，解壓後使用相同 surface
安裝器命令預覽與套用，若 package surface 與 `--surface` 不一致，installer 會在
寫入前報錯。

`.tgrep/` 是 target repo 的 generated index/server state，release builder 會排除它，
也不由 framework 自動建立或管理。兩個精簡 ZIP 內則包含共用 Skill 的
`scripts/tgrep-search.py`、`bin/tgrep-manifest.json`、Windows x64 tgrep 1.0.5 與其旁邊
的獨立 MIT `bin/windows-x64/LICENSE.txt`。tgrep manifest 固定授權識別、路徑與 SHA-256；
release builder 驗證該檔後才封裝，installer 也會在寫入 target 前驗證。`update-manifest.json`
維持 schema v2，`bundled_tools` 欄位仍記錄 binary path、platform、source URL 與 SHA-256。

`--repository OWNER/NAME` 與 `GITHUB_REPOSITORY` 只接受安全的 GitHub owner/name
元件；不合法的 query、path traversal 或額外 path segment 會被拒絕。

## Extension 更新契約

最新 manifest 固定位於：

`https://github.com/dennis8499/code-base-llm-wiki/releases/latest/download/update-manifest.json`

Extension 的最小流程是：讀取本地 version marker、取得 manifest、比較
`version`、選擇 `assets` 中符合 `surface` 的 ZIP、驗證 `sha256`，再執行既有 conflict-safe
`upgrade`。遇到人工修改造成的 conflict 時，必須停止更新並保留目標 Wiki。

目前框架只發布 manifest 與本地版本標記，不負責 Extension 的檢查排程、下載
UI 或更新套用邏輯。

根目錄 `LICENSE` 授權框架；隨附的 tgrep 1.0.5 另依上游 MIT 授權，全文位於 binary 旁
的 `bin/windows-x64/LICENSE.txt`。`release.py validate/build` 驗證框架授權、tgrep 授權檔、
版本、tag 與上游 attribution。其他上游方法論文件只保留原創摘要、作者與來源連結，未鏡像
缺少再散布授權的全文。

## 相關頁面

- [[overview]] — 框架架構、產品結構與版本邊界
- [[framework-introduction]] — 安裝、升級與驗收
- [[platform-adapters-and-release]] — 平台 parity、本機驗證與 release readiness 實作
- [[wiki-quality-and-provenance]] — 摘要、索引和日誌檢查
