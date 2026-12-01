"""Serializadores com allowlists explícitas para a API.

Nenhuma função aqui recalcula regras de negócio. Elas apenas apresentam o que
já está no snapshot, incluindo os resultados de integridade calculados pelo
carregador.
"""

from __future__ import annotations

import unicodedata
from collections import Counter
from datetime import datetime
from typing import Any

from curator.contract import API_VERSION, DIMENSION_LABELS, EXPECTED_DIMENSIONS
from curator.issues import Issue, sanitize_text
from curator.models import Check, GitInfo, Snapshot

SOURCE_LIST_FIELDS = (
    "source_id",
    "title",
    "authors",
    "institution",
    "year",
    "source_type",
    "pages",
    "language",
    "topics",
    "license_declared",
    "rights_basis",
    "rights_status",
    "restrictions",
    "eligible_for_1a",
)

SOURCE_REF_FIELDS = (
    "id",
    "type",
    "source_authority",
    "title",
    "url",
    "license_status",
    "attribution",
    "pages",
    "rights_basis",
    "rights_pending",
    "usage_form",
)

REVIEW_AUTOMATED_FIELDS = (
    "status",
    "tool",
    "model",
    "provider",
    "prompt_version",
    "prompt_sha256",
    "evidence",
)

REVIEW_HUMAN_FIELDS = ("status", "reviewer_role", "date", "note")


