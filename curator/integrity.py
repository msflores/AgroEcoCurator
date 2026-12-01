"""Verificações de integridade sobre um snapshot em memória.

Todas as funções são somente leitura. As regras de negócio continuam vindo de
``schema_rules.py``; este módulo apenas compara o que está armazenado com o que
as funções oficiais calculam.
"""

from __future__ import annotations

import hashlib
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

from curator.issues import IssueCollector
from curator.models import Check, GitInfo
from curator.rules_bridge import RulesModule


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def git_info(root: Path) -> GitInfo:
    if not (root / ".git").exists():
        return GitInfo(available=False, error="diretório não é um repositório Git")

    def run(*args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} falhou")
        return result.stdout.strip()

    try:
        commit = run("rev-parse", "HEAD")
        short_commit = run("rev-parse", "--short", "HEAD")
        branch = run("rev-parse", "--abbrev-ref", "HEAD")
        status = run("status", "--porcelain")
        log = run("log", "-1", "--format=%cI%n%s").splitlines()
        commit_date = log[0] if log else None
        subject = log[1] if len(log) > 1 else None
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return GitInfo(available=False, error=str(exc))

    return GitInfo(
        available=True,
        commit=commit,
        short_commit=short_commit,
        branch=branch,
        dirty=bool(status),
        commit_date=commit_date,
        subject=subject,
    )


def _text_problem(example: dict[str, Any]) -> str | None:
    prompt = example.get("prompt")
    completion = example.get("completion")
    if not isinstance(prompt, list) or not isinstance(completion, list):
        return "estrutura de mensagens inválida"
    if not prompt or not completion:
        return "texto ausente"
    for message in [*prompt, *completion]:
        if not isinstance(message, dict):
            return "mensagem inválida"
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            return "texto vazio"
    return None


def _add_reason(reasons: dict[str, list[str]], example_id: str, reason: str) -> None:
    values = reasons.setdefault(example_id, [])
    if reason not in values:
        values.append(reason)


def check_content_hashes(
    examples: dict[str, dict[str, Any]],
    audits: dict[str, dict[str, Any]],
    rules: RulesModule,
    collector: IssueCollector,
) -> tuple[Check, dict[str, list[str]]]:
    check = Check(total=len(audits))
    quarantined: dict[str, list[str]] = {}

    for example_id, audit in audits.items():
        example = examples.get(example_id)
        if example is None:
            check.skipped += 1
            _add_reason(quarantined, example_id, "texto ausente")
            collector.warning(
                "text_missing",
                "Registro em quarentena: texto ausente em examples_draft.jsonl.",
                example_id=example_id,
            )
            continue

        problem = _text_problem(example)
        if problem:
            check.skipped += 1
            _add_reason(quarantined, example_id, problem)
            collector.warning(
                "text_missing",
                f"Registro em quarentena: {problem}.",
                example_id=example_id,
            )
            continue

        try:
            actual = rules.module.content_sha256(example)
        except Exception as exc:  # noqa: BLE001 - diagnóstico de dados
            check.skipped += 1
            _add_reason(quarantined, example_id, "erro ao calcular hash")
            collector.warning(
                "content_hash_error",
                f"Não foi possível calcular o hash de conteúdo: {exc}",
                example_id=example_id,
            )
            continue

        expected = audit.get("content_sha256")
        if actual == expected:
            check.ok += 1
        else:
            check.divergent += 1
            _add_reason(quarantined, example_id, "hash de conteúdo divergente")
            collector.warning(
                "content_hash_mismatch",
                "Registro em quarentena: hash de conteúdo divergente "
                f"(canônico={str(expected)[:12]}…, recalculado={actual[:12]}…).",
                example_id=example_id,
            )

    return check, quarantined


def check_block_hashes(
    audits: dict[str, dict[str, Any]],
    rules: RulesModule,
    collector: IssueCollector,
) -> tuple[Check, set[tuple[str, str]]]:
    check = Check(total=len(audits) * len(rules.dimensions))
    divergent: set[tuple[str, str]] = set()
    for example_id, audit in audits.items():
        expected = audit.get("content_sha256")
        review = audit.get("review") or {}
        for dimension in rules.dimensions:
            block = review.get(dimension) or {}
            actual = block.get("content_sha256")
            if actual == expected:
                check.ok += 1
            else:
                check.divergent += 1
                divergent.add((example_id, dimension))
                collector.warning(
                    "block_hash_mismatch",
                    "Hash do bloco dimensional divergente do hash do registro "
                    f"(bloco={str(actual)[:12]}…, registro={str(expected)[:12]}…).",
                    example_id=example_id,
                    dimension=dimension,
                )
    return check, divergent


