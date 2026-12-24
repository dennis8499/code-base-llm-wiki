# 版本、GitHub Actions 發佈與更新契約

## 單庫發版最小清單

本庫獨立發布兩個平台的 ZIP、更新清單及校驗檔。其他 Repo 不必存在或同步升版。

1. 在乾淨候選提交執行 `python -X utf8 -B -m unittest discover -s tests -v`、`python -X utf8 -B tools/validate_release.py --format json` 和 `python -X utf8 -B scripts/test_release_ci.py -v`。已有同提交有效完整 CI 時，可沿用該次自動驗證。
2. 核對本版 13 筆 Codex UAT、候選提交及 ChangeLog 摘要。執行 `python -X utf8 -B tools/release.py validate --tag vX.Y.Z --format json`。缺證或失敗時停止建立 tag。
3. 核對 main 的版本、目標提交與驗證矩陣，再依下文發布。工作流程另保存 14 天的 `release-evidence-<SHA>-<attempt>`。當中的 `wiki.framework-validation/v1` 僅代表框架自動檢查。它不涵蓋 Codex UAT、WorkflowKit 的改寫檔案或安裝後行為。

僅修改內部測試、CI 或未隨套件交付的說明時，執行相關回歸即可。WorkflowKit 可繼續使用已固定的舊版本。

## 版本來源與 readiness gate

產品版號唯一來源是 Repo 根目錄的 `VERSION`，格式為穩定 SemVer
`MAJOR.MINOR.PATCH`；目前版號請讀取該檔。Git tag 必須是完全對應的
`vX.Y.Z`。Installer 產生的 `.agents/skills/codebase-wiki/VERSION` 是目標 Repo
的本地版本標記；`contract_version: 9` 則是獨立的 installer/API contract。

兩個 surface 的 ZIP 都從根目錄版號產生唯一一份 Skill 版號檔。驗證時比對封包根目錄、Skill、manifest 及安裝後的版號。原始碼庫不維護第二個版號。新 Release 說明會明列 `static-compatible / runtime-unverified`，主機實測證據另列於驗收紀錄。

`tools/prepare_release.py` 以基準提交的來源清單與 Wiki 品質為起點，只允許版本及對應的 README 變更。
它會檢查摘要、索引和日誌，再次比對來源快照。成功時回報 `wiki_ready` 與 `snapshot_id`。

本 Repo 採用 MIT License。`tools/release.py validate` 與 `build` 會在建立正式資產前
驗證授權、版本與上游 attribution readiness。不得用參數或修改 fixture 以外的資料
繞過此 gate。

## 由 GitHub Actions 建立 Release

`.github/workflows/release.yml` 在 PR、main push、手動與 reusable 呼叫時執行完整
Python 3.11／3.14 deterministic matrix，由 Python 3.14 cell 建置一次兩個平台精簡 ZIP、
manifest 與 checksum。只有版本 tag push 可透過 `GITHUB_TOKEN` 建立正式 GitHub Release。
Tag 先核對 tag target；若同 SHA 有完整成功且 14 天內 artifact 有效的 main push 或手動 run，
Publish 會重用該 proof 與已驗證資產。找不到或無法驗證 proof 時，tag 照常執行完整矩陣，
再核對 source SHA、工作流、矩陣、artifact provenance 與產物摘要並提升相同位元組，不重新建置。
Actions artifact ZIP API 使用 `application/vnd.github+json`，Release asset 的原始下載才使用
`application/octet-stream`。兩者均驗證完整 CI 證據及 SHA；不以本機建置取代正式產物。
Installer 不會把這個 framework-only workflow 安裝到 target repository。

1. 在候選提交完成 `ChangeLog.md`、LICENSE 核對、來源分析與 Wiki 檢查。使用工作台的
   release manager 時，先固定目前 HEAD 的完整 SHA，再只更新 `VERSION` 與 README 的現行版本資訊。

