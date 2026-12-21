---
title: Wiki 品質與證據追溯
type: module
summary: 以安全來源解析、內容摘要、受管索引與 append-only log 建立可稽核的 Markdown 知識層
sources:
  - .agents/skills/codebase-wiki/scripts/validate-frontmatter.py
  - .agents/skills/codebase-wiki/scripts/check-stale.py
  - .agents/skills/codebase-wiki/scripts/validate-log.py
  - tests/wiki/test_stale.py
  - tests/wiki/test_wiki_lint.py
  - tests/wiki/test_log_integrity.py
  - tests/filesystem_fixtures.py
  - .agents/skills/codebase-wiki/scripts/lint-wiki.py
  - tools/validate_release.py
  - tests/release/test_validation.py
  - .agents/skills/codebase-wiki/scripts/rebuild-index.py
  - tests/installer/test_doctor.py
  - .agents/skills/codebase-wiki/scripts/frontmatter.py
  - ".agents/skills/codebase-wiki/references/frontmatter-spec.md"
  - ".agents/skills/codebase-wiki/references/lint-checklist.md"
  - ".agents/skills/codebase-wiki/scripts/wiki_links.py"
source_digest: "sha256:bd841511dfb3ee6c6ecf1c0d409963188b0165f9409ccb0f4fd6659ca50c0c38"
derived_from: ["[[system-architecture]]"]
last_updated: 2026-12-21
tags: [module, lint, provenance, frontmatter, freshness]
status: active
---

# Wiki 品質與證據追溯

## 職責

頁面類型、狀態和證據狀態等列舉欄位必須是單一有效字串。若欄位為空或誤填陣列，Doctor 會在 `frontmatter` 的 `detail.issues` 回報頁面、欄位及原因，退出碼為 2。請修正欄位後重新檢查。

Wiki 和發行測試共用符號連結與 Windows Junction 的測試資料建立函式。

- 驗證頁面 type、路徑、日期、status 與型別特定 frontmatter；`business-requirement` 驗證
  `requirement_id`、`capability_id`、`applies_to`、evidence state、`## 驗收條件` 與 stable
  `AC-*`，`business-process` 驗證 process/actors/coverage，`business-rule` 驗證 rule/applies_to。
- `wiki_links.py` 統一解析正文、規則與需求的適用流程、索引和日誌的受影響頁面。
  短名稱必須唯一，完整路徑由 `wiki/` 起算。只有結尾的 `.md` 可以省略。
  `processes/orders.v1` 對應 `wiki/processes/orders.v1.md`，錯誤目錄不能借用其他目錄的同名頁。
  受管索引檢查第一欄的每個連結。同一頁出現兩次會回報重複，摘要中的連結只作引用。
- 共用 lint 逐項檢查未退役規則與需求的 `applies_to`。連到其他類型或退役流程時，
  `invalid_process_link` 會指出來源頁面與錯誤連結。找不到頁面時仍回報 `broken_wikilink`。
  其中一項不合格就會阻擋發版。一般正文與退役說明可保留指向既有歷史頁面的連結。
- 建立業務頁面無須填寫任何匯出欄位。舊欄位可保留，`standards_profile` 和 `coverage_status` 仍檢查各自的格式。
- 退役頁保留原路徑、類型、共用欄位與筆記，以 `status: retired` 列入 History。新索引只在有退役頁時建立該區。
  首頁、索引和日誌不能退役。
- 分離 raw `sources` 與 Wiki `derived_from`，並以 `source_digest` 偵測內容變更；`check-stale.py --source-digest` 可輸出精確摘要供 Ingest 寫入。
- 檢查 missing/stale sources、broken/ambiguous wikilinks、真正 orphan 與 index completeness。
- 檢查 `sources` 的實際解析路徑仍位於 repo root 內，拒絕 drive-qualified path 或逃逸到
  repo 外的 symlink。
- Repo 內 raw-source symlink 允許作為 evidence，digest 使用 resolved target；逃逸
  Repo 的 symlink/reparse source 必須拒絕。這不同於 installer 對 framework source
  symlink/reparse 的全面拒絕。
- 維護 index 的 managed region，保留 marker 外的人工內容。
- 驗證 log 的操作、日期、受影響頁面與追加規則。在無 Git 資料的發版封存檔中以檔案系統為準。

## 狀態契約

`lint-wiki.py` 分別輸出 `deterministic_status`、`semantic_status` 與
`overall_status`。舊 `ok` 只表示 deterministic Critical/Warning 為零；
`missing_module_coverage` 與 `semantic_contradictions` 在無法機械證明時維持
`agent_review_required`。

