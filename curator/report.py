"""Renderização do diagnóstico CLI."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Iterable

from curator.issues import Issue, SnapshotBuildError
from curator.models import Check, Snapshot

DIMENSION_LABELS = {
    "factual": "factual",
    "provenance": "proveniência",
    "legal": "legal",
    "technical": "técnico",
    "professional": "profissional",
    "language": "linguagem",
}


def _format_counter(counter: Counter[str]) -> str:
    if not counter:
        return "nenhum"
    return ", ".join(f"{key} {value}" for key, value in sorted(counter.items(), key=lambda item: str(item[0])))


def _format_ids(values: Iterable[str], limit: int = 20) -> str:
    ordered = sorted(values)
    if not ordered:
        return "nenhum"
    shown = ", ".join(ordered[:limit])
    if len(ordered) > limit:
        shown += f" … (+{len(ordered) - limit})"
    return shown


def _format_issue(issue: Issue) -> str:
    location = []
    if issue.example_id:
        location.append(issue.example_id)
    if issue.dimension:
        location.append(DIMENSION_LABELS.get(issue.dimension, issue.dimension))
    if issue.path:
        location.append(issue.path)
    prefix = f"[{' / '.join(location)}] " if location else ""
    return f"{prefix}{issue.message}"


def _format_check(name: str, check: Check, unit: str) -> str:
    parts = [f"{check.ok}/{check.total} {unit}"]
    if check.divergent:
        parts.append(f"{check.divergent} divergente(s)")
    if check.skipped:
        parts.append(f"{check.skipped} não verificado(s)")
    return f"{name}: " + "; ".join(parts)


def _file_lines(snapshot: Snapshot) -> list[str]:
    lines: list[str] = []
    for relative, path in sorted(snapshot.loaded_files.items()):
        if relative.endswith("examples_draft.jsonl"):
            detail = f"{len(snapshot.examples)} registros"
        elif relative.endswith("audit_reviewed.jsonl"):
            detail = f"{len(snapshot.audits)} registros"
        elif relative.endswith("provenance.jsonl"):
            detail = f"{len(snapshot.provenance)} registros"
        elif relative.endswith("sources_catalog.jsonl"):
            detail = f"{len(snapshot.catalog)} registros"
        elif relative.startswith("prompts/"):
            version = Path(relative).stem
            detail = f"sha256={snapshot.prompt_hashes.get(version, '?')[:12]}…"
        else:
            detail = "lido"
        lines.append(f"  OK  {relative} — {detail}")
    if snapshot.manifest is not None:
        lines.append("  OK  data/pilot_1c/audit_reviewed.manifest.json — lido")
    return lines


def _git_line(snapshot: Snapshot) -> str:
    git = snapshot.git
    if not git.available:
        return "Git: indisponível — " + (git.error or "não versionado")
    state = "árvore alterada" if git.dirty else "árvore limpa"
    parts = [f"Git: {git.short_commit or git.commit or '?'} ({git.branch or '?'}), {state}"]
    if git.commit_date:
        parts.append(git.commit_date)
    if git.subject:
        parts.append(git.subject)
    return " · ".join(parts)


def render_report(snapshot: Snapshot) -> str:
    lines: list[str] = []
    lines.append("=" * 78)
    lines.append("AgroEco Curator — diagnóstico de leitura")
    lines.append("=" * 78)
    lines.append(f"Base: {snapshot.dataset_root}")
    lines.append(_git_line(snapshot))
    lines.append(f"Regras: schema_rules v{snapshot.rules_version} ({snapshot.rules_path})")
    prompt_info = ", ".join(
        f"{version} ({path.name})" for version, path in sorted(snapshot.prompt_paths.items())
    ) or "nenhum prompt carregado"
    lines.append(f"Prompts: {prompt_info}")
    lines.append(f"Carga: {snapshot.loaded_at.isoformat(timespec='seconds')}")
    lines.append("")

    lines.append("Arquivos lidos")
    file_lines = _file_lines(snapshot)
    lines.extend(file_lines or ["  nenhum"])
    lines.append("")

    lines.append("Estrutura e junção")
    dimensions_per_example = (
        len(next(iter(snapshot.audits.values()))["review"]) if snapshot.audits else 0
    )
    lines.append(f"  Exemplos: {len(snapshot.examples)}")
    lines.append(f"  Dimensões por exemplo: {dimensions_per_example}")
    lines.append(f"  Blocos dimensionais: {len(snapshot.audits) * dimensions_per_example}")
    lines.append(f"  IDs na auditoria: {len(snapshot.audits)}")
    lines.append("  Correspondência 1:1: OK")
    lines.append("")

    lines.append("Hashes e integridade")
    content = snapshot.checks["content"]
    lines.append(
        _format_check("Conteúdo", content, "hashes")
        + f"; em quarentena: {len(snapshot.quarantined)}"
    )
    lines.append(_format_check("Blocos dimensionais", snapshot.checks["blocks"], "blocos"))
    lines.append(_format_check("Estado efetivo", snapshot.checks["effective"], "blocos"))
    lines.append(_format_check("Elegibilidade recalculada", snapshot.checks["eligibility"], "registros"))
    lines.append(_format_check("Direitos agregados", snapshot.checks["rights"], "registros"))
    lines.append(_format_check("Catálogo (eligible_for_1a)", snapshot.checks["catalog"], "fontes"))
    lines.append(_format_check("Manifesto (hashes de arquivos)", snapshot.checks["manifest"], "arquivos"))
    if snapshot.divergent_dimensions:
        lines.append(f"  Dimensões com hash divergente: {len(snapshot.divergent_dimensions)}")
    lines.append("")

    lines.append("Quarentena")
    if snapshot.quarantined:
        for example_id, reasons in sorted(snapshot.quarantined.items()):
            lines.append(f"  {example_id}: {'; '.join(reasons)}")
    else:
        lines.append("  nenhum registro em quarentena")
    lines.append("")

    lines.append("Avaliações")
    summary = snapshot.summary
    lines.append(f"  Automatizado: {_format_counter(summary.automated)}")
    lines.append(f"  Humano dimensional: {_format_counter(summary.human)}")
    lines.append(f"  Efetivo: {_format_counter(summary.effective)}")
    lines.append(f"  Editorial (human_review): {_format_counter(summary.editorial)}")
    lines.append(f"  example_status: {_format_counter(summary.example_status)}")
    lines.append(f"  split: {_format_counter(summary.split)}")
    lines.append(f"  publication_decision: {_format_counter(summary.publication_decision)}")
    lines.append("")

    lines.append("Elegibilidade dos exemplos")
    for profile, label in (
        ("experimental_1a", "experimental_1a"),
        ("validated", "validated"),
        ("publication", "publicação"),
    ):
        counter = summary.eligibility.get(profile, Counter())
        eligible = counter.get("eligible", 0)
        blocked = counter.get("blocked", 0)
        lines.append(f"  {label}: elegíveis {eligible}; bloqueados {blocked}")
        reasons = summary.eligibility_reasons.get(profile, Counter())
        if reasons:
            lines.append(f"    motivos: {_format_counter(reasons)}")
    lines.append("")

    lines.append("Fontes (catálogo, não confundir com elegibilidade de exemplos)")
    if snapshot.catalog:
        lines.append(f"  Fontes no catálogo: {summary.catalog_total}")
        lines.append(f"  Usadas no piloto: {summary.used_sources}")
        lines.append(f"  Não usadas: {summary.unused_sources}")
        lines.append(f"  Fontes elegíveis para 1A: {summary.catalog_eligible}")
        lines.append(f"  Fontes não elegíveis para 1A: {summary.catalog_ineligible}")
    else:
        lines.append("  Catálogo indisponível ou vazio.")
    lines.append("")

    if snapshot.manifest_unverified:
        lines.append("Manifesto — arquivos não verificados (não lidos)")
        for path in snapshot.manifest_unverified:
            lines.append(f"  - {path}")
        lines.append("")

    lines.append("Avisos")
    if snapshot.warnings:
        for issue in snapshot.warnings:
            lines.append(f"  ! {_format_issue(issue)}")
    else:
        lines.append("  nenhum")
    lines.append("")

    lines.append("Observações")
    if snapshot.infos:
        for issue in snapshot.infos:
            lines.append(f"  i {_format_issue(issue)}")
    else:
        lines.append("  nenhuma")
    lines.append("")

    status = "OK" if not snapshot.degraded else "OK COM AVISOS"
    lines.append(f"Status: {status}")
    lines.append("=" * 78)
    return "\n".join(lines)


def render_failure(error: SnapshotBuildError) -> str:
    lines: list[str] = []
    lines.append("=" * 78)
    lines.append("AgroEco Curator — FALHA GLOBAL")
    lines.append("=" * 78)
    lines.append(f"Base: {error.dataset_root}")
    if error.rules_version:
        lines.append(f"Regras: schema_rules v{error.rules_version}")
    else:
        lines.append("Regras: não homologadas")
    lines.append("")
    lines.append("Erros")
    if error.errors:
        for issue in error.errors:
            lines.append(f"  x {_format_issue(issue)}")
    else:
        lines.append("  nenhum")
    lines.append("")
    lines.append("Avisos")
    if error.warnings:
        for issue in error.warnings:
            lines.append(f"  ! {_format_issue(issue)}")
    else:
        lines.append("  nenhum")
    if error.infos:
        lines.append("")
        lines.append("Observações")
        for issue in error.infos:
            lines.append(f"  i {_format_issue(issue)}")
    lines.append("")
    lines.append("Nenhum snapshot foi publicado.")
    lines.append("=" * 78)
    return "\n".join(lines)