```text
python tools/prepare_release.py --baseline <candidate-SHA> --version X.Y.Z --format json
```

   候選提交的 `wiki/` 必須包含 `index.md`、`overview.md` 和 `log.md`，類型分別為 `index`、
   `overview` 和 `log`。索引須與內容頁一致。未退役規則與需求的每一筆 `applies_to` 都必須
   連到未退役的業務流程。核對連結時要保留目錄與完整頁名，例如 `processes/orders.v1`
   只會指向 `wiki/processes/orders.v1.md`。基準檢查失敗時，發版助手會停止，保留原有頁面與日誌。

   v9 會比對更新版本後的來源清單、分類及檔案雜湊。其他來源變更、
   新增或刪除檔案、修改 README 正文及額外的 Wiki 編輯都會阻擋發版。
   發版助手依頁面 `sources` 展開的檔案判斷影響範圍。只更新 `VERSION` 時，
   `VERSION`、`./VERSION`、`.` 和 `./` 都涵蓋這次變更，單獨引用未改動 README 的頁面保持原樣。
   助手會在受影響的頁首補上或更新 `source_digest` 和 `last_updated`，保留正文與人工筆記，
   並追加一筆日誌。完成後再次執行 Wiki 檢查，確認寫入前後的來源快照相同。

   核對 `wiki_ready` 為 true，記錄 `snapshot_id`，並審查 `updated_paths`。相同輸入重跑時，
   `idempotent` 應為 true，且 `updated_paths` 為空。部分寫入只接受原始或精確預期的內容。
   日誌日期依候選提交和既有紀錄決定。Release notes 存在工作台證據目錄。
2. 依 [本機驗證手冊](../validation/README.md) 以 Python 3.11 與 3.14 執行完整
   unit 與 `python tools/validate_release.py --format json`。聚合入口涵蓋 compile、parity、
   frontmatter、stale、log、stats、lint、index 與 scan；PR/main CI 也執行同一組 gates。
3. 在候選 commit 上完成 [Task Tracker Codex host UAT](../../../samples/README.md)：四個可寫入情境
   各 3 次、唯讀 Query 1 次。先複製 [UAT manifest 範本](evidence/codex-uat-template.json)，
   另存為本次版本的檔案，再以實測資料完整取代所有 placeholder：
   `docs/operations/releases/evidence/vX.Y.Z-codex-uat.json`，使用
   `CodeBaseWikiCodexUAT/v1`，記錄候選 commit、Codex CLI／模型、13 個案例結果及各項證據 SHA-256。
   範本的 `passed: false`、零通過次數與 `all_passed: false` 是刻意的 blocked 初始狀態；
   只有實際完成並通過 UAT 的結果才能改為通過，不可只把範本欄位批次改成 true。
   `counts` 的 operation key 固定為 `Interactive Ingest`、`Batch Ingest`、`Lint`、
   `Code Archaeology`、`Read-only Query`，且 `cases` 中 13 個 ID 唯一、每項 `passed: true`。
   該版本的 `ChangeLog.md` UAT 項目須記錄 manifest SHA-256，格式如下：

   ```text
   Evidence: [UAT manifest](docs/operations/releases/evidence/vX.Y.Z-codex-uat.json), SHA-256 `<64 lowercase hex>`
   ```

   原始 JSONL、憑證與 session
   資料留在隔離目錄，不提交至 Repo。
   UAT 後到 tag target 只允許新增／更新這份 manifest 與 `ChangeLog.md`；其餘程式或文件有變更時，
   必須以新候選 commit 重跑 UAT。缺少 manifest、摘要雜湊不符、候選 commit 不在 tag 歷史或有失敗案例時，
   `release.py validate --tag` 與 tag workflow 的 `tag_check` 都會阻擋發版。Validation 需要乾淨工作樹；
   tag 尚未建立時以 `HEAD` 作為 release target，已有 tag ref 時則要求 checkout commit 與 tag target 相同。
4. 驗證版本/tag 契約並建置兩個平台資產：

```powershell
python tools/release.py validate --tag vX.Y.Z
python tools/release.py build --output dist --repository dennis8499/code-base-llm-wiki
```

