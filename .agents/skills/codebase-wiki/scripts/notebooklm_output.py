"""Manifest, incremental actions and recoverable output transactions."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, Callable

from notebooklm_models import (
    ExportError, OUTPUT_TRANSACTION_LOCK_SUFFIX, OUTPUT_TRANSACTION_SUFFIX,
    OUTPUT_TRANSACTION_VERSION, SUPPORTED_MANIFEST_SCHEMAS, Unit,
)
from notebooklm_settings import _is_reparse_point
from offline_git import ProcessLimitError, run_git
from transaction_io import FileLock, write_journal as _write_output_transaction, sha256_file


def git_revision(root: Path) -> str | None:
    metadata = root / ".git"
    if not metadata.exists():
        return None
    try:
        root_path = root.resolve()
        top_level = run_git(root, "rev-parse", "--show-toplevel")
        if Path(top_level.stdout.strip()).resolve() != root_path:
            return None
        result = run_git(root, "rev-parse", "HEAD")
    except (OSError, subprocess.CalledProcessError, ProcessLimitError):
        return None
    value = result.stdout.strip()
    return value or None


def source_manifest_entry(unit: Unit, filename: str, output_sha: str) -> dict[str, Any]:
    return {
        "byte_count": unit.byte_count,
        "estimated_words": unit.estimated_words,
        "file": filename,
        "group": unit.group,
        "inputs": [{"path": item.path, "sha256": item.digest} for item in unit.inputs],
        "kind": unit.kind,
        "logical_source_id": unit.logical_source_id,
        "output_sha256": output_sha,
        "priority": unit.priority,
    }


def document_manifest_entry(
    unit: Unit,
    filename: str,
    output_sha: str,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    return {
        "logical_document_id": unit.logical_source_id,
        "capability_id": metadata["capability_id"],
        "role": metadata["role"],
        "profile": metadata["profile"],
        "group": unit.group,
        "file": filename,
        "byte_count": unit.byte_count,
        "estimated_words": unit.estimated_words,
        "output_sha256": output_sha,
        "inputs": [
            {"path": item.path, "sha256": item.digest} for item in unit.inputs
        ],
        "source_locators": metadata["source_locators"],
    }


def load_previous_manifest(output: Path) -> dict[str, Any] | None:
    _validate_output_tree(output)
    path = output / "manifest.json"
    if not path.exists():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ExportError(f"unable to read previous manifest: {path}: {exc}") from exc
    schema = value.get("schema_version") if isinstance(value, dict) else None
    if not isinstance(value, dict) or schema not in SUPPORTED_MANIFEST_SCHEMAS:
        raise ExportError(
            f"unsupported manifest schema in {path}; expected one of "
            f"{sorted(SUPPORTED_MANIFEST_SCHEMAS)}"
        )
    if not isinstance(value.get("sources", []), list):
        raise ExportError(f"previous manifest sources must be an array: {path}")
    for item in value["sources"]:
        if isinstance(item, dict) and "file" in item:
            _validate_pack_file_path(item["file"], output)
    return value


def _validate_pack_file_path(value: Any, output: Path) -> str:
    """Validate a pack file path before it can be read, written, or deleted."""

    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ExportError(
            "pack file must be a non-empty relative path"
        )
    normalized = value.replace("\\", "/")
    candidate = PurePosixPath(normalized)
    if (
        candidate.is_absolute()
        or candidate == PurePosixPath(".")
        or ".." in candidate.parts
        or re.fullmatch(r"[A-Za-z]:.*", normalized)
    ):
        raise ExportError(
            "pack file must stay inside the output directory: "
            f"{value!r}"
        )
    output_root = output.resolve(strict=False)
    candidate_path = (output / Path(*candidate.parts)).resolve(strict=False)
    try:
        candidate_path.relative_to(output_root)
    except ValueError as exc:
        raise ExportError(
            "pack file must stay inside the output directory: "
            f"{value!r}"
        ) from exc
    return candidate.as_posix()


def _validate_output_tree(output: Path) -> None:
    """Reject output trees containing symlinks before copying or replacing them."""

    if _is_reparse_point(output):
        raise ExportError(f"output path is not a regular directory: {output}")
    if not output.exists():
        return
    if not output.is_dir():
        raise ExportError(f"output path is not a regular directory: {output}")
    for path in output.rglob("*"):
        if _is_reparse_point(path):
            raise ExportError(f"output directory must not contain symlink or reparse point: {path}")


def _output_transaction_path(output: Path) -> Path:
    absolute = output.absolute()
    return absolute.parent / f".{absolute.name}{OUTPUT_TRANSACTION_SUFFIX}"


def _output_transaction_lock_path(output: Path) -> Path:
    absolute = output.absolute()
    return absolute.parent / f".{absolute.name}{OUTPUT_TRANSACTION_LOCK_SUFFIX}"


class _OutputTransactionLock(FileLock):
    label = "NotebookLM"
    boundary_error = ExportError


def _output_transaction_sibling(
    parent: Path, value: object, prefix: str, label: str
) -> Path:
    if not isinstance(value, str) or Path(value).name != value or not value.startswith(prefix):
        raise ExportError(f"invalid NotebookLM transaction {label}")
    candidate = parent / value
    if candidate.parent != parent:
        raise ExportError(f"NotebookLM transaction {label} escapes its parent")
    return candidate


def _remove_output_tree(path: Path, label: str) -> None:
    if _is_reparse_point(path):
        raise ExportError(f"NotebookLM transaction {label} is a symlink or reparse point")
    if not path.exists():
        return
    if not path.is_dir():
        raise ExportError(f"NotebookLM transaction {label} is not a directory")
    _validate_output_tree(path)
    shutil.rmtree(path)


def _remove_output_transaction_tree(path: Path, label: str) -> None:
    if _is_reparse_point(path):
        raise ExportError(f"NotebookLM transaction {label} is a symlink or reparse point")
    if not path.exists():
        return
    if not path.is_dir():
        raise ExportError(f"NotebookLM transaction {label} is not a directory")
    shutil.rmtree(path)


def _recover_pending_output_unlocked(output: Path) -> bool:
    """Recover or finish an output transaction left by a killed process."""

    journal = _output_transaction_path(output)
    if _is_reparse_point(journal):
        raise ExportError(f"NotebookLM transaction journal is a symlink or reparse point: {journal}")
    if not journal.exists():
        return False
    if _is_reparse_point(output):
        raise ExportError(f"output path is a symlink or reparse point: {output}")
    try:
        payload = json.loads(journal.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ExportError(f"unable to read NotebookLM transaction journal: {journal}") from exc
    if not isinstance(payload, dict) or payload.get("version") != OUTPUT_TRANSACTION_VERSION:
        raise ExportError(f"unsupported NotebookLM transaction journal: {journal}")
    absolute = output.absolute()
    if payload.get("output_name") != absolute.name:
        raise ExportError(f"NotebookLM transaction output mismatch: {journal}")
    parent = absolute.parent
    stage = _output_transaction_sibling(
        parent, payload.get("stage"), f"{absolute.name}.staging-", "stage"
    )
    backup = _output_transaction_sibling(
        parent, payload.get("backup"), f"{absolute.name}.backup-", "backup"
    )
    phase = payload.get("phase")
    if phase not in {"active", "committed"}:
        raise ExportError(f"unsupported NotebookLM transaction phase: {phase!r}")
    had_output = payload.get("had_output")
    if not isinstance(had_output, bool):
        raise ExportError(f"invalid NotebookLM transaction output state: {journal}")

    if phase == "active":
        if had_output and backup.exists():
            _validate_output_tree(backup)
            _remove_output_tree(output, "output")
            os.replace(backup, output)
        elif not had_output:
            _remove_output_tree(output, "output")
    elif not output.exists():
        raise ExportError(
            f"committed NotebookLM transaction has no output directory: {journal}"
        )
    else:
        _validate_output_tree(output)

    _remove_output_transaction_tree(stage, "stage")
    _remove_output_transaction_tree(backup, "backup")
    journal.unlink()
    return True


def _recover_pending_output(output: Path) -> bool:
    output.absolute().parent.mkdir(parents=True, exist_ok=True)
    try:
        with _OutputTransactionLock(_output_transaction_lock_path(output)):
            return _recover_pending_output_unlocked(output)
    except OSError as exc:
        raise ExportError(f"unable to acquire NotebookLM transaction lock: {output}") from exc


def previous_by_id(previous: dict[str, Any] | None, output: Path) -> dict[str, dict[str, Any]]:
    if not previous:
        return {}
    result: dict[str, dict[str, Any]] = {}
    for item in previous.get("sources", []):
        if not isinstance(item, dict) or not isinstance(item.get("logical_source_id"), str):
            continue
        entry = dict(item)
        if "file" in entry:
            entry["file"] = _validate_pack_file_path(entry["file"], output)
        if not entry.get("output_sha256") and isinstance(entry.get("file"), str):
            old_path = output / entry["file"]
            if old_path.is_file():
                entry["output_sha256"] = sha256_file(old_path)
        result[entry["logical_source_id"]] = entry
    return result


def build_actions(
    current: list[dict[str, Any]], previous: dict[str, dict[str, Any]]
) -> dict[str, list[dict[str, Any]]]:
    actions: dict[str, list[dict[str, Any]]] = {
        key: [] for key in ("added", "changed", "deleted", "unchanged")
    }
    current_ids = set()
    for item in current:
        source_id = item["logical_source_id"]
        current_ids.add(source_id)
        old = previous.get(source_id)
        if old is None:
            actions["added"].append({"logical_source_id": source_id, "file": item["file"]})
        elif old.get("output_sha256") == item.get("output_sha256") and old.get("file") == item.get("file"):
            actions["unchanged"].append({"logical_source_id": source_id, "file": item["file"]})
        else:
            actions["changed"].append(
                {
                    "logical_source_id": source_id,
                    "previous_file": old.get("file"),
                    "file": item["file"],
                }
            )
    for source_id, old in previous.items():
        if source_id not in current_ids:
            actions["deleted"].append(
                {"logical_source_id": source_id, "file": old.get("file")}
            )
    for values in actions.values():
        values.sort(key=lambda item: str(item.get("logical_source_id", "")))
    return actions


def upload_plan_content(
    source_count: int,
    available_slots: int,
    actions: dict[str, list[dict[str, Any]]],
    omitted_evidence: list[dict[str, str]],
    warnings: list[str],
    migration: dict[str, Any],
    flow_integrity: dict[str, Any] | None = None,
) -> str:
    lines = [
        "# NotebookLM 現況 BA／SA 知識上傳計畫\n\n",
        f"產生來源數：{source_count}/{available_slots} 個可用 slots。\n\n",
        "只上傳 `sources/` 下的 Markdown。不要把 manifest、upload plan 或 README 當成專案證據。\n\n",
    ]
    if migration.get("requires_full_rebuild"):
        lines.extend(
            [
                "## 必須一次性完整重建\n\n",
                "舊 source pack 不是 schema v6 `codebase-ba-sa-retrieval-v1`。請先刪除同一本 Notebook 中所有舊 static sources，再完整上傳本次 `sources/*.md`；不要把 BA-only 舊來源與新版 BA／SA 來源混用，也不要只依增量 actions 操作。\n\n",
            ]
        )
    labels = (
        ("added", "## 新增\n\n"),
        ("changed", "## 替換（先移除舊 source）\n\n"),
        ("deleted", "## 刪除\n\n"),
        ("unchanged", "## 不需動作\n\n"),
    )
    for key, heading in labels:
        lines.append(heading)
        values = actions[key]
        if not values:
            lines.append("_無。_\n\n")
            continue
        for item in values:
            if key == "changed":
                lines.append(
                    f"- `{item['logical_source_id']}` — 移除 `{item.get('previous_file')}`，再上傳 `{item['file']}`\n"
                )
            else:
                lines.append(f"- `{item['logical_source_id']}` — `{item.get('file')}`\n")
        lines.append("\n")
    if omitted_evidence:
        lines.extend(["## 未匯出項目\n\n"])
        lines.extend(f"- {item['reason']}\n" for item in omitted_evidence)
        lines.append("\n")
    if flow_integrity is not None:
        lines.extend(
            [
                "## 流程來源完整性\n\n",
                f"- Status：`{flow_integrity.get('status', 'unknown')}`\n",
                f"- Checked processes：`{flow_integrity.get('process_count', 0)}`\n",
                f"- Embedded requirements：`{flow_integrity.get('embedded_requirement_count', 0)}`\n",
                f"- Embedded rules：`{flow_integrity.get('embedded_rule_count', 0)}`\n",
                f"- Gap classifications：`{flow_integrity.get('gap_classifications', {})}`\n",
                "- 這項檢查只確認實際 `sources/*.md` 的流程／規則內容與追溯完整，不代表 NotebookLM 問答已驗證。\n\n",
            ]
        )
    if warnings:
        lines.extend(["## Warnings\n\n"])
        lines.extend(f"- {warning}\n" for warning in warnings)
    return "".join(lines)


def readme_content() -> str:
    return """# NotebookLM Enterprise — 現況 BA／SA 知識包

