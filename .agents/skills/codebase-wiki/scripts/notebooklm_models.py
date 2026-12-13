"""Shared export contracts, immutable inputs and source units."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from project_scanner import DEFAULT_SCAN_MAX_FILE_BYTES, DEFAULT_SCAN_MAX_TOTAL_BYTES


EXPORT_SCHEMA_VERSION = 6
SUPPORTED_MANIFEST_SCHEMAS = {1, 2, 3, 4, 5, EXPORT_SCHEMA_VERSION}
PREFLIGHT_SCHEMA_VERSION = 6
DISCOVERY_SCHEMA_VERSION = 2
OUTPUT_TRANSACTION_VERSION = 1
OUTPUT_TRANSACTION_SUFFIX = ".notebooklm-transaction.json"
OUTPUT_TRANSACTION_LOCK_SUFFIX = ".notebooklm-transaction.lock"
PROFILE_NAME = "gemini-notebook-enterprise"
ENTERPRISE_MAX_SOURCES = 300
ENTERPRISE_MAX_BYTES = 500_000_000
ENTERPRISE_MAX_WORDS = 500_000
DEFAULT_MAX_SOURCES = ENTERPRISE_MAX_SOURCES
DEFAULT_MAX_BYTES = 450_000_000
DEFAULT_MAX_WORDS = 450_000

WIKI_LOG_PATH = "wiki/log.md"
REQUIRED_BA_DOCUMENTS = (
    "wiki/overview.md",
    "wiki/synthesis/functional-requirement-catalog.md",
    "wiki/synthesis/business-process-catalog.md",
    "wiki/synthesis/business-rule-catalog.md",
    "wiki/synthesis/business-glossary.md",
    "wiki/synthesis/business-knowledge-gaps.md",
)
COVERAGE_LEDGER_PATH = "wiki/synthesis/codebase-functional-coverage.md"
REQUIRED_WIKI_DOCUMENTS = (*REQUIRED_BA_DOCUMENTS, COVERAGE_LEDGER_PATH)
MANAGED_START = "<!-- codebase-wiki:managed:start -->"
MANAGED_END = "<!-- codebase-wiki:managed:end -->"
USER_NOTES_START = "<!-- codebase-wiki:user-notes:start -->"
USER_NOTES_END = "<!-- codebase-wiki:user-notes:end -->"
LOCAL_ONLY_START = "<!-- notebooklm:local-only:start -->"
LOCAL_ONLY_END = "<!-- notebooklm:local-only:end -->"


CJK_PATTERN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
NON_CJK_TOKEN_PATTERN = re.compile(
    r"[^\s\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+"
)
WORD_COUNT_MODEL = "han_characters_plus_non_han_tokens"
GROUP_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
AUDIENCE = "business-and-system-analyst"
CONTENT_MODE = "ba_sa"
KNOWLEDGE_CONTRACT = "codebase-ba-sa-v1"
RETRIEVAL_CONTRACT = "codebase-ba-sa-retrieval-v1"
QUERY_INDEX_SOURCE_ID = "query-index"
SHARED_BUSINESS_CONTEXT_SOURCE_ID = "shared-business-context"
MAX_PRIMARY_SOURCE_GROUPS = 5
DLP_PROFILE = "notebooklm-enterprise-ba-sa-mask-v1"
DLP_ANALYSIS_ENFORCEMENT = "mask_and_continue"
DLP_PAYLOAD_ENFORCEMENT = "mask_then_block_residual"
DLP_DETECTORS = (
    "CREDIT_CARD_NUMBER",
    "FINANCIAL_ACCOUNT_NUMBER",
    "GCP_CREDENTIALS",
    "GCP_API_KEY",
    "PASSWORD",
)
DLP_RULE_METADATA = {
    "CREDIT_CARD_NUMBER": {"category": "financial", "severity": "high"},
    "FINANCIAL_ACCOUNT_NUMBER": {"category": "financial", "severity": "high"},
    "GCP_CREDENTIALS": {"category": "credential", "severity": "high"},
    "GCP_API_KEY": {"category": "credential", "severity": "high"},
    "PASSWORD": {"category": "credential", "severity": "high"},
}
DLP_FINGERPRINT_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")


CAPABILITY_ID_PATTERN = re.compile(r"^cap-[a-z0-9]+(?:-[a-z0-9]+)*$")
CAPABILITY_DOCUMENT_PROFILES = {
    "ba": ("codebase-business-analysis-v1", "business"),
    "sa": ("codebase-system-analysis-v1", "analysis"),
}
SOURCE_LOCATOR_PATTERN = re.compile(r"^(?P<path>.+):(?P<line>[1-9][0-9]*)$")
ANALYZED_DISCOVERY_PATTERN = re.compile(
    r"(?mi)^Analyzed discovery ID:\s*`?(sha256:[0-9a-f]{64})`?\s*$"
)


class ExportError(ValueError):
    """Raised when a safe, complete documentation pack cannot be produced."""


@dataclass(frozen=True)
class DlpFinding:
    path: str
    line: int
    rule: str
    category: str
    severity: str
    fingerprint: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "line": self.line,
            "rule": self.rule,
            "category": self.category,
            "severity": self.severity,
            "fingerprint": self.fingerprint,
        }


@dataclass(frozen=True)
class Settings:
    profile: str
    scan_profile: str
    content_mode: str
    analysis_include_tests: bool
    output_directory: str
    source_limit: int
    reserved_source_slots: int
    max_source_bytes: int
    max_source_words: int
    business_source_paths: tuple[str, ...]
    extra_paths: tuple[str, ...]
    exclude_paths: tuple[str, ...]
    dlp_profile: str
    config_path: Path | None
    scan_max_file_bytes: int = DEFAULT_SCAN_MAX_FILE_BYTES
    scan_max_total_bytes: int = DEFAULT_SCAN_MAX_TOTAL_BYTES

    @property
    def available_source_slots(self) -> int:
        return self.source_limit - self.reserved_source_slots


@dataclass(frozen=True)
class InputFile:
    path: str
    text: str
    digest: str


@dataclass(frozen=True)
class Unit:
    logical_source_id: str
    kind: str
    group: str
    title: str
    inputs: tuple[InputFile, ...]
    content: str
    priority: int = 0
    document_spans: tuple[tuple[str, int, int], ...] = ()
    document_ids: tuple[str, ...] = ()

    @property
    def byte_count(self) -> int:
        return len(self.content.encode("utf-8"))

    @property
    def estimated_words(self) -> int:
        return estimate_words(self.content)


@dataclass(frozen=True)
class EvidenceCandidate:
    input_file: InputFile
    groups: tuple[str, ...]
    priority: int

    @property
    def primary_group(self) -> str:
        functional = sorted(group for group in self.groups if group.startswith("function-"))
        if functional:
            return functional[0]
        return sorted(self.groups)[0] if self.groups else "shared"


def estimate_words(text: str) -> int:
    """Estimate NotebookLM words without dropping mixed-language content.

    NotebookLM can count Han characters independently of whitespace-delimited
    Latin or code tokens.  Counting the larger of those two populations
    underestimates a source that contains both, so the safety estimate adds
    Han characters to maximal non-Han, non-whitespace token runs.  Han
    characters inside a mixed token are therefore counted once as Han and the
    surrounding identifier/text run is counted separately.
    """

    han_characters = len(CJK_PATTERN.findall(text))
    non_han_tokens = len(NON_CJK_TOKEN_PATTERN.findall(text))
    return han_characters + non_han_tokens
