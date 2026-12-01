"""Parsing de parâmetros e filtros da API.

Mantém a API previsível: parâmetros desconhecidos, duplicados ou fora dos
limites geram erro 400 em vez de serem ignorados silenciosamente.
"""

from __future__ import annotations

from typing import Any, Iterable
from urllib.parse import parse_qs

from curator.contract import (
    ALLOWED_EDITORIAL_STATUS,
    ALLOWED_LICENSE_STATUS,
    ALLOWED_SPLIT,
    EXPECTED_DIMENSIONS,
)
from curator.serializers import content_info, normalize
from curator.models import Snapshot

MAX_PAGE_SIZE = 200
DEFAULT_PAGE_SIZE = 50

EXAMPLE_PARAMS = {
    "q",
    "category",
    "competency_area",
    "dimension",
    "automated_status",
    "human_status",
    "effective_status",
    "editorial",
    "human_review",
    "rights_status",
    "license_status",
    "split",
    "example_status",
    "publication_decision",
    "eligibility_profile",
    "eligibility_status",
    "eligibility_reason",
    "source",
    "risk_tag",
    "content_status",
    "sort",
    "order",
    "limit",
    "offset",
}

SOURCE_PARAMS = {
    "q",
    "source_type",
    "language",
    "year",
    "institution",
    "rights_status",
    "eligible_for_1a",
    "used_by_pilot",
    "topic",
    "sort",
    "order",
    "limit",
    "offset",
}

EXAMPLE_SORT_FIELDS = {
    "example_id",
    "category",
    "competency_area",
    "competency",
    "split",
    "example_status",
    "publication_decision",
    "rights_status",
    "license_status",
    "editorial",
    "source_count",
    "risk_tag_count",
}

SOURCE_SORT_FIELDS = {
    "source_id",
    "title",
    "year",
    "rights_status",
    "eligible_for_1a",
    "used_by_pilot",
    "source_type",
    "language",
    "institution",
}

ELIGIBILITY_PROFILES = ("experimental_1a", "validated", "publication")
CONTENT_STATUSES = ("validated", "divergent", "unavailable")
ELIGIBILITY_STATUSES = ("eligible", "blocked")