Orphan inbound 不計 `index.md`、`log.md` 或自我連結。`source_digest` 相符時，
其內容證據優先於 Git commit date 與 dirty-path heuristic；摘要不符則同日變更也會
報 stale。
缺少摘要的舊頁面依 Git 變更和日期判定。`./VERSION` 和 `VERSION` 指向相同檔案，
`.` 和 `./` 都涵蓋根目錄。目錄內已刪除的來源仍計入變更，Wiki 自身的修改不計入根目錄來源。
`overview.md` 只免除 orphan warning，仍必須出現在 index；orphan 與 index
completeness 是兩個獨立判定。持久化 archaeology page 還必須由相關內容頁建立
語意 inbound wikilink，index/log 不算內容關係。

## Evidence

- `tools/validate_release.py` 保留每個 deterministic gate 的結果、退出碼、診斷及耗時，
  frontmatter／stale／log 的結果直接提供同次 lint，避免重複檢查。
- `check-stale.py` 只在單次操作內重用來源的 Git 日期、目錄清單及 resolved-file SHA；
  不跨次保存快取，下一次檢查重新讀取新增或改變的來源，source containment 與語意審查規則維持原契約。
- `validate-frontmatter.py` 驗證摘要、來源、衍生關聯、摘要雜湊、頁面類型與對應欄位。
- `check-stale.py` 對排序後 path/file hash records 建立 aggregate SHA-256。
- 來源目錄列舉或項目屬性讀取失敗時回報錯誤，不以不完整摘要判定內容新鮮。
- `check-stale.py` 在 existence/digest 判定前驗證 source symlink containment。
- Filesystem fallback 在做 repo-relative 比較前，同時 resolve root 與 candidate，避免
  Windows 8.3 路徑和完整路徑指向同一位置卻被誤判為越界。
- `check-stale.py`、`validate-frontmatter.py` 與 `wiki-stats.py` 都提供標準
  `--help` CLI；source directory 在沒有 Git metadata 時 fallback 到 filesystem scan，
  並可由 lint API 明確停用 Git freshness/history lookup。
- `check-stale.py` 與 digest resolver 對 repo-relative source 正規化 `/` 與 `\\`
  separators，讓同一 Wiki source 在 Windows/Linux host 維持一致。
- `validate-log.py` 對新 contract marker 後的 entry 執行嚴格檢查，舊 entry 僅警告。
- `validate-log.py` 也會在讀取前驗證 log parent tree 與 repo containment，直接 CLI
  invocation 遇到 symlink/reparse 或 repo 外 path 會 fail closed。
- CLI 會保留 lexical log path 到 validator 完成 regular-tree 檢查，避免 `resolve()`
  先行隱藏 symlink/reparse parent。
- `rebuild-index.py` 在讀取或寫入 managed index 前拒絕 Wiki tree 中的 symlink 或
  Windows reparse point。從子目錄重建時可用 `../wiki`。快照、索引產生與提交共用同一個已驗證的目錄，保留受管區塊外的筆記並追加一筆 `update` 日誌。
- `frontmatter.py` 的 shared regular-tree guard 讓 stale、frontmatter、lint 與 stats
  在讀取 Wiki pages 前拒絕 symlink/reparse tree，避免 health tools 跟隨外部頁面。
- `lint-wiki.py` CLI 也在 `resolve()` 前驗證 caller-provided Wiki root，避免 CLI
  canonicalization 繞過同一 regular-tree boundary。
- `tests/wiki/test_stale.py` 與 `tests/wiki/test_wiki_lint.py` 也驗證 quality CLI 的成功、warning、
  invalid input 與 unsafe-tree exit contracts，避免只測 library path 而漏掉使用者入口。
- `tests/wiki/test_stale.py` 明確建立 Repo 外 escape target；另固定 Repo 內 symlink 的 resolved
  digest 必須隨 target 內容變化。無建立 symlink 權限的平台會 skip fixture，而 Linux
  clean-run 必須執行該契約。
- `tests/wiki/test_wiki_lint.py` 固定 overview 缺 index 時回報 `index_missing`，同時不把
  overview 誤報為 orphan。

## Contradictions

- 舊 orphan 演算法把 index 與 self-link 算入 inbound，導致已列索引的頁面永遠不會
  成為 orphan；目前已排除。
- 舊 rebuild 會覆寫整份 index；目前只替換 managed region。

## Inferences

- Aggregate digest 是 page-level freshness，不等於逐 claim provenance；body 仍需以
  路徑與 symbol 對重要事實定位。

## Gaps

- 語意矛盾與模組重要性仍需要 agent review。
- 未提供 claim-level AST mapping 或外部資料庫證據的自動 fingerprint。

## 相關頁面

- [[query-follow-ups-and-ingest]]
- [[framework-introduction]]

## 0.6.3 品質與速度

Log validator 一次建立 Wiki 頁面名稱與路徑索引，長期累積的 affected-page links 不再逐次走訪目錄。Lint 在單次操作共用頁面文字及 frontmatter，來源 SHA 採串流計算並可重用該輪 scanner 結果。頁面、index 與 append-only log 的 writer／CAS、並行衝突與中斷恢復詳見 [[bounded-resource-operations]]；語意審查仍另行判斷。
