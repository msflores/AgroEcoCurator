"""Fixtures sintéticas para os testes do carregador."""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from curator.integrity import sha256_file
from curator.rules_bridge import RulesModule, load_rules

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE_ROOT = PROJECT_ROOT.parent / "base-datasets-agroecologicos"
BASE_ROOT = Path(os.environ.get("AGROECO_DATASET_ROOT", DEFAULT_BASE_ROOT)).resolve()
REAL_RULES = BASE_ROOT / "scripts" / "schema_rules.py"

PROMPT_VERSION = "system_agroeco_v0.2"
PROMPT_TEXT = "Prompt canônico sintético para testes.\n"
PROMPT_REL = f"prompts/{PROMPT_VERSION}.md"
EXAMPLES_REL = "data/pilot_1c/examples_draft.jsonl"
AUDIT_REL = "data/pilot_1c/audit_reviewed.jsonl"
PROVENANCE_REL = "data/pilot_1c/audit_reviewed.provenance.jsonl"
MANIFEST_REL = "data/pilot_1c/audit_reviewed.manifest.json"
CATALOG_REL = "data/sources/sources_catalog.jsonl"


@dataclass
class Fixture:
    root: Path
    rules: RulesModule
    examples: list[dict[str, Any]]
    audits: list[dict[str, Any]]

    def write_jsonl(self, relative: str, rows: list[dict[str, Any]]) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    def write_manifest(self) -> None:
        inputs = {
            EXAMPLES_REL: sha256_file(self.root / EXAMPLES_REL),
            PROMPT_REL: sha256_file(self.root / PROMPT_REL),
        }
        outputs = {
            AUDIT_REL: sha256_file(self.root / AUDIT_REL),
            PROVENANCE_REL: sha256_file(self.root / PROVENANCE_REL),
        }
        manifest = {
            "generated_by": "tests/helpers.py",
            "generated_at": "2026-01-01T00:00:00+00:00",
            "rules_version": self.rules.version,
            "inputs": inputs,
            "outputs": outputs,
            "counts": {
                "examples": len(self.examples),
                "dimension_blocks": len(self.audits) * len(self.rules.dimensions),
                "automated_status": {
                    "pass": len(self.audits) * len(self.rules.dimensions),
                },
                "examples_with_needs_human": [],
            },
        }
        path = self.root / MANIFEST_REL
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _catalog_row(rules: RulesModule, source_id: str = "PDF-001") -> dict[str, Any]:
    return {
        "source_id": source_id,
        "title": "Fonte sintética",
        "authors": "Teste",
        "institution": None,
        "year": "2026",
        "source_type": "pdf",
        "original_ref": "data/test.pdf",
        "pages": 1,
        "language": "PT-BR",
        "topics": ["teste"],
        "license_declared": "CC BY 4.0",
        "rights_basis": None,
        "rights_status": "cleared_with_attribution",
        "restrictions": "Nenhuma",
        "eligible_for_1a": rules.module.eligible_for_1a("cleared_with_attribution"),
        "notes": "Fixture sintética",
    }


def _source_ref(source_id: str = "PDF-001") -> dict[str, Any]:
    return {
        "id": source_id,
        "type": "pdf",
        "source_authority": "peer_reviewed_journal",
        "title": "Fonte sintética",
        "url": "https://example.org/source",
        "license_status": "approved_with_restrictions",
        "attribution": "Teste (2026)",
        "pages": [1],
    }