此目錄由 `export-notebooklm.py` 產生。

只上傳 `sources/` 下的 Markdown。`documents/` 保存每個 capability 的完整 BA／SA，
供本機審查與追溯；`manifest.json`、`upload-plan.md`、`governance.md` 與本 README
也保留在本機。重新產生後依 upload plan 操作：`unchanged` 不需重傳；`changed`
必須先移除 NotebookLM 中的舊 static source，再上傳新檔。

## 一次性重建既有 Notebook

若舊 manifest 是 schema v1–v5 或 BA-only contract，請先在同一本 Notebook 刪除舊的
static sources，再完整上傳 schema v6 `sources/` 下的所有 Markdown。Exporter 不會連線、刪除雲端
source 或自動上傳；`upload-plan.md` 只是一份本機操作清單。

## NotebookLM Custom instructions

若 NotebookLM Enterprise 介面提供 Custom instructions，請貼上以下內容：

```text
你是協助 Business Analyst 與 System Analyst 理解當下系統的查詢器。請只使用目前 Notebook 的 sources。

1. 先使用 `query-index.md` 將問題路由到最相關的 1–5 個 capability sources。
   詢問共用詞彙或跨 capability 流程時，同時查閱 `shared-business-context.md`。
2. BA 問題回答目的、角色、觸發、流程、規則、結果與例外；SA 問題回答邊界、輸入輸出、資料、狀態、介面與錯誤處理。
3. 以繁體中文回答，保留 capability ID、API、symbol、設定鍵及必要英文專有名詞。
4. 程式碼與 README、規格、測試或註解衝突時，以程式碼現況為主並說明差異。
5. 找不到可靠證據時使用「Codebase 未提供證據」，不得補寫意圖、政策、品質數值或未實作需求。
6. 不得輸出 secret、token、password、連線字串或其他已遮罩內容。
7. `query-index.md` 是路由索引；結論必須引用對應 capability 的 BA 或 SA 文件內容，
   共用流程或詞彙結論也必須引用 shared business context。
8. 使用者詢問「完整流程」時，先說觸發與前置條件，再逐步列出每個可觀察行為、讀取／寫入的資料、狀態變更、成功結果、阻擋條件、例外、失敗後續與重跑行為；每一步都要能在 BA／SA 或 shared business context 找到證據，不能用四步摘要取代。
9. 將未知分成三種：`analysis-gap` 代表尚未完成追查、`evidence-gap` 代表已檢查來源但沒有證據、`business-confirmation` 代表實作可見但營運政策或責任仍需業務確認。第一種不可當成「Codebase 未提供證據」；後兩種要保留已知的實作行為。
```

