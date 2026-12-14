"""Resolve wikilinks only against pages in a validated Wiki tree."""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path, PurePosixPath
import re


WIKILINK_PATTERN = re.compile(r"\[\[([^\]]+)\]\]")


def normalized_target(raw: str) -> str:
    return raw.split("|", 1)[0].split("#", 1)[0].strip().replace("\\", "/")


class WikiLinks:
    def __init__(self, wiki_dir: Path, pages: Iterable[Path]):
        self.by_stem: dict[str, list[Path]] = {}
        self.by_path: dict[str, Path] = {}
        for page in pages:
            self.by_stem.setdefault(page.stem, []).append(page)
            self.by_path[page.relative_to(wiki_dir).as_posix()] = page

    def matches(self, target: str) -> list[Path]:
        """Only a final .md is optional. Qualified links must match the directory."""
        name = target.removesuffix(".md")
        if "/" not in target:
            return self.by_stem.get(name, [])
        relative = PurePosixPath(name + ".md").as_posix()
        page = self.by_path.get(relative)
        return [page] if page is not None else []
