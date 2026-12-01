"""Carregamento, junção e verificação do snapshot em memória."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from curator.config import Config
from curator.contract import (
    ALLOWED_EDITORIAL_STATUS,
    ALLOWED_LICENSE_STATUS,
    ALLOWED_PRODUCTION_METHOD,
    ALLOWED_SOURCE_AUTHORITY,
    ALLOWED_SOURCE_REF_TYPE,
    ALLOWED_SPLIT,
    AUDIT_REL,
    CATALOG_REL,
    EXAMPLES_REL,
    HASH_RE,
    MANIFEST_REL,
    PROMPTS_DIR_REL,
    PROVENANCE_REL,
    REQUIRED_AUDIT_FIELDS,
    REQUIRED_AUTOMATED_FIELDS,
    REQUIRED_BLOCK_FIELDS,
    REQUIRED_CATALOG_FIELDS,
    REQUIRED_EXAMPLE_FIELDS,
    REQUIRED_HUMAN_FIELDS,
    REQUIRED_MANIFEST_FIELDS,
    REQUIRED_PROFILE_FIELDS,
    REQUIRED_PROVENANCE_FIELDS,
    REQUIRED_PUBLICATION_FIELDS,
    REQUIRED_SOURCE_REF_FIELDS,
    REQUIRED_TRAINING_FIELDS,
)
from curator.integrity import (
    check_block_hashes,
    check_catalog_eligibility,
    check_content_hashes,
    check_effective,
    check_eligibility,
    check_manifest,
    check_rights,
    git_info,
    sha256_file,
)
from curator.issues import IssueCollector, SnapshotBuildError
from curator.jsonl import read_json_object, read_jsonl, relative_label
from curator.models import Snapshot, SnapshotSummary
from curator.rules_bridge import RulesError, RulesModule, load_rules


def _example_label(record: dict[str, Any]) -> str:
    value = record.get("example_id")
    return value if isinstance(value, str) and value else "<sem example_id>"


def _missing_fields(record: dict[str, Any], required: frozenset[str]) -> list[str]:
    return sorted(required - set(record))


def _require_fields(
    record: dict[str, Any],
    required: frozenset[str],
    label: str,
    collector: IssueCollector,
    *,
    example_id: str | None = None,
) -> bool:
    missing = _missing_fields(record, required)
    if missing:
        collector.error(
            "required_fields_missing",
            f"{label}: campos obrigatórios ausentes: {', '.join(missing)}",
            example_id=example_id,
        )
        return False
    return True


def _is_str(value: Any, *, allow_empty: bool = False) -> bool:
    return isinstance(value, str) and (allow_empty or bool(value.strip()))


def _is_hash(value: Any) -> bool:
    return isinstance(value, str) and bool(HASH_RE.fullmatch(value))


def _check_vocab(
    value: Any,
    allowed: Iterable[str],
    label: str,
    collector: IssueCollector,
    *,
    example_id: str | None = None,
    dimension: str | None = None,
) -> None:
    if value not in set(allowed):
        collector.error(
            "invalid_vocabulary",
            f"{label}: valor fora do vocabulário: {value!r}",
            example_id=example_id,
            dimension=dimension,
        )


def _validate_example(record: dict[str, Any], collector: IssueCollector) -> None:
    example_id = _example_label(record)
    if not _require_fields(record, REQUIRED_EXAMPLE_FIELDS, "examples_draft", collector, example_id=example_id):
        return
    if not _is_str(record.get("example_id")):
        collector.error("invalid_example_id", "example_id inválido ou vazio.", example_id=example_id)
    if not isinstance(record.get("chat_template_kwargs"), dict):
        collector.error(
            "invalid_chat_template_kwargs",
            "chat_template_kwargs deve ser um objeto.",
            example_id=example_id,
        )
    for field in ("prompt", "completion"):
        messages = record.get(field)
        if not isinstance(messages, list):
            collector.error(
                "invalid_messages",
                f"{field} deve ser uma lista de mensagens.",
                example_id=example_id,
            )
            continue
        for position, message in enumerate(messages):
            if not isinstance(message, dict):
                collector.error(
                    "invalid_message",
                    f"{field}[{position}] não é um objeto.",
                    example_id=example_id,
                )
                continue
            if not _is_str(message.get("role")):
                collector.error(
                    "invalid_message_role",
                    f"{field}[{position}].role inválido.",
                    example_id=example_id,
                )
            if not isinstance(message.get("content"), str):
                collector.error(
                    "invalid_message_content",
                    f"{field}[{position}].content deve ser texto.",
                    example_id=example_id,
                )


def _validate_source_refs(
    record: dict[str, Any], collector: IssueCollector, example_id: str
) -> None:
    refs = record.get("source_refs")
    if not isinstance(refs, list):
        collector.error("invalid_source_refs", "source_refs deve ser uma lista.", example_id=example_id)
        return
    for position, ref in enumerate(refs):
        if not isinstance(ref, dict):
            collector.error(
                "invalid_source_ref",
                f"source_refs[{position}] não é um objeto.",
                example_id=example_id,
            )
            continue
        _require_fields(
            ref,
            REQUIRED_SOURCE_REF_FIELDS,
            f"source_refs[{position}]",
            collector,
            example_id=example_id,
        )
        _check_vocab(
            ref.get("type"),
            ALLOWED_SOURCE_REF_TYPE,
            "source_refs[].type",
            collector,
            example_id=example_id,
        )
        _check_vocab(
            ref.get("license_status"),
            ALLOWED_LICENSE_STATUS,
            "source_refs[].license_status",
            collector,
            example_id=example_id,
        )
        pages = ref.get("pages")
        if not isinstance(pages, list) or any(not isinstance(page, int) for page in pages):
            collector.error(
                "invalid_source_pages",
                "source_refs[].pages deve ser uma lista de inteiros.",
                example_id=example_id,
            )


def _validate_review(
    record: dict[str, Any],
    rules: RulesModule,
    collector: IssueCollector,
    example_id: str,
) -> None:
    review = record.get("review")
    if not isinstance(review, dict):
        collector.error("invalid_review", "review deve ser um objeto.", example_id=example_id)
        return

    dimensions = set(review)
    expected = set(rules.dimensions)
    missing = sorted(expected - dimensions)
    extra = sorted(dimensions - expected)
    if missing:
        collector.error(
            "dimensions_missing",
            f"Dimensões obrigatórias ausentes: {', '.join(missing)}",
            example_id=example_id,
        )
    if extra:
        collector.error(
            "dimensions_extra",
            f"Dimensões inesperadas: {', '.join(extra)}",
            example_id=example_id,
        )

    for dimension in rules.dimensions:
        block = review.get(dimension)
        if not isinstance(block, dict):
            # O erro de dimensão ausente acima já cobre o caso.
            continue
        _require_fields(
            block,
            REQUIRED_BLOCK_FIELDS,
            f"review.{dimension}",
            collector,
            example_id=example_id,
        )
        automated = block.get("automated")
        human = block.get("human")
        if not isinstance(automated, dict):
            collector.error(
                "invalid_automated",
                f"review.{dimension}.automated deve ser um objeto.",
                example_id=example_id,
                dimension=dimension,
            )
        else:
            _require_fields(
                automated,
                REQUIRED_AUTOMATED_FIELDS,
                f"review.{dimension}.automated",
                collector,
                example_id=example_id,
            )
            _check_vocab(
                automated.get("status"),
                rules.module.AUTOMATED_STATUS,
                f"review.{dimension}.automated.status",
                collector,
                example_id=example_id,
                dimension=dimension,
            )
            evidence = automated.get("evidence")
            if not isinstance(evidence, str):
                collector.error(
                    "invalid_evidence",
                    f"review.{dimension}.automated.evidence deve ser texto.",
                    example_id=example_id,
                    dimension=dimension,
                )
        if not isinstance(human, dict):
            collector.error(
                "invalid_human",
                f"review.{dimension}.human deve ser um objeto.",
                example_id=example_id,
                dimension=dimension,
            )
        else:
            _require_fields(
                human,
                REQUIRED_HUMAN_FIELDS,
                f"review.{dimension}.human",
                collector,
                example_id=example_id,
            )
            _check_vocab(
                human.get("status"),
                rules.module.HUMAN_STATUS,
                f"review.{dimension}.human.status",
                collector,
                example_id=example_id,
                dimension=dimension,
            )
        _check_vocab(
            block.get("effective"),
            rules.module.EFFECTIVE_STATUS,
            f"review.{dimension}.effective",
            collector,
            example_id=example_id,
            dimension=dimension,
        )
        if not isinstance(block.get("review_version"), int):
            collector.error(
                "invalid_review_version",
                f"review.{dimension}.review_version deve ser inteiro.",
                example_id=example_id,
                dimension=dimension,
            )
        if not _is_hash(block.get("content_sha256")):
            collector.error(
                "invalid_block_hash",
                f"review.{dimension}.content_sha256 inválido.",
                example_id=example_id,
                dimension=dimension,
            )


def _validate_training(
    record: dict[str, Any], rules: RulesModule, collector: IssueCollector, example_id: str
) -> None:
    training = record.get("training_eligibility")
    if not isinstance(training, dict):
        collector.error(
            "invalid_training_eligibility",
            "training_eligibility deve ser um objeto.",
            example_id=example_id,
        )
        return
    _require_fields(
        training,
        REQUIRED_TRAINING_FIELDS,
        "training_eligibility",
        collector,
        example_id=example_id,
    )
    for profile in ("experimental_1a", "validated"):
        value = training.get(profile)
        if not isinstance(value, dict):
            collector.error(
                "invalid_eligibility_profile",
                f"training_eligibility.{profile} deve ser um objeto.",
                example_id=example_id,
            )
            continue
        _require_fields(
            value,
            REQUIRED_PROFILE_FIELDS,
            f"training_eligibility.{profile}",
            collector,
            example_id=example_id,
        )
        if not isinstance(value.get("reasons"), list):
            collector.error(
                "invalid_eligibility_reasons",
                f"training_eligibility.{profile}.reasons deve ser uma lista.",
                example_id=example_id,
            )
    if training.get("rules_version") != rules.version:
        collector.error(
            "rules_version_mismatch",
            f"training_eligibility.rules_version={training.get('rules_version')!r}; "
            f"schema_rules.py usa {rules.version!r}.",
            example_id=example_id,
        )


def _validate_publication(
    record: dict[str, Any], rules: RulesModule, collector: IssueCollector, example_id: str
) -> None:
    publication = record.get("publication_eligibility")
    if not isinstance(publication, dict):
        collector.error(
            "invalid_publication_eligibility",
            "publication_eligibility deve ser um objeto.",
            example_id=example_id,
        )
        return
    _require_fields(
        publication,
        REQUIRED_PUBLICATION_FIELDS,
        "publication_eligibility",
        collector,
        example_id=example_id,
    )
    if not isinstance(publication.get("reasons"), list):
        collector.error(
            "invalid_publication_reasons",
            "publication_eligibility.reasons deve ser uma lista.",
            example_id=example_id,
        )
    if publication.get("rules_version") != rules.version:
        collector.error(
            "rules_version_mismatch",
            f"publication_eligibility.rules_version={publication.get('rules_version')!r}; "
            f"schema_rules.py usa {rules.version!r}.",
            example_id=example_id,
        )


def _validate_audit(
    record: dict[str, Any], rules: RulesModule, collector: IssueCollector
) -> None:
    example_id = _example_label(record)
    if not _require_fields(
        record, REQUIRED_AUDIT_FIELDS, "audit_reviewed", collector, example_id=example_id
    ):
        return
    if not _is_str(record.get("example_id")):
        collector.error("invalid_example_id", "example_id inválido ou vazio.", example_id=example_id)

    for field in (
        "category",
        "competency_area",
        "competency",
        "source_authority",
        "production_method",
        "system_prompt_version",
        "creation_date",
        "human_review",
        "quality_notes",
        "license_status",
        "split",
        "example_status",
        "rights_status",
        "publication_decision",
    ):
        if not isinstance(record.get(field), str):
            collector.error(
                "invalid_field_type",
                f"{field} deve ser texto.",
                example_id=example_id,
            )

    _check_vocab(
        record.get("human_review"),
        ALLOWED_EDITORIAL_STATUS,
        "human_review",
        collector,
        example_id=example_id,
    )
    _check_vocab(
        record.get("split"),
        ALLOWED_SPLIT,
        "split",
        collector,
        example_id=example_id,
    )
    _check_vocab(
        record.get("production_method"),
        ALLOWED_PRODUCTION_METHOD,
        "production_method",
        collector,
        example_id=example_id,
    )
    _check_vocab(
        record.get("license_status"),
        ALLOWED_LICENSE_STATUS,
        "license_status",
        collector,
        example_id=example_id,
    )
    _check_vocab(
        record.get("source_authority"),
        ALLOWED_SOURCE_AUTHORITY,
        "source_authority",
        collector,
        example_id=example_id,
    )
    _check_vocab(
        record.get("rights_status"),
        rules.module.RIGHTS_STATUS,
        "rights_status",
        collector,
        example_id=example_id,
    )
    _check_vocab(
        record.get("example_status"),
        rules.module.EXAMPLE_STATUS,
        "example_status",
        collector,
        example_id=example_id,
    )
    _check_vocab(
        record.get("publication_decision"),
        rules.module.PUBLICATION_DECISION,
        "publication_decision",
        collector,
        example_id=example_id,
    )

    source_ids = record.get("source_ids")
    if not isinstance(source_ids, list) or any(not isinstance(value, str) for value in source_ids):
        collector.error(
            "invalid_source_ids",
            "source_ids deve ser uma lista de textos.",
            example_id=example_id,
        )
    source_pages = record.get("source_pages")
    if not isinstance(source_pages, list) or any(not isinstance(value, int) for value in source_pages):
        collector.error(
            "invalid_source_pages",
            "source_pages deve ser uma lista de inteiros.",
            example_id=example_id,
        )
    risk_tags = record.get("risk_tags")
    if not isinstance(risk_tags, list) or any(not isinstance(value, str) for value in risk_tags):
        collector.error(
            "invalid_risk_tags",
            "risk_tags deve ser uma lista de textos.",
            example_id=example_id,
        )
    risk_resolution = record.get("risk_resolution")
    if not isinstance(risk_resolution, dict):
        collector.error(
            "invalid_risk_resolution",
            "risk_resolution deve ser um objeto.",
            example_id=example_id,
        )
    else:
        for tag, value in risk_resolution.items():
            if not isinstance(value, dict):
                collector.error(
                    "invalid_risk_resolution_entry",
                    f"risk_resolution[{tag!r}] deve ser um objeto.",
                    example_id=example_id,
                )
                continue
            if "status" not in value or "note" not in value:
                collector.error(
                    "invalid_risk_resolution_entry",
                    f"risk_resolution[{tag!r}] exige status e note.",
                    example_id=example_id,
                )
                continue
            _check_vocab(
                value.get("status"),
                rules.module.RISK_RESOLUTION_STATUS,
                f"risk_resolution[{tag!r}].status",
                collector,
                example_id=example_id,
            )
    if not _is_hash(record.get("content_sha256")):
        collector.error("invalid_content_hash", "content_sha256 inválido.", example_id=example_id)
    if not _is_hash(record.get("system_prompt_sha256")):
        collector.error("invalid_prompt_hash", "system_prompt_sha256 inválido.", example_id=example_id)

    for field in ("teacher_model", "teacher_provider", "teacher_prompt_version"):
        value = record.get(field)
        if value is not None and not isinstance(value, str):
            collector.error(
                "invalid_teacher_field",
                f"{field} deve ser texto ou null.",
                example_id=example_id,
            )

    _validate_source_refs(record, collector, example_id)
    _validate_review(record, rules, collector, example_id)
    _validate_training(record, rules, collector, example_id)
    _validate_publication(record, rules, collector, example_id)

    refs = record.get("source_refs")
    if isinstance(refs, list):
        ref_ids = {
            ref.get("id")
            for ref in refs
            if isinstance(ref, dict) and isinstance(ref.get("id"), str)
        }
        if isinstance(source_ids, list) and set(source_ids) != ref_ids:
            collector.warning(
                "source_ids_refs_mismatch",
                "source_ids e source_refs[].id não coincidem: "
                f"source_ids={sorted(set(source_ids))!r}, refs={sorted(ref_ids)!r}.",
                example_id=example_id,
            )


def _duplicates(records: list[dict[str, Any]], field: str) -> list[str]:
    counter = Counter(
        record.get(field)
        for record in records
        if isinstance(record.get(field), str) and record.get(field)
    )
    return sorted(key for key, count in counter.items() if count > 1)


def _load_prompts(
    root: Path,
    audits: dict[str, dict[str, Any]],
    collector: IssueCollector,
) -> tuple[dict[str, str], dict[str, Path]]:
    versions = sorted(
        {
            audit.get("system_prompt_version")
            for audit in audits.values()
            if isinstance(audit.get("system_prompt_version"), str)
        }
    )
    hashes: dict[str, str] = {}
    paths: dict[str, Path] = {}
    for version in versions:
        path = root / PROMPTS_DIR_REL / f"{version}.md"
        if not path.is_file():
            collector.warning(
                "prompt_missing",
                f"Prompt canônico ausente: {relative_label(path, root)}; "
                "elegibilidade não será recalculada para esta versão.",
                path=relative_label(path, root),
            )
            continue
        actual = sha256_file(path)
        hashes[version] = actual
        paths[version] = path
        for example_id, audit in audits.items():
            if audit.get("system_prompt_version") == version and audit.get("system_prompt_sha256") != actual:
                collector.warning(
                    "prompt_hash_mismatch",
                    "Hash do system prompt divergente do registrado no exemplo "
                    f"(registrado={str(audit.get('system_prompt_sha256'))[:12]}…, "
                    f"arquivo={actual[:12]}…).",
                    example_id=example_id,
                )
    return hashes, paths


def _load_provenance(
    root: Path,
    audits: dict[str, dict[str, Any]],
    collector: IssueCollector,
) -> dict[str, dict[str, Any]]:
    path = root / PROVENANCE_REL
    rows = read_jsonl(path, root=root, required=False, collector=collector)
    provided: dict[str, dict[str, Any]] = {}
    for row in rows:
        example_id = row.get("example_id")
        if not isinstance(example_id, str) or not example_id:
            collector.warning(
                "provenance_invalid",
                "Proveniência com example_id inválido.",
                path=relative_label(path, root),
            )
            continue
        if example_id in provided:
            collector.warning(
                "provenance_duplicate",
                "Proveniência duplicada; a primeira ocorrência foi preservada.",
                example_id=example_id,
            )
            continue
        missing = _missing_fields(row, REQUIRED_PROVENANCE_FIELDS)
        if missing:
            collector.warning(
                "provenance_invalid",
                f"Proveniência com campos ausentes: {', '.join(missing)}.",
                example_id=example_id,
            )
            continue
        if not isinstance(row.get("pass2_applied"), bool):
            collector.warning(
                "provenance_invalid",
                "Proveniência com pass2_applied inválido.",
                example_id=example_id,
            )
        provided[example_id] = row
        audit = audits.get(example_id)
        if audit is None:
            collector.warning(
                "provenance_orphan",
                "Proveniência para exemplo ausente da auditoria.",
                example_id=example_id,
            )
        elif row.get("content_sha256") != audit.get("content_sha256"):
            collector.warning(
                "provenance_hash_mismatch",
                "content_sha256 da proveniência divergente do canônico.",
                example_id=example_id,
            )
    missing_ids = sorted(set(audits) - set(provided))
    if missing_ids:
        collector.warning(
            "provenance_incomplete",
            f"Proveniência ausente para {len(missing_ids)} exemplo(s): "
            + ", ".join(missing_ids[:20])
            + ("…" if len(missing_ids) > 20 else ""),
            path=relative_label(path, root),
        )
    return provided


def _load_catalog(
    root: Path,
    audits: dict[str, dict[str, Any]],
    rules: RulesModule,
    collector: IssueCollector,
) -> dict[str, dict[str, Any]]:
    path = root / CATALOG_REL
    rows = read_jsonl(path, root=root, required=False, collector=collector)
    catalog: dict[str, dict[str, Any]] = {}
    for row in rows:
        source_id = row.get("source_id")
        if not isinstance(source_id, str) or not source_id:
            collector.warning(
                "catalog_invalid",
                "Fonte com source_id inválido.",
                path=relative_label(path, root),
            )
            continue
        if source_id in catalog:
            collector.warning(
                "catalog_duplicate",
                "Fonte duplicada no catálogo; a primeira ocorrência foi preservada.",
                path=source_id,
            )
            continue
        missing = _missing_fields(row, REQUIRED_CATALOG_FIELDS)
        if missing:
            collector.warning(
                "catalog_invalid",
                f"Fonte com campos ausentes: {', '.join(missing)}.",
                path=source_id,
            )
            continue
        if row.get("rights_status") not in rules.module.RIGHTS_STATUS:
            collector.warning(
                "catalog_invalid",
                f"rights_status fora do vocabulário: {row.get('rights_status')!r}.",
                path=source_id,
            )
        if not isinstance(row.get("eligible_for_1a"), bool):
            collector.warning(
                "catalog_invalid",
                "eligible_for_1a deve ser booleano.",
                path=source_id,
            )
        catalog[source_id] = row

    used = {
        source_id
        for audit in audits.values()
        for source_id in (audit.get("source_ids") or [])
        if isinstance(source_id, str)
    }
    missing_sources = sorted(used - set(catalog))
    if missing_sources and catalog:
        collector.warning(
            "catalog_sources_missing",
            f"{len(missing_sources)} fonte(s) usada(s) no piloto não estão no catálogo: "
            + ", ".join(missing_sources[:20])
            + ("…" if len(missing_sources) > 20 else ""),
            path=relative_label(path, root),
        )
    return catalog


def _build_summary(
    audits: dict[str, dict[str, Any]],
    catalog: dict[str, dict[str, Any]],
    rules: RulesModule,
) -> SnapshotSummary:
    summary = SnapshotSummary()
    used: set[str] = set()
    for audit in audits.values():
        summary.editorial[str(audit.get("human_review"))] += 1
        summary.example_status[str(audit.get("example_status"))] += 1
        summary.split[str(audit.get("split"))] += 1
        summary.publication_decision[str(audit.get("publication_decision"))] += 1
        used.update(
            source_id
            for source_id in (audit.get("source_ids") or [])
            if isinstance(source_id, str)
        )
        review = audit.get("review") or {}
        for dimension in rules.dimensions:
            block = review.get(dimension) or {}
            summary.automated[str((block.get("automated") or {}).get("status"))] += 1
            summary.human[str((block.get("human") or {}).get("status"))] += 1
            summary.effective[str(block.get("effective"))] += 1

    summary.eligibility = {
        "experimental_1a": Counter(),
        "validated": Counter(),
        "publication": Counter(),
    }
    summary.eligibility_reasons = {
        "experimental_1a": Counter(),
        "validated": Counter(),
        "publication": Counter(),
    }
    for audit in audits.values():
        training = audit.get("training_eligibility") or {}
        publication = audit.get("publication_eligibility") or {}
        for profile in ("experimental_1a", "validated"):
            item = training.get(profile) or {}
            status = str(item.get("status"))
            summary.eligibility[profile][status] += 1
            for reason in item.get("reasons") or []:
                summary.eligibility_reasons[profile][str(reason)] += 1
        status = str(publication.get("status"))
        summary.eligibility["publication"][status] += 1
        for reason in publication.get("reasons") or []:
            summary.eligibility_reasons["publication"][str(reason)] += 1

    summary.catalog_total = len(catalog)
    summary.catalog_eligible = sum(
        1 for row in catalog.values() if row.get("eligible_for_1a") is True
    )
    summary.catalog_ineligible = sum(
        1 for row in catalog.values() if row.get("eligible_for_1a") is False
    )
    summary.used_sources = len(used)
    summary.unused_sources = len(set(catalog) - used)
    return summary


def load_snapshot(config: Config) -> Snapshot:
    root = config.dataset_root
    collector = IssueCollector()

    try:
        rules = load_rules(root)
    except RulesError as exc:
        collector.error("rules_import_failed", str(exc))
        raise SnapshotBuildError(root, collector.issues) from exc

    examples_path = root / EXAMPLES_REL
    audit_path = root / AUDIT_REL
    provenance_path = root / PROVENANCE_REL
    manifest_path = root / MANIFEST_REL
    catalog_path = root / CATALOG_REL

    examples_raw = read_jsonl(
        examples_path, root=root, required=True, collector=collector, label=EXAMPLES_REL
    )
    audits_raw = read_jsonl(
        audit_path, root=root, required=True, collector=collector, label=AUDIT_REL
    )

    for record in examples_raw:
        _validate_example(record, collector)
    for record in audits_raw:
        _validate_audit(record, rules, collector)

    for example_id in _duplicates(examples_raw, "example_id"):
        collector.error(
            "duplicate_example_id",
            f"example_id duplicado em examples_draft.jsonl: {example_id}",
            example_id=example_id,
        )
    for example_id in _duplicates(audits_raw, "example_id"):
        collector.error(
            "duplicate_audit_id",
            f"example_id duplicado em audit_reviewed.jsonl: {example_id}",
            example_id=example_id,
        )

    example_ids = {
        record["example_id"]
        for record in examples_raw
        if isinstance(record.get("example_id"), str) and record.get("example_id")
    }
    audit_ids = {
        record["example_id"]
        for record in audits_raw
        if isinstance(record.get("example_id"), str) and record.get("example_id")
    }
    missing_in_examples = sorted(audit_ids - example_ids)
    missing_in_audits = sorted(example_ids - audit_ids)
    if missing_in_examples:
        collector.error(
            "ids_missing_in_examples",
            "IDs presentes na auditoria e ausentes em examples_draft: "
            + ", ".join(missing_in_examples),
        )
    if missing_in_audits:
        collector.error(
            "ids_missing_in_audits",
            "IDs presentes em examples_draft e ausentes na auditoria: "
            + ", ".join(missing_in_audits),
        )

    if collector.has_errors:
        raise SnapshotBuildError(root, collector.issues, rules_version=rules.version)

    examples = {
        record["example_id"]: record
        for record in examples_raw
        if isinstance(record.get("example_id"), str)
    }
    audits = {
        record["example_id"]: record
        for record in audits_raw
        if isinstance(record.get("example_id"), str)
    }

    prompt_hashes, prompt_paths = _load_prompts(root, audits, collector)
    provenance = _load_provenance(root, audits, collector)
    catalog = _load_catalog(root, audits, rules, collector)
    manifest = read_json_object(
        manifest_path, root=root, required=False, collector=collector, label=MANIFEST_REL
    )
    if manifest is not None:
        missing = _missing_fields(manifest, REQUIRED_MANIFEST_FIELDS)
        if missing:
            collector.warning(
                "manifest_invalid",
                f"Manifesto com campos ausentes: {', '.join(missing)}; integridade parcial.",
                path=MANIFEST_REL,
            )

    content_check, quarantined = check_content_hashes(examples, audits, rules, collector)
    block_check, divergent_dimensions = check_block_hashes(audits, rules, collector)
    effective_check, divergent_effective = check_effective(audits, rules, collector)
    eligibility_check, divergent_eligibility = check_eligibility(
        examples, audits, prompt_hashes, rules, collector
    )
    rights_check, divergent_rights = check_rights(audits, catalog, rules, collector)
    catalog_check, divergent_catalog = check_catalog_eligibility(catalog, rules, collector)

    loaded_files: dict[str, Path] = {
        EXAMPLES_REL: examples_path,
        AUDIT_REL: audit_path,
    }
    if provenance_path.is_file():
        loaded_files[PROVENANCE_REL] = provenance_path
    for version, path in prompt_paths.items():
        loaded_files[f"{PROMPTS_DIR_REL}/{version}.md"] = path
    if catalog_path.is_file():
        loaded_files[CATALOG_REL] = catalog_path

    manifest_check, manifest_unverified = check_manifest(
        manifest, loaded_files, rules, examples, audits, collector
    )

    if manifest is not None:
        declared_paths = set()
        for section in ("inputs", "outputs"):
            mapping = manifest.get(section)
            if isinstance(mapping, dict):
                declared_paths.update(mapping)
        if CATALOG_REL not in declared_paths:
            collector.info(
                "catalog_not_in_manifest",
                "O catálogo de fontes não está coberto por hashes do manifesto; "
                "sua integridade é verificada apenas estruturalmente e por recálculo.",
                path=CATALOG_REL,
            )

    git = git_info(root)
    if git.available:
        if git.dirty:
            collector.warning(
                "git_dirty",
                "A árvore de trabalho da Base de Datasets está alterada.",
            )
    else:
        collector.info(
            "git_unavailable",
            f"Metadados Git indisponíveis: {git.error or 'repositório não detectado'}.",
        )

    summary = _build_summary(audits, catalog, rules)

    return Snapshot(
        dataset_root=root,
        loaded_at=datetime.now().astimezone(),
        rules_version=rules.version,
        rules_path=rules.path,
        prompt_hashes=prompt_hashes,
        prompt_paths=prompt_paths,
        git=git,
        examples=examples,
        audits=audits,
        provenance=provenance,
        catalog=catalog,
        manifest=manifest,
        checks={
            "content": content_check,
            "blocks": block_check,
            "effective": effective_check,
            "eligibility": eligibility_check,
            "rights": rights_check,
            "catalog": catalog_check,
            "manifest": manifest_check,
        },
        quarantined=quarantined,
        divergent_dimensions=divergent_dimensions,
        summary=summary,
        issues=collector.issues,
        manifest_unverified=manifest_unverified,
        loaded_files=loaded_files,
        divergent_effective=divergent_effective,
        divergent_eligibility=divergent_eligibility,
        divergent_rights=divergent_rights,
        divergent_catalog=divergent_catalog,
    )