def isoformat(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat(timespec="seconds")


def counter_dict(counter: Counter[str] | dict[str, int]) -> dict[str, int]:
    return {str(key): int(value) for key, value in sorted(counter.items(), key=lambda item: str(item[0]))}


def normalize(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()


def issue_dict(issue: Issue, root) -> dict[str, Any]:
    return {
        "severity": issue.severity,
        "code": issue.code,
        "message": sanitize_text(issue.message, root),
        "example_id": issue.example_id,
        "dimension": issue.dimension,
        "path": sanitize_text(issue.path, root) if issue.path else None,
    }


def git_dict(git: GitInfo, root) -> dict[str, Any]:
    return {
        "available": git.available,
        "commit": git.commit,
        "short_commit": git.short_commit,
        "branch": git.branch,
        "dirty": git.dirty,
        "commit_date": git.commit_date,
        "subject": git.subject,
        "error": sanitize_text(git.error, root) if git.error else None,
    }


def check_dict(check: Check) -> dict[str, Any]:
    return {
        "total": check.total,
        "ok": check.ok,
        "divergent": check.divergent,
        "skipped": check.skipped,
        "status": check.status,
    }


def _messages(messages: Any) -> list[dict[str, Any]]:
    if not isinstance(messages, list):
        return []
    result: list[dict[str, Any]] = []
    for message in messages:
        if not isinstance(message, dict):
            continue
        result.append(
            {
                "role": message.get("role"),
                "content": message.get("content"),
            }
        )
    return result


def _preview_text(messages: Any, limit: int = 160) -> str | None:
    if not isinstance(messages, list):
        return None
    chosen: str | None = None
    for message in messages:
        if not isinstance(message, dict):
            continue
        if message.get("role") != "user":
            continue
        content = message.get("content")
        if isinstance(content, str) and content.strip():
            chosen = content
            break
    if chosen is None:
        for message in messages:
            if not isinstance(message, dict):
                continue
            content = message.get("content")
            if isinstance(content, str) and content.strip():
                chosen = content
                break
    if chosen is None:
        return None
    collapsed = " ".join(chosen.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 1].rstrip() + "…"


def content_info(snapshot: Snapshot, example_id: str) -> dict[str, Any]:
    audit = snapshot.audits.get(example_id) or {}
    reasons = list(snapshot.quarantined.get(example_id, []))
    if not reasons and example_id not in snapshot.examples:
        reasons = ["texto ausente"]
    if not reasons:
        status = "validated"
    elif any("hash de conteúdo divergente" in reason for reason in reasons):
        status = "divergent"
    else:
        status = "unavailable"
    return {
        "status": status,
        "confirmed": status == "validated",
        "reasons": reasons,
        "content_sha256": audit.get("content_sha256"),
    }


def dimension_states(audit: dict[str, Any]) -> dict[str, Any]:
    review = audit.get("review") or {}
    result: dict[str, Any] = {}
    for dimension in EXPECTED_DIMENSIONS:
        block = review.get(dimension) or {}
        if not isinstance(block, dict) or not block:
            continue
        result[dimension] = {
            "label": DIMENSION_LABELS.get(dimension, dimension),
            "automated": (block.get("automated") or {}).get("status"),
            "human": (block.get("human") or {}).get("status"),
            "effective": block.get("effective"),
        }
    return result


def _dimension_counts(review: dict[str, Any]) -> dict[str, dict[str, int]]:
    automated: Counter[str] = Counter()
    human: Counter[str] = Counter()
    effective: Counter[str] = Counter()
    for dimension in EXPECTED_DIMENSIONS:
        block = review.get(dimension) or {}
        automated[str((block.get("automated") or {}).get("status"))] += 1
        human[str((block.get("human") or {}).get("status"))] += 1
        effective[str(block.get("effective"))] += 1
    return {
        "automated": counter_dict(automated),
        "human": counter_dict(human),
        "effective": counter_dict(effective),
    }


def _eligibility(audit: dict[str, Any]) -> dict[str, Any]:
    training = audit.get("training_eligibility") or {}
    publication = audit.get("publication_eligibility") or {}

    def block(value: Any) -> dict[str, Any]:
        if not isinstance(value, dict):
            return {"status": None, "reasons": []}
        return {
            "status": value.get("status"),
            "reasons": list(value.get("reasons") or []),
        }

    return {
        "training": {
            "experimental_1a": block(training.get("experimental_1a")),
            "validated": block(training.get("validated")),
        },
        "publication": block(publication),
    }


def _prompt_integrity(snapshot: Snapshot, audit: dict[str, Any]) -> dict[str, Any]:
    version = audit.get("system_prompt_version")
    registered = audit.get("system_prompt_sha256")
    file_hash = snapshot.prompt_hashes.get(version) if isinstance(version, str) else None
    if file_hash is None:
        status = "not_checked"
    elif registered == file_hash:
        status = "ok"
    else:
        status = "divergent"
    return {
        "status": status,
        "version": version,
        "registered_sha256": registered,
        "file_sha256": file_hash,
    }


def _record_integrity(snapshot: Snapshot, example_id: str, audit: dict[str, Any]) -> dict[str, Any]:
    block_divergent = sorted(
        dimension
        for item_id, dimension in snapshot.divergent_dimensions
        if item_id == example_id
    )
    effective_divergent = sorted(
        dimension
        for item_id, dimension in snapshot.divergent_effective
        if item_id == example_id
    )
    if not snapshot.catalog:
        rights_status = "not_checked"
    elif example_id in snapshot.divergent_rights:
        rights_status = "divergent"
    else:
        rights_status = "ok"
    return {
        "content": content_info(snapshot, example_id),
        "block_hashes": {
            "status": "divergent" if block_divergent else "ok",
            "divergent_dimensions": block_divergent,
        },
        "effective": {
            "status": "divergent" if effective_divergent else "ok",
            "divergent_dimensions": effective_divergent,
        },
        "eligibility": {
            "status": "divergent" if example_id in snapshot.divergent_eligibility else "ok",
        },
        "rights": {"status": rights_status},
        "prompt": _prompt_integrity(snapshot, audit),
    }


def example_list_item(snapshot: Snapshot, example_id: str) -> dict[str, Any]:
    example = snapshot.examples.get(example_id) or {}
    audit = snapshot.audits.get(example_id) or {}
    content = content_info(snapshot, example_id)
    return {
        "example_id": example_id,
        "category": audit.get("category"),
        "competency_area": audit.get("competency_area"),
        "competency": audit.get("competency"),
        "question_preview": _preview_text(example.get("prompt")),
        "content": content,
        "dimensions": dimension_states(audit),
        "editorial_review": {"human_review": audit.get("human_review")},
        "rights": {
            "status": audit.get("rights_status"),
            "license_status": audit.get("license_status"),
        },
        "classification": {
            "split": audit.get("split"),
            "example_status": audit.get("example_status"),
            "publication_decision": audit.get("publication_decision"),
        },
        "eligibility": _eligibility(audit),
        "risk_tags": list(audit.get("risk_tags") or []),
        "source_ids": list(audit.get("source_ids") or []),
        "production_method": audit.get("production_method"),
        "system_prompt_version": audit.get("system_prompt_version"),
        "integrity": _record_integrity(snapshot, example_id, audit),
    }


def _source_ref_dict(ref: Any) -> dict[str, Any] | None:
    if not isinstance(ref, dict):
        return None
    result = {field: ref.get(field) for field in SOURCE_REF_FIELDS if field in ref}
    url = result.get("url")
    if isinstance(url, str) and not url.lower().startswith(("http://", "https://")):
        result["url"] = None
    return result


def _source_catalog_dict(row: dict[str, Any]) -> dict[str, Any]:
    return {field: row.get(field) for field in SOURCE_LIST_FIELDS}


def _related_examples(
    snapshot: Snapshot,
    source_id: str,
    usage: dict[str, list[str]],
) -> list[dict[str, Any]]:
    related: list[dict[str, Any]] = []
    for example_id in usage.get(source_id, []):
        example = snapshot.examples.get(example_id) or {}
        audit = snapshot.audits.get(example_id) or {}
        ref = next(
            (
                item
                for item in (audit.get("source_refs") or [])
                if isinstance(item, dict) and item.get("id") == source_id
            ),
            None,
        )
        related.append(
            {
                "example_id": example_id,
                "question_preview": _preview_text(example.get("prompt")),
                "content_status": content_info(snapshot, example_id)["status"],
                "source_pages": list((ref or {}).get("pages") or []),
                "reference": _source_ref_dict(ref),
            }
        )
    return related


def build_source_usage(snapshot: Snapshot) -> dict[str, list[str]]:
    usage: dict[str, list[str]] = {}
    for example_id in sorted(snapshot.audits):
        audit = snapshot.audits[example_id]
        for source_id in audit.get("source_ids") or []:
            if isinstance(source_id, str):
                usage.setdefault(source_id, []).append(example_id)
    return usage


def source_list_item(
    snapshot: Snapshot,
    source_id: str,
    usage: dict[str, list[str]],
) -> dict[str, Any]:
    row = snapshot.catalog.get(source_id) or {}
    item = _source_catalog_dict(row)
    item["used_by_pilot"] = source_id in usage
    item["related_examples_count"] = len(usage.get(source_id, []))
    return item


def source_detail(
    snapshot: Snapshot,
    source_id: str,
    usage: dict[str, list[str]],
) -> dict[str, Any]:
    row = snapshot.catalog.get(source_id) or {}
    item = source_list_item(snapshot, source_id, usage)
    item["notes"] = sanitize_text(row.get("notes"), snapshot.dataset_root)
    item["related_examples"] = _related_examples(snapshot, source_id, usage)

    if not isinstance(row.get("rights_status"), str) or not isinstance(
        row.get("eligible_for_1a"), bool
    ):
        eligible_status = "not_checked"
    elif source_id in snapshot.divergent_catalog:
        eligible_status = "divergent"
    else:
        eligible_status = "ok"
    item["integrity"] = {"eligible_for_1a_recalculated": eligible_status}
    return item


def _review_detail(audit: dict[str, Any]) -> dict[str, Any]:
    review = audit.get("review") or {}
    dimensions: dict[str, Any] = {}
    for dimension in EXPECTED_DIMENSIONS:
        block = review.get(dimension)
        if not isinstance(block, dict) or not block:
            continue
        automated = block.get("automated") or {}
        human = block.get("human") or {}
        dimensions[dimension] = {
            "label": DIMENSION_LABELS.get(dimension, dimension),
            "automated": {
                field: automated.get(field) for field in REVIEW_AUTOMATED_FIELDS
            },
            "human": {field: human.get(field) for field in REVIEW_HUMAN_FIELDS},
            "effective": block.get("effective"),
            "review_version": block.get("review_version"),
            "content_sha256": block.get("content_sha256"),
        }
    return {
        "dimensions": dimensions,
        "counts": _dimension_counts(review),
    }


def example_detail(snapshot: Snapshot, example_id: str) -> dict[str, Any]:
    example = snapshot.examples.get(example_id) or {}
    audit = snapshot.audits.get(example_id) or {}
    provenance = snapshot.provenance.get(example_id)
    usage = build_source_usage(snapshot)

    sources: list[dict[str, Any]] = []
    source_refs = {
        item.get("id"): item
        for item in (audit.get("source_refs") or [])
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    for source_id in audit.get("source_ids") or []:
        if not isinstance(source_id, str):
            continue
        row = snapshot.catalog.get(source_id)
        if row is not None:
            source = _source_catalog_dict(row)
        else:
            source = {"source_id": source_id, "catalog_present": False}
        source["used_by_pilot"] = source_id in usage
        source["reference"] = _source_ref_dict(source_refs.get(source_id))
        sources.append(source)

    return {
        "example_id": example_id,
        "prompt": _messages(example.get("prompt")),
        "completion": _messages(example.get("completion")),
        "chat_template_kwargs": example.get("chat_template_kwargs"),
        "content": content_info(snapshot, example_id),
        "metadata": {
            "category": audit.get("category"),
            "competency_area": audit.get("competency_area"),
            "competency": audit.get("competency"),
            "source_ids": list(audit.get("source_ids") or []),
            "source_pages": list(audit.get("source_pages") or []),
            "source_authority": audit.get("source_authority"),
            "production_method": audit.get("production_method"),
            "teacher_model": audit.get("teacher_model"),
            "teacher_provider": audit.get("teacher_provider"),
            "teacher_prompt_version": audit.get("teacher_prompt_version"),
            "system_prompt_version": audit.get("system_prompt_version"),
            "system_prompt_sha256": audit.get("system_prompt_sha256"),
            "creation_date": audit.get("creation_date"),
        },
        "review": _review_detail(audit),
        "editorial_review": {
            "human_review": audit.get("human_review"),
            "quality_notes": sanitize_text(
                audit.get("quality_notes"), snapshot.dataset_root
            ),
        },
        "rights": {
            "status": audit.get("rights_status"),
            "license_status": audit.get("license_status"),
            "risk_tags": list(audit.get("risk_tags") or []),
            "risk_resolution": audit.get("risk_resolution"),
        },
        "classification": {
            "split": audit.get("split"),
            "example_status": audit.get("example_status"),
            "publication_decision": audit.get("publication_decision"),
        },
        "eligibility": _eligibility(audit),
        "provenance": provenance,
        "sources": sources,
        "integrity": _record_integrity(snapshot, example_id, audit),
    }


def _dimension_totals(snapshot: Snapshot) -> dict[str, Any]:
    automated: dict[str, Counter[str]] = {d: Counter() for d in EXPECTED_DIMENSIONS}
    human: dict[str, Counter[str]] = {d: Counter() for d in EXPECTED_DIMENSIONS}
    effective: dict[str, Counter[str]] = {d: Counter() for d in EXPECTED_DIMENSIONS}
    for audit in snapshot.audits.values():
        review = audit.get("review") or {}
        for dimension in EXPECTED_DIMENSIONS:
            block = review.get(dimension) or {}
            automated[dimension][str((block.get("automated") or {}).get("status"))] += 1
            human[dimension][str((block.get("human") or {}).get("status"))] += 1
            effective[dimension][str(block.get("effective"))] += 1
    return {
        dimension: {
            "label": DIMENSION_LABELS.get(dimension, dimension),
            "automated": counter_dict(automated[dimension]),
            "human": counter_dict(human[dimension]),
            "effective": counter_dict(effective[dimension]),
        }
        for dimension in EXPECTED_DIMENSIONS
    }


def summary_payload(snapshot: Snapshot) -> dict[str, Any]:
    summary = snapshot.summary
    quarantine_reasons: Counter[str] = Counter()
    for reasons in snapshot.quarantined.values():
        for reason in reasons:
            quarantine_reasons[reason] += 1
    used_sources = {
        source_id
        for audit in snapshot.audits.values()
        for source_id in (audit.get("source_ids") or [])
        if isinstance(source_id, str)
    }

    return {
        "counts": {
            "examples": len(snapshot.examples),
            "audits": len(snapshot.audits),
            "dimensions_per_example": len(EXPECTED_DIMENSIONS),
            "dimension_blocks": len(snapshot.audits) * len(EXPECTED_DIMENSIONS),
            "quarantined": len(snapshot.quarantined),
            "catalog_sources": summary.catalog_total,
        },
        "reviews": {
            "automated": counter_dict(summary.automated),
            "human": counter_dict(summary.human),
            "effective": counter_dict(summary.effective),
            "by_dimension": _dimension_totals(snapshot),
        },
        "editorial": counter_dict(summary.editorial),
        "example_status": counter_dict(summary.example_status),
        "split": counter_dict(summary.split),
        "publication_decision": counter_dict(summary.publication_decision),
        "eligibility": {
            "training": {
                "experimental_1a": {
                    "counts": counter_dict(
                        summary.eligibility.get("experimental_1a", Counter())
                    ),
                    "reasons": counter_dict(
                        summary.eligibility_reasons.get("experimental_1a", Counter())
                    ),
                },
                "validated": {
                    "counts": counter_dict(summary.eligibility.get("validated", Counter())),
                    "reasons": counter_dict(
                        summary.eligibility_reasons.get("validated", Counter())
                    ),
                },
            },
            "publication": {
                "counts": counter_dict(summary.eligibility.get("publication", Counter())),
                "reasons": counter_dict(
                    summary.eligibility_reasons.get("publication", Counter())
                ),
            },
        },
        "quarantine": {
            "count": len(snapshot.quarantined),
            "by_reason": counter_dict(quarantine_reasons),
        },
        "sources": {
            "catalog_total": summary.catalog_total,
            "used_by_pilot": summary.used_sources,
            "used_missing_from_catalog": len(used_sources - set(snapshot.catalog)),
            "unused": summary.unused_sources,
            "eligible_for_1a": summary.catalog_eligible,
            "ineligible_for_1a": summary.catalog_ineligible,
        },
    }


def integrity_payload(snapshot: Snapshot) -> dict[str, Any]:
    root = snapshot.dataset_root
    return {
        "checks": {
            name: check_dict(check) for name, check in sorted(snapshot.checks.items())
        },
        "quarantine": [
            {"example_id": example_id, "reasons": reasons}
            for example_id, reasons in sorted(snapshot.quarantined.items())
        ],
        "divergent_dimensions": [
            {"example_id": example_id, "dimension": dimension}
            for example_id, dimension in sorted(snapshot.divergent_dimensions)
        ],
        "divergent_effective": [
            {"example_id": example_id, "dimension": dimension}
            for example_id, dimension in sorted(snapshot.divergent_effective)
        ],
        "divergent_eligibility": sorted(snapshot.divergent_eligibility),
        "divergent_rights": sorted(snapshot.divergent_rights),
        "divergent_catalog": sorted(snapshot.divergent_catalog),
        "manifest_unverified": [
            sanitize_text(path, root) for path in snapshot.manifest_unverified
        ],
        "prompts": {
            version: {"loaded": True, "sha256": value}
            for version, value in sorted(snapshot.prompt_hashes.items())
        },
        "git": git_dict(snapshot.git, root),
        "warnings": [issue_dict(issue, root) for issue in snapshot.warnings],
        "infos": [issue_dict(issue, root) for issue in snapshot.infos],
        "degraded": snapshot.degraded,
    }


def health_payload(snapshot: Snapshot, reload: Any) -> dict[str, Any]:
    return {
        "status": "degraded" if snapshot.degraded else "ok",
        "snapshot_id": reload.snapshot_id,
        "loaded_at": isoformat(reload.loaded_at),
        "reload_status": reload.status,
        "last_error": reload.last_error,
        "cooldown_remaining_seconds": round(reload.cooldown_remaining, 3),
        "rules_version": snapshot.rules_version,
        "dataset": {
            "available": snapshot.git.available,
            "commit": snapshot.git.commit,
            "short_commit": snapshot.git.short_commit,
            "branch": snapshot.git.branch,
            "dirty": snapshot.git.dirty,
        },
        "counts": {
            "examples": len(snapshot.examples),
            "sources": len(snapshot.catalog),
            "quarantined": len(snapshot.quarantined),
            "warnings": len(snapshot.warnings),
        },
        "degraded": snapshot.degraded,
    }


def meta_payload(snapshot: Snapshot, reload: Any) -> dict[str, Any]:
    root = snapshot.dataset_root
    return {
        "api_version": API_VERSION,
        "snapshot_id": reload.snapshot_id,
        "loaded_at": isoformat(reload.loaded_at),
        "rules_version": snapshot.rules_version,
        "dataset": git_dict(snapshot.git, root),
        "prompts": {
            version: value for version, value in sorted(snapshot.prompt_hashes.items())
        },
        "reload": {
            "status": reload.status,
            "last_reload_at": isoformat(reload.last_reload_at),
            "last_error": reload.last_error,
            "cooldown_remaining_seconds": round(reload.cooldown_remaining, 3),
        },
        "counts": {
            "examples": len(snapshot.examples),
            "sources": len(snapshot.catalog),
        },
        "security": {
            "reload_header": "X-AgroEco-Reload",
            "token_endpoint": "/api/reload-token",
        },
    }


def envelope(
    data: Any,
    snapshot: Snapshot,
    reload: Any,
    *,
    extra_meta: dict[str, Any] | None = None,
    error: dict[str, Any] | None = None,
) -> dict[str, Any]:
    meta = {
        "api_version": API_VERSION,
        "snapshot_id": reload.snapshot_id,
        "loaded_at": isoformat(reload.loaded_at),
        "generated_at": isoformat(datetime.now().astimezone()),
        "dataset": {
            "commit": snapshot.git.commit,
            "short_commit": snapshot.git.short_commit,
            "branch": snapshot.git.branch,
            "dirty": snapshot.git.dirty,
        },
        "rules_version": snapshot.rules_version,
    }
    if extra_meta:
        meta.update(extra_meta)
    return {"data": data, "error": error, "meta": meta}