5. 確認 `dist/` 只包含並正確描述以下資產：

- `dist/codebase-llm-wiki-codex.zip`
- `dist/codebase-llm-wiki-copilot.zip`
- `dist/update-manifest.json`
- `dist/SHA256SUMS`

`bundled_tools` 不是額外的 Release asset；它描述會隨兩個 archive 一起發佈的共用
Skill 工具。此次 bundle 是 Windows x64 tgrep 1.0.5 + Archify v3.2.0； release builder 會驗證 manifest
中的固定 binary path 與 SHA-256，然後將相同 metadata 寫入 `update-manifest.json`。
tgrep 的獨立 MIT 授權檔 `bin/windows-x64/LICENSE.txt` 也隨 Skill 進入兩個 ZIP，並由發佈與安裝完整性檢查驗證；
它不是額外 Release asset，`update-manifest.json` schema 維持 v2。

6. 提交核准變更並合併至 `main`，再建立並推送與 `VERSION` 完全相符的 tag：

```powershell
git tag vX.Y.Z
git push origin vX.Y.Z
```

7. Workflow 的 `scripts/release_ci.py publish` 重新確認版本/tag、固定提交、完整證據與
   SHA-256，驗證已推送 tag、產生 Release notes，並明列四個資產建立 GitHub Release。
   下例顯示首次建立 Release 的等價命令；正常發布由 helper 執行，維護者無須手動執行：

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

不得以 `dist/*` 取代明列資產；這可避免把額外暫存檔誤發佈。完成後從 GitHub
下載四個資產，重新核對 `SHA256SUMS` 與 manifest URL。Publish 可重試：既有同名附件必須
內容相同，只補齊缺漏附件；不同內容即停止，不覆寫既有資產。發布完成後重新下載正式附件
核對摘要，並保存 publication 證據。維護者完成本機檢查、合併及 tag 推送後，仍須確認 workflow 成功。

每個 ZIP 是一個精簡平台安裝包，包含完整共用 `codebase-wiki` skill、內嵌 installer、
Wiki starter、固定 tgrep and Archify bundles、`VERSION`、LICENSE、target `AGENTS.md` 模板，以及
對應的 Codex 或 Copilot adapter。Release builder 會排除框架開發文件、測試、樣例、
框架 Wiki、另一平台入口、generated/cache、
舊版本機產物、hook state、transaction journal/lock、stage/backup/temp siblings、
`.env`、credentials/secrets 與 private-key paths。輸出目錄若在 Repo 內，也不會
被重新收入 archive；非排除路徑的 symlink/reparse source 會讓建置失敗。

`.tgrep/` 是 target repo 的使用者管理 generated index/server state，永遠不進入 release
archive；framework 不會自動建立或管理它。共用 Skill 內的 tgrep wrapper、manifest 與
Windows x64 binary 則會隨兩個 ZIP 一起發佈。解壓後仍以 installer 的
`--surface copilot` 或 `--surface codex` 選擇相同平台；若使用錯誤平台包，installer
會在任何 target 寫入前失敗。

Archify v3.2.0 is pinned and packaged offline. Install and diagram generation do not download or update it. Node.js 18+ is required. The first runtime acceptance targets Windows; other operating systems are not yet tested. `.gitattributes` marks the vendored files and manifest as `-text` so Git does not normalize their upstream line endings and invalidate pinned hashes on Windows checkouts.

## Update manifest

最新 manifest 的穩定網址是：

`https://github.com/dennis8499/code-base-llm-wiki/releases/latest/download/update-manifest.json`

最小契約如下：