class QueryError(Exception):
    def __init__(self, code: str, message: str, details: dict | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details


def parse_params(query: str, allowed: set[str]) -> dict[str, str]:
    raw = parse_qs(query, keep_blank_values=True)
    params: dict[str, str] = {}
    for key, values in raw.items():
        if key not in allowed:
            raise QueryError(
                "unknown_parameter",
                f"Parâmetro desconhecido: {key!r}.",
                {"parameter": key, "allowed": sorted(allowed)},
            )
        if len(values) != 1:
            raise QueryError(
                "duplicate_parameter",
                f"Parâmetro informado mais de uma vez: {key!r}.",
                {"parameter": key},
            )
        value = values[0].strip()
        if value == "" and key != "q":
            raise QueryError(
                "invalid_parameter",
                f"Parâmetro vazio: {key!r}.",
                {"parameter": key},
            )
        params[key] = value
    return params


def _parse_int(params: dict[str, str], key: str, default: int) -> int:
    value = params.get(key)
    if value is None:
        return default
    try:
        return int(value, 10)
    except ValueError as exc:
        raise QueryError(
            "invalid_parameter",
            f"Parâmetro {key!r} deve ser inteiro.",
            {"parameter": key, "value": value},
        ) from exc


def parse_pagination(params: dict[str, str]) -> tuple[int, int]:
    limit = _parse_int(params, "limit", DEFAULT_PAGE_SIZE)
    offset = _parse_int(params, "offset", 0)
    if limit < 1 or limit > MAX_PAGE_SIZE:
        raise QueryError(
            "invalid_parameter",
            f"Parâmetro 'limit' deve estar entre 1 e {MAX_PAGE_SIZE}.",
            {"parameter": "limit", "value": limit},
        )
    if offset < 0:
        raise QueryError(
            "invalid_parameter",
            "Parâmetro 'offset' deve ser maior ou igual a zero.",
            {"parameter": "offset", "value": offset},
        )
    return limit, offset


def parse_bool(params: dict[str, str], key: str) -> bool | None:
    value = params.get(key)
    if value is None:
        return None
    lowered = value.casefold()
    if lowered in {"true", "1", "yes"}:
        return True
    if lowered in {"false", "0", "no"}:
        return False
    raise QueryError(
        "invalid_parameter",
        f"Parâmetro {key!r} deve ser booleano (true/false).",
        {"parameter": key, "value": value},
    )


def parse_sort(params: dict[str, str], allowed: set[str], default: str) -> tuple[str, bool]:
    sort = params.get("sort", default)
    if sort not in allowed:
        raise QueryError(
            "invalid_parameter",
            f"Campo de ordenação inválido: {sort!r}.",
            {"parameter": "sort", "allowed": sorted(allowed)},
        )
    order = params.get("order", "asc").casefold()
    if order not in {"asc", "desc"}:
        raise QueryError(
            "invalid_parameter",
            "Parâmetro 'order' deve ser 'asc' ou 'desc'.",
            {"parameter": "order", "value": params.get("order")},
        )
    return sort, order == "desc"


def _validate_choice(
    params: dict[str, str],
    key: str,
    allowed: Iterable[str],
) -> str | None:
    value = params.get(key)
    if value is not None and value not in set(allowed):
        raise QueryError(
            "invalid_parameter",
            f"Valor inválido para {key!r}: {value!r}.",
            {"parameter": key, "allowed": sorted(allowed)},
        )
    return value


def _example_haystack(snapshot: Snapshot, example_id: str) -> str:
    example = snapshot.examples.get(example_id) or {}
    audit = snapshot.audits.get(example_id) or {}
    parts: list[str] = [example_id]
    for field in (
        "category",
        "competency_area",
        "competency",
        "production_method",
        "human_review",
        "license_status",
        "split",
        "example_status",
        "rights_status",
        "publication_decision",
        "system_prompt_version",
    ):
        value = audit.get(field)
        if isinstance(value, str):
            parts.append(value)
    parts.extend(str(value) for value in (audit.get("risk_tags") or []))
    parts.extend(str(value) for value in (audit.get("source_ids") or []))
    for field in ("prompt", "completion"):
        for message in example.get(field) or []:
            if isinstance(message, dict) and isinstance(message.get("content"), str):
                parts.append(message["content"])
    for profile in ("training_eligibility", "publication_eligibility"):
        value = audit.get(profile) or {}
        blocks = [value]
        if profile == "training_eligibility":
            blocks = [value.get("experimental_1a"), value.get("validated")]
        for block in blocks:
            if isinstance(block, dict):
                parts.extend(str(reason) for reason in (block.get("reasons") or []))
    return normalize(" \n ".join(parts))


def _matches_query(haystack: str, query: str) -> bool:
    if not query:
        return True
    return all(token in haystack for token in normalize(query).split())


def _review_block(audit: dict[str, Any], dimension: str) -> dict[str, Any]:
    review = audit.get("review") or {}
    block = review.get(dimension) or {}
    return block if isinstance(block, dict) else {}


def _matches_status(
    audit: dict[str, Any],
    *,
    dimension: str | None,
    automated: str | None,
    human: str | None,
    effective: str | None,
) -> bool:
    dimensions = [dimension] if dimension else list(EXPECTED_DIMENSIONS)
    for current in dimensions:
        block = _review_block(audit, current)
        if automated is not None and (block.get("automated") or {}).get("status") != automated:
            continue
        if human is not None and (block.get("human") or {}).get("status") != human:
            continue
        if effective is not None and block.get("effective") != effective:
            continue
        return True
    return False


def _eligibility_blocks(audit: dict[str, Any], profile: str | None) -> list[dict[str, Any]]:
    training = audit.get("training_eligibility") or {}
    publication = audit.get("publication_eligibility") or {}
    blocks: list[dict[str, Any]] = []
    if profile in (None, "experimental_1a"):
        blocks.append(training.get("experimental_1a") or {})
    if profile in (None, "validated"):
        blocks.append(training.get("validated") or {})
    if profile in (None, "publication"):
        blocks.append(publication)
    return [block for block in blocks if isinstance(block, dict)]


def filter_examples(snapshot: Snapshot, params: dict[str, str]) -> list[str]:
    dimension = params.get("dimension")
    if dimension is not None and dimension not in EXPECTED_DIMENSIONS:
        raise QueryError(
            "invalid_parameter",
            f"Dimensão inválida: {dimension!r}.",
            {"parameter": "dimension", "allowed": list(EXPECTED_DIMENSIONS)},
        )

    editorial = _validate_choice(params, "editorial", ALLOWED_EDITORIAL_STATUS)
    human_review = _validate_choice(params, "human_review", ALLOWED_EDITORIAL_STATUS)
    if editorial and human_review and editorial != human_review:
        raise QueryError(
            "conflicting_parameters",
            "Os parâmetros 'editorial' e 'human_review' apontam para valores diferentes.",
        )
    editorial = editorial or human_review
    split = _validate_choice(params, "split", ALLOWED_SPLIT)
    license_status = _validate_choice(params, "license_status", ALLOWED_LICENSE_STATUS)
    content_status = _validate_choice(params, "content_status", CONTENT_STATUSES)
    profile = _validate_choice(params, "eligibility_profile", ELIGIBILITY_PROFILES)
    eligibility_status = _validate_choice(
        params, "eligibility_status", ELIGIBILITY_STATUSES
    )

    query = params.get("q", "")
    automated = params.get("automated_status")
    human = params.get("human_status")
    effective = params.get("effective_status")
    source = params.get("source")
    risk_tag = params.get("risk_tag")
    eligibility_reason = params.get("eligibility_reason")

    result: list[str] = []
    haystacks: dict[str, str] = {}
    for example_id in sorted(snapshot.audits):
        audit = snapshot.audits[example_id]
        if query and example_id not in haystacks:
            haystacks[example_id] = _example_haystack(snapshot, example_id)
        if query and not _matches_query(haystacks[example_id], query):
            continue
        if params.get("category") and audit.get("category") != params["category"]:
            continue
        if (
            params.get("competency_area")
            and audit.get("competency_area") != params["competency_area"]
        ):
            continue
        if not _matches_status(
            audit,
            dimension=dimension,
            automated=automated,
            human=human,
            effective=effective,
        ):
            continue
        if editorial and audit.get("human_review") != editorial:
            continue
        if params.get("rights_status") and audit.get("rights_status") != params["rights_status"]:
            continue
        if license_status and audit.get("license_status") != license_status:
            continue
        if split and audit.get("split") != split:
            continue
        if params.get("example_status") and audit.get("example_status") != params["example_status"]:
            continue
        if (
            params.get("publication_decision")
            and audit.get("publication_decision") != params["publication_decision"]
        ):
            continue
        if source and source not in (audit.get("source_ids") or []):
            continue
        if risk_tag and risk_tag not in (audit.get("risk_tags") or []):
            continue
        if content_status and content_info(snapshot, example_id)["status"] != content_status:
            continue
        if eligibility_reason:
            reasons = [
                str(reason)
                for block in _eligibility_blocks(audit, profile)
                for reason in (block.get("reasons") or [])
            ]
            if eligibility_reason not in reasons:
                continue
        if eligibility_status:
            statuses = [block.get("status") for block in _eligibility_blocks(audit, profile)]
            if eligibility_status not in statuses:
                continue
        result.append(example_id)
    return result


def _source_haystack(snapshot: Snapshot, source_id: str) -> str:
    row = snapshot.catalog.get(source_id) or {}
    parts: list[str] = [source_id]
    for field in (
        "title",
        "authors",
        "institution",
        "year",
        "source_type",
        "language",
        "license_declared",
        "rights_basis",
        "rights_status",
        "restrictions",
    ):
        value = row.get(field)
        if isinstance(value, str):
            parts.append(value)
    parts.extend(str(value) for value in (row.get("topics") or []))
    return normalize(" \n ".join(parts))


def filter_sources(
    snapshot: Snapshot,
    params: dict[str, str],
    usage: dict[str, list[str]],
) -> list[str]:
    eligible = parse_bool(params, "eligible_for_1a")
    used = parse_bool(params, "used_by_pilot")
    query = params.get("q", "")

    result: list[str] = []
    for source_id in sorted(snapshot.catalog):
        row = snapshot.catalog[source_id]
        if query and not _matches_query(_source_haystack(snapshot, source_id), query):
            continue
        if params.get("source_type") and row.get("source_type") != params["source_type"]:
            continue
        if params.get("language") and row.get("language") != params["language"]:
            continue
        if params.get("year") and str(row.get("year")) != params["year"]:
            continue
        if params.get("institution") and row.get("institution") != params["institution"]:
            continue
        if params.get("rights_status") and row.get("rights_status") != params["rights_status"]:
            continue
        if eligible is not None and row.get("eligible_for_1a") is not eligible:
            continue
        if used is not None and (source_id in usage) is not used:
            continue
        if params.get("topic") and params["topic"] not in (row.get("topics") or []):
            continue
        result.append(source_id)
    return result


def sort_examples(
    snapshot: Snapshot,
    ids: list[str],
    sort: str,
    reverse: bool,
) -> list[str]:
    def key(example_id: str) -> Any:
        audit = snapshot.audits.get(example_id) or {}
        if sort == "example_id":
            return example_id
        if sort == "editorial":
            return audit.get("human_review") or ""
        if sort == "source_count":
            return len(audit.get("source_ids") or [])
        if sort == "risk_tag_count":
            return len(audit.get("risk_tags") or [])
        return str(audit.get(sort) or "")

    return sorted(ids, key=key, reverse=reverse)


def sort_sources(
    snapshot: Snapshot,
    ids: list[str],
    sort: str,
    reverse: bool,
    usage: dict[str, list[str]],
) -> list[str]:
    def key(source_id: str) -> Any:
        row = snapshot.catalog.get(source_id) or {}
        if sort == "source_id":
            return source_id
        if sort == "used_by_pilot":
            return source_id in usage
        if sort == "eligible_for_1a":
            return bool(row.get("eligible_for_1a"))
        return str(row.get(sort) or "")

    return sorted(ids, key=key, reverse=reverse)
