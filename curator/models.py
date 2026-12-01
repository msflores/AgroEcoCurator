"""Modelos de dados do snapshot em memória."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from curator.issues import Issue


@dataclass(frozen=True)
class GitInfo:
    available: bool
    commit: str | None = None
    short_commit: str | None = None
    branch: str | None = None
    dirty: bool | None = None
    commit_date: str | None = None
    subject: str | None = None
    error: str | None = None


@dataclass
class Check:
    total: int = 0
    ok: int = 0
    divergent: int = 0
    skipped: int = 0

    @property
    def status(self) -> str:
        if self.divergent:
            return "divergente"
        if self.skipped and not self.ok:
            return "parcial"
        return "ok"


@dataclass
class SnapshotSummary:
    automated: Counter[str] = field(default_factory=Counter)
    human: Counter[str] = field(default_factory=Counter)
    effective: Counter[str] = field(default_factory=Counter)
    editorial: Counter[str] = field(default_factory=Counter)
    example_status: Counter[str] = field(default_factory=Counter)
    split: Counter[str] = field(default_factory=Counter)
    publication_decision: Counter[str] = field(default_factory=Counter)
    eligibility: dict[str, Counter[str]] = field(default_factory=dict)
    eligibility_reasons: dict[str, Counter[str]] = field(default_factory=dict)
    catalog_total: int = 0
    catalog_eligible: int = 0
    catalog_ineligible: int = 0
    used_sources: int = 0
    unused_sources: int = 0


@dataclass
class Snapshot:
    dataset_root: Path
    loaded_at: datetime
    rules_version: str
    rules_path: Path
    prompt_hashes: dict[str, str]
    prompt_paths: dict[str, Path]
    git: GitInfo
    examples: dict[str, dict[str, Any]]
    audits: dict[str, dict[str, Any]]
    provenance: dict[str, dict[str, Any]]
    catalog: dict[str, dict[str, Any]]
    manifest: dict[str, Any] | None
    checks: dict[str, Check]
    quarantined: dict[str, list[str]]
    divergent_dimensions: set[tuple[str, str]]
    summary: SnapshotSummary
    issues: list[Issue]
    manifest_unverified: list[str] = field(default_factory=list)
    loaded_files: dict[str, Path] = field(default_factory=dict)
    divergent_effective: set[tuple[str, str]] = field(default_factory=set)
    divergent_eligibility: set[str] = field(default_factory=set)
    divergent_rights: set[str] = field(default_factory=set)
    divergent_catalog: set[str] = field(default_factory=set)

    @property
    def warnings(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def infos(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "info"]

    @property
    def degraded(self) -> bool:
        return bool(self.warnings or self.quarantined)