```json
{
  "schema_version": 2,
  "product": "codebase-llm-wiki",
  "version": "<X.Y.Z>",
  "tag": "v<X.Y.Z>",
  "channel": "stable",
  "installer_contract_version": 9,
  "release_url": "https://github.com/dennis8499/code-base-llm-wiki/releases/tag/v<X.Y.Z>",
  "bundled_tools": [
    {
      "tool": "tgrep",
      "version": "1.0.5",
      "platform": "windows-x86_64",
      "path": ".agents/skills/codebase-wiki/bin/windows-x64/tgrep.exe",
      "sha256": "9b90e4446e2cbf05e1da086547501e35d7b32f0f6d5f687548cf270b07fbd9d7",
      "source_url": "https://github.com/microsoft/tgrep/releases/tag/v1.0.5"
    },
    {
      "tool": "archify",
      "version": "3.2.0",
      "platform": "node.js-cross-platform",
      "path": ".agents/skills/codebase-wiki/vendor/archify/bin/archify.mjs",
      "sha256": "3cebcee3fa339e3b98deacae8cb9a5570525e003d8823368d304d904ba9ceecd",
      "source_url": "https://github.com/tt-a1i/archify/releases/tag/v3.2.0",
      "source_commit": "208acba8d412335185b2056fedf54b3405df43fb",
      "archive_sha256": "70e210265c59f24dcbdf2a502ff671104b5454e7ee7d3554aecd86bad32384f5",
      "manifest_path": ".agents/skills/codebase-wiki/vendor/archify-manifest.json",
      "manifest_sha256": "15c1b258d6958b964d4bf41f87e596e79ff5751cb438173c6b4f95bbad519509",
      "license": "MIT",
      "node_requirement": ">=18",
      "file_count": 200
    }
  ],
  "assets": [
    {
      "name": "codebase-llm-wiki-codex.zip",
      "surface": "codex",
      "format": "zip",
      "download_url": "https://github.com/dennis8499/code-base-llm-wiki/releases/download/v<X.Y.Z>/codebase-llm-wiki-codex.zip",
      "sha256": "<sha256>"
    },
    {
      "name": "codebase-llm-wiki-copilot.zip",
      "surface": "copilot",
      "format": "zip",
      "download_url": "https://github.com/dennis8499/code-base-llm-wiki/releases/download/v<X.Y.Z>/codebase-llm-wiki-copilot.zip",
      "sha256": "<sha256>"
    }
  ]
}
```

未來 Extension 應讀取本地 `.agents/skills/codebase-wiki/VERSION`，比較 manifest
的 SemVer，下載對應 asset、驗證 `sha256`，最後呼叫 conflict-safe `upgrade`。
本專案目前只提供 manifest 與版本標記，不自動執行更新。

## 常見錯誤

- 缺少 LICENSE、`VERSION` 不是三段數字，或 tag 不等於 `v` 加上 `VERSION` 時，
  `release.py` 會在建立資產前失敗。
- tgrep manifest、固定版本／平台／路徑或 binary SHA-256 不一致時，`release.py build`
  會在建立 archive 前失敗；這不會自動下載或替換 binary。
- 任一 deterministic check 失敗，或本次 Codex host UAT 缺少證據／有情境失敗時，不得發版。
  Release 說明仍以 `static-compatible / runtime-unverified` 描述整體 adapter 支援狀態；
  Codex UAT 結果只適用於紀錄中的 CLI／模型，Copilot runtime 仍未驗證。
- 每次正式發版前，Codex 的 Interactive Ingest、Batch Ingest、Lint 與 Code Archaeology
  必須各有 3 次通過，唯讀 Query 須有 1 次通過。缺少紀錄或任何失敗都不得推送 tag；
  修復後須對受影響情境重跑完整指定次數。歷史 v4 結果不能代替本次驗收。
- Codex UAT 僅適用於紀錄中的 Codex CLI 與模型版本；Copilot runtime 未驗證時，仍須標示
  `static-compatible / runtime-unverified`，不得由 Codex UAT 推論 Copilot 已驗證。
- `gh release create` 前若 tag 未推送，`--verify-tag` 會拒絕發布。
- 下載後應先驗證 `SHA256SUMS`，再執行 installer。
- `upgrade` 發現目標檔案有人工修改時會回報 conflict，不會覆寫 Wiki 或其他
  使用者內容。
