"""Leitura tolerante de JSONL, com diagnóstico por linha."""

from __future__ import annotations

import json
from pathlib import Path

from curator.issues import IssueCollector


def relative_label(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def read_jsonl(
    path: Path,
    *,
    root: Path,
    required: bool,
    collector: IssueCollector,
    label: str | None = None,
) -> list[dict]:
    """Lê um JSONL.

    Em arquivos obrigatórios, linhas inválidas geram erro. Em arquivos
    auxiliares, geram aviso e o restante válido é preservado.
    """
    label = label or relative_label(path, root)
    if not path.exists():
        if required:
            collector.error(
                "file_missing",
                f"Arquivo obrigatório ausente: {label}",
                path=label,
            )
        else:
            collector.warning(
                "file_missing_optional",
                f"Arquivo auxiliar ausente: {label}; funcionalidade parcial.",
                path=label,
            )
        return []

    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        if required:
            collector.error(
                "file_unreadable",
                f"Não foi possível ler {label}: {exc}",
                path=label,
            )
        else:
            collector.warning(
                "file_unreadable_optional",
                f"Não foi possível ler {label}: {exc}; funcionalidade parcial.",
                path=label,
            )
        return []

    records: list[dict] = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            message = f"{label}:{number}: linha vazia"
            if required:
                collector.error("jsonl_empty_line", message, path=label)
            else:
                collector.warning("jsonl_empty_line_optional", message, path=label)
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            message = f"{label}:{number}: JSON inválido: {exc.msg}"
            if required:
                collector.error("jsonl_invalid", message, path=label)
            else:
                collector.warning("jsonl_invalid_optional", message, path=label)
            continue
        if not isinstance(value, dict):
            message = f"{label}:{number}: o registro não é um objeto JSON"
            if required:
                collector.error("jsonl_not_object", message, path=label)
            else:
                collector.warning("jsonl_not_object_optional", message, path=label)
            continue
        records.append(value)
    return records


def read_json_object(
    path: Path,
    *,
    root: Path,
    required: bool,
    collector: IssueCollector,
    label: str | None = None,
) -> dict | None:
    label = label or relative_label(path, root)
    if not path.exists():
        if required:
            collector.error("file_missing", f"Arquivo obrigatório ausente: {label}", path=label)
        else:
            collector.warning(
                "file_missing_optional",
                f"Arquivo auxiliar ausente: {label}; funcionalidade parcial.",
                path=label,
            )
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        collector.warning(
            "file_unreadable_optional",
            f"Não foi possível ler {label}: {exc}; funcionalidade parcial.",
            path=label,
        )
        return None
    except json.JSONDecodeError as exc:
        collector.warning(
            "json_invalid_optional",
            f"{label}: JSON inválido: {exc.msg}; funcionalidade parcial.",
            path=label,
        )
        return None
    if not isinstance(value, dict):
        collector.warning(
            "json_not_object_optional",
            f"{label}: o conteúdo não é um objeto JSON; funcionalidade parcial.",
            path=label,
        )
        return None
    return value