若介面沒有 Custom instructions，請在問題前加上：
`請先用 query-index.md 路由；共用詞彙或跨功能流程查 shared-business-context.md，再依問題使用 BA 或 SA 現況文件。若詢問完整流程，逐步列出條件、資料／狀態變更與所有例外；以繁體中文直接回答，未知內容依 analysis-gap、evidence-gap、business-confirmation 分類。`

Exporter 完全離線，不會呼叫 NotebookLM、不會上傳檔案，也不會修改 raw sources
或 Wiki pages。

Exporter 會在本機分析階段與最終 payload 階段執行
`notebooklm-enterprise-ba-sa-mask-v1` DLP：documents 與 sources 的命中內容先以規則名稱遮罩，遮罩後若仍有
殘留 finding 才會在 commit 前阻擋。報告不包含命中值，raw sources 永不改寫。
"""


def governance_content() -> str:
    return """# NotebookLM Enterprise 本機交付治理清單

- 產品基準：Google Cloud Gemini Notebook Enterprise。
- 官方限制與控制查核日期：2026-09-07。
- 上傳模型：`sources/*.md` 是靜態副本；Codebase 或文件更新後，依 `upload-plan.md` 替換同一 Notebook 的來源。

## 本機已檢查

- 單一 Notebook source 數不超過 300。
- 每個上傳候選不超過 500 MB 或 500,000 字；匯出器另採設定中的保守 safety limits。
- `documents/*.md` 與 `sources/*.md` 均已執行本機 Basic DLP 遮罩及 residual scan。
- BA／SA 配對、來源 locator、hash、文件到 upload source 映射及原子交付已檢查。

