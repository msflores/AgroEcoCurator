"""Coleta de erros, avisos e observações do carregador."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Severity = Literal["error", "warning", "info"]


def sanitize_text(value: str | None, root: Path) -> str | None:
    """Remove caminhos absolutos conhecidos antes de expor um texto na API."""
    if value is None:
        return None
    candidates = {
        str(root),
        str(root.resolve()),
        root.as_posix(),
    }
    for candidate in sorted((c for c in candidates if c), key=len, reverse=True):
        value = value.replace(candidate, "<base>")
    return value


@dataclass(frozen=True)
class Issue:
    severity: Severity
    code: str
    message: str
    example_id: str | None = None
    dimension: str | None = None
    path: str | None = None


class IssueCollector:
    def __init__(self) -> None:
        self._issues: list[Issue] = []

    def add(
        self,
        severity: Severity,
        code: str,
        message: str,
        *,
        example_id: str | None = None,
        dimension: str | None = None,
        path: str | None = None,
    ) -> None:
        self._issues.append(
            Issue(
                severity=severity,
                code=code,
                message=message,
                example_id=example_id,
                dimension=dimension,
                path=path,
            )
        )

    def error(self, code: str, message: str, **kwargs: str | None) -> None:
        self.add("error", code, message, **kwargs)

    def warning(self, code: str, message: str, **kwargs: str | None) -> None:
        self.add("warning", code, message, **kwargs)

    def info(self, code: str, message: str, **kwargs: str | None) -> None:
        self.add("info", code, message, **kwargs)

    @property
    def issues(self) -> list[Issue]:
        return list(self._issues)

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self._issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [issue for issue in self._issues if issue.severity == "warning"]

    @property
    def infos(self) -> list[Issue]:
        return [issue for issue in self._issues if issue.severity == "info"]

    @property
    def has_errors(self) -> bool:
        return bool(self.errors)


class SnapshotBuildError(Exception):
    """Falha global que impede a publicação de um snapshot."""

    def __init__(
        self,
        dataset_root: Path,
        issues: list[Issue],
        *,
        rules_version: str | None = None,
    ) -> None:
        super().__init__("Falha ao construir o snapshot de leitura.")
        self.dataset_root = dataset_root
        self.issues = issues
        self.rules_version = rules_version

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    @property
    def infos(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "info"]