def check_effective(
    audits: dict[str, dict[str, Any]],
    rules: RulesModule,
    collector: IssueCollector,
) -> tuple[Check, set[tuple[str, str]]]:
    check = Check(total=len(audits) * len(rules.dimensions))
    divergent: set[tuple[str, str]] = set()
    for example_id, audit in audits.items():
        review = audit.get("review") or {}
        for dimension in rules.dimensions:
            block = review.get(dimension) or {}
            automated = block.get("automated") or {}
            human = block.get("human") or {}
            try:
                calculated = rules.module.compute_effective(automated, human)
            except Exception as exc:  # noqa: BLE001
                check.divergent += 1
                divergent.add((example_id, dimension))
                collector.warning(
                    "effective_error",
                    f"Não foi possível recalcular o estado efetivo: {exc}",
                    example_id=example_id,
                    dimension=dimension,
                )
                continue
            stored = block.get("effective")
            if calculated == stored:
                check.ok += 1
            else:
                check.divergent += 1
                divergent.add((example_id, dimension))
                collector.warning(
                    "effective_mismatch",
                    f"Estado efetivo divergente (armazenado={stored!r}, calculado={calculated!r}).",
                    example_id=example_id,
                    dimension=dimension,
                )
    return check, divergent


def check_eligibility(
    examples: dict[str, dict[str, Any]],
    audits: dict[str, dict[str, Any]],
    prompt_hashes: dict[str, str],
    rules: RulesModule,
    collector: IssueCollector,
) -> tuple[Check, set[str]]:
    check = Check(total=len(audits))
    divergent: set[str] = set()
    for example_id, audit in audits.items():
        example = examples.get(example_id)
        if example is None or _text_problem(example):
            check.skipped += 1
            collector.warning(
                "eligibility_not_checked",
                "Elegibilidade não recalculada: texto ausente ou inválido.",
                example_id=example_id,
            )
            continue

        version = audit.get("system_prompt_version")
        prompt_sha = prompt_hashes.get(version) if isinstance(version, str) else None
        if not prompt_sha:
            check.skipped += 1
            collector.warning(
                "eligibility_not_checked",
                f"Elegibilidade não recalculada: prompt {version!r} indisponível.",
                example_id=example_id,
            )
            continue

        try:
            calculated = rules.module.compute_eligibility(audit, example, prompt_sha)
        except Exception as exc:  # noqa: BLE001
            check.divergent += 1
            divergent.add(example_id)
            collector.warning(
                "eligibility_error",
                f"Não foi possível recalcular a elegibilidade: {exc}",
                example_id=example_id,
            )
            continue

        training_ok = audit.get("training_eligibility") == calculated["training_eligibility"]
        publication_ok = audit.get("publication_eligibility") == calculated["publication_eligibility"]
        if training_ok and publication_ok:
            check.ok += 1
        else:
            check.divergent += 1
            divergent.add(example_id)
            collector.warning(
                "eligibility_mismatch",
                "Perfis de elegibilidade divergentes do cálculo oficial "
                f"(treino={'ok' if training_ok else 'divergente'}, "
                f"publicação={'ok' if publication_ok else 'divergente'}).",
                example_id=example_id,
            )
    return check, divergent


def check_rights(
    audits: dict[str, dict[str, Any]],
    catalog: dict[str, dict[str, Any]],
    rules: RulesModule,
    collector: IssueCollector,
) -> tuple[Check, set[str]]:
    if not catalog:
        return Check(total=0, skipped=len(audits)), set()

    check = Check(total=len(audits))
    divergent: set[str] = set()
    for example_id, audit in audits.items():
        source_ids = audit.get("source_ids") or []
        statuses: list[str] = []
        missing: list[str] = []
        for source_id in source_ids:
            row = catalog.get(source_id)
            if row is None or not isinstance(row.get("rights_status"), str):
                missing.append(str(source_id))
            else:
                statuses.append(row["rights_status"])
        if missing:
            check.skipped += 1
            collector.warning(
                "rights_not_checked",
                "Direitos agregados não verificados; fontes ausentes no catálogo: "
                + ", ".join(missing),
                example_id=example_id,
            )
            continue
        try:
            calculated = rules.module.expected_rights_status_from_sources(statuses)
        except Exception as exc:  # noqa: BLE001
            check.divergent += 1
            divergent.add(example_id)
            collector.warning(
                "rights_error",
                f"Não foi possível recalcular os direitos agregados: {exc}",
                example_id=example_id,
            )
            continue
        stored = audit.get("rights_status")
        if calculated == stored:
            check.ok += 1
        else:
            check.divergent += 1
            divergent.add(example_id)
            collector.warning(
                "rights_status_mismatch",
                f"Direitos agregados divergentes (armazenado={stored!r}, calculado={calculated!r}).",
                example_id=example_id,
            )
    return check, divergent