def _build_audit(
    rules: RulesModule,
    example_id: str,
    content_hash: str,
    prompt_hash: str,
    example: dict[str, Any],
) -> dict[str, Any]:
    review: dict[str, Any] = {}
    for dimension in rules.dimensions:
        review[dimension] = {
            "automated": {
                "status": "pass",
                "tool": "llm",
                "model": "fixture",
                "provider": "test",
                "prompt_version": "reviewer_test_v0.1",
                "prompt_sha256": "a" * 64,
                "evidence": "Evidência sintética.",
            },
            "human": {
                "status": "pending",
                "reviewer_role": None,
                "date": None,
                "note": "",
            },
            "effective": "automated_pass",
            "review_version": 1,
            "content_sha256": content_hash,
        }

    audit: dict[str, Any] = {
        "example_id": example_id,
        "category": "A_conhecimento_conceitual",
        "competency_area": "Solo e água",
        "competency": "Explicar um conceito sintético.",
        "source_ids": ["PDF-001"],
        "source_pages": [1],
        "source_refs": [_source_ref()],
        "source_authority": "peer_reviewed_journal",
        "production_method": "manual",
        "teacher_model": None,
        "teacher_provider": None,
        "teacher_prompt_version": None,
        "system_prompt_version": PROMPT_VERSION,
        "system_prompt_sha256": prompt_hash,
        "creation_date": "2026-01-01",
        "human_review": "approved",
        "quality_notes": "Fixture sintética.",
        "review": review,
        "risk_tags": [],
        "license_status": "approved_with_restrictions",
        "split": "pilot_review",
        "example_status": "in_review",
        "rights_status": "cleared_with_attribution",
        "risk_resolution": {},
        "publication_decision": "not_evaluated",
        "content_sha256": content_hash,
    }
    derived = rules.module.compute_eligibility(audit, example, prompt_hash)
    audit["training_eligibility"] = derived["training_eligibility"]
    audit["publication_eligibility"] = derived["publication_eligibility"]
    return audit


def _provenance(example_id: str, content_hash: str, rules: RulesModule) -> dict[str, Any]:
    dimensions = {}
    for dimension in rules.dimensions:
        dimensions[dimension] = {
            "origin": "pass1",
            "pass1_status": "pass",
            "pass2_status": None,
            "consolidated_status": "pass",
            "effective": "automated_pass",
            "prompt_version": "reviewer_test_v0.1",
            "prompt_sha256": "a" * 64,
        }
    return {
        "example_id": example_id,
        "content_sha256": content_hash,
        "pass2_applied": False,
        "pass1_sha256": "b" * 64,
        "pass2_sha256": "c" * 64,
        "pass2_context_sha256": "d" * 64,
        "dimensions": dimensions,
    }


def make_fixture(
    root: Path,
    *,
    num_examples: int = 2,
    include_catalog: bool = True,
    include_provenance: bool = True,
    include_manifest: bool = True,
    include_prompt: bool = True,
) -> Fixture:
    if not REAL_RULES.is_file():
        raise RuntimeError(f"schema_rules.py real não encontrado em {REAL_RULES}")

    scripts = root / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REAL_RULES, scripts / "schema_rules.py")

    prompts = root / "prompts"
    prompts.mkdir(parents=True, exist_ok=True)
    if include_prompt:
        (prompts / f"{PROMPT_VERSION}.md").write_text(PROMPT_TEXT, encoding="utf-8")
    prompt_hash = sha256_file(prompts / f"{PROMPT_VERSION}.md") if include_prompt else "f" * 64

    rules = load_rules(root)

    examples: list[dict[str, Any]] = []
    audits: list[dict[str, Any]] = []
    provenance: list[dict[str, Any]] = []

    for index in range(1, num_examples + 1):
        example_id = f"EX{index:03d}"
        example = {
            "example_id": example_id,
            "prompt": [{"role": "user", "content": f"Pergunta sintética {index}?"}],
            "completion": [
                {"role": "assistant", "content": f"Resposta sintética {index}."}
            ],
            "chat_template_kwargs": {"enable_thinking": False},
        }
        content_hash = rules.module.content_sha256(example)
        examples.append(example)
        audits.append(_build_audit(rules, example_id, content_hash, prompt_hash, example))
        provenance.append(_provenance(example_id, content_hash, rules))

    fixture = Fixture(root=root, rules=rules, examples=examples, audits=audits)
    fixture.write_jsonl(EXAMPLES_REL, examples)
    fixture.write_jsonl(AUDIT_REL, audits)
    if include_provenance:
        fixture.write_jsonl(PROVENANCE_REL, provenance)
    if include_catalog:
        fixture.write_jsonl(CATALOG_REL, [_catalog_row(rules)])
    if include_manifest and include_provenance and include_prompt:
        fixture.write_manifest()
    return fixture


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
