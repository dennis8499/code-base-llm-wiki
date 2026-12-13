"""Detect, mask and report sensitive values without exposing the matches."""
from __future__ import annotations

import re
from collections import Counter
from typing import Any, Iterable

from notebooklm_models import (
    DLP_ANALYSIS_ENFORCEMENT, DLP_DETECTORS, DLP_PAYLOAD_ENFORCEMENT, DLP_PROFILE,
    DLP_RULE_METADATA, DlpFinding, InputFile,
)
from transaction_io import sha256_bytes


DLP_GCP_API_KEY_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_-])AIza[0-9A-Za-z_-]{35}(?![A-Za-z0-9_-])"
)
DLP_PRIVATE_KEY_PATTERN = re.compile(
    r"-----BEGIN(?: [A-Z0-9]+)? PRIVATE KEY-----.*?"
    r"-----END(?: [A-Z0-9]+)? PRIVATE KEY-----",
    re.DOTALL,
)
DLP_PASSWORD_PATTERN = re.compile(
    r"""(?ix)
    (?<![A-Za-z0-9])
    (?P<key>['"]?(?:[a-z0-9]+[_-])*(?:password|passwd|pwd)['"]?)
    \s*(?:[:=]|=>)\s*
    (?P<quote>['"]?)(?P<value>[^\s,;#}\]"']{3,})(?P=quote)
    """
)
DLP_FINANCIAL_ACCOUNT_PATTERN = re.compile(
    r"""(?ix)
    \b(?:account(?:[_ -]?number)?|bank(?:[_ -]?account)?|iban)\b
    \s*(?:[:=]\s*)?['"]?
    (?P<value>\d(?:[\d -]{6,18}\d))['"]?
    """
)
DLP_CREDIT_CARD_PATTERN = re.compile(r"(?<!\d)(?:\d[ -]?){11,18}\d(?!\d)")


def _line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _normalized_digits(value: str) -> str:
    return re.sub(r"\D", "", value)


def _luhn_valid(value: str) -> bool:
    digits = _normalized_digits(value)
    if not 12 <= len(digits) <= 19:
        return False
    total = 0
    parity = len(digits) % 2
    for index, digit in enumerate(digits):
        number = int(digit)
        if index % 2 == parity:
            number *= 2
            if number > 9:
                number -= 9
        total += number
    return total % 10 == 0


def _password_is_literal(value: str) -> bool:
    normalized = value.strip().strip("'\"")
    lowered = normalized.lower()
    if not normalized:
        return False
    if lowered in {
        "changeme",
        "change-me",
        "change_me",
        "example",
        "replace-me",
        "replace_me",
        "sample",
        "todo",
        "tbd",
        "your-password",
        "your_password",
    }:
        return False
    return not normalized.startswith(
        ("${", "{{", "$(", "<", "[MASKED:", "os.", "process.env", "getenv(", "env[")
    )


def _line_text(text: str, offset: int) -> str:
    start = text.rfind("\n", 0, offset) + 1
    end = text.find("\n", offset)
    return text[start:] if end == -1 else text[start:end]


def _iter_dlp_matches(text: str) -> Iterable[tuple[str, str, int, int]]:
    for match in DLP_PRIVATE_KEY_PATTERN.finditer(text):
        yield "GCP_CREDENTIALS", match.group(0), match.start(), match.end()

    for match in DLP_GCP_API_KEY_PATTERN.finditer(text):
        yield "GCP_API_KEY", match.group(0), match.start(), match.end()

    for match in DLP_PASSWORD_PATTERN.finditer(text):
        value = match.group("value")
        if _password_is_literal(value):
            yield "PASSWORD", value, match.start("value"), match.end("value")

    for match in DLP_FINANCIAL_ACCOUNT_PATTERN.finditer(text):
        value = match.group("value")
        if len(_normalized_digits(value)) >= 8:
            yield (
                "FINANCIAL_ACCOUNT_NUMBER",
                value,
                match.start("value"),
                match.end("value"),
            )

    for match in DLP_CREDIT_CARD_PATTERN.finditer(text):
        value = match.group(0)
        digits = _normalized_digits(value)
        if not _luhn_valid(value):
            continue
        if not any(separator in value for separator in (" ", "-")):
            context = _line_text(text, match.start()).lower()
            if not any(
                marker in context
                for marker in ("credit", "card", "visa", "mastercard", "amex", "cc_number")
            ):
                continue
        yield "CREDIT_CARD_NUMBER", digits, match.start(), match.end()