def check_catalog_eligibility(
    catalog: dict[str, dict[str, Any]],
    rules: RulesModule,
    collector: IssueCollector,
) -> tuple[Check, set[str]]:
    check = Check(total=len(catalog))
    divergent: set[str] = set()
    for source_id, row in catalog.items():
        status = row.get("rights_status")
        stored = row.get("eligible_for_1a")
        if not isinstance(status, str) or not isinstance(stored, bool):
            check.skipped += 1
            continue
        try:
            calculated = rules.module.eligible_for_1a(status)
        except Exception as exc:  # noqa: BLE001
            check.divergent += 1
            divergent.add(source_id)
            collector.warning(
                "catalog_eligibility_error",
                f"Não foi possível recalcular eligible_for_1a: {exc}",
                path=source_id,
            )
            continue
        if calculated == stored:
            check.ok += 1
        else:
            check.divergent += 1
            divergent.add(source_id)
            collector.warning(
                "catalog_eligibility_mismatch",
                f"eligible_for_1a divergente (armazenado={stored}, calculado={calculated}).",
                path=source_id,
            )
    return check, divergent


def check_manifest(
    manifest: dict[str, Any] | None,
    loaded_files: dict[str, Path],
    rules: RulesModule,
    examples: dict[str, dict[str, Any]],
    audits: dict[str, dict[str, Any]],
    collector: IssueCollector,
) -> tuple[Check, list[str]]:
    check = Check()
    unverified: list[str] = []
    if manifest is None:
        return check, unverified

    for section in ("inputs", "outputs"):
        mapping = manifest.get(section)
        if not isinstance(mapping, dict):
            collector.warning(
                "manifest_section_invalid",
                f"Manifesto: seção {section!r} ausente ou inválida.",
                path="data/pilot_1c/audit_reviewed.manifest.json",
            )
            continue
        for relative, expected in mapping.items():
            if not isinstance(relative, str) or not isinstance(expected, str):
                continue
            path = loaded_files.get(relative)
            if path is None:
                unverified.append(relative)
                continue
            check.total += 1
            if not path.exists():
                check.divergent += 1
                collector.warning(
                    "manifest_file_missing",
                    f"Manifesto: arquivo referenciado não existe: {relative}",
                    path=relative,
                )
                continue
            actual = sha256_file(path)
            if actual == expected:
                check.ok += 1
            else:
                check.divergent += 1
                collector.warning(
                    "manifest_hash_mismatch",
                    f"Manifesto: hash divergente para {relative} "
                    f"(esperado={expected[:12]}…, atual={actual[:12]}…).",
                    path=relative,
                )

    manifest_version = manifest.get("rules_version")
    if isinstance(manifest_version, str) and manifest_version != rules.version:
        collector.warning(
            "manifest_rules_version_mismatch",
            f"Manifesto declara regras {manifest_version!r}; schema_rules.py usa {rules.version!r}.",
            path="data/pilot_1c/audit_reviewed.manifest.json",
        )

    counts = manifest.get("counts")
    if isinstance(counts, dict):
        if counts.get("examples") != len(examples):
            collector.warning(
                "manifest_count_mismatch",
                f"Manifesto declara {counts.get('examples')!r} exemplos; encontrados {len(examples)}.",
                path="data/pilot_1c/audit_reviewed.manifest.json",
            )
        expected_blocks = len(audits) * len(rules.dimensions)
        if counts.get("dimension_blocks") != expected_blocks:
            collector.warning(
                "manifest_count_mismatch",
                "Manifesto declara "
                f"{counts.get('dimension_blocks')!r} blocos; encontrados {expected_blocks}.",
                path="data/pilot_1c/audit_reviewed.manifest.json",
            )
        automated = Counter()
        for audit in audits.values():
            review = audit.get("review") or {}
            for dimension in rules.dimensions:
                block = review.get(dimension) or {}
                automated[(block.get("automated") or {}).get("status")] += 1
        declared = counts.get("automated_status")
        if isinstance(declared, dict) and dict(automated) != declared:
            collector.warning(
                "manifest_count_mismatch",
                f"Manifesto declara automated_status={declared!r}; encontrado {dict(automated)!r}.",
                path="data/pilot_1c/audit_reviewed.manifest.json",
            )
        needs_human = sorted(
            example_id
            for example_id, audit in audits.items()
            if any(
                ((audit.get("review") or {}).get(dimension) or {}).get("effective") == "needs_human"
                for dimension in rules.dimensions
            )
        )
        if counts.get("examples_with_needs_human") != needs_human:
            collector.warning(
                "manifest_count_mismatch",
                "Manifesto declara exemplos com needs_human diferentes dos encontrados: "
                f"{counts.get('examples_with_needs_human')!r} != {needs_human!r}.",
                path="data/pilot_1c/audit_reviewed.manifest.json",
            )

    return check, unverified
