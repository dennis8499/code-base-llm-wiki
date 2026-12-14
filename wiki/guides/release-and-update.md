---
title: Codebase LLM Wiki — 版本、發佈與更新
type: guide
summary: 以 VERSION、本機驗證、surface-specific ZIP、tag-triggered GitHub Actions 與授權 gate 管理框架發布，並驗證內含 tgrep 的獨立 MIT 授權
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
source_digest: "sha256:22d2e6232cfdb66ced891173c0e2ee64c39167128071442150ed3cb23d26795f"
derived_from: ["[[overview]]", "[[platform-adapters-and-release]]"]
last_updated: 2026-12-14
tags: [guide, release, version, extension]
status: active
---

# Codebase LLM Wiki — 版本、發佈與更新

> 本指南給框架維護者與未來 Extension 作者，說明版號來源、GitHub Release
> 資產與更新 manifest。相關安裝背景請先閱讀 [[framework-introduction]]。

## 0.7.4 選用風格修正的發布準備

主要 Skill 與 README 將 `output-style` 改為使用者明確要求或選取時才載入，並新增不隱式載入的契約回歸。0.7.4 發行說明已定稿，產品版號以根目錄 `VERSION` 為準，正式 tag 與附件由 release manager 後續驗證及發布；installer contract、既有 BA／SA／SD 及匯出契約不變，host runtime UAT 仍未驗證。

## 0.6.1 Skills 修正版

本版同步雙平台的 Concise 輸出、集中式意圖路由與逐分支完成條件，重新建置 Codex／Copilot 安裝包及更新資訊。產品版號為 0.6.1，installer contract 維持 v6。Host runtime 保留 `runtime-unverified`。

## 0.7.2 tgrep 授權修正與發布

v0.7.2 已於 2026-11-01 發布，tag 指向 `2e413f873a9bd7f770b01d6e702123b11b1ae363`。Python 3.11／3.14 完整 CI 與正式 tag 發布工作均通過；隨框架發佈的 tgrep 1.0.5 已在 Codex／Copilot ZIP 內附獨立 MIT License。四項正式資產與 SHA-256 見 [[platform-adapters-and-release]]。

## 0.7.1 文件核對與發版

v0.7.1 已於 2026-10-30 發布，tag 指向 `7df56c9148293751f3f097e00e3dcf69ac169897`。本版整理現行 framework 文件與 Wiki，更新 Changelog、發版驗收證據及既有 coverage metadata；未改變 runtime 行為或 installer contract v7。Python 3.11／3.14 完整 CI 與正式資產驗證通過，Codex／Copilot host runtime UAT 仍為 `runtime-unverified`。正式附件及 SHA-256 見 [[platform-adapters-and-release]]。

## 0.7.0 Archify 視覺化

v0.7.0 將 Archify v3.2.0 納入 Codex 與 Copilot 套件，並將 installer/capability contract 升為 v7。release manifest 記錄 Archify 來源 commit、官方 ZIP SHA-256、逐檔 manifest、MIT 授權與 Node.js 需求；套件不在安裝時下載更新。十類互動圖表只在使用者明確要求時產生，必須通過四項原生驗證，並以 Wiki CAS 同步提交 UUID 產物、伴隨頁、索引及一筆日誌。Windows browser fixtures 已完成；兩個 host 的 runtime UAT 與其他作業系統仍未實測。詳細設計見 [[archify-visualization]]。

## v9 安裝與發版契約

兩平台共用十個意圖和同一套掃描器。發版準備先驗證基準提交，再核對版本變更、來源快照與 Wiki 品質。
成功結果包含 `wiki_ready` 與 `snapshot_id`。升級時退役舊檔的條件見 [[installer-and-upgrade]]。

## 版本規則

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
   完整自動檢查通過後可發佈；尚未重跑的 Codex／Copilot host runtime 在文件與
   Release 說明保留 `runtime-unverified`。只有五項 active Codex 情境各取得完整
   3/3 後，才宣告相應 host/runtime 的 `runtime-verified`。
3. 執行 `python tools/release.py validate --tag vX.Y.Z` 與
   `python tools/release.py build --output dist --repository OWNER/NAME`，確認
   `codebase-llm-wiki-codex.zip`、`codebase-llm-wiki-copilot.zip`、
   `update-manifest.json`、`SHA256SUMS` 四個資產及 checksum。
4. 將變更合併到 `main`，建立並推送對應 `vX.Y.Z` tag。
5. `.github/workflows/release.yml` 的 `scripts/release_ci.py` 只重用七天內可信 main push／main 手動執行、相同提交、
   完整 Python 3.11／3.14 矩陣及來源／workflow／政策／環境一致的證據；缺漏即重跑全部 gates。
   Publish 核對附件 SHA 後提升已建置資產，不重建；以下是首次發布的等價命令，正常由 helper 執行：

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

## 0.6.3 維護驗證

本機候選 0.6.3 加入 [[bounded-resource-operations]]。核心變更在原生 framework／Skill 維護，通過單元、parity、frontmatter、stale、index、log 及 readiness 後再交給外層組合包重建。`tools/benchmark_resources.py` 可比較 HEAD 與目前 scanner／log 的本機微型基準；保存結果不代表真 GitLab 壓測或正式發布。

## 0.6.4 附件下載相容性

Actions artifact ZIP API 使用 `application/vnd.github+json`，Release asset raw GET 才使用 `application/octet-stream`；錯用後者會使 artifact 下載回傳 HTTP 415。修正保留來源、完整 CI 矩陣及 SHA 驗證。失敗的 v0.6.3 tag 保持原值且不發布未完成資產，以 0.6.4 重新走完整 CI 與正式發版流程。Root／Skill 版本及發布文件已同步。