def _dlp_fingerprint(rule: str, value: str) -> str:
    normalized = _normalized_digits(value) if rule in {
        "CREDIT_CARD_NUMBER",
        "FINANCIAL_ACCOUNT_NUMBER",
    } else value
    return f"sha256:{sha256_bytes(normalized.encode('utf-8'))}"


def _finding_from_match(path: str, text: str, rule: str, value: str, offset: int) -> DlpFinding:
    metadata = DLP_RULE_METADATA[rule]
    return DlpFinding(
        path=path,
        line=_line_number(text, offset),
        rule=rule,
        category=metadata["category"],
        severity=metadata["severity"],
        fingerprint=_dlp_fingerprint(rule, value),
    )


def _dlp_findings(
    inputs: Iterable[InputFile],
) -> tuple[dict[str, InputFile], list[DlpFinding], dict[str, list[tuple[int, int, str]]]]:
    unique_inputs = {item.path: item for item in inputs}
    findings: list[DlpFinding] = []
    spans: dict[str, list[tuple[int, int, str]]] = {}
    seen: set[tuple[str, int, str, str]] = set()
    for item in sorted(unique_inputs.values(), key=lambda value: value.path):
        for rule, value, offset, end in _iter_dlp_matches(item.text):
            finding = _finding_from_match(item.path, item.text, rule, value, offset)
            key = (finding.path, finding.line, finding.rule, finding.fingerprint)
            if key in seen:
                continue
            seen.add(key)
            findings.append(finding)
            spans.setdefault(item.path, []).append((offset, end, rule))

    findings.sort(key=lambda item: (item.path, item.line, item.rule, item.fingerprint))
    return unique_inputs, findings, spans


def _dlp_report(
    inputs: Iterable[InputFile], *, phase: str, enforcement: str, blocked: bool
) -> dict[str, Any]:
    unique_inputs, findings, _ = _dlp_findings(inputs)
    findings_by_rule = dict(sorted(Counter(item.rule for item in findings).items()))
    status = "blocked" if findings and blocked else "passed"
    return {
        "profile": DLP_PROFILE,
        "phase": phase,
        "enforcement": enforcement,
        "status": status,
        "detectors": list(DLP_DETECTORS),
        "scanned_input_count": len(unique_inputs),
        "finding_count": len(findings),
        "findings_by_rule": findings_by_rule,
        "masked_count": 0,
        "findings": [item.as_dict() for item in findings],
    }


def mask_dlp_inputs(
    inputs: Iterable[InputFile], *, phase: str
) -> tuple[tuple[InputFile, ...], dict[str, Any]]:
    """Return deterministic masked copies without changing repository files."""

    unique_inputs, findings, spans = _dlp_findings(inputs)
    masked: list[InputFile] = []
    masked_count = 0
    for path in sorted(unique_inputs):
        item = unique_inputs[path]
        selected: list[tuple[int, int, str]] = []
        last_end = -1
        for start, end, rule in sorted(
            spans.get(path, []), key=lambda value: (value[0], -(value[1] - value[0]), value[2])
        ):
            if start < last_end:
                continue
            selected.append((start, end, rule))
            last_end = end
        text = item.text
        for start, end, rule in reversed(selected):
            text = text[:start] + f"[MASKED:{rule}]" + text[end:]
        masked_count += len(selected)
        masked.append(InputFile(path=item.path, text=text, digest=item.digest))

    findings_by_rule = dict(sorted(Counter(item.rule for item in findings).items()))
    report = {
        "profile": DLP_PROFILE,
        "phase": phase,
        "enforcement": (
            DLP_ANALYSIS_ENFORCEMENT
            if phase == "analysis"
            else DLP_PAYLOAD_ENFORCEMENT
        ),
        "status": "passed_with_masking" if findings else "passed",
        "detectors": list(DLP_DETECTORS),
        "scanned_input_count": len(unique_inputs),
        "finding_count": len(findings),
        "masked_count": masked_count,
        "findings_by_rule": findings_by_rule,
        "findings": [item.as_dict() for item in findings],
    }
    return tuple(masked), report


def dlp_warning(report: dict[str, Any]) -> str | None:
    if report["status"] == "blocked":
        return (
            f"DLP payload 檢核阻擋 export：仍有 {report['finding_count']} 個未遮罩 finding；"
            "報告不包含敏感原文"
        )
    if report["status"] == "passed_with_masking":
        return (
            f"DLP 已遮罩 {report['masked_count']} 個命中；原始值未進入 BA／SA 工作副本"
        )
    return None