本機結果只代表這份離線 pack；不代表 Google Cloud tenant 控制或 NotebookLM 問答品質已驗證。

## 租戶管理員待驗證

- IAM 存取與分享權限是否符合租戶設定。
- VPC Service Controls 是否適用且已在目標 project／perimeter 生效。
- CMEK 是否適用且金鑰、權限與 rotation 狀態符合租戶要求。
- data location／data residency 的選擇與實際資源位置。
- Sensitive Data Protection 的來源內容政策與檢查狀態。大型檔案另受產品掃描限制，符合來源容量不等同雲端內容掃描完成。
- Model Armor 的 prompt／response 防護是否適用且已啟用。Model Armor 不取代 Sensitive Data Protection 的來源內容檢查。

## Google 官方來源

- Product overview and limits: https://docs.cloud.google.com/gemini/enterprise/notebooklm-enterprise/docs/overview
- Protect sensitive data: https://docs.cloud.google.com/gemini/enterprise/notebooklm-enterprise/docs/protect-sensitive-data
"""


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode(
        "utf-8"
    )


def _commit_output_unlocked(
    output: Path,
    files: dict[str, bytes],
    previous: dict[str, Any] | None,
) -> None:
    _recover_pending_output_unlocked(output)
    _validate_output_tree(output)
    safe_files: dict[str, bytes] = {}
    for relative, data in files.items():
        safe_relative = _validate_pack_file_path(relative, output)
        if safe_relative in safe_files:
            raise ExportError(f"duplicate output file path after normalization: {relative!r}")
        safe_files[safe_relative] = data
    parent = output.parent
    parent.mkdir(parents=True, exist_ok=True)
    stage: Path | None = Path(tempfile.mkdtemp(prefix=f"{output.name}.staging-", dir=parent))
    backup = Path(tempfile.mkdtemp(prefix=f"{output.name}.backup-", dir=parent))
    backup.rmdir()
    journal = _output_transaction_path(output)
    journal_created = False
    had_output = output.exists()
    assert stage is not None
    stage_name = stage.name
    backup_name = backup.name
    try:
        if output.is_dir():
            assert stage is not None
            shutil.copytree(output, stage, dirs_exist_ok=True)
        old_sources = {
            _validate_pack_file_path(item["file"], output)
            for item in (previous or {}).get("sources", [])
            if isinstance(item, dict) and "file" in item
        }
        old_documents = {
            _validate_pack_file_path(item["file"], output)
            for item in (previous or {}).get("documents", [])
            if isinstance(item, dict) and "file" in item
        }
        for old_file in old_sources | old_documents:
            assert stage is not None
            old_path = stage / old_file
            if old_path.is_file():
                old_path.unlink()
        for relative, data in safe_files.items():
            assert stage is not None
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        _write_output_transaction(
            journal,
            {
                "version": OUTPUT_TRANSACTION_VERSION,
                "output_name": output.absolute().name,
                "phase": "active",
                "stage": stage_name,
                "backup": backup_name,
                "had_output": had_output,
            },
        )
        journal_created = True
        if had_output:
            assert backup is not None
            os.replace(output, backup)
        assert stage is not None
        os.replace(stage, output)
        stage = None
        _write_output_transaction(
            journal,
            {
                "version": OUTPUT_TRANSACTION_VERSION,
                "output_name": output.absolute().name,
                "phase": "committed",
                "stage": stage_name,
                "backup": backup_name,
                "had_output": had_output,
            },
        )
        _recover_pending_output_unlocked(output)
        journal_created = False
    except OSError as exc:
        if journal_created:
            _recover_pending_output_unlocked(output)
            journal_created = False
        raise ExportError(f"unable to commit NotebookLM output: {exc}") from exc
    finally:
        if not journal_created and stage is not None and stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
        if not journal_created and backup is not None and backup.exists():
            shutil.rmtree(backup, ignore_errors=True)


def commit_output(
    output: Path,
    files: dict[str, bytes],
    previous: dict[str, Any] | None,
    *,
    pre_commit_check: Callable[[], None] | None = None,
) -> None:
    output.absolute().parent.mkdir(parents=True, exist_ok=True)
    try:
        with _OutputTransactionLock(_output_transaction_lock_path(output)):
            if pre_commit_check is not None:
                pre_commit_check()
            _commit_output_unlocked(output, files, previous)
    except OSError as exc:
        raise ExportError(f"unable to acquire NotebookLM transaction lock: {output}") from exc
