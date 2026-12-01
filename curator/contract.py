"""Contrato estrutural de leitura do Curator.

Este módulo não implementa regras de elegibilidade, direitos ou hashes.
Ele apenas declara a estrutura que o Curator sabe ler e a versão de schema
com a qual foi homologado.
"""

from __future__ import annotations

import re
from typing import Final

SUPPORTED_RULES_VERSION: Final[str] = "0.9"
API_VERSION: Final[str] = "1"

EXPECTED_DIMENSIONS: Final[tuple[str, ...]] = (
    "factual",
    "provenance",
    "legal",
    "technical",
    "professional",
    "language",
)

DIMENSION_LABELS: Final[dict[str, str]] = {
    "factual": "Factual",
    "provenance": "Proveniência",
    "legal": "Legal",
    "technical": "Técnico",
    "professional": "Profissional",
    "language": "Linguagem",
}

REQUIRED_EXAMPLE_FIELDS: Final[frozenset[str]] = frozenset(
    {"example_id", "prompt", "completion", "chat_template_kwargs"}
)

REQUIRED_AUDIT_FIELDS: Final[frozenset[str]] = frozenset(
    {
        "example_id",
        "category",
        "competency_area",
        "competency",
        "source_ids",
        "source_pages",
        "source_refs",
        "source_authority",
        "production_method",
        "teacher_model",
        "teacher_provider",
        "teacher_prompt_version",
        "system_prompt_version",
        "system_prompt_sha256",
        "creation_date",
        "human_review",
        "quality_notes",
        "review",
        "risk_tags",
        "license_status",
        "split",
        "example_status",
        "rights_status",
        "risk_resolution",
        "publication_decision",
        "content_sha256",
        "training_eligibility",
        "publication_eligibility",
    }
)

REQUIRED_SOURCE_REF_FIELDS: Final[frozenset[str]] = frozenset(
    {
        "id",
        "type",
        "source_authority",
        "title",
        "url",
        "license_status",
        "attribution",
        "pages",
    }
)

REQUIRED_CATALOG_FIELDS: Final[frozenset[str]] = frozenset(
    {
        "source_id",
        "title",
        "authors",
        "institution",
        "year",
        "source_type",
        "original_ref",
        "pages",
        "language",
        "topics",
        "license_declared",
        "rights_basis",
        "rights_status",
        "restrictions",
        "eligible_for_1a",
        "notes",
    }
)

REQUIRED_BLOCK_FIELDS: Final[frozenset[str]] = frozenset(
    {"automated", "human", "effective", "review_version", "content_sha256"}
)

REQUIRED_AUTOMATED_FIELDS: Final[frozenset[str]] = frozenset(
    {
        "status",
        "tool",
        "model",
        "provider",
        "prompt_version",
        "prompt_sha256",
        "evidence",
    }
)

REQUIRED_HUMAN_FIELDS: Final[frozenset[str]] = frozenset(
    {"status", "reviewer_role", "date", "note"}
)

REQUIRED_TRAINING_FIELDS: Final[frozenset[str]] = frozenset(
    {"experimental_1a", "validated", "rules_version", "derived_by"}
)
REQUIRED_PROFILE_FIELDS: Final[frozenset[str]] = frozenset({"status", "reasons"})
REQUIRED_PUBLICATION_FIELDS: Final[frozenset[str]] = frozenset(
    {"status", "reasons", "rules_version", "derived_by"}
)

REQUIRED_PROVENANCE_FIELDS: Final[frozenset[str]] = frozenset(
    {"example_id", "content_sha256", "dimensions", "pass2_applied"}
)

REQUIRED_MANIFEST_FIELDS: Final[frozenset[str]] = frozenset(
    {"rules_version", "inputs", "outputs", "counts"}
)

ALLOWED_EDITORIAL_STATUS: Final[frozenset[str]] = frozenset(
    {"draft", "pending", "approved", "rejected"}
)
ALLOWED_SPLIT: Final[frozenset[str]] = frozenset(
    {"train", "validation", "test", "pilot_review"}
)
ALLOWED_PRODUCTION_METHOD: Final[frozenset[str]] = frozenset(
    {"manual", "teacher_assisted", "synthetic"}
)
ALLOWED_LICENSE_STATUS: Final[frozenset[str]] = frozenset(
    {
        "approved_with_restrictions",
        "license_not_declared",
        "mixed_eligible",
        "mixed_pending",
        "pending_license",
    }
)
ALLOWED_SOURCE_AUTHORITY: Final[frozenset[str]] = frozenset(
    {"peer_reviewed_journal", "official_public_body", "mixed"}
)
ALLOWED_SOURCE_REF_TYPE: Final[frozenset[str]] = frozenset({"pdf", "norm", "web"})

HASH_RE: Final[re.Pattern[str]] = re.compile(r"^[0-9a-f]{64}$")

# Arquivos de leitura obrigatória e auxiliar, relativos à raiz da Base.
EXAMPLES_REL: Final[str] = "data/pilot_1c/examples_draft.jsonl"
AUDIT_REL: Final[str] = "data/pilot_1c/audit_reviewed.jsonl"
PROVENANCE_REL: Final[str] = "data/pilot_1c/audit_reviewed.provenance.jsonl"
MANIFEST_REL: Final[str] = "data/pilot_1c/audit_reviewed.manifest.json"
CATALOG_REL: Final[str] = "data/sources/sources_catalog.jsonl"
PROMPTS_DIR_REL: Final[str] = "prompts"
