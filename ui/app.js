"use strict";

const els = {
  appState: document.getElementById("app-state"),
  reloadButton: document.getElementById("reload-button"),
  noticeStack: document.getElementById("notice-stack"),
  metaCommit: document.getElementById("meta-commit"),
  metaRules: document.getElementById("meta-rules"),
  metaSnapshot: document.getElementById("meta-snapshot"),
  metaLoaded: document.getElementById("meta-loaded"),
  metaReload: document.getElementById("meta-reload"),
  pageStamp: document.getElementById("page-stamp"),
  metricExamples: document.getElementById("metric-examples"),
  metricDimensionBlocks: document.getElementById("metric-dimension-blocks"),
  metricNeedsHumanExamples: document.getElementById("metric-needs-human-examples"),
  metricHumanPending: document.getElementById("metric-human-pending"),
  automatedDistribution: document.getElementById("automated-distribution"),
  humanReviewSummary: document.getElementById("human-review-summary"),
  editorialSummary: document.getElementById("editorial-summary"),
  needsHumanDimensions: document.getElementById("needs-human-dimensions"),
  eligibility: {
    experimental_1a: {
      figure: document.getElementById("elig-exp-figure"),
      reasons: document.getElementById("elig-exp-reasons")
    },
    validated: {
      figure: document.getElementById("elig-validated-figure"),
      reasons: document.getElementById("elig-validated-reasons")
    },
    publication: {
      figure: document.getElementById("elig-publication-figure"),
      reasons: document.getElementById("elig-publication-reasons")
    }
  },
  sources: {
    catalog: document.getElementById("src-catalog"),
    used: document.getElementById("src-used"),
    unused: document.getElementById("src-unused"),
    eligible: document.getElementById("src-eligible"),
    ineligible: document.getElementById("src-ineligible"),
    usedChart: document.getElementById("sources-used-chart"),
    eligibleChart: document.getElementById("sources-eligible-chart"),
    footnote: document.getElementById("sources-footnote")
  },
  integrity: {
    overall: document.getElementById("integrity-overall"),
    overallNote: document.getElementById("integrity-overall-note"),
    checksBody: document.getElementById("integrity-checks-body"),
    warnings: document.getElementById("integrity-warnings"),
    manifest: document.getElementById("integrity-manifest")
  },
  pendingList: document.getElementById("pending-list"),
  views: {
    overview: document.getElementById("view-overview"),
    examples: document.getElementById("view-examples"),
    example: document.getElementById("view-example"),
    sources: document.getElementById("view-sources"),
    source: document.getElementById("view-source"),
    integrity: document.getElementById("view-integrity")
  },
  nav: {
    overview: document.querySelector('[data-nav="overview"]'),
    examples: document.querySelector('[data-nav="examples"]'),
    sources: document.querySelector('[data-nav="sources"]'),
    integrity: document.querySelector('[data-nav="integrity"]')
  },
  examples: {
    stamp: document.getElementById("examples-stamp"),
    indicators: document.getElementById("examples-indicators"),
    indicatorsNote: document.getElementById("examples-indicators-note"),
    form: document.getElementById("examples-filter-form"),
    search: document.getElementById("examples-search"),
    clear: document.getElementById("examples-clear"),
    filterPanel: document.getElementById("examples-filter-panel"),
    filters: document.getElementById("examples-filters"),
    filterCount: document.getElementById("examples-filter-count"),
    sort: document.getElementById("examples-sort"),
    order: document.getElementById("examples-order"),
    pageSize: document.getElementById("examples-page-size"),
    apply: document.getElementById("examples-apply"),
    status: document.getElementById("examples-status"),
    count: document.getElementById("examples-count"),
    pageLabel: document.getElementById("examples-page-label"),
    tbody: document.getElementById("examples-tbody"),
    pagination: document.getElementById("examples-pagination")
  },
  example: {
    back: document.getElementById("detail-back"),
    nav: document.getElementById("detail-nav"),
    status: document.getElementById("detail-status"),
    content: document.getElementById("example-content")
  },
  sourceCatalog: {
    stamp: document.getElementById("sources-stamp"),
    indicators: document.getElementById("sources-indicators"),
    indicatorsNote: document.getElementById("sources-indicators-note"),
    form: document.getElementById("sources-filter-form"),
    search: document.getElementById("sources-search"),
    searchButton: document.getElementById("sources-search-button"),
    clear: document.getElementById("sources-clear"),
    filterPanel: document.getElementById("sources-filter-panel"),
    filters: document.getElementById("sources-filters"),
    filterCount: document.getElementById("sources-filter-count"),
    sort: document.getElementById("sources-sort"),
    order: document.getElementById("sources-order"),
    pageSize: document.getElementById("sources-page-size"),
    apply: document.getElementById("sources-apply"),
    status: document.getElementById("sources-status"),
    count: document.getElementById("sources-count"),
    pageLabel: document.getElementById("sources-page-label"),
    tbody: document.getElementById("sources-tbody"),
    pagination: document.getElementById("sources-pagination")
  },
  sourceDetail: {
    back: document.getElementById("source-back"),
    status: document.getElementById("source-status"),
    content: document.getElementById("source-content")
  },
  integrityView: {
    stamp: document.getElementById("integrity-stamp"),
    status: document.getElementById("integrity-status"),
    content: document.getElementById("integrity-content")
  }
};

const state = {
  data: null,
  hasData: false,
  loading: false,
  reloading: false,
  cooldown: 0,
  cooldownTimer: null,
  lastSuccessfulLoad: null,
  route: { name: "overview", exampleId: null, params: new URLSearchParams() }
};

const examplesState = {
  reference: null,
  referencePromise: null,
  referenceTotal: 0,
  referenceError: null,
  items: null,
  total: 0,
  loading: false,
  error: null,
  requestId: 0,
  listState: null,
  snapshotId: null
};

const detailState = {
  exampleId: null,
  data: null,
  context: new URLSearchParams(),
  contextItems: null,
  contextTotal: 0,
  contextIndex: -1,
  contextError: null,
  loading: false,
  error: null,
  requestId: 0
};

const sourcesState = {
  reference: null,
  referencePromise: null,
  referenceError: null,
  summary: null,
  summaryError: null,
  items: null,
  total: 0,
  loading: false,
  error: null,
  requestId: 0,
  listState: null,
  snapshotId: null
};

const sourceDetailState = {
  sourceId: null,
  data: null,
  context: new URLSearchParams(),
  loading: false,
  error: null,
  requestId: 0
};

const integrityState = {
  data: null,
  meta: null,
  envelopeMeta: null,
  summary: null,
  loading: false,
  error: null,
  requestId: 0
};

const numberFormatter = new Intl.NumberFormat("pt-BR");
const dateFormatter = new Intl.DateTimeFormat("pt-BR", {
  dateStyle: "short",
  timeStyle: "short"
});
const dateTimeFormatter = new Intl.DateTimeFormat("pt-BR", {
  dateStyle: "short",
  timeStyle: "medium"
});

const AUTOMATED_LABELS = {
  pass: "Passou (automatizada)",
  flag: "Sinalizado pelo automático",
  not_applicable: "Não aplicável"
};

const AUTOMATED_TONES = {
  pass: "success",
  flag: "warning",
  not_applicable: "neutral"
};

const HUMAN_LABELS = {
  pending: "Pendente",
  approved: "Aprovada",
  corrected: "Corrigida",
  rejected: "Rejeitada",
  not_applicable: "Não aplicável",
  stale: "Desatualizada"
};

const EDITORIAL_LABELS = {
  approved: "Aprovado",
  pending: "Pendente",
  rejected: "Rejeitado"
};

const REASON_LABELS = {
  split_pilot_review: "Split de revisão do piloto",
  review_not_ready_for_experimental_1a: "Revisão não pronta para 1A experimental",
  review_not_human_validated: "Revisão humana ainda não validada",
  needs_human: "Dimensões aguardando revisão humana",
  rights_not_cleared: "Direitos ainda não liberados",
  risk_tags_unresolved: "Risk tags não resolvidas",
  no_publication_decision: "Sem decisão de publicação",
  missing_prompt: "Prompt canônico ausente",
  prompt_hash_mismatch: "Hash do prompt divergente"
};

const INTEGRITY_LABELS = {
  verified: "Verificado",
  warning: "Atenção",
  divergence: "Divergência",
  unverified: "Não verificado"
};

const AUTOMATED_SHORT_LABELS = {
  pass: "Passou",
  flag: "Sinalizado pelo automático",
  not_applicable: "Não aplicável"
};

const HUMAN_SHORT_LABELS = {
  pending: "Pendente",
  approved: "Aprovada",
  corrected: "Corrigida",
  rejected: "Rejeitada",
  not_applicable: "Não aplicável",
  stale: "Desatualizada"
};

const EFFECTIVE_LABELS = {
  automated_pass: "Passou no automático",
  needs_human: "Aguarda revisão humana",
  not_applicable: "Não aplicável",
  human_approved: "Aprovação humana",
  human_corrected: "Correção humana",
  human_rejected: "Rejeição humana"
};

const ELIGIBILITY_STATUS_LABELS = {
  eligible: "Elegível",
  blocked: "Bloqueado",
  not_evaluated: "Não avaliado"
};

const CONTENT_STATUS_LABELS = {
  validated: "Correspondência confirmada",
  divergent: "Divergência",
  unavailable: "Não confirmado"
};

const EDITORIAL_FULL_LABELS = {
  approved: "Aprovado",
  pending: "Pendente",
  rejected: "Rejeitado",
  draft: "Rascunho"
};

const ROLE_LABELS = {
  user: "Usuário",
  assistant: "Assistente",
  system: "Sistema"
};

const SPLIT_LABELS = {
  pilot_review: "Revisão do piloto",
  train: "Treino",
  validation: "Validação",
  test: "Teste"
};

const EXAMPLE_STATUS_LABELS = {
  in_review: "Em revisão",
  approved: "Aprovado",
  rejected: "Rejeitado",
  draft: "Rascunho"
};

const PUBLICATION_DECISION_LABELS = {
  not_evaluated: "Não avaliada",
  approved: "Aprovada",
  rejected: "Rejeitada"
};

const RIGHTS_STATUS_LABELS = {
  cleared: "Liberados",
  cleared_with_attribution: "Liberados com atribuição",
  pending: "Pendentes",
  mixed_pending: "Parcialmente pendentes",
  blocked: "Bloqueados",
  official_text_no_copyright: "Texto oficial sem direito autoral"
};

const SOURCE_TYPE_LABELS = {
  pdf: "PDF",
  norma_oficial: "Norma oficial",
  web: "Página web",
  artigo: "Artigo",
  tese: "Tese",
  compendio: "Compêndio"
};

const SOURCE_INTEGRITY_LABELS = {
  ok: "Recalculada sem divergência",
  divergent: "Divergência no recálculo",
  not_checked: "Não verificada"
};

const LICENSE_STATUS_LABELS = {
  approved_with_restrictions: "Aprovada com restrições",
  license_not_declared: "Licença não declarada",
  mixed_eligible: "Parcialmente elegível",
  mixed_pending: "Parcialmente pendente",
  pending_license: "Licença pendente"
};

const PRODUCTION_METHOD_LABELS = {
  manual: "Manual",
  teacher_assisted: "Assistido por teacher",
  synthetic: "Sintético"
};

const SOURCE_AUTHORITY_LABELS = {
  peer_reviewed_journal: "Periódico revisado por pares",
  official_public_body: "Órgão público oficial",
  mixed: "Mista"
};

const RESOLUTION_STATUS_LABELS = {
  pending: "Pendente",
  resolved: "Resolvida",
  rejected: "Rejeitada"
};

const RISK_TAG_LABELS = {
  lab_analysis_needed: "Análise laboratorial necessária",
  technical_data_missing: "Dados técnicos ausentes",
  professional_practice_limit: "Limite de prática profissional",
  therapeutic_claim: "Alegação terapêutica",
  veterinary_prescription: "Prescrição veterinária",
  agronomic_prescription: "Prescrição agronômica",
  regulated_use: "Uso regulamentado"
};

const DEFAULT_PAGE_SIZE = 25;
const REFERENCE_LIMIT = 200;
const LIST_FILTER_KEYS = [
  "q",
  "category",
  "competency_area",
  "dimension",
  "automated_status",
  "human_status",
  "editorial",
  "rights_status",
  "split",
  "example_status",
  "publication_decision",
  "eligibility_reason",
  "source"
];
const LIST_CONTEXT_KEYS = LIST_FILTER_KEYS.concat(["sort", "order", "limit", "offset"]);
const SOURCE_FILTER_KEYS = [
  "q",
  "source_type",
  "rights_status",
  "eligible_for_1a",
  "used_by_pilot",
  "institution",
  "language",
  "topic"
];
const SOURCE_CONTEXT_KEYS = SOURCE_FILTER_KEYS.concat(["sort", "order", "limit", "offset"]);
const SOURCE_SORT_FIELDS = [
  "source_id",
  "title",
  "year",
  "rights_status",
  "eligible_for_1a",
  "used_by_pilot",
  "source_type",
  "language",
  "institution"
];
const SORTABLE_FIELDS = {
  example_id: true,
  category: true,
  competency_area: true,
  editorial: true
};
const QUERY_VALUE_KEYS = {
  category: true,
  competency_area: true,
  dimension: true,
  automated_status: true,
  human_status: true,
  editorial: true,
  rights_status: true,
  split: true,
  example_status: true,
  publication_decision: true,
  eligibility_reason: true,
  source: true
};

class UiError extends Error {
  constructor(message, status, code, details, retryAfter, reloadMeta) {
    super(message);
    this.name = "UiError";
    this.status = status || 0;
    this.code = code || null;
    this.details = details || null;
    this.retryAfter = retryAfter || null;
    this.reloadMeta = reloadMeta || null;
  }
}

function createElement(tag, options) {
  const settings = options || {};
  const node = document.createElement(tag);
  if (settings.className) {
    node.className = settings.className;
  }
  if (settings.text !== undefined && settings.text !== null) {
    node.textContent = String(settings.text);
  }
  if (settings.attrs) {
    Object.keys(settings.attrs).forEach((name) => {
      const value = settings.attrs[name];
      if (value !== undefined && value !== null) {
        node.setAttribute(name, String(value));
      }
    });
  }
  return node;
}

function clearNode(node) {
  if (!node) {
    return;
  }
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

function setText(node, value) {
  if (node) {
    node.textContent = value === undefined || value === null ? "—" : String(value);
  }
}

function formatNumber(value) {
  return typeof value === "number" && Number.isFinite(value)
    ? numberFormatter.format(value)
    : "—";
}

function formatDateTime(value) {
  if (!value) {
    return "—";
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return String(value);
  }
  return dateFormatter.format(parsed);
}

function formatDateTimeLong(value) {
  if (!value) {
    return "—";
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return String(value);
  }
  return dateTimeFormatter.format(parsed);
}

function humanize(value) {
  if (value === undefined || value === null || value === "") {
    return "—";
  }
  return String(value)
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function sumCounts(counts) {
  if (!counts || typeof counts !== "object") {
    return 0;
  }
  return Object.keys(counts).reduce((total, key) => {
    const value = Number(counts[key]);
    return total + (Number.isFinite(value) ? value : 0);
  }, 0);
}

function uniqueValues(values) {
  const seen = Object.create(null);
  const result = [];
  values.forEach((value) => {
    if (value === undefined || value === null || value === "") {
      return;
    }
    const key = String(value);
    if (seen[key]) {
      return;
    }
    seen[key] = true;
    result.push(value);
  });
  return result;
}

function sortedValues(values, labeler) {
  return uniqueValues(values).sort((left, right) => {
    const leftLabel = labeler ? labeler(left) : String(left);
    const rightLabel = labeler ? labeler(right) : String(right);
    return leftLabel.localeCompare(rightLabel, "pt-BR", { sensitivity: "base" });
  });
}

function toInteger(value, fallback) {
  const parsed = Number.parseInt(value, 10);
  return Number.isFinite(parsed) ? parsed : fallback;
}

function clamp(value, minimum, maximum) {
  return Math.min(maximum, Math.max(minimum, value));
}

function categoryLabel(value) {
  if (!value) {
    return "—";
  }
  const match = /^([A-Z])_(.+)$/.exec(String(value));
  if (!match) {
    return humanize(value);
  }
  return match[1] + " · " + humanize(match[2]);
}

function reasonLabel(value) {
  return REASON_LABELS[value] || humanize(value);
}

function riskTagLabel(value) {
  return RISK_TAG_LABELS[value] || humanize(value);
}

function splitLabel(value) {
  return SPLIT_LABELS[value] || humanize(value);
}

function exampleStatusLabel(value) {
  return EXAMPLE_STATUS_LABELS[value] || humanize(value);
}

function publicationDecisionLabel(value) {
  return PUBLICATION_DECISION_LABELS[value] || humanize(value);
}

function rightsStatusLabel(value) {
  return RIGHTS_STATUS_LABELS[value] || humanize(value);
}

function licenseStatusLabel(value) {
  return LICENSE_STATUS_LABELS[value] || humanize(value);
}

function licenseDeclaredLabel(value) {
  if (value === undefined || value === null || value === "") {
    return null;
  }
  if (value === "license_not_declared") {
    return "Não declarada no catálogo.";
  }
  if (value === "unknown" || value === "not_informed") {
    return "Não informada no catálogo.";
  }
  if (LICENSE_STATUS_LABELS[value]) {
    return LICENSE_STATUS_LABELS[value];
  }
  if (/^[a-z0-9_]+$/.test(String(value))) {
    return humanize(value);
  }
  return String(value);
}

function productionMethodLabel(value) {
  return PRODUCTION_METHOD_LABELS[value] || humanize(value);
}

function sourceAuthorityLabel(value) {
  return SOURCE_AUTHORITY_LABELS[value] || humanize(value);
}

function sourceTypeLabel(value) {
  return SOURCE_TYPE_LABELS[value] || humanize(value);
}

function sourceIntegrityLabel(value) {
  return SOURCE_INTEGRITY_LABELS[value] || "Não verificada";
}

function sourceIntegrityTone(value) {
  if (value === "ok") {
    return "success";
  }
  if (value === "divergent") {
    return "danger";
  }
  return "neutral";
}

function rightsTone(status) {
  if (status === "cleared" || status === "cleared_with_attribution") {
    return "success";
  }
  if (status === "official_text_no_copyright") {
    return "info";
  }
  if (status === "pending" || status === "mixed_pending") {
    return "warning";
  }
  if (status === "blocked") {
    return "danger";
  }
  return "unverified";
}

function isPublicHttpUrl(value) {
  if (typeof value !== "string") {
    return false;
  }
  const text = value.trim();
  if (!/^https?:\/\//i.test(text) || /\s/.test(text)) {
    return false;
  }
  try {
    const parsed = new URL(text);
    return (parsed.protocol === "http:" || parsed.protocol === "https:") && Boolean(parsed.hostname);
  } catch (error) {
    return false;
  }
}

function publicUrlLink(label, value) {
  if (!isPublicHttpUrl(value)) {
    return null;
  }
  return createElement("a", {
    className: "external-link",
    text: label || value,
    attrs: {
      href: value.trim(),
      target: "_blank",
      rel: "noopener noreferrer"
    }
  });
}

function safePathLabel(value) {
  const text = value === undefined || value === null ? "" : String(value);
  if (/^([A-Za-z]:[\\/]|[\\/])/.test(text)) {
    const parts = text.split(/[\\/]/).filter(Boolean);
    return parts.length ? parts[parts.length - 1] : "arquivo interno";
  }
  return text;
}

function resolutionStatusLabel(value) {
  return RESOLUTION_STATUS_LABELS[value] || humanize(value);
}

function contentLabel(status) {
  return CONTENT_STATUS_LABELS[status] || "Não verificado";
}

function contentTone(status) {
  if (status === "validated") {
    return "success";
  }
  if (status === "divergent") {
    return "danger";
  }
  if (status === "unavailable") {
    return "warning";
  }
  return "neutral";
}

function integrityTone(status) {
  if (status === "ok") {
    return "success";
  }
  if (status === "divergent") {
    return "danger";
  }
  return "neutral";
}

function integrityLabel(status, useCorrespondence) {
  if (status === "ok") {
    return useCorrespondence ? "Correspondência confirmada" : "Verificado";
  }
  if (status === "divergent") {
    return "Divergência";
  }
  return "Não verificado";
}

function automatedTone(status) {
  if (status === "pass") {
    return "success";
  }
  if (status === "flag") {
    return "warning";
  }
  return "neutral";
}

function humanTone(status) {
  if (status === "approved") {
    return "success";
  }
  if (status === "corrected") {
    return "info";
  }
  if (status === "rejected") {
    return "danger";
  }
  if (status === "stale") {
    return "warning";
  }
  return "neutral";
}

function effectiveTone(status) {
  if (status === "automated_pass" || status === "human_approved" || status === "human_corrected") {
    return "success";
  }
  if (status === "needs_human") {
    return "warning";
  }
  if (status === "human_rejected") {
    return "danger";
  }
  return "neutral";
}

function editorialTone(status) {
  if (status === "approved") {
    return "success";
  }
  if (status === "rejected") {
    return "danger";
  }
  return "neutral";
}

function eligibilityTone(status) {
  if (status === "eligible") {
    return "success";
  }
  return "neutral";
}

function badge(text, tone) {
  return createElement("span", {
    className: "badge badge--" + (tone || "unverified"),
    text: text === undefined || text === null || text === "" ? "—" : text
  });
}

function smallBadge(text, tone) {
  return createElement("span", {
    className: "badge badge--small badge--" + (tone || "unverified"),
    text: text === undefined || text === null || text === "" ? "—" : text
  });
}

function contentBadge(status) {
  return badge(contentLabel(status), contentTone(status));
}

function automatedBadge(status) {
  return smallBadge(AUTOMATED_SHORT_LABELS[status] || humanize(status), automatedTone(status));
}

function humanBadge(status) {
  return smallBadge(HUMAN_SHORT_LABELS[status] || humanize(status), humanTone(status));
}

function effectiveBadge(status) {
  return smallBadge(EFFECTIVE_LABELS[status] || humanize(status), effectiveTone(status));
}

function editorialBadge(status) {
  return smallBadge(EDITORIAL_FULL_LABELS[status] || humanize(status), editorialTone(status));
}

function eligibilityBadge(status) {
  return smallBadge(
    ELIGIBILITY_STATUS_LABELS[status] || humanize(status),
    eligibilityTone(status)
  );
}

function appendDefinition(container, label, value, options) {
  const settings = options || {};
  if (value === undefined || value === null || value === "") {
    return;
  }
  const row = createElement("div", { className: "definition-row" });
  row.appendChild(createElement("dt", { text: label }));
  const detail = createElement("dd", { className: settings.mono ? "mono" : "" });
  if (Array.isArray(value)) {
    if (!value.length) {
      return;
    }
    detail.appendChild(createElement("span", { text: value.join(", ") }));
  } else {
    detail.textContent = String(value);
  }
  row.appendChild(detail);
  container.appendChild(row);
}

function appendChipList(container, values, labeler, emptyText) {
  const items = Array.isArray(values) ? values.filter((value) => value !== undefined && value !== null) : [];
  if (!items.length) {
    container.appendChild(
      createElement("p", { className: "empty-state", text: emptyText || "Nenhum item registrado." })
    );
    return;
  }
  const list = createElement("ul", { className: "inline-list" });
  items.forEach((value) => {
    list.appendChild(
      createElement("li", { text: labeler ? labeler(value) : String(value) })
    );
  });
  container.appendChild(list);
}

function messagesOf(value) {
  return Array.isArray(value) ? value : [];
}

function messageRoleLabel(role) {
  return ROLE_LABELS[role] || humanize(role);
}

function setStatusMessage(container, options) {
  const settings = options || {};
  clearNode(container);
  if (!settings.title && !settings.message) {
    return;
  }
  const tone = settings.tone || "info";
  const notice = createElement("div", { className: "notice notice--" + tone });
  const content = createElement("div", { className: "notice-content" });
  if (settings.title) {
    content.appendChild(createElement("p", { className: "notice-title", text: settings.title }));
  }
  if (settings.message) {
    content.appendChild(createElement("p", { className: "notice-message", text: settings.message }));
  }
  notice.appendChild(content);
  if (settings.action) {
    const actions = createElement("div", { className: "notice-actions" });
    const button = createElement("button", {
      className: "button button--small button--quiet",
      text: settings.action.label,
      attrs: { type: "button" }
    });
    button.addEventListener("click", settings.action.onClick);
    actions.appendChild(button);
    notice.appendChild(actions);
  }
  container.appendChild(notice);
}

function clearStatusMessage(container) {
  clearNode(container);
}

function actionButton(label, onClick, options) {
  const settings = options || {};
  const button = createElement("button", {
    className: "button " + (settings.className || "button--small button--quiet"),
    text: label,
    attrs: { type: "button" }
  });
  if (settings.disabled) {
    button.disabled = true;
  }
  button.addEventListener("click", onClick);
  return button;
}

function setAppState(label, tone) {
  if (!els.appState) {
    return;
  }
  els.appState.textContent = label;
  els.appState.dataset.tone = tone || "neutral";
}

function setBusy(isBusy) {
  document.body.classList.toggle("is-loading", Boolean(isBusy));
  const main = document.getElementById("conteudo");
  if (main) {
    main.setAttribute("aria-busy", isBusy ? "true" : "false");
  }
  if (isBusy && !state.reloading) {
    setAppState(state.hasData ? "Atualizando…" : "Carregando…", "info");
  }
}

function removeNotices(scope) {
  if (!els.noticeStack) {
    return;
  }
  const nodes = els.noticeStack.querySelectorAll("[data-notice-scope]");
  nodes.forEach((node) => {
    if (node.getAttribute("data-notice-scope") === scope) {
      node.remove();
    }
  });
}

function showNotice(options) {
  if (!els.noticeStack) {
    return;
  }
  const settings = options || {};
  const scope = settings.scope || "load";
  removeNotices(scope);

  const notice = createElement("div", {
    className: "notice notice--" + (settings.tone || "info"),
    attrs: {
      role: settings.tone === "danger" ? "alert" : "status",
      "data-notice-scope": scope
    }
  });

  const content = createElement("div", { className: "notice-content" });
  content.appendChild(
    createElement("p", { className: "notice-title", text: settings.title || "Aviso" })
  );
  content.appendChild(
    createElement("p", {
      className: "notice-message",
      text: settings.message || ""
    })
  );

  const actions = createElement("div", { className: "notice-actions" });
  if (settings.action) {
    const actionButton = createElement("button", {
      className: "button button--small button--quiet",
      text: settings.action.label,
      attrs: { type: "button" }
    });
    actionButton.addEventListener("click", () => {
      notice.remove();
      settings.action.onClick();
    });
    actions.appendChild(actionButton);
  }
  if (settings.dismissible !== false) {
    const dismiss = createElement("button", {
      className: "notice-dismiss",
      text: "×",
      attrs: { type: "button", "aria-label": "Fechar aviso" }
    });
    dismiss.addEventListener("click", () => notice.remove());
    actions.appendChild(dismiss);
  }

  notice.appendChild(content);
  notice.appendChild(actions);

  if (Array.isArray(settings.details) && settings.details.length) {
    const list = createElement("ul", { className: "notice-details" });
    settings.details.forEach((detail) => {
      list.appendChild(createElement("li", { text: detail }));
    });
    notice.appendChild(list);
  }

  els.noticeStack.appendChild(notice);
}

async function fetchJson(path, options) {
  const settings = options || {};
  let response;
  try {
    response = await fetch(path, {
      cache: "no-store",
      credentials: "same-origin",
      method: settings.method || "GET",
      headers: Object.assign({ Accept: "application/json" }, settings.headers || {})
    });
  } catch (cause) {
    throw new UiError(
      "Não foi possível contatar a API local. Verifique se o servidor está em execução."
    );
  }

  const raw = await response.text();
  let payload = null;
  if (raw) {
    try {
      payload = JSON.parse(raw);
    } catch (cause) {
      throw new UiError("A API retornou uma resposta inválida.", response.status);
    }
  }

  if (!response.ok) {
    const error = payload && payload.error ? payload.error : {};
    const reloadMeta =
      payload && payload.meta && payload.meta.reload ? payload.meta.reload : null;
    const retryHeader = Number(response.headers.get("Retry-After"));
    const retryDetail =
      error.details && Number(error.details.retry_after_seconds)
        ? Number(error.details.retry_after_seconds)
        : null;
    throw new UiError(
      error.message || "Falha HTTP " + response.status + ".",
      response.status,
      error.code || null,
      error.details || null,
      retryHeader || retryDetail,
      reloadMeta
    );
  }

  if (!payload || payload.error || payload.data === undefined) {
    throw new UiError("A API retornou um envelope inesperado.", response.status);
  }
  return payload;
}

async function fetchDashboardOnce() {
  const responses = await Promise.all([
    fetchJson("/api/health"),
    fetchJson("/api/meta"),
    fetchJson("/api/summary"),
    fetchJson("/api/integrity")
  ]);
  const health = responses[0];
  const meta = responses[1];
  const summary = responses[2];
  const integrity = responses[3];

  const ids = responses.map((payload) =>
    payload.meta ? payload.meta.snapshot_id : null
  );
  const consistent = ids.every((id) => id !== null && id !== undefined) &&
    new Set(ids).size === 1;

  if (!consistent) {
    throw new UiError(
      "Os endpoints retornaram snapshots diferentes.",
      0,
      "snapshot_mismatch"
    );
  }
  if (
    health.data.snapshot_id !== health.meta.snapshot_id ||
    meta.data.snapshot_id !== meta.meta.snapshot_id
  ) {
    throw new UiError(
      "Os metadados do snapshot estão inconsistentes.",
      0,
      "snapshot_mismatch"
    );
  }

  return {
    health: health.data,
    meta: meta.data,
    summary: summary.data,
    integrity: integrity.data,
    snapshotId: health.meta.snapshot_id
  };
}

async function fetchDashboard() {
  try {
    return await fetchDashboardOnce();
  } catch (error) {
    if (error instanceof UiError && error.code === "snapshot_mismatch") {
      await new Promise((resolve) => setTimeout(resolve, 250));
      return fetchDashboardOnce();
    }
    throw error;
  }
}

function renderAll() {
  if (!state.data) {
    return;
  }
  renderHeader();
  renderPilotSummary();
  renderEligibility();
  renderSources();
  renderIntegrity();
  renderPending();
}

function reloadMetaText(reload) {
  if (!reload || !reload.status) {
    return "—";
  }
  if (reload.status === "ok") {
    return reload.last_reload_at
      ? "OK · " + formatDateTime(reload.last_reload_at)
      : "OK (carga inicial)";
  }
  if (reload.status === "failed") {
    return reload.last_reload_at
      ? "Falhou · " + formatDateTime(reload.last_reload_at)
      : "Falhou";
  }
  return humanize(reload.status);
}

function renderHeader() {
  const health = state.data.health;
  const meta = state.data.meta;
  const dataset = health.dataset || meta.dataset || {};
  const reload = meta.reload || {};

  let commit = dataset.short_commit || "Indisponível";
  if (dataset.dirty) {
    commit += " · alterações locais";
  }
  setText(els.metaCommit, commit);
  setText(els.metaRules, health.rules_version ? "v" + health.rules_version : "—");
  setText(els.metaSnapshot, "#" + health.snapshot_id);
  setText(els.metaLoaded, formatDateTime(health.loaded_at));
  setText(els.metaReload, reloadMetaText(reload));

  if (health.reload_status === "failed") {
    setAppState("Falha na última recarga", "warning");
  } else if (health.degraded) {
    setAppState("Snapshot degradado", "warning");
  } else {
    setAppState("Operacional", "success");
  }

  setText(
    els.pageStamp,
    "Snapshot #" + health.snapshot_id + " · " + formatDateTimeLong(health.loaded_at)
  );
  state.lastSuccessfulLoad = health.loaded_at || null;
}

function distributionParts(counts, order, labelMap, toneMap) {
  const source = counts || {};
  const keys = order.concat(
    Object.keys(source).filter((key) => order.indexOf(key) === -1)
  );
  return keys
    .filter((key) => Object.prototype.hasOwnProperty.call(source, key))
    .map((key) => ({
      key,
      label: labelMap[key] || humanize(key),
      value: Number(source[key]) || 0,
      tone: (toneMap && toneMap[key]) || "neutral"
    }));
}

function renderProportionBar(container, parts, emptyMessage) {
  clearNode(container);
  const total = parts.reduce((sum, part) => sum + (Number(part.value) || 0), 0);

  if (!total) {
    container.appendChild(
      createElement("p", {
        className: "empty-state",
        text: emptyMessage || "Sem dados para exibir."
      })
    );
    return;
  }

  const description = parts
    .map((part) => part.label + ": " + formatNumber(part.value))
    .join("; ");

  const bar = createElement("div", {
    className: "stacked-bar",
    attrs: { role: "img", "aria-label": description }
  });

  parts.forEach((part) => {
    const value = Number(part.value) || 0;
    if (value <= 0) {
      return;
    }
    const segment = createElement("span", {
      className: "stacked-segment stacked-segment--" + (part.tone || "neutral"),
      attrs: { title: part.label + ": " + formatNumber(value) }
    });
    segment.style.setProperty("--share", (value / total) * 100 + "%");
    bar.appendChild(segment);
  });
  container.appendChild(bar);

  const legend = createElement("ul", { className: "legend-list" });
  parts.forEach((part) => {
    const value = Number(part.value) || 0;
    const percent = total ? Math.round((value / total) * 100) : 0;
    const item = createElement("li", { className: "legend-item" });
    item.appendChild(
      createElement("span", {
        className: "legend-swatch legend-swatch--" + (part.tone || "neutral"),
        attrs: { "aria-hidden": "true" }
      })
    );
    item.appendChild(createElement("span", { className: "legend-label", text: part.label }));
    item.appendChild(createElement("span", { className: "legend-value", text: formatNumber(value) }));
    item.appendChild(
      createElement("span", { className: "legend-share", text: percent + "%" })
    );
    legend.appendChild(item);
  });
  container.appendChild(legend);
}

function renderStatusList(container, counts, order, labelMap, emptyMessage) {
  clearNode(container);
  const source = counts || {};
  const keys = order.concat(
    Object.keys(source).filter((key) => order.indexOf(key) === -1)
  ).filter((key) => Object.prototype.hasOwnProperty.call(source, key));

  if (!keys.length) {
    container.appendChild(
      createElement("p", {
        className: "empty-state",
        text: emptyMessage || "Sem dados para exibir."
      })
    );
    return;
  }

  const list = createElement("dl", { className: "stat-list" });
  keys.forEach((key) => {
    const row = createElement("div", { className: "stat-row" });
    row.appendChild(createElement("dt", { text: labelMap[key] || humanize(key) }));
    row.appendChild(createElement("dd", { text: formatNumber(Number(source[key]) || 0) }));
    list.appendChild(row);
  });
  container.appendChild(list);
}

function renderPilotSummary() {
  const summary = state.data.summary;
  const counts = summary.counts || {};
  const reviews = summary.reviews || {};
  const eligibilityReasons =
    (summary.eligibility &&
      summary.eligibility.training &&
      summary.eligibility.training.experimental_1a &&
      summary.eligibility.training.experimental_1a.reasons) ||
    {};

  setText(els.metricExamples, formatNumber(counts.examples || 0));
  setText(els.metricDimensionBlocks, formatNumber(counts.dimension_blocks || 0));
  setText(els.metricNeedsHumanExamples, formatNumber(eligibilityReasons.needs_human || 0));
  setText(
    els.metricHumanPending,
    formatNumber((reviews.human && reviews.human.pending) || 0)
  );

  renderProportionBar(
    els.automatedDistribution,
    distributionParts(
      reviews.automated,
      ["pass", "flag", "not_applicable"],
      AUTOMATED_LABELS,
      AUTOMATED_TONES
    ),
    "Nenhuma avaliação automatizada registrada."
  );

  renderStatusList(
    els.humanReviewSummary,
    reviews.human,
    ["pending", "approved", "corrected", "rejected", "not_applicable", "stale"],
    HUMAN_LABELS,
    "Nenhuma revisão humana dimensional registrada."
  );
  const pending = (reviews.human && reviews.human.pending) || 0;
  if (pending) {
    els.humanReviewSummary.appendChild(
      createElement("p", {
        className: "empty-state",
        text:
          formatNumber(pending) +
          " de " +
          formatNumber(counts.dimension_blocks || 0) +
          " blocos aguardando revisão humana."
      })
    );
  }

  renderStatusList(
    els.editorialSummary,
    summary.editorial,
    ["approved", "pending", "rejected"],
    EDITORIAL_LABELS,
    "Nenhuma decisão editorial registrada."
  );

  renderNeedsHumanDimensions(summary);
}

function renderNeedsHumanDimensions(summary) {
  clearNode(els.needsHumanDimensions);
  const byDimension =
    (summary.reviews && summary.reviews.by_dimension) || {};
  const rows = Object.keys(byDimension)
    .map((key) => {
      const block = byDimension[key] || {};
      const effective = block.effective || {};
      return {
        key,
        label: block.label || humanize(key),
        count: Number(effective.needs_human) || 0,
        total: sumCounts(effective)
      };
    })
    .filter((row) => row.count > 0)
    .sort((left, right) => right.count - left.count);

  if (!rows.length) {
    els.needsHumanDimensions.appendChild(
      createElement("p", {
        className: "empty-state",
        text: "Nenhuma dimensão requer revisão humana no snapshot atual."
      })
    );
    return;
  }

  const list = createElement("ul", { className: "dimension-list" });
  rows.forEach((row) => {
    const item = createElement("li", { className: "dimension-item" });
    const head = createElement("div", { className: "dimension-head" });
    head.appendChild(createElement("span", { className: "dimension-name", text: row.label }));
    head.appendChild(
      createElement("span", {
        className: "badge badge--warning",
        text: formatNumber(row.count) + " bloco(s)"
      })
    );
    item.appendChild(head);
    item.appendChild(
      createElement("p", {
        className: "dimension-note",
        text:
          formatNumber(row.count) +
          " de " +
          formatNumber(row.total) +
          " exemplos com estado efetivo needs_human."
      })
    );
    list.appendChild(item);
  });
  els.needsHumanDimensions.appendChild(list);

  const reasons =
    (summary.eligibility &&
      summary.eligibility.training &&
      summary.eligibility.training.experimental_1a &&
      summary.eligibility.training.experimental_1a.reasons) ||
    {};
  if (reasons.needs_human) {
    els.needsHumanDimensions.appendChild(
      createElement("p", {
        className: "section-footnote",
        text:
          formatNumber(reasons.needs_human) +
          " exemplo(s) têm ao menos uma dimensão aguardando revisão humana. " +
          "Isso não altera a avaliação automatizada nem a decisão editorial."
      })
    );
  }
}

function renderEligibilityBlock(block, target) {
  const counts = (block && block.counts) || {};
  const reasons = (block && block.reasons) || {};
  const eligible = Number(counts.eligible) || 0;
  const blocked = Number(counts.blocked) || 0;

  clearNode(target.figure);
  const figure = createElement("div", {
    className:
      "eligibility-figure " +
      (blocked > 0 ? "eligibility-figure--blocked" : "eligibility-figure--clear")
  });
  figure.appendChild(
    createElement("strong", {
      className: "eligibility-number",
      text: formatNumber(eligible)
    })
  );
  figure.appendChild(createElement("span", { className: "eligibility-caption", text: "elegíveis" }));
  figure.appendChild(createElement("span", { className: "eligibility-divider", text: "·" }));
  figure.appendChild(
    createElement("strong", {
      className: "eligibility-number",
      text: formatNumber(blocked)
    })
  );
  figure.appendChild(createElement("span", { className: "eligibility-caption", text: "bloqueados" }));
  target.figure.appendChild(figure);

  clearNode(target.reasons);
  const entries = Object.keys(reasons)
    .map((key) => ({ key, value: Number(reasons[key]) || 0 }))
    .filter((entry) => entry.value > 0)
    .sort((left, right) => right.value - left.value);

  if (!entries.length) {
    target.reasons.appendChild(
      createElement("p", {
        className: "empty-state",
        text: "Nenhum motivo de bloqueio registrado."
      })
    );
    return;
  }

  const list = createElement("ul", { className: "reason-list" });
  entries.forEach((entry) => {
    const item = createElement("li", { className: "reason-item" });
    item.appendChild(
      createElement("span", {
        className: "reason-label",
        text: REASON_LABELS[entry.key] || humanize(entry.key)
      })
    );
    item.appendChild(
      createElement("span", {
        className: "reason-count",
        text: formatNumber(entry.value)
      })
    );
    list.appendChild(item);
  });
  target.reasons.appendChild(list);
}

function renderEligibility() {
  const eligibility = state.data.summary.eligibility || {};
  const training = eligibility.training || {};
  renderEligibilityBlock(
    training.experimental_1a,
    els.eligibility.experimental_1a
  );
  renderEligibilityBlock(training.validated, els.eligibility.validated);
  renderEligibilityBlock(eligibility.publication, els.eligibility.publication);
}

function renderSources() {
  const sources = state.data.summary.sources || {};
  const catalog = Number(sources.catalog_total) || 0;
  const used = Number(sources.used_by_pilot) || 0;
  const unused = Number(sources.unused) || 0;
  const eligible = Number(sources.eligible_for_1a) || 0;
  const ineligible = Number(sources.ineligible_for_1a) || 0;
  const missing = Number(sources.used_missing_from_catalog) || 0;

  setText(els.sources.catalog, formatNumber(catalog));
  setText(els.sources.used, formatNumber(used));
  setText(els.sources.unused, formatNumber(unused));
  setText(els.sources.eligible, formatNumber(eligible));
  setText(els.sources.ineligible, formatNumber(ineligible));

  renderProportionBar(
    els.sources.usedChart,
    [
      { label: "Usadas no piloto", value: used, tone: "info" },
      { label: "Não utilizadas", value: unused, tone: "neutral" }
    ],
    "Nenhuma fonte no catálogo."
  );

  renderProportionBar(
    els.sources.eligibleChart,
    [
      { label: "Elegíveis para 1A", value: eligible, tone: "success" },
      { label: "Não elegíveis para 1A", value: ineligible, tone: "neutral" }
    ],
    "Nenhuma fonte no catálogo."
  );

  let note =
    "Uso no piloto não implica elegibilidade. A elegibilidade da fonte (eligible_for_1a) " +
    "não autoriza automaticamente um exemplo.";
  if (missing > 0) {
    note +=
      " " +
      formatNumber(missing) +
      " fonte(s) usada(s) não estão no catálogo.";
  } else {
    note += " Todas as fontes usadas estão no catálogo.";
  }
  setText(els.sources.footnote, note);
}

function checkStatus(check) {
  if (!check) {
    return "unverified";
  }
  if (Number(check.divergent) > 0) {
    return "divergence";
  }
  if (Number(check.skipped) > 0) {
    return "warning";
  }
  if (!Number(check.total)) {
    return "unverified";
  }
  if (Number(check.ok) === Number(check.total)) {
    return "verified";
  }
  return "warning";
}

function checkCountLabel(check, suffix) {
  if (!check) {
    return "Verificação indisponível na API.";
  }
  const total = Number(check.total) || 0;
  const ok = Number(check.ok) || 0;
  const skipped = Number(check.skipped) || 0;
  let text = formatNumber(ok) + "/" + formatNumber(total) + " " + suffix;
  if (skipped) {
    text += " · " + formatNumber(skipped) + " não verificados";
  }
  return text;
}

function integrityBadge(status) {
  return createElement("span", {
    className: "badge badge--" + status,
    text: INTEGRITY_LABELS[status] || humanize(status)
  });
}

function appendIntegrityRow(label, status, detail) {
  const row = createElement("tr");
  row.appendChild(createElement("th", { text: label, attrs: { scope: "row" } }));
  const statusCell = createElement("td");
  statusCell.appendChild(integrityBadge(status));
  row.appendChild(statusCell);
  row.appendChild(createElement("td", { className: "detail-cell", text: detail }));
  els.integrity.checksBody.appendChild(row);
}

function renderIntegrity() {
  const integrity = state.data.integrity;
  const summary = state.data.summary;
  const health = state.data.health;
  const checks = integrity.checks || {};
  const prompts = integrity.prompts || {};
  const unverifiedManifest = integrity.manifest_unverified || [];
  const body = els.integrity.checksBody;
  clearNode(body);

  const examples = Number(summary.counts && summary.counts.examples) || 0;
  const audits = Number(summary.counts && summary.counts.audits) || 0;
  let idStatus = "unverified";
  if (examples > 0 && examples === audits) {
    idStatus = "verified";
  } else if (examples > 0 || audits > 0) {
    idStatus = "divergence";
  }
  appendIntegrityRow(
    "Correspondência de IDs",
    idStatus,
    formatNumber(examples) + " exemplos · " + formatNumber(audits) + " auditorias"
  );

  const contentStatus = checkStatus(checks.content);
  let contentDetail = checkCountLabel(
    checks.content,
    "registros com hash de conteúdo correspondente"
  );
  if (
    checks.content &&
    Number(checks.content.total) > 0 &&
    Number(checks.content.ok) === Number(checks.content.total) &&
    Number(checks.content.divergent) === 0
  ) {
    contentDetail =
      "Correspondência confirmada em " +
      formatNumber(checks.content.ok) +
      "/" +
      formatNumber(checks.content.total) +
      " registros";
  }
  appendIntegrityRow("Hashes de conteúdo", contentStatus, contentDetail);

  appendIntegrityRow(
    "Hashes dimensionais",
    checkStatus(checks.blocks),
    checkCountLabel(checks.blocks, "blocos dimensionais")
  );

  appendIntegrityRow(
    "Estado efetivo",
    checkStatus(checks.effective),
    checkCountLabel(checks.effective, "estados efetivos recalculados")
  );

  appendIntegrityRow(
    "Elegibilidade",
    checkStatus(checks.eligibility),
    checkCountLabel(checks.eligibility, "perfis de elegibilidade")
  );

  appendIntegrityRow(
    "Direitos agregados",
    checkStatus(checks.rights),
    checkCountLabel(checks.rights, "registros com direitos recalculados")
  );

  appendIntegrityRow(
    "Catálogo de fontes",
    checkStatus(checks.catalog),
    checkCountLabel(checks.catalog, "fontes com eligible_for_1a recalculado")
  );

  let manifestStatus = checkStatus(checks.manifest);
  if (manifestStatus === "verified" && unverifiedManifest.length) {
    manifestStatus = "warning";
  }
  let manifestDetail = checkCountLabel(checks.manifest, "arquivos do manifesto");
  if (unverifiedManifest.length) {
    manifestDetail +=
      " · " + formatNumber(unverifiedManifest.length) + " fora do manifesto";
  }
  appendIntegrityRow("Manifesto", manifestStatus, manifestDetail);

  const promptEntries = Object.keys(prompts).map((key) => prompts[key]);
  let promptStatus = "unverified";
  if (promptEntries.length) {
    promptStatus = promptEntries.every((entry) => entry && entry.loaded)
      ? "verified"
      : "divergence";
  }
  appendIntegrityRow(
    "Prompts canônicos",
    promptStatus,
    formatNumber(promptEntries.length) + " prompt(s) carregado(s)"
  );

  const statuses = [
    idStatus,
    contentStatus,
    checkStatus(checks.blocks),
    checkStatus(checks.effective),
    checkStatus(checks.eligibility),
    checkStatus(checks.rights),
    checkStatus(checks.catalog),
    manifestStatus,
    promptStatus
  ];

  let overall = "verified";
  if (statuses.indexOf("divergence") !== -1) {
    overall = "divergence";
  } else if (statuses.indexOf("warning") !== -1) {
    overall = "warning";
  } else if (statuses.indexOf("unverified") !== -1) {
    overall = "warning";
  }

  clearNode(els.integrity.overall);
  els.integrity.overall.appendChild(integrityBadge(overall));

  const divergentChecks = Object.keys(checks).filter(
    (key) => Number(checks[key] && checks[key].divergent) > 0
  ).length;
  let overallNote = "Todas as verificações disponíveis foram concluídas.";
  if (overall === "divergence") {
    overallNote =
      formatNumber(divergentChecks) +
      " verificação(ões) com divergência. O snapshot não deve ser tratado como íntegro.";
  } else if (overall === "warning") {
    overallNote =
      "Há verificações parciais ou não realizadas. Consulte os detalhes antes de concluir.";
  }
  if (health.degraded) {
    overallNote += " O snapshot está marcado como degradado.";
  }
  setText(els.integrity.overallNote, overallNote);

  renderIntegrityIssues(integrity);
  renderManifest(integrity);
}

function renderIntegrityIssues(integrity) {
  clearNode(els.integrity.warnings);
  const divergences = [];
  const warnings = integrity.warnings || [];
  const infos = integrity.infos || [];

  (integrity.divergent_dimensions || []).forEach((item) => {
    divergences.push(
      (item.example_id || "—") + " · " + humanize(item.dimension) + " (hash de bloco)"
    );
  });
  (integrity.divergent_effective || []).forEach((item) => {
    divergences.push(
      (item.example_id || "—") + " · " + humanize(item.dimension) + " (estado efetivo)"
    );
  });
  (integrity.divergent_eligibility || []).forEach((id) => {
    divergences.push(id + " (elegibilidade do exemplo)");
  });
  (integrity.divergent_rights || []).forEach((id) => {
    divergences.push(id + " (direitos agregados)");
  });
  (integrity.divergent_catalog || []).forEach((id) => {
    divergences.push(id + " (elegibilidade da fonte)");
  });

  if (!divergences.length && !warnings.length && !infos.length) {
    els.integrity.warnings.appendChild(
      createElement("p", {
        className: "empty-state",
        text: "Nenhum aviso ou divergência registrado."
      })
    );
    return;
  }

  if (divergences.length) {
    els.integrity.warnings.appendChild(createElement("h5", { text: "Divergências" }));
    const list = createElement("ul", { className: "file-list" });
    divergences.forEach((text) => list.appendChild(createElement("li", { text })));
    els.integrity.warnings.appendChild(list);
  }

  if (warnings.length) {
    els.integrity.warnings.appendChild(createElement("h5", { text: "Avisos" }));
    const list = createElement("ul", { className: "file-list" });
    warnings.forEach((issue) => {
      const location = [];
      if (issue.example_id) {
        location.push(issue.example_id);
      }
      if (issue.dimension) {
        location.push(humanize(issue.dimension));
      }
      const suffix = location.length ? " (" + location.join(" · ") + ")" : "";
      list.appendChild(
        createElement("li", {
          text: (issue.code || "aviso") + ": " + (issue.message || "") + suffix
        })
      );
    });
    els.integrity.warnings.appendChild(list);
  }

  if (infos.length) {
    els.integrity.warnings.appendChild(createElement("h5", { text: "Observações" }));
    const list = createElement("ul", { className: "file-list" });
    infos.forEach((issue) => {
      list.appendChild(
        createElement("li", {
          text: (issue.code || "observação") + ": " + (issue.message || "")
        })
      );
    });
    els.integrity.warnings.appendChild(list);
  }
}

function renderManifest(integrity) {
  clearNode(els.integrity.manifest);
  const unverified = integrity.manifest_unverified || [];
  const manifestCheck = integrity.checks && integrity.checks.manifest;

  if (!unverified.length) {
    els.integrity.manifest.appendChild(
      createElement("p", {
        className: "empty-state",
        text: manifestCheck
          ? "Todos os arquivos cobertos pelo manifesto foram verificados."
          : "Estado do manifesto indisponível na API."
      })
    );
    return;
  }

  els.integrity.manifest.appendChild(
    createElement("p", {
      className: "empty-state",
      text:
        formatNumber(unverified.length) +
        " arquivo(s) não cobertos pelo manifesto. Eles não devem ser apresentados como verificados."
    })
  );

  const details = document.createElement("details");
  details.className = "file-details";
  details.appendChild(
    createElement("summary", { text: "Ver caminhos não verificados" })
  );
  const list = createElement("ul", { className: "file-list" });
  unverified.forEach((path) => {
    list.appendChild(createElement("li", { text: path }));
  });
  details.appendChild(list);
  els.integrity.manifest.appendChild(details);
}

function reasonFrom(block, key) {
  const reasons = (block && block.reasons) || {};
  return Number(reasons[key]) || 0;
}

function renderPending() {
  const summary = state.data.summary;
  const integrity = state.data.integrity;
  const health = state.data.health;
  const items = [];

  const byDimension =
    (summary.reviews && summary.reviews.by_dimension) || {};
  const dimensions = Object.keys(byDimension)
    .map((key) => {
      const block = byDimension[key] || {};
      const effective = block.effective || {};
      return {
        label: block.label || humanize(key),
        count: Number(effective.needs_human) || 0
      };
    })
    .filter((row) => row.count > 0);
  if (dimensions.length) {
    items.push({
      title: "Dimensões com needs_human",
      detail: dimensions
        .map((row) => row.label + ": " + formatNumber(row.count))
        .join(" · "),
      count: dimensions.reduce((total, row) => total + row.count, 0),
      tone: "warning"
    });
  }

  const experimental =
    (summary.eligibility &&
      summary.eligibility.training &&
      summary.eligibility.training.experimental_1a) ||
    {};
  const validated =
    (summary.eligibility &&
      summary.eligibility.training &&
      summary.eligibility.training.validated) ||
    {};

  const needsHuman = reasonFrom(experimental, "needs_human");
  if (needsHuman) {
    items.push({
      title: "Exemplos com dimensões aguardando revisão humana",
      detail: "Contagem de exemplos com pelo menos uma dimensão needs_human.",
      count: needsHuman,
      tone: "warning"
    });
  }

  const humanPending = Number(summary.reviews && summary.reviews.human && summary.reviews.human.pending) || 0;
  if (humanPending) {
    items.push({
      title: "Revisões humanas dimensionais pendentes",
      detail: formatNumber(humanPending) + " blocos de dimensão ainda pendentes.",
      count: humanPending,
      tone: "info"
    });
  }

  const quarantineCount =
    Number(summary.quarantine && summary.quarantine.count) || 0;
  items.push({
    title: "Registros em quarentena",
    detail: quarantineCount
      ? "Conteúdo não confirmado; não deve ser tratado como validado."
      : "Nenhum registro em quarentena no snapshot.",
    count: quarantineCount,
    tone: quarantineCount ? "danger" : "success"
  });

  const rights = reasonFrom(experimental, "rights_not_cleared");
  if (rights) {
    items.push({
      title: "Direitos não liberados",
      detail: "Exemplos bloqueados por direitos ainda não liberados.",
      count: rights,
      tone: "warning"
    });
  }

  const riskTags = reasonFrom(experimental, "risk_tags_unresolved");
  if (riskTags) {
    items.push({
      title: "Risk tags não resolvidas",
      detail: "Exemplos com risk tags pendentes de resolução.",
      count: riskTags,
      tone: "warning"
    });
  }

  const notValidated = reasonFrom(validated, "review_not_human_validated");
  if (notValidated) {
    items.push({
      title: "Aguardando validação humana das dimensões",
      detail: "Perfil validado ainda bloqueado por revisão humana incompleta.",
      count: notValidated,
      tone: "info"
    });
  }

  const noDecision =
    Number(summary.publication_decision && summary.publication_decision.not_evaluated) || 0;
  if (noDecision) {
    items.push({
      title: "Sem decisão de publicação",
      detail: "Exemplos com publication_decision = not_evaluated.",
      count: noDecision,
      tone: "info"
    });
  }

  const missingSources =
    Number(summary.sources && summary.sources.used_missing_from_catalog) || 0;
  if (missingSources) {
    items.push({
      title: "Fontes usadas fora do catálogo",
      detail: "Fontes referenciadas por exemplos sem ficha no catálogo.",
      count: missingSources,
      tone: "warning"
    });
  }

  const checks = integrity.checks || {};
  const divergentChecks = Object.keys(checks).filter(
    (key) => Number(checks[key] && checks[key].divergent) > 0
  ).length;
  const warningCount = (integrity.warnings || []).length;
  const unverifiedManifest = (integrity.manifest_unverified || []).length;
  const degraded = Boolean(integrity.degraded || health.degraded);
  const integrityProblems = divergentChecks + warningCount + unverifiedManifest;
  items.push({
    title: "Problemas de integridade",
    detail:
      formatNumber(divergentChecks) +
      " check(s) com divergência · " +
      formatNumber(warningCount) +
      " aviso(s) · " +
      formatNumber(unverifiedManifest) +
      " arquivo(s) fora do manifesto" +
      (degraded ? " · snapshot degradado." : "."),
    count: integrityProblems,
    tone: divergentChecks ? "danger" : unverifiedManifest || warningCount ? "warning" : "success"
  });

  clearNode(els.pendingList);
  if (!items.length) {
    els.pendingList.appendChild(
      createElement("p", {
        className: "empty-state",
        text: "Nenhuma pendência registrada."
      })
    );
    return;
  }

  const list = createElement("ul", { className: "pending-list" });
  items.forEach((item) => {
    const node = createElement("li", {
      className: "pending-item pending-item--" + item.tone
    });
    const copy = createElement("div", { className: "pending-copy" });
    copy.appendChild(createElement("strong", { text: item.title }));
    copy.appendChild(createElement("p", { text: item.detail }));
    node.appendChild(copy);
    node.appendChild(
      createElement("span", {
        className: "pending-count",
        text: formatNumber(item.count)
      })
    );
    list.appendChild(node);
  });
  els.pendingList.appendChild(list);
}

function renderLoadError(error) {
  const message =
    error && error.message
      ? error.message
      : "Falha inesperada ao carregar os dados.";
  setAppState(
    state.hasData ? "Falha ao atualizar" : "Erro ao carregar",
    state.hasData ? "warning" : "danger"
  );
  showNotice({
    scope: "load",
    tone: "danger",
    title: state.hasData
      ? "Não foi possível atualizar o painel"
      : "Não foi possível carregar o painel",
    message: message,
    action: {
      label: "Tentar novamente",
      onClick: () => {
        loadDashboard();
      }
    },
    dismissible: state.hasData
  });
}

async function loadDashboard() {
  if (state.loading) {
    return false;
  }
  state.loading = true;
  setBusy(true);
  try {
    const data = await fetchDashboard();
    state.data = data;
    state.hasData = true;
    state.lastSuccessfulLoad = data.health.loaded_at || null;
    renderAll();
    removeNotices("load");
    if (!state.reloading && !state.cooldownTimer) {
      setReloadUi(false, 0);
    }
    return true;
  } catch (error) {
    renderLoadError(error);
    return false;
  } finally {
    state.loading = false;
    setBusy(false);
  }
}

function describeReloadError(error) {
  const last = state.lastSuccessfulLoad
    ? " Última carga bem-sucedida: " + formatDateTimeLong(state.lastSuccessfulLoad) + "."
    : "";

  if (error && error.status === 409) {
    return {
      tone: "warning",
      title: "Recarga já em andamento",
      message:
        "Outra recarga está em andamento. Os indicadores atuais foram mantidos." +
        last
    };
  }
  if (error && error.status === 429) {
    const seconds = Math.max(1, Math.ceil(Number(error.retryAfter) || 1));
    return {
      tone: "warning",
      title: "Aguarde para recarregar",
      message:
        "O cooldown de recarga está ativo. Tente novamente em " +
        seconds +
        "s. Os indicadores atuais foram mantidos." +
        last,
      cooldown: seconds
    };
  }
  if (error && error.status === 422) {
    const issues =
      error.details && Array.isArray(error.details.errors)
        ? error.details.errors
            .slice(0, 3)
            .map((issue) => issue.message || issue.code)
            .filter((value) => Boolean(value))
        : [];
    return {
      tone: "danger",
      title: "Validação global falhou",
      message:
        "A recarga foi recusada e o snapshot anterior foi mantido." +
        last,
      details: issues
    };
  }
  if (error && error.status === 403) {
    return {
      tone: "danger",
      title: "Recarga não autorizada",
      message:
        "A API recusou a solicitação de recarga (" +
        (error.code || "sem código") +
        "). Os indicadores atuais foram mantidos." +
        last
    };
  }
  if (error && error.status === 500) {
    return {
      tone: "danger",
      title: "Erro inesperado na recarga",
      message:
        "A recarga falhou e o snapshot anterior foi mantido." + last
    };
  }
  return {
    tone: "danger",
    title: "Não foi possível recarregar",
    message:
      (error && error.message ? error.message : "Falha ao recarregar.") +
      " Os indicadores atuais foram mantidos." +
      last
  };
}

function startCooldown(seconds) {
  const button = els.reloadButton;
  const label = button ? button.querySelector(".button-label") : null;
  if (!button || !label) {
    return;
  }
  let remaining = Math.max(1, Math.ceil(seconds));
  button.disabled = true;
  label.textContent = "Aguarde " + remaining + "s";

  if (state.cooldownTimer) {
    clearInterval(state.cooldownTimer);
  }
  state.cooldownTimer = setInterval(() => {
    remaining -= 1;
    if (remaining <= 0) {
      clearInterval(state.cooldownTimer);
      state.cooldownTimer = null;
      button.disabled = !state.hasData;
      label.textContent = "Recarregar dados";
      return;
    }
    label.textContent = "Aguarde " + remaining + "s";
  }, 1000);
}

function setReloadUi(reloading, cooldownSeconds) {
  const button = els.reloadButton;
  if (!button) {
    return;
  }
  const label = button.querySelector(".button-label");
  if (state.cooldownTimer) {
    clearInterval(state.cooldownTimer);
    state.cooldownTimer = null;
  }

  if (reloading) {
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    if (label) {
      label.textContent = "Recarregando…";
    }
    setAppState("Recarregando…", "info");
    return;
  }

  button.removeAttribute("aria-busy");
  if (cooldownSeconds && cooldownSeconds > 0) {
    startCooldown(cooldownSeconds);
    return;
  }
  button.disabled = !state.hasData;
  if (label) {
    label.textContent = "Recarregar dados";
  }
}

async function handleReload() {
  if (state.reloading) {
    return;
  }
  state.reloading = true;
  state.cooldown = 0;
  let failure = null;
  let refreshFailed = false;
  removeNotices("reload");
  setReloadUi(true);

  try {
    const tokenPayload = await fetchJson("/api/reload-token");
    const token = tokenPayload.data && tokenPayload.data.token;
    if (!token) {
      throw new UiError("A API não retornou o token de recarga.", 0, "missing_token");
    }

    const reloadPayload = await fetchJson("/api/reload", {
      method: "POST",
      headers: { "X-AgroEco-Reload": token }
    });
    const snapshotId = reloadPayload.data && reloadPayload.data.snapshot_id;

    const refreshed = await loadDashboard();
    if (refreshed) {
      showNotice({
        scope: "reload",
        tone: "success",
        title: "Recarga concluída",
        message:
          "Snapshot #" + snapshotId + " publicado e indicadores atualizados."
      });
      refreshActiveRouteView();
    } else {
      refreshFailed = true;
      showNotice({
        scope: "reload",
        tone: "warning",
        title: "Recarga concluída com aviso",
        message:
          "O snapshot #" +
          snapshotId +
          " foi publicado, mas os indicadores não puderam ser atualizados agora. " +
          "Os valores anteriores continuam visíveis."
      });
    }
  } catch (error) {
    failure = describeReloadError(error);
    failure.reloadMeta = error && error.reloadMeta ? error.reloadMeta : null;
    showNotice({
      scope: "reload",
      tone: failure.tone,
      title: failure.title,
      message: failure.message,
      details: failure.details
    });
    state.cooldown = failure.cooldown || 0;
  } finally {
    state.reloading = false;
    setReloadUi(false, state.cooldown || 0);
    if (failure) {
      if (failure.reloadMeta && failure.reloadMeta.status === "failed") {
        setText(els.metaReload, reloadMetaText(failure.reloadMeta));
      }
      setAppState(
        failure.tone === "danger" ? "Falha na recarga" : "Recarga não concluída",
        failure.tone === "danger" ? "danger" : "warning"
      );
    } else if (refreshFailed) {
      setAppState("Dados desatualizados", "warning");
    } else if (state.data) {
      renderHeader();
    }
  }
}

/* -------------------------------------------------------------- fontes */

function normalizeSourceSortField(value) {
  return SOURCE_SORT_FIELDS.indexOf(value) === -1 ? "source_id" : value;
}

function readSourceListState(params) {
  const listState = {
    q: (params.get("q") || "").trim(),
    filters: {},
    sort: normalizeSourceSortField(params.get("sort")),
    order: params.get("order") === "desc" ? "desc" : "asc",
    limit: normalizePageSize(params.get("limit")),
    offset: Math.max(0, toInteger(params.get("offset"), 0))
  };
  SOURCE_FILTER_KEYS.forEach((key) => {
    if (key === "q") {
      return;
    }
    const value = params.get(key);
    if (value !== null && value !== "") {
      listState.filters[key] = value;
    }
  });
  return listState;
}

function buildSourceApiParams(listState) {
  const params = new URLSearchParams();
  if (listState.q) {
    params.set("q", listState.q);
  }
  Object.keys(listState.filters).forEach((key) => {
    const value = listState.filters[key];
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, value);
    }
  });
  params.set("sort", listState.sort);
  params.set("order", listState.order);
  params.set("limit", String(listState.limit));
  params.set("offset", String(listState.offset));
  return params;
}

function buildSourceListUrl(listState) {
  const params = new URLSearchParams();
  if (listState.q) {
    params.set("q", listState.q);
  }
  Object.keys(listState.filters).forEach((key) => {
    const value = listState.filters[key];
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, value);
    }
  });
  if (listState.sort !== "source_id") {
    params.set("sort", listState.sort);
  }
  if (listState.order !== "asc") {
    params.set("order", listState.order);
  }
  if (listState.limit !== DEFAULT_PAGE_SIZE) {
    params.set("limit", String(listState.limit));
  }
  if (listState.offset > 0) {
    params.set("offset", String(listState.offset));
  }
  const query = params.toString();
  return "/fontes" + (query ? "?" + query : "");
}

function sourceDetailUrl(sourceId, listState) {
  const params = buildSourceListUrl(listState).split("?")[1] || "";
  return "/fontes/" + encodeURIComponent(sourceId) + (params ? "?" + params : "");
}

function fetchSourceList(listState) {
  const params = buildSourceApiParams(listState);
  return fetchJson("/api/sources?" + params.toString());
}

function resetSourceReference() {
  sourcesState.reference = null;
  sourcesState.referencePromise = null;
  sourcesState.referenceError = null;
}

function ensureSourceReference(force) {
  if (!force && sourcesState.reference) {
    return Promise.resolve(sourcesState.reference);
  }
  if (!force && sourcesState.referencePromise) {
    return sourcesState.referencePromise;
  }
  sourcesState.referenceError = null;
  const params = new URLSearchParams();
  params.set("limit", String(REFERENCE_LIMIT));
  params.set("sort", "source_id");
  params.set("order", "asc");
  sourcesState.referencePromise = fetchJson("/api/sources?" + params.toString())
    .then((payload) => {
      sourcesState.reference = {
        items: payload.data.items || [],
        total: Number(payload.data.total) || 0
      };
      sourcesState.referencePromise = null;
      return sourcesState.reference;
    })
    .catch((error) => {
      sourcesState.referencePromise = null;
      sourcesState.referenceError = error;
      throw error;
    });
  return sourcesState.referencePromise;
}

function sourceBooleanLabel(value, trueLabel, falseLabel) {
  if (value === "true") {
    return trueLabel;
  }
  if (value === "false") {
    return falseLabel;
  }
  return humanize(value);
}

function sourceEligibilityLabel(value) {
  return sourceBooleanLabel(value, "Elegível para 1A", "Não elegível para 1A");
}

function sourceUseLabel(value) {
  return sourceBooleanLabel(value, "Utilizada no piloto", "Não utilizada no piloto");
}

function buildSourceFilterDefinitions(items) {
  const values = {
    source_type: [],
    rights_status: [],
    eligible_for_1a: [],
    used_by_pilot: [],
    institution: [],
    language: [],
    topic: []
  };
  items.forEach((item) => {
    values.source_type.push(item.source_type);
    values.rights_status.push(item.rights_status);
    if (item.eligible_for_1a !== undefined && item.eligible_for_1a !== null) {
      values.eligible_for_1a.push(String(item.eligible_for_1a));
    }
    if (item.used_by_pilot !== undefined && item.used_by_pilot !== null) {
      values.used_by_pilot.push(String(item.used_by_pilot));
    }
    values.institution.push(item.institution);
    values.language.push(item.language);
    (item.topics || []).forEach((topic) => values.topic.push(topic));
  });
  return [
    {
      key: "source_type",
      label: "Tipo",
      values: sortedValues(values.source_type, sourceTypeLabel),
      labeler: sourceTypeLabel
    },
    {
      key: "rights_status",
      label: "Direitos",
      values: sortedValues(values.rights_status, rightsStatusLabel),
      labeler: rightsStatusLabel
    },
    {
      key: "eligible_for_1a",
      label: "Elegibilidade 1A",
      values: sortedValues(values.eligible_for_1a, sourceEligibilityLabel),
      labeler: sourceEligibilityLabel
    },
    {
      key: "used_by_pilot",
      label: "Uso no piloto",
      values: sortedValues(values.used_by_pilot, sourceUseLabel),
      labeler: sourceUseLabel
    },
    {
      key: "institution",
      label: "Instituição",
      values: sortedValues(values.institution, String),
      labeler: (value) => String(value)
    },
    {
      key: "language",
      label: "Idioma",
      values: sortedValues(values.language, String),
      labeler: (value) => String(value)
    },
    {
      key: "topic",
      label: "Tópico",
      values: sortedValues(values.topic, String),
      labeler: (value) => String(value)
    }
  ];
}

function updateSourceFilterCount(listState) {
  let count = listState.q ? 1 : 0;
  Object.keys(listState.filters).forEach((key) => {
    if (listState.filters[key]) {
      count += 1;
    }
  });
  setText(els.sourceCatalog.filterCount, count ? count + " ativo(s)" : "0 ativos");
}

function renderSourceFilterFields(listState) {
  if (!els.sourceCatalog.filters) {
    return;
  }
  const items = (sourcesState.reference && sourcesState.reference.items) || [];
  const definitions = buildSourceFilterDefinitions(items);
  clearNode(els.sourceCatalog.filters);

  if (!items.length) {
    els.sourceCatalog.filters.appendChild(
      createElement("p", {
        className: "empty-state",
        text: "Opções de filtro indisponíveis enquanto o catálogo não for carregado."
      })
    );
    return;
  }

  definitions.forEach((definition) => {
    const field = createElement("label", {
      className: "field",
      attrs: { for: "source-filter-" + definition.key }
    });
    field.appendChild(createElement("span", { className: "field-label", text: definition.label }));
    const select = createElement("select", {
      attrs: { id: "source-filter-" + definition.key, name: definition.key }
    });
    select.appendChild(createElement("option", { text: "Todos", attrs: { value: "" } }));
    const options = definition.values.slice();
    const current = listState.filters[definition.key];
    if (current && options.indexOf(current) === -1) {
      options.push(current);
    }
    options.forEach((value) => {
      select.appendChild(
        createElement("option", {
          text: definition.labeler(value),
          attrs: { value: String(value) }
        })
      );
    });
    select.value = current || "";
    select.addEventListener("change", () => {
      const next = currentSourceFormState();
      next.offset = 0;
      navigateSourceListState(next);
    });
    field.appendChild(select);
    els.sourceCatalog.filters.appendChild(field);
  });
}

function currentSourceFormState() {
  const base = sourcesState.listState || readSourceListState(state.route.params);
  const next = {
    q: els.sourceCatalog.search ? els.sourceCatalog.search.value.trim() : base.q,
    filters: Object.assign({}, base.filters),
    sort: els.sourceCatalog.sort
      ? normalizeSourceSortField(els.sourceCatalog.sort.value)
      : base.sort,
    order:
      els.sourceCatalog.order && els.sourceCatalog.order.value === "desc" ? "desc" : "asc",
    limit: els.sourceCatalog.pageSize
      ? normalizePageSize(els.sourceCatalog.pageSize.value)
      : base.limit,
    offset: base.offset
  };
  SOURCE_FILTER_KEYS.forEach((key) => {
    if (key === "q") {
      return;
    }
    const field = document.getElementById("source-filter-" + key);
    if (!field) {
      return;
    }
    if (field.value) {
      next.filters[key] = field.value;
    } else {
      delete next.filters[key];
    }
  });
  return next;
}

function navigateSourceListState(listState) {
  history.pushState({}, "", buildSourceListUrl(listState));
  renderRoute({ scroll: false });
}

function applySourceFilters(resetOffset) {
  const next = currentSourceFormState();
  if (resetOffset !== false) {
    next.offset = 0;
  }
  navigateSourceListState(next);
}

function setSourcesLoading(isLoading) {
  sourcesState.loading = Boolean(isLoading);
  if (els.views.sources) {
    els.views.sources.setAttribute("aria-busy", isLoading ? "true" : "false");
  }
  if (els.sourceCatalog.apply) {
    els.sourceCatalog.apply.disabled = Boolean(isLoading);
  }
  if (els.sourceCatalog.searchButton) {
    els.sourceCatalog.searchButton.disabled = Boolean(isLoading);
  }
  if (isLoading) {
    setStatusMessage(els.sourceCatalog.status, {
      tone: "info",
      title: "Carregando fontes",
      message: "Consultando o catálogo no snapshot em memória."
    });
  }
}

function syncSourceControls(listState) {
  if (els.sourceCatalog.search) {
    els.sourceCatalog.search.value = listState.q;
  }
  if (els.sourceCatalog.sort) {
    els.sourceCatalog.sort.value = normalizeSourceSortField(listState.sort);
  }
  if (els.sourceCatalog.order) {
    els.sourceCatalog.order.value = listState.order;
  }
  if (els.sourceCatalog.pageSize) {
    els.sourceCatalog.pageSize.value = String(listState.limit);
  }
  renderSourceFilterFields(listState);
  updateSourceFilterCount(listState);
}

function renderSourceIndicators() {
  if (!els.sourceCatalog.indicators) {
    return;
  }
  clearNode(els.sourceCatalog.indicators);
  const summary = sourcesState.summary && sourcesState.summary.sources;
  const metrics = [
    { label: "Fontes no catálogo", key: "catalog_total", note: "Registros no catálogo" },
    { label: "Usadas no piloto", key: "used_by_pilot", note: "Ao menos um exemplo" },
    { label: "Não utilizadas", key: "unused", note: "Sem uso no piloto" },
    { label: "Elegíveis para 1A", key: "eligible_for_1a", note: "Elegibilidade da fonte" },
    { label: "Não elegíveis para 1A", key: "ineligible_for_1a", note: "Elegibilidade da fonte" }
  ];
  metrics.forEach((metric) => {
    const card = createElement("div", { className: "metric" });
    card.appendChild(createElement("span", { className: "metric-label", text: metric.label }));
    card.appendChild(
      createElement("strong", {
        className: "metric-value",
        text: summary ? formatNumber(Number(summary[metric.key]) || 0) : "—"
      })
    );
    card.appendChild(createElement("span", { className: "metric-note", text: metric.note }));
    els.sourceCatalog.indicators.appendChild(card);
  });

  let note =
    "Contagens retornadas por /api/summary. A elegibilidade da fonte não significa elegibilidade automática dos exemplos que a utilizam.";
  if (sourcesState.summaryError) {
    note =
      "Não foi possível carregar os indicadores do catálogo: " +
      (sourcesState.summaryError.message || "falha na consulta") +
      ". A lista abaixo continua disponível.";
  } else if (
    sourcesState.reference &&
    sourcesState.reference.total > (sourcesState.reference.items || []).length
  ) {
    note +=
      " As opções de filtro usam a amostra de " +
      formatNumber((sourcesState.reference.items || []).length) +
      " fontes retornada pela API.";
  }
  setText(els.sourceCatalog.indicatorsNote, note);
}

function sourceEligibilityBadge(item, compact) {
  let badge;
  if (item && item.eligible_for_1a === true) {
    badge = smallBadge(compact ? "Elegível" : "Elegível para 1A", "success");
    badge.title = "Elegível para 1A";
  } else if (item && item.eligible_for_1a === false) {
    badge = smallBadge(compact ? "Não elegível" : "Não elegível para 1A", "unverified");
    badge.title = "Não elegível para 1A";
  } else {
    badge = smallBadge("Não informado", "unverified");
  }
  return badge;
}

function sourceUsageBadge(item, compact) {
  let badge;
  if (item && item.used_by_pilot === true) {
    badge = smallBadge(compact ? "Utilizada" : "Utilizada no piloto", "info");
    badge.title = "Utilizada no piloto";
  } else {
    badge = smallBadge("Não utilizada", "neutral");
  }
  return badge;
}

function sourceRightsBadge(source) {
  const label = source.rights_status ? rightsStatusLabel(source.rights_status) : "—";
  return smallBadge(label, rightsTone(source.rights_status));
}

function renderSourcesTable(listState) {
  const tbody = els.sourceCatalog.tbody;
  clearNode(tbody);
  const items = sourcesState.items || [];

  if (!items.length) {
    const row = createElement("tr");
    const cell = createElement("td", {
      className: "table-empty",
      attrs: { colspan: "8" }
    });
    const empty = createElement("div", { className: "empty-state-block" });
    empty.appendChild(
      createElement("p", {
        text:
          sourcesState.total === 0
            ? "Nenhuma fonte corresponde à busca e aos filtros atuais."
            : "Nenhuma fonte retornada nesta página."
      })
    );
    empty.appendChild(
      actionButton("Limpar busca e filtros", () => {
        if (els.sourceCatalog.search) {
          els.sourceCatalog.search.value = "";
        }
        navigateSourceListState({
          q: "",
          filters: {},
          sort: listState.sort,
          order: listState.order,
          limit: listState.limit,
          offset: 0
        });
      })
    );
    cell.appendChild(empty);
    row.appendChild(cell);
    tbody.appendChild(row);
    return;
  }

  items.forEach((item) => {
    const href = sourceDetailUrl(item.source_id, listState);
    const row = createElement("tr", {
      className: "source-row",
      attrs: {
        tabindex: "0",
        id: "fonte-" + item.source_id,
        "aria-label": "Abrir a ficha da fonte " + item.source_id
      }
    });
    row.setAttribute("data-href", href);
    row.addEventListener("click", (event) => {
      if (event.target && typeof event.target.closest === "function" && event.target.closest("a")) {
        return;
      }
      navigateTo(href);
    });
    row.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        navigateTo(href);
      }
    });

    const idCell = createElement("td", { className: "cell-id" });
    idCell.appendChild(
      createElement("a", {
        className: "row-link",
        text: item.source_id || "—",
        attrs: { href, "data-internal": "" }
      })
    );
    row.appendChild(idCell);

    const titleCell = createElement("td", { className: "source-title-cell" });
    titleCell.appendChild(
      createElement("a", {
        className: "row-link source-title-link",
        text: item.title || "Título não informado",
        attrs: { href, "data-internal": "" }
      })
    );
    row.appendChild(titleCell);

    row.appendChild(createElement("td", { text: item.source_type ? sourceTypeLabel(item.source_type) : "—" }));
    row.appendChild(
      createElement("td", {
        className: "cell-clip",
        text: item.institution || item.authors || "—"
      })
    );
    row.appendChild(
      createElement("td", { className: "cell-year", text: item.year === undefined || item.year === null ? "—" : item.year })
    );

    const rightsCell = createElement("td");
    rightsCell.appendChild(sourceRightsBadge(item));
    row.appendChild(rightsCell);

    const eligibleCell = createElement("td");
    eligibleCell.appendChild(sourceEligibilityBadge(item, true));
    row.appendChild(eligibleCell);

    const usedCell = createElement("td");
    usedCell.appendChild(sourceUsageBadge(item, true));
    if (Number(item.related_examples_count) > 0) {
      usedCell.appendChild(
        createElement("span", {
          className: "cell-subnote",
          text: formatNumber(Number(item.related_examples_count)) + " exemplo(s)"
        })
      );
    }
    row.appendChild(usedCell);

    tbody.appendChild(row);
  });
}

function updateSourcesChrome(listState) {
  const total = Number(sourcesState.total) || 0;
  const items = sourcesState.items || [];
  const start = items.length ? listState.offset + 1 : 0;
  const end = listState.offset + items.length;
  if (total) {
    setText(
      els.sourceCatalog.count,
      "Mostrando " +
        formatNumber(start) +
        "–" +
        formatNumber(end) +
        " de " +
        formatNumber(total) +
        (total === 1 ? " fonte" : " fontes")
    );
  } else {
    setText(els.sourceCatalog.count, "Nenhuma fonte encontrada");
  }
  const totalPages = total ? Math.ceil(total / listState.limit) : 0;
  const currentPage = totalPages ? Math.floor(listState.offset / listState.limit) + 1 : 0;
  setText(
    els.sourceCatalog.pageLabel,
    totalPages ? "Página " + formatNumber(currentPage) + " de " + formatNumber(totalPages) : ""
  );
  const snapshot =
    sourcesState.snapshotId || (state.data && state.data.health && state.data.health.snapshot_id);
  const catalogTotal =
    sourcesState.summary && sourcesState.summary.sources
      ? Number(sourcesState.summary.sources.catalog_total)
      : null;
  const stampParts = [];
  if (snapshot) {
    stampParts.push("Snapshot #" + snapshot);
  }
  if (Number.isFinite(catalogTotal) && catalogTotal >= 0) {
    stampParts.push(
      formatNumber(catalogTotal) + (catalogTotal === 1 ? " fonte no catálogo" : " fontes no catálogo")
    );
  } else {
    stampParts.push(formatNumber(total) + (total === 1 ? " resultado" : " resultados"));
  }
  setText(els.sourceCatalog.stamp, stampParts.join(" · "));
  updateSourceFilterCount(listState);

  const headerMap = {
    source_id: "source-th-id",
    title: "source-th-title",
    source_type: "source-th-type",
    institution: "source-th-institution",
    year: "source-th-year",
    rights_status: "source-th-rights",
    eligible_for_1a: "source-th-eligible",
    used_by_pilot: "source-th-used"
  };
  Object.keys(headerMap).forEach((field) => {
    const cell = document.getElementById(headerMap[field]);
    if (!cell) {
      return;
    }
    if (listState.sort === field) {
      cell.setAttribute("aria-sort", listState.order === "desc" ? "descending" : "ascending");
    } else {
      cell.setAttribute("aria-sort", "none");
    }
    const button = cell.querySelector(".sort-button");
    if (button) {
      button.classList.toggle("sort-button--active", listState.sort === field);
      button.title =
        listState.sort === field
          ? "Ordenação atual; clique para inverter"
          : "Ordenar por " + button.textContent;
    }
  });
}

function renderSourcePagination(listState) {
  const container = els.sourceCatalog.pagination;
  clearNode(container);
  const total = Number(sourcesState.total) || 0;
  if (!total) {
    return;
  }
  const totalPages = Math.ceil(total / listState.limit);
  const currentPage = Math.floor(listState.offset / listState.limit) + 1;
  if (totalPages <= 1) {
    container.appendChild(createElement("span", { className: "pagination-info", text: "Página única" }));
    return;
  }

  const previous = createElement("button", {
    className: "button button--small button--quiet",
    text: "← Anterior",
    attrs: { type: "button" }
  });
  previous.disabled = currentPage <= 1;
  previous.addEventListener("click", () => {
    navigateSourceListState(
      Object.assign({}, listState, { offset: Math.max(0, listState.offset - listState.limit) })
    );
  });
  container.appendChild(previous);

  const pages = [];
  if (totalPages <= 7) {
    for (let page = 1; page <= totalPages; page += 1) {
      pages.push(page);
    }
  } else {
    pages.push(1);
    if (currentPage > 4) {
      pages.push("…");
    }
    const from = Math.max(2, currentPage - 1);
    const to = Math.min(totalPages - 1, currentPage + 1);
    for (let page = from; page <= to; page += 1) {
      pages.push(page);
    }
    if (currentPage < totalPages - 3) {
      pages.push("…");
    }
    pages.push(totalPages);
  }

  pages.forEach((page) => {
    if (page === "…") {
      container.appendChild(createElement("span", { className: "pagination-ellipsis", text: "…" }));
      return;
    }
    const button = createElement("button", {
      className:
        "button button--small " +
        (page === currentPage ? "button--primary pagination-current" : "button--quiet"),
      text: String(page),
      attrs: { type: "button", "aria-label": "Página " + page }
    });
    if (page === currentPage) {
      button.setAttribute("aria-current", "page");
    }
    button.addEventListener("click", () => {
      navigateSourceListState(
        Object.assign({}, listState, { offset: (page - 1) * listState.limit })
      );
    });
    container.appendChild(button);
  });

  const next = createElement("button", {
    className: "button button--small button--quiet",
    text: "Próxima →",
    attrs: { type: "button" }
  });
  next.disabled = currentPage >= totalPages;
  next.addEventListener("click", () => {
    navigateSourceListState(
      Object.assign({}, listState, { offset: listState.offset + listState.limit })
    );
  });
  container.appendChild(next);
}

function focusSourceListHash() {
  let hash = "";
  try {
    hash = window.location.hash ? decodeURIComponent(window.location.hash.slice(1)) : "";
  } catch (error) {
    hash = "";
  }
  if (!hash) {
    return;
  }
  const row = document.getElementById(hash);
  if (!row) {
    return;
  }
  row.classList.add("source-row--highlight");
  try {
    row.focus({ preventScroll: true });
    row.scrollIntoView({ block: "center" });
  } catch (error) {
    // Navegadores sem opções de foco mantêm o comportamento padrão.
  }
}

function renderSourceListError(error) {
  sourcesState.items = [];
  sourcesState.total = 0;
  if (els.sourceCatalog.tbody) {
    clearNode(els.sourceCatalog.tbody);
  }
  if (els.sourceCatalog.pagination) {
    clearNode(els.sourceCatalog.pagination);
  }
  setText(els.sourceCatalog.count, "Consulta não concluída");
  setText(els.sourceCatalog.pageLabel, "");
  setText(
    els.sourceCatalog.stamp,
    error && error.status === 400 ? "Filtros recusados pela API" : "Falha ao consultar fontes"
  );
  const isQueryError = error && error.status === 400;
  setStatusMessage(els.sourceCatalog.status, {
    tone: "danger",
    title: isQueryError ? "A API recusou a consulta" : "Não foi possível consultar as fontes",
    message: error && error.message ? error.message : "Falha inesperada na consulta.",
    action: {
      label: "Tentar novamente",
      onClick: () => loadSourcesView()
    }
  });
}

async function loadSourcesView() {
  const listState = readSourceListState(state.route.params);
  sourcesState.listState = listState;
  syncSourceControls(listState);
  const requestId = sourcesState.requestId + 1;
  sourcesState.requestId = requestId;
  setSourcesLoading(true);

  const results = await Promise.allSettled([
    ensureSourceReference(false),
    fetchSourceList(listState),
    fetchJson("/api/summary")
  ]);
  if (requestId !== sourcesState.requestId) {
    return;
  }
  setSourcesLoading(false);

  const referenceResult = results[0];
  if (referenceResult.status === "rejected") {
    sourcesState.referenceError = referenceResult.reason;
  }
  const summaryResult = results[2];
  if (summaryResult.status === "fulfilled") {
    sourcesState.summary = summaryResult.value.data;
    sourcesState.summaryError = null;
  } else {
    sourcesState.summaryError = summaryResult.reason;
  }
  renderSourceFilterFields(listState);
  renderSourceIndicators();

  const listResult = results[1];
  if (listResult.status === "rejected") {
    sourcesState.error = listResult.reason;
    renderSourceListError(listResult.reason);
    return;
  }

  sourcesState.error = null;
  sourcesState.items = listResult.value.data.items || [];
  sourcesState.total = Number(listResult.value.data.total) || 0;
  sourcesState.snapshotId =
    (listResult.value.meta && listResult.value.meta.snapshot_id) || sourcesState.snapshotId;
  clearStatusMessage(els.sourceCatalog.status);
  renderSourcesTable(listState);
  renderSourcePagination(listState);
  updateSourcesChrome(listState);
  focusSourceListHash();
}

/* ------------------------------------------------------------------ rotas */

function parseRoute() {
  const path = window.location.pathname;
  const params = new URLSearchParams(window.location.search);
  if (path === "/exemplos" || path === "/exemplos/") {
    return { name: "examples", exampleId: null, params };
  }
  const match = /^\/exemplos\/([^/]+)\/?$/.exec(path);
  if (match) {
    let identifier = match[1];
    try {
      identifier = decodeURIComponent(identifier);
    } catch (error) {
      identifier = match[1];
    }
    return { name: "example", exampleId: identifier, params };
  }
  if (path === "/fontes" || path === "/fontes/") {
    return { name: "sources", exampleId: null, params };
  }
  const sourceMatch = /^\/fontes\/([^/]+)\/?$/.exec(path);
  if (sourceMatch) {
    let identifier = sourceMatch[1];
    try {
      identifier = decodeURIComponent(identifier);
    } catch (error) {
      identifier = sourceMatch[1];
    }
    return { name: "source", exampleId: null, sourceId: identifier, params };
  }
  if (path === "/integridade" || path === "/integridade/") {
    return { name: "integrity", exampleId: null, params };
  }
  return { name: "overview", exampleId: null, params };
}

function setActiveNav(name) {
  const items = [els.nav.overview, els.nav.examples, els.nav.sources, els.nav.integrity];
  items.forEach((item) => {
    if (!item) {
      return;
    }
    const active = item.getAttribute("data-nav") === name;
    item.classList.toggle("nav-item--active", active);
    if (active) {
      item.setAttribute("aria-current", "page");
    } else {
      item.removeAttribute("aria-current");
    }
  });
}

function showView(name) {
  Object.keys(els.views).forEach((key) => {
    const view = els.views[key];
    if (view) {
      view.hidden = key !== name;
    }
  });
}

function scrollPageTop() {
  try {
    window.scrollTo({ top: 0, behavior: "auto" });
  } catch (error) {
    window.scrollTo(0, 0);
  }
}

function renderRoute(options) {
  const settings = options || {};
  const route = parseRoute();
  state.route = route;
  showView(route.name);
  document.body.setAttribute("data-view", route.name);

  if (route.name === "example") {
    setActiveNav("examples");
    document.title = "AgroEco Curator — " + route.exampleId;
    loadExampleDetail(route.exampleId, route.params);
  } else if (route.name === "examples") {
    setActiveNav("examples");
    document.title = "AgroEco Curator — Exemplos";
    loadExamplesView();
  } else if (route.name === "source") {
    setActiveNav("sources");
    document.title = "AgroEco Curator — Fonte " + route.sourceId;
    loadSourceDetail(route.sourceId, route.params);
  } else if (route.name === "sources") {
    setActiveNav("sources");
    document.title = "AgroEco Curator — Fontes";
    loadSourcesView();
  } else if (route.name === "integrity") {
    setActiveNav("integrity");
    document.title = "AgroEco Curator — Integridade";
    loadIntegrityView();
  } else {
    setActiveNav("overview");
    document.title = "AgroEco Curator — Visão geral";
    if (!state.hasData && !state.loading) {
      loadDashboard();
    }
  }

  if (settings.scroll !== false) {
    scrollPageTop();
  }
}

function navigateTo(url) {
  history.pushState({}, "", url);
  renderRoute({ scroll: true });
}

function handleInternalLink(event) {
  if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
    return;
  }
  const target = event.target;
  if (!target || typeof target.closest !== "function") {
    return;
  }
  const anchor = target.closest("a[data-internal]");
  if (!anchor) {
    return;
  }
  const href = anchor.getAttribute("href");
  if (!href || href.charAt(0) === "#") {
    return;
  }
  event.preventDefault();
  navigateTo(href);
}

/* --------------------------------------------------------------- lista */

const PAGE_SIZES = [10, 25, 50];

function normalizePageSize(value) {
  const parsed = toInteger(value, DEFAULT_PAGE_SIZE);
  return PAGE_SIZES.indexOf(parsed) === -1 ? DEFAULT_PAGE_SIZE : parsed;
}

function normalizeSortField(value) {
  if (!els.examples.sort) {
    return "example_id";
  }
  const options = Array.prototype.slice.call(els.examples.sort.options);
  return options.some((option) => option.value === value) ? value : "example_id";
}

function readListState(params) {
  const listState = {
    q: (params.get("q") || "").trim(),
    filters: {},
    sort: normalizeSortField(params.get("sort")),
    order: params.get("order") === "desc" ? "desc" : "asc",
    limit: normalizePageSize(params.get("limit")),
    offset: Math.max(0, toInteger(params.get("offset"), 0))
  };
  LIST_FILTER_KEYS.forEach((key) => {
    if (key === "q") {
      return;
    }
    const value = params.get(key);
    if (value !== null && value !== "") {
      listState.filters[key] = value;
    }
  });
  return listState;
}

function buildApiListParams(listState) {
  const params = new URLSearchParams();
  if (listState.q) {
    params.set("q", listState.q);
  }
  Object.keys(listState.filters).forEach((key) => {
    const value = listState.filters[key];
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, value);
    }
  });
  params.set("sort", listState.sort);
  params.set("order", listState.order);
  params.set("limit", String(listState.limit));
  params.set("offset", String(listState.offset));
  return params;
}

function buildListUrl(listState, hash) {
  const params = new URLSearchParams();
  if (listState.q) {
    params.set("q", listState.q);
  }
  Object.keys(listState.filters).forEach((key) => {
    const value = listState.filters[key];
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, value);
    }
  });
  if (listState.sort !== "example_id") {
    params.set("sort", listState.sort);
  }
  if (listState.order !== "asc") {
    params.set("order", listState.order);
  }
  if (listState.limit !== DEFAULT_PAGE_SIZE) {
    params.set("limit", String(listState.limit));
  }
  if (listState.offset > 0) {
    params.set("offset", String(listState.offset));
  }
  const query = params.toString();
  return "/exemplos" + (query ? "?" + query : "") + (hash ? "#" + hash : "");
}

function detailUrl(exampleId, listState) {
  const params = buildListUrl(listState).split("#")[0].split("?")[1] || "";
  return "/exemplos/" + encodeURIComponent(exampleId) + (params ? "?" + params : "");
}

async function fetchExampleList(listState) {
  const params = buildApiListParams(listState);
  return fetchJson("/api/examples?" + params.toString());
}

function ensureExampleReference(force) {
  if (!force && examplesState.reference) {
    return Promise.resolve(examplesState.reference);
  }
  if (!force && examplesState.referencePromise) {
    return examplesState.referencePromise;
  }
  examplesState.referenceError = null;
  const params = new URLSearchParams();
  params.set("limit", String(REFERENCE_LIMIT));
  params.set("sort", "example_id");
  params.set("order", "asc");
  examplesState.referencePromise = fetchJson("/api/examples?" + params.toString())
    .then((payload) => {
      examplesState.reference = {
        items: payload.data.items || [],
        total: Number(payload.data.total) || 0
      };
      examplesState.referenceTotal = examplesState.reference.total;
      examplesState.referencePromise = null;
      return examplesState.reference;
    })
    .catch((error) => {
      examplesState.referencePromise = null;
      examplesState.referenceError = error;
      throw error;
    });
  return examplesState.referencePromise;
}

function resetExampleReference() {
  examplesState.reference = null;
  examplesState.referencePromise = null;
  examplesState.referenceError = null;
  examplesState.referenceTotal = 0;
}

function eligibilityReasonsOf(eligibility) {
  const reasons = [];
  const training = (eligibility && eligibility.training) || {};
  [training.experimental_1a, training.validated].forEach((block) => {
    if (block && Array.isArray(block.reasons)) {
      block.reasons.forEach((reason) => reasons.push(reason));
    }
  });
  const publication = eligibility && eligibility.publication;
  if (publication && Array.isArray(publication.reasons)) {
    publication.reasons.forEach((reason) => reasons.push(reason));
  }
  return reasons;
}

function buildFilterDefinitions(items) {
  const dimensionLabels = {};
  const values = {
    category: [],
    competency_area: [],
    automated_status: [],
    human_status: [],
    editorial: [],
    rights_status: [],
    split: [],
    example_status: [],
    publication_decision: [],
    eligibility_reason: [],
    source: []
  };

  items.forEach((item) => {
    values.category.push(item.category);
    values.competency_area.push(item.competency_area);
    const dimensions = item.dimensions || {};
    Object.keys(dimensions).forEach((key) => {
      const block = dimensions[key] || {};
      dimensionLabels[key] = block.label || humanize(key);
      values.automated_status.push(block.automated);
      values.human_status.push(block.human);
    });
    values.editorial.push(item.editorial_review && item.editorial_review.human_review);
    values.rights_status.push(item.rights && item.rights.status);
    const classification = item.classification || {};
    values.split.push(classification.split);
    values.example_status.push(classification.example_status);
    values.publication_decision.push(classification.publication_decision);
    eligibilityReasonsOf(item.eligibility).forEach((reason) => values.eligibility_reason.push(reason));
    (item.source_ids || []).forEach((source) => values.source.push(source));
  });

  return [
    { key: "category", label: "Categoria", values: sortedValues(values.category, categoryLabel), labeler: categoryLabel },
    { key: "competency_area", label: "Área de competência", values: sortedValues(values.competency_area), labeler: humanize },
    { key: "dimension", label: "Dimensão", values: sortedValues(Object.keys(dimensionLabels), (key) => dimensionLabels[key]), labeler: (key) => dimensionLabels[key] || humanize(key) },
    { key: "automated_status", label: "Avaliação automatizada", values: sortedValues(values.automated_status, (key) => AUTOMATED_SHORT_LABELS[key] || humanize(key)), labeler: (key) => AUTOMATED_SHORT_LABELS[key] || humanize(key) },
    { key: "human_status", label: "Revisão humana dimensional", values: sortedValues(values.human_status, (key) => HUMAN_SHORT_LABELS[key] || humanize(key)), labeler: (key) => HUMAN_SHORT_LABELS[key] || humanize(key) },
    { key: "editorial", label: "Estado editorial", values: sortedValues(values.editorial, (key) => EDITORIAL_FULL_LABELS[key] || humanize(key)), labeler: (key) => EDITORIAL_FULL_LABELS[key] || humanize(key) },
    { key: "rights_status", label: "Direitos", values: sortedValues(values.rights_status, rightsStatusLabel), labeler: rightsStatusLabel },
    { key: "split", label: "Split", values: sortedValues(values.split, splitLabel), labeler: splitLabel },
    { key: "example_status", label: "Estado do exemplo", values: sortedValues(values.example_status, exampleStatusLabel), labeler: exampleStatusLabel },
    { key: "publication_decision", label: "Decisão de publicação", values: sortedValues(values.publication_decision, publicationDecisionLabel), labeler: publicationDecisionLabel },
    { key: "eligibility_reason", label: "Motivo de inelegibilidade", values: sortedValues(values.eligibility_reason, reasonLabel), labeler: reasonLabel },
    { key: "source", label: "Fonte", values: sortedValues(values.source, (value) => String(value)), labeler: (value) => String(value) }
  ];
}

function updateFilterCount(listState) {
  let count = listState.q ? 1 : 0;
  Object.keys(listState.filters).forEach((key) => {
    if (listState.filters[key]) {
      count += 1;
    }
  });
  setText(els.examples.filterCount, count ? count + " ativo(s)" : "0 ativos");
}

function renderFilterFields(listState) {
  if (!els.examples.filters) {
    return;
  }
  const items =
    (examplesState.reference && examplesState.reference.items) ||
    examplesState.items ||
    [];
  const definitions = buildFilterDefinitions(items);
  clearNode(els.examples.filters);

  if (!definitions.length) {
    els.examples.filters.appendChild(
      createElement("p", {
        className: "empty-state",
        text: "Opções de filtro indisponíveis enquanto a lista não for carregada."
      })
    );
    return;
  }

  definitions.forEach((definition) => {
    const field = createElement("label", {
      className: "field",
      attrs: { for: "filter-" + definition.key }
    });
    field.appendChild(createElement("span", { className: "field-label", text: definition.label }));
    const select = createElement("select", {
      attrs: { id: "filter-" + definition.key, name: definition.key }
    });
    select.appendChild(createElement("option", { text: "Todos", attrs: { value: "" } }));
    const options = definition.values.slice();
    const current = listState.filters[definition.key];
    if (current && options.indexOf(current) === -1) {
      options.push(current);
    }
    options.forEach((value) => {
      select.appendChild(
        createElement("option", {
          text: definition.labeler(value),
          attrs: { value: String(value) }
        })
      );
    });
    select.value = current || "";
    select.addEventListener("change", () => {
      const next = currentFormListState();
      next.offset = 0;
      navigateListState(next);
    });
    field.appendChild(select);
    els.examples.filters.appendChild(field);
  });
}

function currentFormListState() {
  const base = examplesState.listState || readListState(state.route.params);
  const next = {
    q: els.examples.search ? els.examples.search.value.trim() : base.q,
    filters: Object.assign({}, base.filters),
    sort: els.examples.sort ? normalizeSortField(els.examples.sort.value) : base.sort,
    order: els.examples.order && els.examples.order.value === "desc" ? "desc" : "asc",
    limit: els.examples.pageSize ? normalizePageSize(els.examples.pageSize.value) : base.limit,
    offset: base.offset
  };
  LIST_FILTER_KEYS.forEach((key) => {
    if (key === "q") {
      return;
    }
    const field = document.getElementById("filter-" + key);
    if (!field) {
      return;
    }
    if (field.value) {
      next.filters[key] = field.value;
    } else {
      delete next.filters[key];
    }
  });
  return next;
}

function navigateListState(listState) {
  history.pushState({}, "", buildListUrl(listState));
  renderRoute({ scroll: false });
}

function applyListFilters(resetOffset) {
  const next = currentFormListState();
  if (resetOffset !== false) {
    next.offset = 0;
  }
  navigateListState(next);
}

function setExamplesLoading(isLoading) {
  examplesState.loading = Boolean(isLoading);
  if (els.views.examples) {
    els.views.examples.setAttribute("aria-busy", isLoading ? "true" : "false");
  }
  if (els.examples.apply) {
    els.examples.apply.disabled = Boolean(isLoading);
  }
  const searchButton = document.getElementById("examples-search-button");
  if (searchButton) {
    searchButton.disabled = Boolean(isLoading);
  }
  if (isLoading) {
    setStatusMessage(els.examples.status, {
      tone: "info",
      title: "Carregando exemplos",
      message: "Consultando o snapshot em memória."
    });
  }
}

function syncListControls(listState) {
  if (els.examples.search) {
    els.examples.search.value = listState.q;
  }
  if (els.examples.sort) {
    els.examples.sort.value = normalizeSortField(listState.sort);
  }
  if (els.examples.order) {
    els.examples.order.value = listState.order;
  }
  if (els.examples.pageSize) {
    els.examples.pageSize.value = String(listState.limit);
  }
  renderFilterFields(listState);
  updateFilterCount(listState);
}

function renderListError(error, listState) {
  examplesState.items = [];
  examplesState.total = 0;
  if (els.examples.tbody) {
    clearNode(els.examples.tbody);
  }
  if (els.examples.pagination) {
    clearNode(els.examples.pagination);
  }
  setText(els.examples.count, "Consulta não concluída");
  setText(els.examples.pageLabel, "");
  setText(
    els.examples.stamp,
    error && error.status === 400 ? "Filtros recusados pela API" : "Falha ao consultar exemplos"
  );
  const isQueryError = error && error.status === 400;
  setStatusMessage(els.examples.status, {
    tone: "danger",
    title: isQueryError ? "A API recusou a consulta" : "Não foi possível consultar os exemplos",
    message: error && error.message ? error.message : "Falha inesperada na consulta.",
    action: {
      label: "Tentar novamente",
      onClick: () => loadExamplesView()
    }
  });
  updateFilterCount(listState);
}

function dimensionCounts(dimensions, field) {
  const counts = {};
  Object.keys(dimensions || {}).forEach((key) => {
    const block = dimensions[key] || {};
    const value = block[field];
    if (value) {
      counts[value] = (counts[value] || 0) + 1;
    }
  });
  return counts;
}

function appendStatusCountBadges(container, counts, order, labels, toneFunction) {
  let rendered = 0;
  order.forEach((key) => {
    const value = Number(counts[key]) || 0;
    if (!value) {
      return;
    }
    rendered += 1;
    container.appendChild(
      smallBadge(
        (labels[key] || humanize(key)) + " " + formatNumber(value),
        toneFunction(key)
      )
    );
  });
  Object.keys(counts).forEach((key) => {
    if (order.indexOf(key) !== -1) {
      return;
    }
    const value = Number(counts[key]) || 0;
    if (!value) {
      return;
    }
    rendered += 1;
    container.appendChild(smallBadge((labels[key] || humanize(key)) + " " + formatNumber(value), toneFunction(key)));
  });
  if (!rendered) {
    container.appendChild(createElement("span", { className: "empty-state", text: "Sem dados" }));
  }
}

function contentIndicator(item) {
  const status =
    (item.content && item.content.status) ||
    (item.integrity && item.integrity.content && item.integrity.content.status);
  return createElement("span", {
    className: "status-dot status-dot--" + contentTone(status),
    attrs: {
      role: "img",
      "aria-label": contentLabel(status),
      title: contentLabel(status)
    }
  });
}

function appendEligibilityBadges(container, item) {
  const eligibility = item.eligibility || {};
  const training = eligibility.training || {};
  const blocks = [
    { label: "1A", block: training.experimental_1a },
    { label: "Validado", block: training.validated },
    { label: "Publicação", block: eligibility.publication }
  ];
  let rendered = 0;
  blocks.forEach((entry) => {
    if (!entry.block || entry.block.status === undefined) {
      return;
    }
    rendered += 1;
    const line = createElement("span", { className: "badge-line" });
    line.appendChild(createElement("span", { className: "badge-line-label", text: entry.label }));
    const node = eligibilityBadge(entry.block.status);
    const reasons = (entry.block.reasons || []).map(reasonLabel);
    if (reasons.length) {
      node.title = reasons.join("; ");
    }
    line.appendChild(node);
    container.appendChild(line);
  });
  if (!rendered) {
    container.appendChild(createElement("span", { className: "empty-state", text: "Sem dados" }));
  }
}

function renderExampleIndicators() {
  if (!els.examples.indicators) {
    return;
  }
  clearNode(els.examples.indicators);
  const reference = examplesState.reference;
  const items = (reference && reference.items) || [];
  const total = examplesState.referenceTotal || (reference && reference.total) || 0;

  const needsHuman = items.filter((item) =>
    Object.keys(item.dimensions || {}).some((key) => (item.dimensions[key] || {}).effective === "needs_human")
  ).length;
  const automatedFlags = items.filter((item) =>
    Object.keys(item.dimensions || {}).some((key) => (item.dimensions[key] || {}).automated === "flag")
  ).length;
  const rightsPending = items.filter((item) => {
    const status = String((item.rights && item.rights.status) || "").toLowerCase();
    const license = String((item.rights && item.rights.license_status) || "").toLowerCase();
    return status.indexOf("pending") !== -1 || license.indexOf("pending") !== -1 || license.indexOf("not_declared") !== -1;
  }).length;

  const metrics = [
    {
      label: "Total de exemplos",
      value: total,
      note: "Informado pela API"
    },
    {
      label: "Exemplos com needs_human",
      value: needsHuman,
      note: "Ao menos uma dimensão efetiva"
    },
    {
      label: "Exemplos com flags automatizadas",
      value: automatedFlags,
      note: "Ao menos uma dimensão sinalizada"
    },
    {
      label: "Direitos com pendência",
      value: rightsPending,
      note: "Status de direitos ou licença pendente"
    }
  ];

  metrics.forEach((metric) => {
    const card = createElement("div", { className: "metric" });
    card.appendChild(createElement("span", { className: "metric-label", text: metric.label }));
    card.appendChild(
      createElement("strong", {
        className: "metric-value",
        text: reference ? formatNumber(metric.value) : "—"
      })
    );
    card.appendChild(createElement("span", { className: "metric-note", text: metric.note }));
    els.examples.indicators.appendChild(card);
  });

  let note =
    "Indicadores calculados sobre " +
    formatNumber(items.length) +
    " prévia(s) retornada(s) por /api/examples; nenhum texto integral é carregado.";
  if (total > items.length) {
    note +=
      " A API informa " +
      formatNumber(total) +
      " exemplos, mas as opções e os indicadores usam a amostra carregada.";
  }
  if (examplesState.referenceError) {
    note =
      "Não foi possível carregar o panorama do conjunto: " +
      (examplesState.referenceError.message || "falha na consulta") +
      ". A lista abaixo continua disponível.";
  }
  setText(els.examples.indicatorsNote, note);
}

function appendCountCell(container, counts, order, labels, toneFunction) {
  appendStatusCountBadges(container, counts, order, labels, toneFunction);
}

function renderExamplesTable(listState) {
  const tbody = els.examples.tbody;
  clearNode(tbody);
  const items = examplesState.items || [];

  if (!items.length) {
    const row = createElement("tr");
    const cell = createElement("td", {
      className: "table-empty",
      attrs: { colspan: "8" }
    });
    const empty = createElement("div", { className: "empty-state-block" });
    empty.appendChild(
      createElement("p", {
        text:
          examplesState.total === 0
            ? "Nenhum exemplo corresponde à busca e aos filtros atuais."
            : "Nenhum exemplo retornado nesta página."
      })
    );
    empty.appendChild(
      actionButton("Limpar busca e filtros", () => {
        if (els.examples.search) {
          els.examples.search.value = "";
        }
        const next = { q: "", filters: {}, sort: listState.sort, order: listState.order, limit: listState.limit, offset: 0 };
        navigateListState(next);
      })
    );
    cell.appendChild(empty);
    row.appendChild(cell);
    tbody.appendChild(row);
    return;
  }

  items.forEach((item) => {
    const row = createElement("tr", {
      className: "example-row",
      attrs: {
        tabindex: "0",
        id: "exemplo-" + item.example_id,
        "aria-label": "Abrir a ficha do exemplo " + item.example_id
      }
    });
    const href = detailUrl(item.example_id, listState);
    row.setAttribute("data-href", href);
    row.addEventListener("click", (event) => {
      if (event.target && typeof event.target.closest === "function" && event.target.closest("a")) {
        return;
      }
      navigateTo(href);
    });
    row.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        navigateTo(href);
      }
    });

    const idCell = createElement("td", { className: "cell-id" });
    const idWrap = createElement("div", { className: "cell-id-row" });
    idWrap.appendChild(contentIndicator(item));
    idWrap.appendChild(
      createElement("a", {
        className: "row-link",
        text: item.example_id,
        attrs: { href, "data-internal": "" }
      })
    );
    idCell.appendChild(idWrap);
    row.appendChild(idCell);

    const categoryCell = createElement("td", { className: "cell-clip" });
    categoryCell.appendChild(createElement("span", { text: categoryLabel(item.category) }));
    row.appendChild(categoryCell);

    row.appendChild(createElement("td", { className: "cell-clip", text: item.competency_area || "—" }));

    const questionCell = createElement("td", { className: "cell-question" });
    questionCell.appendChild(
      createElement("p", {
        className: "question-preview",
        text: item.question_preview || "Prévia indisponível."
      })
    );
    row.appendChild(questionCell);

    const automatedCell = createElement("td");
    appendCountCell(
      automatedCell,
      dimensionCounts(item.dimensions, "automated"),
      ["pass", "flag", "not_applicable"],
      AUTOMATED_SHORT_LABELS,
      automatedTone
    );
    row.appendChild(automatedCell);

    const humanCell = createElement("td");
    appendCountCell(
      humanCell,
      dimensionCounts(item.dimensions, "human"),
      ["pending", "approved", "corrected", "rejected", "not_applicable", "stale"],
      HUMAN_SHORT_LABELS,
      humanTone
    );
    row.appendChild(humanCell);

    const editorialCell = createElement("td");
    editorialCell.appendChild(
      editorialBadge(item.editorial_review && item.editorial_review.human_review)
    );
    row.appendChild(editorialCell);

    const eligibilityCell = createElement("td", { className: "cell-eligibility" });
    appendEligibilityBadges(eligibilityCell, item);
    row.appendChild(eligibilityCell);

    tbody.appendChild(row);
  });
}

function updateListChrome(listState) {
  const total = Number(examplesState.total) || 0;
  const items = examplesState.items || [];
  const start = items.length ? listState.offset + 1 : 0;
  const end = listState.offset + items.length;
  if (total) {
    setText(
      els.examples.count,
      "Mostrando " +
        formatNumber(start) +
        "–" +
        formatNumber(end) +
        " de " +
        formatNumber(total) +
        (total === 1 ? " exemplo" : " exemplos")
    );
  } else {
    setText(els.examples.count, "Nenhum exemplo encontrado");
  }
  const totalPages = total ? Math.ceil(total / listState.limit) : 0;
  const currentPage = totalPages ? Math.floor(listState.offset / listState.limit) + 1 : 0;
  setText(
    els.examples.pageLabel,
    totalPages ? "Página " + formatNumber(currentPage) + " de " + formatNumber(totalPages) : ""
  );
  const snapshot = examplesState.snapshotId || (state.data && state.data.health && state.data.health.snapshot_id);
  setText(
    els.examples.stamp,
    snapshot
      ? "Snapshot #" + snapshot + " · " + formatNumber(total) + (total === 1 ? " exemplo" : " exemplos")
      : formatNumber(total) + (total === 1 ? " exemplo" : " exemplos")
  );
  updateFilterCount(listState);

  const headerMap = {
    example_id: "th-id",
    category: "th-category",
    competency_area: "th-area",
    editorial: "th-editorial"
  };
  Object.keys(headerMap).forEach((field) => {
    const cell = document.getElementById(headerMap[field]);
    if (!cell) {
      return;
    }
    if (listState.sort === field) {
      cell.setAttribute("aria-sort", listState.order === "desc" ? "descending" : "ascending");
    } else {
      cell.setAttribute("aria-sort", "none");
    }
    const button = cell.querySelector(".sort-button");
    if (button) {
      button.classList.toggle("sort-button--active", listState.sort === field);
      button.title =
        listState.sort === field
          ? "Ordenação atual; clique para inverter"
          : "Ordenar por " + button.textContent;
    }
  });
}

function renderPagination(listState) {
  const container = els.examples.pagination;
  clearNode(container);
  const total = Number(examplesState.total) || 0;
  if (!total) {
    return;
  }
  const totalPages = Math.ceil(total / listState.limit);
  const currentPage = Math.floor(listState.offset / listState.limit) + 1;
  if (totalPages <= 1) {
    container.appendChild(createElement("span", { className: "pagination-info", text: "Página única" }));
    return;
  }

  const previous = createElement("button", {
    className: "button button--small button--quiet",
    text: "← Anterior",
    attrs: { type: "button" }
  });
  previous.disabled = currentPage <= 1;
  previous.addEventListener("click", () => {
    navigateListState(Object.assign({}, listState, { offset: Math.max(0, listState.offset - listState.limit) }));
  });
  container.appendChild(previous);

  const pages = [];
  if (totalPages <= 7) {
    for (let page = 1; page <= totalPages; page += 1) {
      pages.push(page);
    }
  } else {
    pages.push(1);
    if (currentPage > 4) {
      pages.push("…");
    }
    const from = Math.max(2, currentPage - 1);
    const to = Math.min(totalPages - 1, currentPage + 1);
    for (let page = from; page <= to; page += 1) {
      pages.push(page);
    }
    if (currentPage < totalPages - 3) {
      pages.push("…");
    }
    pages.push(totalPages);
  }

  pages.forEach((page) => {
    if (page === "…") {
      container.appendChild(createElement("span", { className: "pagination-ellipsis", text: "…" }));
      return;
    }
    const button = createElement("button", {
      className:
        "button button--small " +
        (page === currentPage ? "button--primary pagination-current" : "button--quiet"),
      text: String(page),
      attrs: { type: "button", "aria-label": "Página " + page }
    });
    if (page === currentPage) {
      button.setAttribute("aria-current", "page");
    }
    button.addEventListener("click", () => {
      navigateListState(Object.assign({}, listState, { offset: (page - 1) * listState.limit }));
    });
    container.appendChild(button);
  });

  const next = createElement("button", {
    className: "button button--small button--quiet",
    text: "Próxima →",
    attrs: { type: "button" }
  });
  next.disabled = currentPage >= totalPages;
  next.addEventListener("click", () => {
    navigateListState(Object.assign({}, listState, { offset: listState.offset + listState.limit }));
  });
  container.appendChild(next);
}

function focusListHash() {
  let hash = "";
  try {
    hash = window.location.hash ? decodeURIComponent(window.location.hash.slice(1)) : "";
  } catch (error) {
    hash = "";
  }
  if (!hash) {
    return;
  }
  const row = document.getElementById(hash);
  if (!row) {
    return;
  }
  row.classList.add("example-row--highlight");
  try {
    row.focus({ preventScroll: true });
    row.scrollIntoView({ block: "center" });
  } catch (error) {
    // Navegadores sem opções de foco mantêm o comportamento padrão.
  }
}

async function loadExamplesView() {
  const listState = readListState(state.route.params);
  examplesState.listState = listState;
  syncListControls(listState);
  const requestId = examplesState.requestId + 1;
  examplesState.requestId = requestId;
  setExamplesLoading(true);

  const referencePromise = ensureExampleReference(false);
  const listPromise = fetchExampleList(listState);
  const results = await Promise.allSettled([referencePromise, listPromise]);
  if (requestId !== examplesState.requestId) {
    return;
  }
  setExamplesLoading(false);

  const referenceResult = results[0];
  if (referenceResult.status === "rejected") {
    examplesState.referenceError = referenceResult.reason;
  }
  renderFilterFields(listState);
  renderExampleIndicators();

  const listResult = results[1];
  if (listResult.status === "rejected") {
    examplesState.error = listResult.reason;
    renderListError(listResult.reason, listState);
    return;
  }

  examplesState.error = null;
  examplesState.items = listResult.value.data.items || [];
  examplesState.total = Number(listResult.value.data.total) || 0;
  examplesState.snapshotId =
    (listResult.value.meta && listResult.value.meta.snapshot_id) || examplesState.snapshotId;
  if (referenceResult.status === "rejected") {
    renderFilterFields(listState);
  }
  clearStatusMessage(els.examples.status);
  renderExamplesTable(listState);
  renderPagination(listState);
  updateListChrome(listState);
  focusListHash();
}

/* --------------------------------------------------------------- ficha */

function createRecordSection(kicker, title, note) {
  const section = createElement("section", { className: "record-section" });
  const head = createElement("div", { className: "section-head" });
  const heading = createElement("div");
  if (kicker) {
    heading.appendChild(createElement("p", { className: "section-kicker", text: kicker }));
  }
  heading.appendChild(createElement("h3", { text: title }));
  head.appendChild(heading);
  if (note) {
    head.appendChild(createElement("p", { className: "section-note", text: note }));
  }
  section.appendChild(head);
  return section;
}

function appendAlert(container, tone, title, message, details) {
  const alert = createElement("div", { className: "alert alert--" + (tone || "warning") });
  alert.appendChild(createElement("p", { className: "alert-title", text: title }));
  if (message) {
    alert.appendChild(createElement("p", { className: "alert-message", text: message }));
  }
  if (Array.isArray(details) && details.length) {
    const list = createElement("ul", { className: "file-list" });
    details.forEach((detail) => list.appendChild(createElement("li", { text: detail })));
    alert.appendChild(list);
  }
  container.appendChild(alert);
}

function renderRecordHeader(data) {
  const metadata = data.metadata || {};
  const classification = data.classification || {};
  const integrity = data.integrity || {};
  const content = integrity.content || data.content || {};
  const header = createElement("header", { className: "record-header" });

  const main = createElement("div", { className: "record-head-main" });
  main.appendChild(createElement("p", { className: "eyebrow", text: "Exemplo" }));
  const titleRow = createElement("div", { className: "record-title-row" });
  titleRow.appendChild(
    createElement("h2", { className: "record-title", text: data.example_id || "Exemplo" })
  );
  titleRow.appendChild(contentBadge(content.status));
  main.appendChild(titleRow);
  main.appendChild(
    createElement("p", {
      className: "record-subtitle",
      text:
        categoryLabel(metadata.category) +
        (metadata.competency_area ? " · " + metadata.competency_area : "")
    })
  );

  const badges = createElement("div", { className: "record-badge-row" });
  badges.appendChild(
    editorialBadge((data.editorial_review && data.editorial_review.human_review) || null)
  );
  if (classification.split) {
    badges.appendChild(smallBadge("Split: " + splitLabel(classification.split), "unverified"));
  }
  if (classification.example_status) {
    badges.appendChild(smallBadge("Exemplo: " + exampleStatusLabel(classification.example_status), "unverified"));
  }
  main.appendChild(badges);

  const statusGrid = createElement("div", { className: "record-status-grid" });
  const editorialItem = createElement("div");
  editorialItem.appendChild(createElement("span", { className: "metric-label", text: "Situação editorial" }));
  editorialItem.appendChild(
    editorialBadge((data.editorial_review && data.editorial_review.human_review) || null)
  );
  statusGrid.appendChild(editorialItem);

  const contentItem = createElement("div");
  contentItem.appendChild(
    createElement("span", { className: "metric-label", text: "Correspondência do conteúdo" })
  );
  contentItem.appendChild(contentBadge(content.status));
  statusGrid.appendChild(contentItem);

  const publicationItem = createElement("div");
  publicationItem.appendChild(
    createElement("span", { className: "metric-label", text: "Decisão de publicação" })
  );
  publicationItem.appendChild(
    smallBadge(
      classification.publication_decision ? publicationDecisionLabel(classification.publication_decision) : "—",
      "unverified"
    )
  );
  statusGrid.appendChild(publicationItem);
  main.appendChild(statusGrid);

  header.appendChild(main);
  return header;
}

function appendDetailAlerts(container, data) {
  const integrity = data.integrity || {};
  const content = integrity.content || data.content || {};
  const blockHashes = integrity.block_hashes || {};
  const effective = integrity.effective || {};
  const blockDivergent = blockHashes.divergent_dimensions || [];
  const effectiveDivergent = effective.divergent_dimensions || [];

  if (content.status === "divergent") {
    appendAlert(
      container,
      "danger",
      "Divergência no hash do conteúdo",
      "O texto desta ficha não corresponde ao conteúdo avaliado. Nenhuma correspondência confirmada é apresentada para este registro. A inspeção permanece disponível para diagnóstico.",
      content.reasons || []
    );
  } else if (content.status === "unavailable") {
    appendAlert(
      container,
      "warning",
      "Correspondência não confirmada",
      "O conteúdo não está disponível para confirmação técnica. O texto exibido, quando existir, não deve ser tratado como correspondência confirmada.",
      content.reasons || []
    );
  }

  if (blockDivergent.length) {
    appendAlert(
      container,
      "warning",
      "Divergência em dimensões específicas",
      "Os hashes dimensionais divergem apenas nas dimensões listadas. As demais dimensões continuam visíveis e não há aprovação global do registro.",
      blockDivergent.map((dimension) => dimensionLabelOf(data, dimension))
    );
  }
  if (effectiveDivergent.length) {
    appendAlert(
      container,
      "warning",
      "Estado efetivo divergente em dimensões específicas",
      "O estado efetivo armazenado diverge do recálculo oficial apenas nas dimensões listadas.",
      effectiveDivergent.map((dimension) => dimensionLabelOf(data, dimension))
    );
  }
}

function dimensionLabelOf(data, dimension) {
  const dimensions = (data.review && data.review.dimensions) || {};
  return (dimensions[dimension] && dimensions[dimension].label) || humanize(dimension);
}

function appendMessageBlock(container, title, kind, messages, emptyText) {
  const block = createElement("article", { className: "qa-block qa-block--" + kind });
  const head = createElement("div", { className: "qa-head" });
  head.appendChild(createElement("h4", { text: title }));
  head.appendChild(
    createElement("span", {
      className: "qa-count",
      text: messages.length ? messages.length + " mensagem(ns)" : "Sem mensagens"
    })
  );
  block.appendChild(head);

  if (!messages.length) {
    block.appendChild(createElement("p", { className: "empty-state", text: emptyText }));
    return block;
  }

  messages.forEach((message, index) => {
    const messageBlock = createElement("div", { className: "message-block" });
    const meta = createElement("div", { className: "message-meta" });
    meta.appendChild(
      createElement("span", {
        className: "message-role",
        text: messageRoleLabel(message.role)
      })
    );
    meta.appendChild(
      createElement("span", { className: "message-order", text: "Mensagem " + (index + 1) })
    );
    messageBlock.appendChild(meta);
    const content =
      typeof message.content === "string"
        ? message.content
        : message.content === undefined || message.content === null
          ? "Conteúdo não disponível."
          : String(message.content);
    messageBlock.appendChild(createElement("div", { className: "qa-text", text: content }));
    block.appendChild(messageBlock);
  });
  return block;
}

function renderQuestionAnswerSection(data) {
  const section = createRecordSection(
    "Área A",
    "Pergunta e resposta",
    "Conteúdo integral preservado na ordem e nos papéis retornados pela API."
  );
  const grid = createElement("div", { className: "qa-grid" });
  grid.appendChild(
    appendMessageBlock(grid, "Pergunta", "question", messagesOf(data.prompt), "Pergunta não disponível neste registro.")
  );
  grid.appendChild(
    appendMessageBlock(grid, "Resposta", "answer", messagesOf(data.completion), "Resposta não disponível neste registro.")
  );
  section.appendChild(grid);
  return section;
}

function renderMetadataSection(data) {
  const metadata = data.metadata || {};
  const classification = data.classification || {};
  const section = createRecordSection(
    "Área B",
    "Metadados do registro",
    "Somente campos presentes no registro são exibidos."
  );
  const card = createElement("div", { className: "record-card" });
  const list = createElement("dl", { className: "definition-list" });

  appendDefinition(list, "Categoria", metadata.category ? categoryLabel(metadata.category) : null);
  appendDefinition(list, "Área de competência", metadata.competency_area);
  appendDefinition(list, "Competência", metadata.competency);

  if (Array.isArray(metadata.source_ids) && metadata.source_ids.length) {
    const row = createElement("div", { className: "definition-row" });
    row.appendChild(createElement("dt", { text: "IDs das fontes" }));
    const detail = createElement("dd");
    const chipList = createElement("ul", { className: "inline-list" });
    metadata.source_ids.forEach((sourceId) => {
      chipList.appendChild(createElement("li", { text: sourceId }));
    });
    detail.appendChild(chipList);
    row.appendChild(detail);
    list.appendChild(row);
  }
  appendDefinition(list, "Páginas das fontes", metadata.source_pages, { mono: true });
  appendDefinition(list, "Autoridade da fonte", metadata.source_authority ? sourceAuthorityLabel(metadata.source_authority) : null);
  appendDefinition(list, "Split", classification.split ? splitLabel(classification.split) : null);
  appendDefinition(list, "Estado do exemplo", classification.example_status ? exampleStatusLabel(classification.example_status) : null);
  appendDefinition(
    list,
    "Decisão de publicação",
    classification.publication_decision ? publicationDecisionLabel(classification.publication_decision) : null
  );
  appendDefinition(list, "Data de criação", metadata.creation_date);
  appendDefinition(list, "Método de produção", metadata.production_method ? productionMethodLabel(metadata.production_method) : null);
  appendDefinition(list, "Versão do prompt do sistema", metadata.system_prompt_version, { mono: true });
  appendDefinition(list, "Hash do prompt do sistema", metadata.system_prompt_sha256, { mono: true });
  appendDefinition(list, "Modelo teacher", metadata.teacher_model);
  appendDefinition(list, "Provedor teacher", metadata.teacher_provider);
  appendDefinition(list, "Versão do prompt teacher", metadata.teacher_prompt_version, { mono: true });

  if (!list.children.length) {
    card.appendChild(createElement("p", { className: "empty-state", text: "Nenhum metadado adicional presente no registro." }));
  } else {
    card.appendChild(list);
  }
  section.appendChild(card);
  return section;
}

function appendReviewDefinition(list, label, value, options) {
  appendDefinition(list, label, value, options);
}

function renderDimensionsSection(data) {
  const section = createRecordSection(
    "Área C",
    "Seis dimensões",
    "Avaliação automatizada, revisão humana e estado efetivo ficam visivelmente separados."
  );
  const dimensions = (data.review && data.review.dimensions) || {};
  const integrity = data.integrity || {};
  const blockDivergent = (integrity.block_hashes && integrity.block_hashes.divergent_dimensions) || [];
  const list = createElement("div", { className: "dimension-detail-list" });
  const keys = Object.keys(dimensions);

  if (!keys.length) {
    section.appendChild(createElement("p", { className: "empty-state", text: "Nenhuma dimensão retornada para este exemplo." }));
    return section;
  }

  keys.forEach((key) => {
    const dimension = dimensions[key] || {};
    const automated = dimension.automated || {};
    const human = dimension.human || {};
    const divergent = blockDivergent.indexOf(key) !== -1;
    const panel = createElement("details", {
      className: "dimension-panel" + (divergent ? " dimension-panel--divergent" : "")
    });
    const summary = createElement("summary", { className: "dimension-summary" });
    summary.appendChild(
      createElement("span", {
        className: "dimension-title",
        text: dimension.label || humanize(key)
      })
    );
    const summaryBadges = createElement("span", { className: "dimension-summary-badges" });
    summaryBadges.appendChild(automatedBadge(automated.status));
    summaryBadges.appendChild(humanBadge(human.status));
    summaryBadges.appendChild(effectiveBadge(dimension.effective));
    if (divergent) {
      summaryBadges.appendChild(smallBadge("Divergência", "danger"));
    }
    summary.appendChild(summaryBadges);
    panel.appendChild(summary);

    const body = createElement("div", { className: "dimension-body" });
    if (divergent) {
      body.appendChild(
        createElement("p", {
          className: "dimension-warning",
          text: "O hash deste bloco divergiu. A dimensão permanece visível, mas não deve ser tratada como correspondência confirmada."
        })
      );
    }

    const columns = createElement("div", { className: "dimension-columns" });

    const automatedColumn = createElement("div", {
      className: "dimension-column dimension-column--automated"
    });
    automatedColumn.appendChild(createElement("h5", { text: "Avaliação automatizada" }));
    automatedColumn.appendChild(automatedBadge(automated.status));
    const automatedList = createElement("dl", { className: "definition-list" });
    appendReviewDefinition(automatedList, "Ferramenta", automated.tool);
    appendReviewDefinition(automatedList, "Modelo", automated.model);
    appendReviewDefinition(automatedList, "Provedor", automated.provider);
    appendReviewDefinition(automatedList, "Versão do prompt", automated.prompt_version, { mono: true });
    appendReviewDefinition(automatedList, "Hash do prompt", automated.prompt_sha256, { mono: true });
    automatedColumn.appendChild(automatedList);
    if (automated.evidence) {
      automatedColumn.appendChild(createElement("p", { className: "evidence-text", text: automated.evidence }));
    } else {
      automatedColumn.appendChild(createElement("p", { className: "empty-state", text: "Sem evidência automatizada registrada." }));
    }
    columns.appendChild(automatedColumn);

    const humanColumn = createElement("div", { className: "dimension-column dimension-column--human" });
    humanColumn.appendChild(createElement("h5", { text: "Revisão humana" }));
    humanColumn.appendChild(humanBadge(human.status));
    const humanList = createElement("dl", { className: "definition-list" });
    appendReviewDefinition(humanList, "Papel do revisor", human.reviewer_role ? humanize(human.reviewer_role) : null);
    appendReviewDefinition(humanList, "Data", human.date);
    appendReviewDefinition(humanList, "Nota", human.note);
    humanColumn.appendChild(humanList);
    if (!human.note) {
      humanColumn.appendChild(
        createElement("p", {
          className: "empty-state",
          text: "Nenhuma nota humana registrada."
        })
      );
    }
    columns.appendChild(humanColumn);

    const effectiveColumn = createElement("div", { className: "dimension-column dimension-column--effective" });
    effectiveColumn.appendChild(createElement("h5", { text: "Estado efetivo" }));
    effectiveColumn.appendChild(effectiveBadge(dimension.effective));
    const effectiveList = createElement("dl", { className: "definition-list" });
    appendReviewDefinition(effectiveList, "Versão da revisão", dimension.review_version);
    appendReviewDefinition(effectiveList, "Hash do conteúdo", dimension.content_sha256, { mono: true });
    effectiveColumn.appendChild(effectiveList);
    effectiveColumn.appendChild(
      createElement("p", {
        className: "empty-state",
        text: "Calculado pelo motor oficial; a interface não recalcula este estado."
      })
    );
    columns.appendChild(effectiveColumn);

    body.appendChild(columns);
    panel.appendChild(body);
    list.appendChild(panel);
  });

  section.appendChild(list);
  section.appendChild(
    createElement("p", {
      className: "section-footnote",
      text: "As seis dimensões são independentes. Um estado efetivo automatizado não representa aprovação humana."
    })
  );
  return section;
}

function renderEditorialSection(data) {
  const editorial = data.editorial_review || {};
  const classification = data.classification || {};
  const section = createRecordSection(
    "Área D",
    "Revisão editorial",
    "A decisão editorial é apresentada separadamente da revisão humana das dimensões."
  );
  const card = createElement("div", { className: "record-card" });
  const statusRow = createElement("div", { className: "editorial-status-row" });
  statusRow.appendChild(createElement("span", { className: "metric-label", text: "human_review" }));
  statusRow.appendChild(editorialBadge(editorial.human_review));
  statusRow.appendChild(createElement("span", { className: "metric-label", text: "Estado do exemplo (example_status)" }));
  statusRow.appendChild(
    smallBadge(
      classification.example_status ? exampleStatusLabel(classification.example_status) : "—",
      "unverified"
    )
  );
  card.appendChild(statusRow);

  const list = createElement("dl", { className: "definition-list" });
  appendDefinition(list, "Decisão editorial (human_review)", editorial.human_review ? EDITORIAL_FULL_LABELS[editorial.human_review] || humanize(editorial.human_review) : null);
  appendDefinition(list, "Estado do exemplo", classification.example_status ? exampleStatusLabel(classification.example_status) : null);
  appendDefinition(
    list,
    "Decisão de publicação",
    classification.publication_decision ? publicationDecisionLabel(classification.publication_decision) : null
  );
  if (list.children.length) {
    card.appendChild(list);
  }

  if (editorial.quality_notes) {
    card.appendChild(createElement("h4", { className: "record-subheading", text: "Notas editoriais" }));
    card.appendChild(createElement("p", { className: "long-text", text: editorial.quality_notes }));
  } else {
    card.appendChild(createElement("p", { className: "empty-state", text: "Nenhuma nota editorial registrada." }));
  }

  card.appendChild(
    createElement("p", {
      className: "record-note",
      text: "Aprovação editorial (human_review) não representa aprovação das seis dimensões. A decisão editorial e a revisão humana dimensional são registros diferentes."
    })
  );
  section.appendChild(card);
  return section;
}

function renderEligibilitySection(data) {
  const eligibility = data.eligibility || {};
  const training = eligibility.training || {};
  const section = createRecordSection(
    "Área E",
    "Elegibilidade",
    "Estados e motivos são exibidos como retornados pela API; a interface não recalcula critérios."
  );
  const grid = createElement("div", { className: "eligibility-cards" });
  const blocks = [
    { title: "Experimental 1A", subtitle: "Treinamento experimental", block: training.experimental_1a },
    { title: "Validada", subtitle: "Treinamento com validação humana", block: training.validated },
    { title: "Publicação", subtitle: "Autorização editorial e de direitos", block: eligibility.publication }
  ];

  blocks.forEach((entry) => {
    const card = createElement("article", { className: "eligibility-card" });
    card.appendChild(createElement("h4", { text: entry.title }));
    card.appendChild(createElement("p", { className: "panel-subtitle", text: entry.subtitle }));
    card.appendChild(
      eligibilityBadge(entry.block && entry.block.status ? entry.block.status : null)
    );
    const reasons = (entry.block && entry.block.reasons) || [];
    if (reasons.length) {
      const reasonList = createElement("ul", { className: "reason-list" });
      reasons.forEach((reason) => {
        const item = createElement("li", { className: "reason-item" });
        item.appendChild(createElement("span", { className: "reason-label", text: reasonLabel(reason) }));
        reasonList.appendChild(item);
      });
      card.appendChild(reasonList);
    } else {
      card.appendChild(
        createElement("p", {
          className: "empty-state",
          text: "Nenhum motivo de bloqueio registrado."
        })
      );
    }
    grid.appendChild(card);
  });

  section.appendChild(grid);
  return section;
}

function renderRightsSection(data) {
  const rights = data.rights || {};
  const sources = data.sources || [];
  const section = createRecordSection(
    "Área F",
    "Direitos e risco",
    "Direitos agregados, fontes relacionadas e risk tags efetivamente registradas."
  );
  const card = createElement("div", { className: "record-card" });
  const summary = createElement("div", { className: "rights-summary" });
  const rightsList = createElement("dl", { className: "definition-list" });
  appendDefinition(rightsList, "Direitos agregados", rights.status ? rightsStatusLabel(rights.status) : null);
  appendDefinition(rightsList, "Licença", rights.license_status ? licenseStatusLabel(rights.license_status) : null);
  summary.appendChild(rightsList);
  card.appendChild(summary);

  card.appendChild(createElement("h4", { className: "record-subheading", text: "Risk tags registradas" }));
  const riskContainer = createElement("div");
  appendChipList(riskContainer, rights.risk_tags, riskTagLabel, "Nenhuma risk tag registrada.");
  card.appendChild(riskContainer);
  card.appendChild(
    createElement("p", {
      className: "record-note",
      text: "Risk tags sugeridas não são apresentadas como decisões aprovadas. A ficha mostra apenas as tags e a resolução presentes no registro."
    })
  );

  card.appendChild(createElement("h4", { className: "record-subheading", text: "Resolução de riscos" }));
  const resolution = rights.risk_resolution;
  if (resolution && typeof resolution === "object" && Object.keys(resolution).length) {
    const resolutionList = createElement("div", { className: "resolution-list" });
    Object.keys(resolution).forEach((key) => {
      const value = resolution[key] || {};
      const row = createElement("div", { className: "resolution-row" });
      row.appendChild(createElement("span", { className: "resolution-tag", text: riskTagLabel(key) }));
      if (value && typeof value === "object") {
        row.appendChild(
          smallBadge(
            value.status ? resolutionStatusLabel(value.status) : "—",
            value.status === "resolved" ? "success" : value.status === "pending" ? "warning" : "unverified"
          )
        );
        if (value.note) {
          row.appendChild(createElement("span", { className: "resolution-note", text: value.note }));
        }
      } else {
        row.appendChild(createElement("span", { text: humanize(value) }));
      }
      resolutionList.appendChild(row);
    });
    card.appendChild(resolutionList);
  } else {
    card.appendChild(createElement("p", { className: "empty-state", text: "Nenhuma resolução de risco registrada." }));
  }

  card.appendChild(createElement("h4", { className: "record-subheading", text: "Fontes relacionadas" }));
  if (!sources.length) {
    card.appendChild(createElement("p", { className: "empty-state", text: "Nenhuma fonte relacionada retornada para este exemplo." }));
  } else {
    const sourceList = createElement("div", { className: "source-cards" });
    sources.forEach((source) => {
      const sourceCard = createElement("article", { className: "source-card" });
      const head = createElement("div", { className: "source-card-head" });
      const sourceHref =
        source.catalog_present === false
          ? null
          : "/fontes/" + encodeURIComponent(source.source_id || "");
      if (sourceHref) {
        head.appendChild(
          createElement("a", {
            className: "source-card-id row-link",
            text: source.source_id || "—",
            attrs: { href: sourceHref, "data-internal": "" }
          })
        );
      } else {
        head.appendChild(
          createElement("strong", { className: "source-card-id", text: source.source_id || "—" })
        );
      }
      head.appendChild(sourceRightsBadge(source));
      sourceCard.appendChild(head);
      const titleNode = createElement("p", { className: "source-card-title" });
      if (sourceHref) {
        titleNode.appendChild(
          createElement("a", {
            className: "row-link",
            text: source.title || "Título não informado.",
            attrs: { href: sourceHref, "data-internal": "" }
          })
        );
      } else {
        titleNode.textContent =
          source.title || (source.catalog_present === false ? "Fora do catálogo" : "Título não informado.");
      }
      sourceCard.appendChild(titleNode);
      const facts = createElement("dl", { className: "definition-list source-card-facts" });
      const rightsRow = createElement("div", { className: "definition-row" });
      rightsRow.appendChild(createElement("dt", { text: "Licença" }));
      const rightsDetail = createElement("dd");
      rightsDetail.appendChild(
        smallBadge(
          source.license_status ? licenseStatusLabel(source.license_status) : "—",
          source.license_status === "approved_with_restrictions" || source.license_status === "mixed_eligible" ? "success" : "unverified"
        )
      );
      rightsRow.appendChild(rightsDetail);
      facts.appendChild(rightsRow);

      const eligibleRow = createElement("div", { className: "definition-row" });
      eligibleRow.appendChild(createElement("dt", { text: "Elegível 1A" }));
      const eligibleDetail = createElement("dd");
      eligibleDetail.appendChild(
        source.eligible_for_1a === true
          ? smallBadge("Sim", "success")
          : source.eligible_for_1a === false
            ? smallBadge("Não", "unverified")
            : smallBadge("—", "unverified")
      );
      eligibleRow.appendChild(eligibleDetail);
      facts.appendChild(eligibleRow);
      sourceCard.appendChild(facts);
      sourceList.appendChild(sourceCard);
    });
    card.appendChild(sourceList);
  }
  card.appendChild(
    createElement("p", {
      className: "record-note",
      text: "A situação de uma fonte não autoriza automaticamente o uso do exemplo. Elegibilidade de fontes e elegibilidade de exemplos são conceitos diferentes."
    })
  );

  section.appendChild(card);
  return section;
}

function appendIntegrityCard(container, title, label, tone, rows, note) {
  const card = createElement("article", { className: "integrity-card" });
  card.appendChild(createElement("h4", { text: title }));
  card.appendChild(badge(label, tone));
  if (rows && rows.length) {
    const list = createElement("dl", { className: "definition-list" });
    rows.forEach((row) => {
      appendDefinition(list, row.label, row.value, { mono: row.mono });
    });
    card.appendChild(list);
  }
  if (note) {
    card.appendChild(createElement("p", { className: "empty-state", text: note }));
  }
  container.appendChild(card);
}

function renderProvenanceSection(data) {
  const integrity = data.integrity || {};
  const content = integrity.content || data.content || {};
  const provenance = data.provenance || {};
  const section = createRecordSection(
    "Área G",
    "Proveniência e integridade",
    "Correspondência técnica de hashes e proveniência das avaliações. Não representa validação humana ou agronômica."
  );

  const grid = createElement("div", { className: "integrity-grid" });
  appendIntegrityCard(
    grid,
    "Conteúdo",
    contentLabel(content.status),
    contentTone(content.status),
    [
      { label: "Hash do conteúdo", value: content.content_sha256, mono: true },
      { label: "Motivos", value: (content.reasons || []).join("; ") }
    ],
    content.status === "validated"
      ? "O texto corresponde ao hash canônico do conteúdo avaliado."
      : "A correspondência do conteúdo não foi confirmada."
  );

  const blockHashes = integrity.block_hashes || {};
  appendIntegrityCard(
    grid,
    "Hashes dimensionais",
    integrityLabel(blockHashes.status, true),
    integrityTone(blockHashes.status),
    [
      {
        label: "Dimensões divergentes",
        value: (blockHashes.divergent_dimensions || []).map((dimension) => dimensionLabelOf(data, dimension)).join("; ") || "Nenhuma"
      }
    ],
    blockHashes.status === "ok"
      ? "Os hashes dos blocos dimensionais correspondem ao conteúdo avaliado."
      : "Há divergência em blocos dimensionais específicos."
  );

  const effective = integrity.effective || {};
  appendIntegrityCard(
    grid,
    "Estado efetivo",
    integrityLabel(effective.status, false),
    integrityTone(effective.status),
    [
      {
        label: "Dimensões divergentes",
        value: (effective.divergent_dimensions || []).map((dimension) => dimensionLabelOf(data, dimension)).join("; ") || "Nenhuma"
      }
    ],
    effective.status === "ok"
      ? "O estado efetivo armazenado corresponde ao recálculo oficial."
      : "O estado efetivo diverge em dimensões específicas."
  );

  const eligibilityIntegrity = integrity.eligibility || {};
  appendIntegrityCard(
    grid,
    "Elegibilidade",
    integrityLabel(eligibilityIntegrity.status, false),
    integrityTone(eligibilityIntegrity.status),
    [],
    eligibilityIntegrity.status === "ok"
      ? "A elegibilidade armazenada corresponde ao recálculo oficial."
      : "A elegibilidade não foi confirmada pelo recálculo oficial."
  );

  const rightsIntegrity = integrity.rights || {};
  appendIntegrityCard(
    grid,
    "Direitos",
    integrityLabel(rightsIntegrity.status, false),
    integrityTone(rightsIntegrity.status),
    [],
    rightsIntegrity.status === "ok"
      ? "Os direitos agregados correspondem ao recálculo oficial."
      : "Os direitos agregados não foram confirmados pelo recálculo oficial."
  );

  const prompt = integrity.prompt || {};
  appendIntegrityCard(
    grid,
    "Prompt do sistema",
    integrityLabel(prompt.status, false),
    integrityTone(prompt.status),
    [
      { label: "Versão", value: prompt.version, mono: true },
      { label: "Hash registrado", value: prompt.registered_sha256, mono: true },
      { label: "Hash do arquivo", value: prompt.file_sha256, mono: true }
    ],
    prompt.status === "ok"
      ? "O prompt registrado corresponde ao arquivo canônico."
      : "O prompt não foi confirmado contra o arquivo canônico."
  );
  section.appendChild(grid);

  const provenanceCard = createElement("div", { className: "record-card provenance-card" });
  provenanceCard.appendChild(createElement("h4", { className: "record-subheading", text: "Proveniência das avaliações" }));
  const provenanceList = createElement("dl", { className: "definition-list" });
  appendDefinition(
    provenanceList,
    "Passada 2 aplicada",
    provenance.pass2_applied === true ? "Sim" : provenance.pass2_applied === false ? "Não" : null
  );
  appendDefinition(provenanceList, "Hash da passada 1", provenance.pass1_sha256, { mono: true });
  appendDefinition(provenanceList, "Hash da passada 2", provenance.pass2_sha256, { mono: true });
  appendDefinition(provenanceList, "Hash de contexto da passada 2", provenance.pass2_context_sha256, { mono: true });
  provenanceCard.appendChild(provenanceList);

  const provenanceDimensions = provenance.dimensions || {};
  const affected = Object.keys(provenanceDimensions).filter((key) => {
    const block = provenanceDimensions[key] || {};
    return block.origin === "pass2" || block.pass2_status !== null && block.pass2_status !== undefined;
  });
  const affectedWrap = createElement("div", { className: "provenance-affected" });
  affectedWrap.appendChild(createElement("h5", { text: "Dimensões afetadas pela passada 2" }));
  appendChipList(
    affectedWrap,
    affected,
    (key) => dimensionLabelOf(data, key),
    provenance.pass2_applied === false ? "Passada 2 não aplicada a este registro." : "Nenhuma dimensão afetada pela passada 2."
  );
  provenanceCard.appendChild(affectedWrap);

  if (Object.keys(provenanceDimensions).length) {
    const wrap = createElement("div", { className: "table-wrap table-wrap--nested" });
    const table = createElement("table", { className: "data-table provenance-table" });
    table.appendChild(createElement("caption", { className: "visually-hidden", text: "Proveniência por dimensão" }));
    const thead = createElement("thead");
    const headRow = createElement("tr");
    ["Dimensão", "Origem", "Passada 1", "Passada 2", "Consolidado", "Efetivo"].forEach((label) => {
      headRow.appendChild(createElement("th", { text: label, attrs: { scope: "col" } }));
    });
    thead.appendChild(headRow);
    table.appendChild(thead);
    const tbody = createElement("tbody");
    Object.keys(provenanceDimensions).forEach((key) => {
      const block = provenanceDimensions[key] || {};
      const row = createElement("tr");
      row.appendChild(createElement("th", { text: dimensionLabelOf(data, key), attrs: { scope: "row" } }));
      row.appendChild(createElement("td", { text: block.origin === "pass2" ? "Passada 2" : block.origin === "pass1" ? "Passada 1" : humanize(block.origin) }));
      const pass1 = createElement("td");
      pass1.appendChild(automatedBadge(block.pass1_status));
      row.appendChild(pass1);
      const pass2 = createElement("td");
      if (block.pass2_status === null || block.pass2_status === undefined) {
        pass2.appendChild(createElement("span", { className: "empty-state", text: "—" }));
      } else {
        pass2.appendChild(automatedBadge(block.pass2_status));
      }
      row.appendChild(pass2);
      const consolidated = createElement("td");
      consolidated.appendChild(automatedBadge(block.consolidated_status));
      row.appendChild(consolidated);
      const effectiveCell = createElement("td");
      effectiveCell.appendChild(effectiveBadge(block.effective));
      row.appendChild(effectiveCell);
      tbody.appendChild(row);
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    provenanceCard.appendChild(wrap);
  }

  provenanceCard.appendChild(
    createElement("p", {
      className: "record-note",
      text: "Os rótulos Correspondência confirmada, Não confirmado, Divergência e Não verificado descrevem apenas a correspondência técnica de hashes."
    })
  );
  section.appendChild(provenanceCard);
  return section;
}

function renderDetail(data) {
  clearStatusMessage(els.example.status);
  const content = els.example.content;
  clearNode(content);
  content.setAttribute("aria-busy", "false");
  content.appendChild(renderRecordHeader(data));
  appendDetailAlerts(content, data);
  content.appendChild(renderQuestionAnswerSection(data));

  const layout = createElement("div", { className: "record-layout" });
  const main = createElement("div", { className: "record-main" });
  const side = createElement("div", { className: "record-side" });
  main.appendChild(renderDimensionsSection(data));
  main.appendChild(renderEditorialSection(data));
  main.appendChild(renderProvenanceSection(data));
  side.appendChild(renderMetadataSection(data));
  side.appendChild(renderEligibilitySection(data));
  side.appendChild(renderRightsSection(data));
  layout.appendChild(main);
  layout.appendChild(side);
  content.appendChild(layout);
}

function detailContextFromParams(params) {
  const context = new URLSearchParams();
  LIST_CONTEXT_KEYS.forEach((key) => {
    const value = params.get(key);
    if (value !== null && value !== "") {
      context.set(key, value);
    }
  });
  return context;
}

async function fetchDetailContext(context, exampleId) {
  const listState = readListState(context);
  const target = { q: listState.q, filters: listState.filters, sort: listState.sort, order: listState.order, limit: REFERENCE_LIMIT, offset: 0 };
  const items = [];
  let total = 0;
  let pages = 0;
  while (pages < 50) {
    pages += 1;
    const payload = await fetchExampleList(target);
    const pageItems = payload.data.items || [];
    total = Number(payload.data.total) || total;
    pageItems.forEach((item) => items.push(item));
    const index = items.findIndex((item) => item.example_id === exampleId);
    if (index !== -1) {
      return { items, index, total };
    }
    if (!pageItems.length || target.offset + REFERENCE_LIMIT >= total) {
      break;
    }
    target.offset += REFERENCE_LIMIT;
  }
  return { items, index: -1, total };
}

function createDetailNavLink(label, href, disabled) {
  if (disabled) {
    return createElement("span", {
      className: "detail-nav-link detail-nav-link--disabled",
      text: label,
      attrs: { "aria-disabled": "true" }
    });
  }
  return createElement("a", {
    className: "detail-nav-link",
    text: label,
    attrs: { href, "data-internal": "" }
  });
}

function neighbourPageOffset(index, listState) {
  return Math.max(0, Math.floor(index / listState.limit) * listState.limit);
}

function updateDetailToolbar() {
  const context = detailState.context;
  const listState = readListState(context);
  const index = detailState.contextIndex;
  const items = detailState.contextItems || [];
  const total = detailState.contextTotal || 0;

  const pageOffset = index >= 0 ? neighbourPageOffset(index, listState) : listState.offset;
  const backState = Object.assign({}, listState, { offset: pageOffset });
  const backParams = buildListUrl(backState);
  const backHash = detailState.exampleId ? "#exemplo-" + encodeURIComponent(detailState.exampleId) : "";
  els.example.back.setAttribute("href", backParams + backHash);

  clearNode(els.example.nav);
  if (index < 0) {
    els.example.nav.appendChild(
      createElement("span", {
        className: "detail-nav-link detail-nav-link--disabled",
        text: "Navegação indisponível para o contexto atual",
        attrs: { "aria-disabled": "true" }
      })
    );
    return;
  }

  els.example.nav.appendChild(
    createElement("span", {
      className: "detail-position",
      text: "Exemplo " + formatNumber(index + 1) + " de " + formatNumber(total)
    })
  );

  const previousItem = index > 0 ? items[index - 1] : null;
  const nextItem = index + 1 < items.length ? items[index + 1] : null;
  const previousIndex = index - 1;
  const nextIndex = index + 1;

  const previousState = Object.assign({}, listState, {
    offset: previousItem ? neighbourPageOffset(previousIndex, listState) : 0
  });
  const nextState = Object.assign({}, listState, {
    offset: nextItem ? neighbourPageOffset(nextIndex, listState) : 0
  });

  els.example.nav.appendChild(
    createDetailNavLink(
      previousItem ? "← Anterior · " + previousItem.example_id : "← Anterior",
      previousItem ? detailUrl(previousItem.example_id, previousState) : "#",
      !previousItem
    )
  );
  els.example.nav.appendChild(
    createDetailNavLink(
      nextItem ? "Próximo · " + nextItem.example_id + " →" : "Próximo →",
      nextItem ? detailUrl(nextItem.example_id, nextState) : "#",
      !nextItem
    )
  );
}

function renderDetailError(error) {
  const content = els.example.content;
  clearNode(content);
  content.setAttribute("aria-busy", "false");
  const notFound = error && error.status === 404;
  setStatusMessage(els.example.status, {
    tone: "danger",
    title: notFound ? "Exemplo não encontrado" : "Não foi possível carregar a ficha",
    message:
      (error && error.message ? error.message : "Falha inesperada.") +
      " Use o link de voltar para retornar à lista.",
    action: {
      label: "Tentar novamente",
      onClick: () => loadExampleDetail(detailState.exampleId, state.route.params)
    }
  });
  if (notFound) {
    document.title = "AgroEco Curator — Exemplo não encontrado";
  }
}

async function loadExampleDetail(exampleId, params) {
  const context = detailContextFromParams(params);
  detailState.exampleId = exampleId;
  detailState.context = context;
  detailState.data = null;
  detailState.error = null;
  detailState.contextItems = null;
  detailState.contextTotal = 0;
  detailState.contextIndex = -1;
  detailState.contextError = null;
  const requestId = detailState.requestId + 1;
  detailState.requestId = requestId;
  detailState.loading = true;

  els.example.content.setAttribute("aria-busy", "true");
  clearNode(els.example.content);
  setStatusMessage(els.example.status, {
    tone: "info",
    title: "Carregando ficha",
    message: "Consultando o exemplo e o contexto da lista."
  });
  updateDetailToolbar();

  const detailPromise = fetchJson("/api/examples/" + encodeURIComponent(exampleId));
  const contextPromise = fetchDetailContext(context, exampleId);
  const results = await Promise.allSettled([detailPromise, contextPromise]);
  if (requestId !== detailState.requestId) {
    return;
  }
  detailState.loading = false;

  const contextResult = results[1];
  if (contextResult.status === "fulfilled") {
    detailState.contextItems = contextResult.value.items;
    detailState.contextTotal = contextResult.value.total;
    detailState.contextIndex = contextResult.value.index;
  } else {
    detailState.contextError = contextResult.reason;
  }
  updateDetailToolbar();

  const detailResult = results[0];
  if (detailResult.status === "rejected") {
    detailState.error = detailResult.reason;
    renderDetailError(detailResult.reason);
    return;
  }

  detailState.data = detailResult.value.data;
  renderDetail(detailState.data);
  document.title = "AgroEco Curator — " + (detailState.data.example_id || exampleId);
}

/* ------------------------------------------------------- ficha da fonte */

function sourceContextFromParams(params) {
  const context = new URLSearchParams();
  SOURCE_CONTEXT_KEYS.forEach((key) => {
    const value = params.get(key);
    if (value !== null && value !== "") {
      context.set(key, value);
    }
  });
  return context;
}

function updateSourceToolbar() {
  const listState = readSourceListState(sourceDetailState.context);
  const hash = sourceDetailState.sourceId
    ? "#fonte-" + encodeURIComponent(sourceDetailState.sourceId)
    : "";
  els.sourceDetail.back.setAttribute("href", buildSourceListUrl(listState) + hash);
}

function renderSourceDetailHeader(data) {
  const header = createElement("header", { className: "record-header source-record-header" });
  const main = createElement("div", { className: "record-head-main" });
  main.appendChild(createElement("p", { className: "eyebrow", text: "Fonte do catálogo" }));
  const titleRow = createElement("div", { className: "record-title-row" });
  titleRow.appendChild(
    createElement("h2", {
      className: "record-title",
      text: data.title || data.source_id || "Fonte"
    })
  );
  titleRow.appendChild(sourceEligibilityBadge(data));
  main.appendChild(titleRow);
  main.appendChild(
    createElement("p", {
      className: "record-subtitle mono",
      text: data.source_id || "Identificador não informado"
    })
  );

  const badges = createElement("div", { className: "record-badge-row" });
  badges.appendChild(sourceRightsBadge(data));
  badges.appendChild(sourceUsageBadge(data));
  badges.appendChild(
    smallBadge(data.source_type ? sourceTypeLabel(data.source_type) : "Tipo não informado", "unverified")
  );
  main.appendChild(badges);

  const statusGrid = createElement("div", { className: "record-status-grid" });
  const catalogueItem = createElement("div");
  catalogueItem.appendChild(createElement("span", { className: "metric-label", text: "Catálogo" }));
  catalogueItem.appendChild(smallBadge("Presente no catálogo", "info"));
  statusGrid.appendChild(catalogueItem);

  const usageItem = createElement("div");
  usageItem.appendChild(createElement("span", { className: "metric-label", text: "Exemplos relacionados" }));
  usageItem.appendChild(
    smallBadge(formatNumber(Number(data.related_examples_count) || 0) + " exemplo(s)", "neutral")
  );
  statusGrid.appendChild(usageItem);

  const eligibilityItem = createElement("div");
  eligibilityItem.appendChild(
    createElement("span", { className: "metric-label", text: "Elegibilidade da fonte" })
  );
  const integrity = data.integrity || {};
  eligibilityItem.appendChild(
    smallBadge(
      sourceIntegrityLabel(integrity.eligible_for_1a_recalculated),
      sourceIntegrityTone(integrity.eligible_for_1a_recalculated)
    )
  );
  statusGrid.appendChild(eligibilityItem);
  main.appendChild(statusGrid);

  header.appendChild(main);
  return header;
}

function sourcePublicReferenceLinks(data) {
  const seen = Object.create(null);
  const urls = [];
  (data.related_examples || []).forEach((example) => {
    const reference = example.reference || {};
    const url = reference.url;
    if (isPublicHttpUrl(url) && !seen[url]) {
      seen[url] = true;
      urls.push(url);
    }
  });
  return urls;
}

function renderSourceMetadataSection(data) {
  const section = createRecordSection(
    "Identificação",
    "Metadados da fonte",
    "Somente campos presentes no catálogo são exibidos. Referências internas não são apresentadas."
  );
  const card = createElement("div", { className: "record-card" });
  const list = createElement("dl", { className: "definition-list" });
  appendDefinition(list, "Identificador", data.source_id, { mono: true });
  appendDefinition(list, "Título", data.title);
  appendDefinition(list, "Tipo", data.source_type ? sourceTypeLabel(data.source_type) : null);
  appendDefinition(list, "Autoria", data.authors);
  appendDefinition(list, "Instituição", data.institution);
  appendDefinition(list, "Ano", data.year);
  appendDefinition(list, "Idioma", data.language);

  if (Array.isArray(data.topics) && data.topics.length) {
    const row = createElement("div", { className: "definition-row" });
    row.appendChild(createElement("dt", { text: "Tópicos" }));
    const detail = createElement("dd");
    const listNode = createElement("ul", { className: "inline-list" });
    data.topics.forEach((topic) => listNode.appendChild(createElement("li", { text: topic })));
    detail.appendChild(listNode);
    row.appendChild(detail);
    list.appendChild(row);
  }

  const urls = sourcePublicReferenceLinks(data);
  if (urls.length) {
    const row = createElement("div", { className: "definition-row" });
    row.appendChild(createElement("dt", { text: "URL pública nas referências" }));
    const detail = createElement("dd");
    urls.forEach((url, index) => {
      if (index) {
        detail.appendChild(createElement("br"));
      }
      const link = publicUrlLink(url, url);
      if (link) {
        detail.appendChild(link);
      }
    });
    row.appendChild(detail);
    list.appendChild(row);
  } else {
    appendDefinition(
      list,
      "URL pública nas referências",
      "Nenhuma referência de exemplo traz uma URL pública http/https."
    );
  }

  if (!list.children.length) {
    card.appendChild(
      createElement("p", { className: "empty-state", text: "Nenhum metadado disponível para esta fonte." })
    );
  } else {
    card.appendChild(list);
  }
  section.appendChild(card);
  return section;
}

function renderSourceRightsSection(data) {
  const section = createRecordSection(
    "Direitos",
    "Direitos declarados",
    "Informação declarada no catálogo; não é parecer jurídico nem aprovação de uso."
  );
  const card = createElement("div", { className: "record-card" });

  const summary = createElement("div", { className: "rights-summary" });
  const summaryList = createElement("dl", { className: "definition-list" });
  const rightsRow = createElement("div", { className: "definition-row" });
  rightsRow.appendChild(createElement("dt", { text: "Situação de direitos" }));
  const rightsDetail = createElement("dd");
  rightsDetail.appendChild(sourceRightsBadge(data));
  rightsRow.appendChild(rightsDetail);
  summaryList.appendChild(rightsRow);
  appendDefinition(
    summaryList,
    "Licença declarada",
    data.license_declared
      ? licenseDeclaredLabel(data.license_declared)
      : "Não declarada no catálogo."
  );
  summary.appendChild(summaryList);
  card.appendChild(summary);

  const basisList = createElement("dl", { className: "definition-list" });
  appendDefinition(basisList, "Base de direitos", data.rights_basis);
  appendDefinition(basisList, "Restrições declaradas", data.restrictions);
  if (basisList.children.length) {
    card.appendChild(basisList);
  }

  card.appendChild(
    createElement("p", {
      className: "record-note",
      text: "Direitos pendentes ou bloqueados não são apresentados como aprovação. A situação declarada descreve o catálogo, não um parecer jurídico."
    })
  );
  section.appendChild(card);
  return section;
}

function renderSourceUsageSection(data) {
  const section = createRecordSection(
    "Uso no piloto",
    "Elegibilidade e uso",
    "A fonte, seu uso e a elegibilidade do exemplo são conceitos diferentes."
  );
  const card = createElement("div", { className: "record-card" });
  const integrity = data.integrity || {};
  const list = createElement("dl", { className: "definition-list" });

  const eligibilityRow = createElement("div", { className: "definition-row" });
  eligibilityRow.appendChild(createElement("dt", { text: "Elegível para 1A" }));
  const eligibilityDetail = createElement("dd");
  eligibilityDetail.appendChild(sourceEligibilityBadge(data));
  eligibilityRow.appendChild(eligibilityDetail);
  list.appendChild(eligibilityRow);

  const usageRow = createElement("div", { className: "definition-row" });
  usageRow.appendChild(createElement("dt", { text: "Uso no piloto" }));
  const usageDetail = createElement("dd");
  usageDetail.appendChild(sourceUsageBadge(data));
  usageRow.appendChild(usageDetail);
  list.appendChild(usageRow);

  appendDefinition(
    list,
    "Exemplos relacionados",
    formatNumber(Number(data.related_examples_count) || 0)
  );
  appendDefinition(
    list,
    "Recálculo da elegibilidade",
    sourceIntegrityLabel(integrity.eligible_for_1a_recalculated)
  );
  appendDefinition(list, "Observações do catálogo", data.notes);
  card.appendChild(list);

  card.appendChild(
    createElement("p", {
      className: "record-note",
      text: "Uma fonte pode estar no catálogo sem ser usada, pode ser usada sem ser elegível e pode ser elegível sem que o exemplo que a utiliza seja elegível."
    })
  );
  section.appendChild(card);
  return section;
}

function renderSourceRelatedExamples(data) {
  const section = createRecordSection(
    "Relação",
    "Exemplos relacionados",
    "Cada exemplo abre sua própria ficha no Curator."
  );
  const card = createElement("div", { className: "record-card" });
  const related = data.related_examples || [];

  if (!related.length) {
    card.appendChild(
      createElement("p", {
        className: "empty-state",
        text: "Esta fonte não é usada por nenhum exemplo do piloto."
      })
    );
    section.appendChild(card);
    return section;
  }

  const list = createElement("div", { className: "related-example-list" });
  related.forEach((example) => {
    const href = "/exemplos/" + encodeURIComponent(example.example_id);
    const item = createElement("a", {
      className: "related-example",
      attrs: { href, "data-internal": "" }
    });
    const head = createElement("span", { className: "related-example-head" });
    head.appendChild(
      createElement("strong", { className: "row-link", text: example.example_id || "—" })
    );
    head.appendChild(contentBadge(example.content_status));
    if (Array.isArray(example.source_pages) && example.source_pages.length) {
      head.appendChild(
        smallBadge(
          "Páginas: " + example.source_pages.join(", "),
          "neutral"
        )
      );
    }
    item.appendChild(head);
    item.appendChild(
      createElement("span", {
        className: "related-example-question",
        text: example.question_preview || "Prévia da pergunta indisponível."
      })
    );
    const reference = example.reference || {};
    if (reference.license_status) {
      item.appendChild(
        createElement("span", {
          className: "related-example-reference",
          text: "Licença na referência: " + licenseStatusLabel(reference.license_status)
        })
      );
    }
    list.appendChild(item);
  });
  card.appendChild(list);

  card.appendChild(
    createElement("p", {
      className: "record-note",
      text: "A elegibilidade da fonte não substitui a elegibilidade, a revisão humana ou a decisão editorial do exemplo relacionado."
    })
  );
  section.appendChild(card);
  return section;
}

function renderSourceDetail(data) {
  clearStatusMessage(els.sourceDetail.status);
  const content = els.sourceDetail.content;
  clearNode(content);
  content.setAttribute("aria-busy", "false");
  content.appendChild(renderSourceDetailHeader(data));

  const layout = createElement("div", { className: "record-layout" });
  const main = createElement("div", { className: "record-main" });
  const side = createElement("div", { className: "record-side" });
  main.appendChild(renderSourceMetadataSection(data));
  main.appendChild(renderSourceRightsSection(data));
  main.appendChild(renderSourceRelatedExamples(data));
  side.appendChild(renderSourceUsageSection(data));
  layout.appendChild(main);
  layout.appendChild(side);
  content.appendChild(layout);
}

function renderSourceDetailError(error) {
  const content = els.sourceDetail.content;
  clearNode(content);
  content.setAttribute("aria-busy", "false");
  const notFound = error && error.status === 404;
  setStatusMessage(els.sourceDetail.status, {
    tone: "danger",
    title: notFound ? "Fonte não encontrada" : "Não foi possível carregar a fonte",
    message:
      (error && error.message ? error.message : "Falha inesperada.") +
      " Use o link de voltar para retornar ao catálogo.",
    action: {
      label: "Tentar novamente",
      onClick: () => loadSourceDetail(sourceDetailState.sourceId, state.route.params)
    }
  });
  if (notFound) {
    document.title = "AgroEco Curator — Fonte não encontrada";
  }
}

async function loadSourceDetail(sourceId, params) {
  sourceDetailState.sourceId = sourceId;
  sourceDetailState.context = sourceContextFromParams(params);
  sourceDetailState.data = null;
  sourceDetailState.error = null;
  const requestId = sourceDetailState.requestId + 1;
  sourceDetailState.requestId = requestId;
  sourceDetailState.loading = true;

  updateSourceToolbar();
  els.sourceDetail.content.setAttribute("aria-busy", "true");
  clearNode(els.sourceDetail.content);
  setStatusMessage(els.sourceDetail.status, {
    tone: "info",
    title: "Carregando fonte",
    message: "Consultando a fonte e os exemplos relacionados."
  });

  try {
    const payload = await fetchJson("/api/sources/" + encodeURIComponent(sourceId));
    if (requestId !== sourceDetailState.requestId) {
      return;
    }
    sourceDetailState.loading = false;
    sourceDetailState.data = payload.data;
    renderSourceDetail(payload.data);
    document.title = "AgroEco Curator — " + (payload.data.source_id || sourceId);
  } catch (error) {
    if (requestId !== sourceDetailState.requestId) {
      return;
    }
    sourceDetailState.loading = false;
    sourceDetailState.error = error;
    renderSourceDetailError(error);
  }
}

function refreshActiveRouteView() {
  if (state.route.name === "examples") {
    resetExampleReference();
    loadExamplesView();
  } else if (state.route.name === "example") {
    loadExampleDetail(state.route.exampleId, state.route.params);
  } else if (state.route.name === "sources") {
    resetSourceReference();
    loadSourcesView();
  } else if (state.route.name === "source") {
    loadSourceDetail(state.route.sourceId, state.route.params);
  } else if (state.route.name === "integrity") {
    loadIntegrityView();
  }
}

/* ------------------------------------------------------------- integridade */

const INTEGRITY_CHECK_META = {
  content: {
    name: "Hashes de conteúdo",
    explanation:
      "Compara o hash SHA-256 do texto de cada exemplo com o valor registrado na auditoria."
  },
  blocks: {
    name: "Hashes dimensionais",
    explanation:
      "Confere os hashes dos seis blocos dimensionais de cada exemplo contra o conteúdo avaliado."
  },
  effective: {
    name: "Estado efetivo",
    explanation:
      "Compara o estado efetivo armazenado com o recálculo do motor oficial de regras."
  },
  eligibility: {
    name: "Elegibilidade dos exemplos",
    explanation:
      "Compara a elegibilidade armazenada com o recálculo oficial dos perfis de treinamento e publicação."
  },
  rights: {
    name: "Direitos agregados",
    explanation:
      "Compara os direitos agregados de cada exemplo com o recálculo oficial das fontes."
  },
  catalog: {
    name: "Catálogo de fontes",
    explanation:
      "Recalcula a elegibilidade das fontes do catálogo e compara com o valor armazenado."
  },
  manifest: {
    name: "Manifesto",
    explanation:
      "Confere os arquivos listados no manifesto do snapshot; não cobre necessariamente todos os arquivos da Base."
  }
};

function integrityIssueReason(warnings, options) {
  const settings = options || {};
  const match = (warnings || []).find((issue) => {
    if (settings.exampleId && issue.example_id !== settings.exampleId) {
      return false;
    }
    if (settings.dimension && issue.dimension !== settings.dimension) {
      return false;
    }
    if (settings.codePrefix && String(issue.code || "").indexOf(settings.codePrefix) !== 0) {
      return false;
    }
    return true;
  });
  return match ? match.message || match.code || null : null;
}

function integrityCheckExplanation(key) {
  return (INTEGRITY_CHECK_META[key] && INTEGRITY_CHECK_META[key].explanation) || "Verificação executada pelo carregador.";
}

function buildIntegrityRows(data) {
  const checks = data.checks || {};
  const prompts = data.prompts || {};
  const summary = integrityState.summary || {};
  const counts = summary.counts || {};
  const rows = [];

  const examples = Number(counts.examples);
  const audits = Number(counts.audits);
  let idStatus = "unverified";
  if (Number.isFinite(examples) && Number.isFinite(audits) && examples > 0) {
    idStatus = examples === audits ? "verified" : "divergence";
  }
  rows.push({
    key: "ids",
    name: "Correspondência de IDs",
    status: idStatus,
    verified: Number.isFinite(examples) && Number.isFinite(audits) ? Math.min(examples, audits) : null,
    total: Number.isFinite(examples) && Number.isFinite(audits) ? Math.max(examples, audits) : null,
    divergent: Number.isFinite(examples) && Number.isFinite(audits) && examples !== audits ? Math.abs(examples - audits) : 0,
    skipped: 0,
    explanation:
      "Compara a quantidade de exemplos carregados com a quantidade de auditorias disponíveis."
  });

  Object.keys(INTEGRITY_CHECK_META).forEach((key) => {
    const check = checks[key];
    rows.push({
      key,
      name: INTEGRITY_CHECK_META[key].name,
      status: checkStatus(check),
      verified: check ? Number(check.ok) || 0 : null,
      total: check ? Number(check.total) || 0 : null,
      divergent: check ? Number(check.divergent) || 0 : 0,
      skipped: check ? Number(check.skipped) || 0 : 0,
      explanation: check ? INTEGRITY_CHECK_META[key].explanation : "Verificação indisponível na API.",
      available: Boolean(check)
    });
  });

  const promptEntries = Object.keys(prompts).map((key) => prompts[key]);
  const loadedPrompts = promptEntries.filter((entry) => entry && entry.loaded).length;
  rows.push({
    key: "prompts",
    name: "Prompts canônicos",
    status: promptEntries.length
      ? loadedPrompts === promptEntries.length
        ? "verified"
        : "divergence"
      : "unverified",
    verified: loadedPrompts,
    total: promptEntries.length,
    divergent: promptEntries.length - loadedPrompts,
    skipped: 0,
    explanation:
      "Indica se os prompts canônicos registrados foram carregados a partir dos arquivos esperados."
  });

  const unverifiedFiles = (data.manifest_unverified || []).length;
  const manifestRow = rows.find((row) => row.key === "manifest");
  if (manifestRow) {
    manifestRow.outsideManifest = unverifiedFiles;
  }
  if (manifestRow && unverifiedFiles > 0) {
    manifestRow.status = "warning";
    manifestRow.explanation +=
      " " +
      formatNumber(unverifiedFiles) +
      " arquivo(s) existem na Base, mas estão fora da cobertura do manifesto e não foram verificados.";
  }

  return rows;
}

function integrityOverallFromRows(rows, data) {
  const statuses = rows.map((row) => row.status);
  if (data && data.degraded) {
    statuses.push("warning");
  }
  if (statuses.indexOf("divergence") !== -1) {
    return "divergence";
  }
  if (statuses.indexOf("warning") !== -1 || statuses.indexOf("unverified") !== -1) {
    return "warning";
  }
  return "verified";
}

function renderIntegritySnapshot(data) {
  const meta = integrityState.meta || integrityState.envelopeMeta || {};
  const git = data.git || meta.dataset || {};
  const reload = meta.reload || {};
  const rows = buildIntegrityRows(data);
  const overall = integrityOverallFromRows(rows, data);

  const section = createRecordSection(
    "Snapshot",
    "Identificação e estado",
    "Os mesmos identificadores exibidos no cabeçalho global."
  );
  const card = createElement("div", { className: "record-card" });
  const list = createElement("dl", { className: "definition-list" });

  appendDefinition(list, "Commit da Base", git.short_commit || git.commit || "Indisponível", {
    mono: true
  });
  appendDefinition(list, "Branch", git.branch);
  appendDefinition(list, "Alterações locais", git.dirty === true ? "Sim" : git.dirty === false ? "Não" : null);
  appendDefinition(list, "Versão das regras", meta.rules_version ? "v" + meta.rules_version : null);
  appendDefinition(list, "Snapshot", meta.snapshot_id ? "#" + meta.snapshot_id : null, { mono: true });
  appendDefinition(list, "Horário da carga", meta.loaded_at ? formatDateTimeLong(meta.loaded_at) : null);

  const overallRow = createElement("div", { className: "definition-row" });
  overallRow.appendChild(createElement("dt", { text: "Estado geral" }));
  const overallDetail = createElement("dd");
  overallDetail.appendChild(integrityBadge(overall));
  overallRow.appendChild(overallDetail);
  list.appendChild(overallRow);

  appendDefinition(list, "Snapshot degradado", data.degraded ? "Sim" : "Não");
  appendDefinition(list, "Estado da última recarga", reloadMetaText(reload));
  if (reload.last_error && reload.last_error.message) {
    appendDefinition(list, "Erro da última recarga", reload.last_error.message);
  }
  card.appendChild(list);

  let note =
    overall === "verified"
      ? "Todas as verificações disponíveis foram concluídas e nenhuma divergência foi reportada."
      : overall === "divergence"
        ? "Há divergência reportada pelo backend. O snapshot não deve ser tratado como integralmente íntegro."
        : "Há verificações parciais, itens não verificados ou arquivos fora da cobertura do manifesto. O snapshot não deve ser apresentado como integralmente verificado.";
  if (data.degraded) {
    note += " O snapshot está marcado como degradado.";
  }
  card.appendChild(createElement("p", { className: "record-note", text: note }));
  section.appendChild(card);
  return { section, overall };
}

function renderIntegrityMetrics(data, rows, overall) {
  const section = createElement("section", { className: "section section--tight" });
  const head = createElement("div", { className: "section-head" });
  const heading = createElement("div");
  heading.appendChild(createElement("h3", { text: "Resumo da integridade" }));
  head.appendChild(heading);
  const overallWrap = createElement("p", { className: "section-note" });
  overallWrap.appendChild(createElement("span", { text: "Estado geral: " }));
  overallWrap.appendChild(integrityBadge(overall));
  head.appendChild(overallWrap);
  section.appendChild(head);

  const verifiedChecks = rows.filter((row) => row.status === "verified").length;
  const warningChecks = rows.filter((row) => row.status === "warning").length;
  const divergentChecks = rows.filter((row) => row.status === "divergence").length;
  const unverifiedChecks = rows.filter((row) => row.status === "unverified").length;
  const skippedItems = rows.reduce((total, row) => total + (Number(row.skipped) || 0), 0);
  const unverifiedFiles = (data.manifest_unverified || []).length;
  const warnings = (data.warnings || []).length;
  const infos = (data.infos || []).length;
  const quarantine = (data.quarantine || []).length;

  const metrics = [
    { label: "Verificações concluídas", value: verifiedChecks, note: "Com resultado verificado" },
    {
      label: "Verificações em atenção",
      value: warningChecks,
      note: "Resultado parcial, sem divergência"
    },
    { label: "Divergências", value: divergentChecks, note: "Verificações divergentes" },
    {
      label: "Itens não verificados",
      value: skippedItems + unverifiedFiles + unverifiedChecks,
      note:
        formatNumber(skippedItems) +
        " ignorado(s) · " +
        formatNumber(unverifiedFiles) +
        " fora do manifesto · " +
        formatNumber(unverifiedChecks) +
        " check(s) sem resultado"
    },
    {
      label: "Avisos do backend",
      value: warnings,
      note: formatNumber(warnings) + " aviso(s) e " + formatNumber(infos) + " observação(ões)"
    },
    { label: "Quarentena", value: quarantine, note: "Registros em quarentena" }
  ];

  const strip = createElement("div", { className: "metric-strip metric-strip--five" });
  metrics.forEach((metric) => {
    const card = createElement("div", { className: "metric" });
    card.appendChild(createElement("span", { className: "metric-label", text: metric.label }));
    card.appendChild(
      createElement("strong", { className: "metric-value", text: formatNumber(metric.value) })
    );
    card.appendChild(createElement("span", { className: "metric-note", text: metric.note }));
    strip.appendChild(card);
  });
  section.appendChild(strip);
  section.appendChild(
    createElement("p", {
      className: "section-footnote",
      text: "Verificado, Atenção, Divergência e Não verificado são estados distintos. Uma verificação parcial não é apresentada como concluída."
    })
  );
  return section;
}

function renderIntegrityChecks(data, rows) {
  const section = createRecordSection(
    "Verificações",
    "Checks do snapshot",
    "Resultados calculados pelo backend; a interface não refaz as verificações."
  );
  const wrap = createElement("div", { className: "table-wrap" });
  const table = createElement("table", { className: "data-table integrity-checks-table" });
  table.appendChild(
    createElement("caption", { className: "visually-hidden", text: "Verificações de integridade" })
  );
  const thead = createElement("thead");
  const headRow = createElement("tr");
  ["Verificação", "Situação", "Verificados", "Divergentes / não verificados", "Explicação"].forEach(
    (label) => headRow.appendChild(createElement("th", { text: label, attrs: { scope: "col" } }))
  );
  thead.appendChild(headRow);
  table.appendChild(thead);

  const tbody = createElement("tbody");
  rows.forEach((row) => {
    const tr = createElement("tr");
    tr.appendChild(createElement("th", { text: row.name, attrs: { scope: "row" } }));

    const statusCell = createElement("td");
    statusCell.appendChild(integrityBadge(row.status));
    tr.appendChild(statusCell);

    const verifiedCell = createElement("td", { className: "mono" });
    verifiedCell.textContent =
      row.verified === null || row.total === null
        ? "—"
        : formatNumber(row.verified) + "/" + formatNumber(row.total);
    tr.appendChild(verifiedCell);

    const problemCell = createElement("td");
    if (row.divergent) {
      problemCell.appendChild(smallBadge(formatNumber(row.divergent) + " divergente(s)", "danger"));
    }
    if (row.skipped) {
      problemCell.appendChild(smallBadge(formatNumber(row.skipped) + " não verificado(s)", "warning"));
    }
    if (row.outsideManifest) {
      problemCell.appendChild(
        smallBadge(formatNumber(row.outsideManifest) + " fora do manifesto", "warning")
      );
    }
    if (!row.divergent && !row.skipped && !row.outsideManifest) {
      problemCell.appendChild(createElement("span", { className: "empty-state", text: "Nenhum" }));
    }
    tr.appendChild(problemCell);

    tr.appendChild(createElement("td", { className: "detail-cell", text: row.explanation }));
    tbody.appendChild(tr);
  });
  table.appendChild(tbody);
  wrap.appendChild(table);
  section.appendChild(wrap);
  return section;
}

function appendDivergenceTable(container, items, options) {
  const settings = options || {};
  const wrap = createElement("div", { className: "table-wrap table-wrap--nested" });
  const table = createElement("table", { className: "data-table divergence-table" });
  table.appendChild(
    createElement("caption", { className: "visually-hidden", text: settings.title || "Divergências" })
  );
  const thead = createElement("thead");
  const headRow = createElement("tr");
  ["ID", "Dimensão", "Tipo", "Situação", "Motivo informado"].forEach((label) =>
    headRow.appendChild(createElement("th", { text: label, attrs: { scope: "col" } }))
  );
  thead.appendChild(headRow);
  table.appendChild(thead);
  const tbody = createElement("tbody");

  items.forEach((item) => {
    const row = createElement("tr");
    const idCell = createElement("td");
    const href =
      settings.target === "source"
        ? "/fontes/" + encodeURIComponent(item.id)
        : "/exemplos/" + encodeURIComponent(item.id);
    idCell.appendChild(
      createElement("a", {
        className: "row-link",
        text: item.id,
        attrs: { href, "data-internal": "" }
      })
    );
    row.appendChild(idCell);
    row.appendChild(createElement("td", { text: item.dimension || "—" }));
    row.appendChild(createElement("td", { text: item.type }));
    const statusCell = createElement("td");
    statusCell.appendChild(smallBadge(item.status, item.status === "Divergência" ? "danger" : "warning"));
    row.appendChild(statusCell);
    row.appendChild(createElement("td", { className: "detail-cell", text: item.reason || "Reportado pelo backend em /api/integrity." }));
    tbody.appendChild(row);
  });
  table.appendChild(tbody);
  wrap.appendChild(table);
  container.appendChild(wrap);
}

function renderIntegrityDivergences(data) {
  const section = createRecordSection(
    "Divergências",
    "Divergências por registro e dimensão",
    "Detalhes reportados pelo backend. Registros em quarentena permanecem separados."
  );
  const warnings = data.warnings || [];
  const groups = [];

  const blockItems = (data.divergent_dimensions || []).map((item) => ({
    id: item.example_id,
    dimension: humanize(item.dimension),
    type: "Hash de bloco",
    status: "Divergência",
    reason: integrityIssueReason(warnings, {
      exampleId: item.example_id,
      dimension: item.dimension
    })
  }));
  if (blockItems.length) {
    groups.push({ title: "Hashes dimensionais", items: blockItems, target: "example" });
  }

  const effectiveItems = (data.divergent_effective || []).map((item) => ({
    id: item.example_id,
    dimension: humanize(item.dimension),
    type: "Estado efetivo",
    status: "Divergência",
    reason: integrityIssueReason(warnings, {
      exampleId: item.example_id,
      dimension: item.dimension,
      codePrefix: "effective"
    })
  }));
  if (effectiveItems.length) {
    groups.push({ title: "Estado efetivo", items: effectiveItems, target: "example" });
  }

  const eligibilityItems = (data.divergent_eligibility || []).map((id) => ({
    id,
    dimension: "—",
    type: "Elegibilidade do exemplo",
    status: "Divergência",
    reason: integrityIssueReason(warnings, { exampleId: id, codePrefix: "eligibility" })
  }));
  if (eligibilityItems.length) {
    groups.push({ title: "Elegibilidade", items: eligibilityItems, target: "example" });
  }

  const rightsItems = (data.divergent_rights || []).map((id) => ({
    id,
    dimension: "—",
    type: "Direitos agregados",
    status: "Divergência",
    reason: integrityIssueReason(warnings, { exampleId: id, codePrefix: "rights" })
  }));
  if (rightsItems.length) {
    groups.push({ title: "Direitos agregados", items: rightsItems, target: "example" });
  }

  const catalogItems = (data.divergent_catalog || []).map((id) => ({
    id,
    dimension: "—",
    type: "Elegibilidade da fonte",
    status: "Divergência",
    reason: integrityIssueReason(warnings, { codePrefix: "catalog" })
  }));
  if (catalogItems.length) {
    groups.push({ title: "Catálogo de fontes", items: catalogItems, target: "source" });
  }

  if (!groups.length) {
    section.appendChild(
      createElement("p", {
        className: "empty-state",
        text: "Nenhuma divergência por registro ou dimensão foi reportada pela API."
      })
    );
  } else {
    groups.forEach((group) => {
      const details = document.createElement("details");
      details.className = "file-details check-details";
      details.appendChild(
        createElement("summary", {
          text: group.title + " · " + formatNumber(group.items.length) + " registro(s)"
        })
      );
      appendDivergenceTable(details, group.items, {
        title: group.title,
        target: group.target
      });
      section.appendChild(details);
    });
  }

  const quarantine = data.quarantine || [];
  section.appendChild(
    createElement("h4", { className: "record-subheading", text: "Registros em quarentena" })
  );
  if (!quarantine.length) {
    section.appendChild(
      createElement("p", { className: "empty-state", text: "Nenhum registro em quarentena." })
    );
  } else {
    const list = createElement("div", { className: "quarantine-list" });
    quarantine.forEach((item) => {
      const card = createElement("div", { className: "quarantine-item" });
      const head = createElement("div", { className: "quarantine-head" });
      head.appendChild(
        createElement("a", {
          className: "row-link",
          text: item.example_id || "—",
          attrs: {
            href: "/exemplos/" + encodeURIComponent(item.example_id || ""),
            "data-internal": ""
          }
        })
      );
      head.appendChild(smallBadge("Quarentena", "warning"));
      card.appendChild(head);
      appendChipList(card, item.reasons, (reason) => reason, "Motivo não informado.");
      list.appendChild(card);
    });
    section.appendChild(list);
  }

  return section;
}

function renderIntegrityManifest(data) {
  const section = createRecordSection(
    "Manifesto",
    "Cobertura de arquivos",
    "O manifesto não cobre necessariamente todos os arquivos existentes na Base."
  );
  const check = data.checks && data.checks.manifest;
  const unverified = data.manifest_unverified || [];
  const grid = createElement("div", { className: "coverage-grid" });

  const covered = createElement("article", { className: "coverage-card" });
  covered.appendChild(createElement("h4", { text: "Cobertos pelo manifesto" }));
  const coveredStatus = check
    ? Number(check.divergent) > 0
      ? "warning"
      : "verified"
    : "unverified";
  covered.appendChild(integrityBadge(coveredStatus));
  covered.appendChild(
    createElement("p", {
      className: "coverage-figure",
      text: check
        ? formatNumber(Number(check.ok) || 0) + "/" + formatNumber(Number(check.total) || 0)
        : "—"
    })
  );
  covered.appendChild(
    createElement("p", {
      className: "coverage-note",
      text: check
        ? "Arquivos listados no manifesto e conferidos contra o hash registrado."
        : "Verificação de manifesto indisponível na API."
    })
  );
  grid.appendChild(covered);

  const outside = createElement("article", { className: "coverage-card coverage-card--attention" });
  outside.appendChild(createElement("h4", { text: "Existem, mas estão fora do manifesto" }));
  outside.appendChild(
    smallBadge(unverified.length ? "Fora da cobertura · não verificado" : "Nenhum arquivo fora da cobertura", unverified.length ? "warning" : "neutral")
  );
  outside.appendChild(
    createElement("p", {
      className: "coverage-figure",
      text: formatNumber(unverified.length)
    })
  );
  outside.appendChild(
    createElement("p", {
      className: "coverage-note",
      text: "Esses arquivos existem na Base, mas não estão cobertos pelo manifesto. Eles não estão corrompidos por isso e também não foram verificados."
    })
  );
  if (unverified.length) {
    const details = document.createElement("details");
    details.className = "file-details";
    details.appendChild(createElement("summary", { text: "Ver arquivos fora da cobertura" }));
    const list = createElement("ul", { className: "file-list" });
    unverified.forEach((path) => {
      list.appendChild(createElement("li", { text: safePathLabel(path) }));
    });
    details.appendChild(list);
    outside.appendChild(details);
  }
  grid.appendChild(outside);

  const missing = createElement("article", { className: "coverage-card" });
  missing.appendChild(createElement("h4", { text: "Ausentes ou divergentes" }));
  const divergentFiles = check ? Number(check.divergent) || 0 : 0;
  missing.appendChild(
    smallBadge(
      divergentFiles ? formatNumber(divergentFiles) + " divergente(s)" : "Nenhum reportado",
      divergentFiles ? "danger" : "neutral"
    )
  );
  missing.appendChild(
    createElement("p", {
      className: "coverage-figure",
      text: formatNumber(divergentFiles)
    })
  );
  missing.appendChild(
    createElement("p", {
      className: "coverage-note",
      text: check
        ? "Arquivos do manifesto ausentes ou com hash divergente, conforme a verificação do backend."
        : "Verificação indisponível na API."
    })
  );
  grid.appendChild(missing);

  section.appendChild(grid);
  section.appendChild(
    createElement("p", {
      className: "section-footnote",
      text: "Arquivos fora do manifesto não são apresentados como verificados nem como corrompidos. A cobertura do manifesto é parcial por definição."
    })
  );
  return section;
}

function renderIntegrityIssuesPanel(data) {
  const section = createRecordSection(
    "Avisos",
    "Avisos e observações do backend",
    "Avisos não são convertidos em erros; divergências não são escondidas."
  );
  const warnings = data.warnings || [];
  const infos = data.infos || [];

  if (!warnings.length && !infos.length) {
    section.appendChild(
      createElement("p", { className: "empty-state", text: "Nenhum aviso ou observação registrado." })
    );
    return section;
  }

  if (warnings.length) {
    section.appendChild(createElement("h4", { className: "record-subheading", text: "Avisos" }));
    const list = createElement("ul", { className: "issue-list" });
    warnings.forEach((issue) => {
      const item = createElement("li", { className: "issue-item issue-item--warning" });
      item.appendChild(
        createElement("span", { className: "issue-code", text: issue.code || "aviso" })
      );
      item.appendChild(
        createElement("span", { className: "issue-message", text: issue.message || "Sem descrição." })
      );
      if (issue.example_id) {
        item.appendChild(
          createElement("a", {
            className: "row-link",
            text: issue.example_id,
            attrs: {
              href: "/exemplos/" + encodeURIComponent(issue.example_id),
              "data-internal": ""
            }
          })
        );
      }
      if (issue.dimension) {
        item.appendChild(smallBadge(humanize(issue.dimension), "neutral"));
      }
      list.appendChild(item);
    });
    section.appendChild(list);
  }

  if (infos.length) {
    section.appendChild(
      createElement("h4", { className: "record-subheading", text: "Observações" })
    );
    const list = createElement("ul", { className: "issue-list" });
    infos.forEach((issue) => {
      const item = createElement("li", { className: "issue-item" });
      item.appendChild(
        createElement("span", { className: "issue-code", text: issue.code || "observação" })
      );
      item.appendChild(
        createElement("span", { className: "issue-message", text: issue.message || "Sem descrição." })
      );
      list.appendChild(item);
    });
    section.appendChild(list);
  }
  return section;
}

function renderIntegritySecurity() {
  const section = createRecordSection(
    "Segurança",
    "Limites desta tela",
    "A integridade técnica não substitui revisão humana, editorial, jurídica ou agronômica."
  );
  const card = createElement("div", { className: "record-card" });
  const list = createElement("ul", { className: "security-list" });
  [
    "A Base de Datasets permanece a fonte da verdade.",
    "O AgroEco Curator é uma aplicação estritamente de leitura.",
    "As verificações não implicam aprovação humana ou jurídica.",
    "Integridade técnica não significa correção agronômica do conteúdo.",
    "Nenhuma operação desta tela modifica os arquivos originais da Base.",
    "PDFs originais e trechos protegidos não são abertos, listados ou servidos por esta interface."
  ].forEach((text) => {
    list.appendChild(createElement("li", { text }));
  });
  card.appendChild(list);
  section.appendChild(card);
  return section;
}

function renderIntegrityView(data) {
  clearStatusMessage(els.integrityView.status);
  const content = els.integrityView.content;
  clearNode(content);
  content.setAttribute("aria-busy", "false");

  const rows = buildIntegrityRows(data);
  const snapshot = renderIntegritySnapshot(data);
  content.appendChild(snapshot.section);
  content.appendChild(renderIntegrityMetrics(data, rows, snapshot.overall));
  content.appendChild(renderIntegrityChecks(data, rows));
  content.appendChild(renderIntegrityDivergences(data));
  content.appendChild(renderIntegrityManifest(data));
  content.appendChild(renderIntegrityIssuesPanel(data));
  content.appendChild(renderIntegritySecurity());

  const meta = integrityState.meta || integrityState.envelopeMeta || {};
  const snapshotId = meta.snapshot_id || null;
  const loadedAt = meta.loaded_at || null;
  setText(
    els.integrityView.stamp,
    snapshotId ? "Snapshot #" + snapshotId + " · " + formatDateTimeLong(loadedAt) : "Snapshot em memória"
  );
}

function renderIntegrityViewError(error) {
  const content = els.integrityView.content;
  clearNode(content);
  content.setAttribute("aria-busy", "false");
  setText(els.integrityView.stamp, "Falha ao consultar integridade");
  setStatusMessage(els.integrityView.status, {
    tone: "danger",
    title: "Não foi possível carregar a integridade",
    message:
      (error && error.message ? error.message : "Falha inesperada.") +
      " As demais áreas carregadas permanecem disponíveis.",
    action: {
      label: "Tentar novamente",
      onClick: () => loadIntegrityView()
    }
  });
}

async function loadIntegrityView() {
  const requestId = integrityState.requestId + 1;
  integrityState.requestId = requestId;
  integrityState.loading = true;
  els.integrityView.content.setAttribute("aria-busy", "true");
  clearNode(els.integrityView.content);
  setStatusMessage(els.integrityView.status, {
    tone: "info",
    title: "Carregando integridade",
    message: "Consultando as verificações do snapshot em memória."
  });

  const results = await Promise.allSettled([
    fetchJson("/api/integrity"),
    fetchJson("/api/meta"),
    fetchJson("/api/summary")
  ]);
  if (requestId !== integrityState.requestId) {
    return;
  }
  integrityState.loading = false;

  const integrityResult = results[0];
  if (integrityResult.status === "rejected") {
    integrityState.error = integrityResult.reason;
    renderIntegrityViewError(integrityResult.reason);
    return;
  }

  integrityState.error = null;
  integrityState.data = integrityResult.value.data;
  integrityState.envelopeMeta = integrityResult.value.meta || null;
  integrityState.meta =
    results[1].status === "fulfilled" ? results[1].value.data : null;
  integrityState.summary =
    results[2].status === "fulfilled" ? results[2].value.data : null;
  renderIntegrityView(integrityState.data);
}

function initialize() {
  document.addEventListener("click", handleInternalLink);
  window.addEventListener("popstate", () => renderRoute({ scroll: false }));

  document.querySelectorAll(".sort-button[data-sort]").forEach((button) => {
    button.addEventListener("click", () => {
      const base = examplesState.listState || readListState(state.route.params);
      const field = button.getAttribute("data-sort");
      const same = base.sort === field;
      const next = Object.assign({}, base, {
        sort: field,
        order: same && base.order === "asc" ? "desc" : same ? "asc" : "asc",
        offset: 0
      });
      navigateListState(next);
    });
  });

  if (els.examples.form) {
    els.examples.form.addEventListener("submit", (event) => {
      event.preventDefault();
      applyListFilters(true);
    });
  }
  if (els.examples.clear) {
    els.examples.clear.addEventListener("click", () => {
      if (els.examples.search) {
        els.examples.search.value = "";
      }
      const base = examplesState.listState || readListState(state.route.params);
      navigateListState({
        q: "",
        filters: {},
        sort: base.sort,
        order: base.order,
        limit: base.limit,
        offset: 0
      });
    });
  }
  if (els.examples.apply) {
    els.examples.apply.addEventListener("click", () => applyListFilters(true));
  }
  if (els.examples.sort) {
    els.examples.sort.addEventListener("change", () => {
      const next = currentFormListState();
      next.offset = 0;
      navigateListState(next);
    });
  }
  if (els.examples.order) {
    els.examples.order.addEventListener("change", () => {
      const next = currentFormListState();
      next.offset = 0;
      navigateListState(next);
    });
  }
  if (els.examples.pageSize) {
    els.examples.pageSize.addEventListener("change", () => {
      const next = currentFormListState();
      next.offset = 0;
      navigateListState(next);
    });
  }

  document.querySelectorAll(".sort-button[data-source-sort]").forEach((button) => {
    button.addEventListener("click", () => {
      const base = sourcesState.listState || readSourceListState(state.route.params);
      const field = normalizeSourceSortField(button.getAttribute("data-source-sort"));
      const same = base.sort === field;
      const next = Object.assign({}, base, {
        sort: field,
        order: same && base.order === "asc" ? "desc" : same ? "asc" : "asc",
        offset: 0
      });
      navigateSourceListState(next);
    });
  });

  if (els.sourceCatalog.form) {
    els.sourceCatalog.form.addEventListener("submit", (event) => {
      event.preventDefault();
      applySourceFilters(true);
    });
  }
  if (els.sourceCatalog.clear) {
    els.sourceCatalog.clear.addEventListener("click", () => {
      if (els.sourceCatalog.search) {
        els.sourceCatalog.search.value = "";
      }
      const base = sourcesState.listState || readSourceListState(state.route.params);
      navigateSourceListState({
        q: "",
        filters: {},
        sort: base.sort,
        order: base.order,
        limit: base.limit,
        offset: 0
      });
    });
  }
  if (els.sourceCatalog.apply) {
    els.sourceCatalog.apply.addEventListener("click", () => applySourceFilters(true));
  }
  if (els.sourceCatalog.sort) {
    els.sourceCatalog.sort.addEventListener("change", () => {
      const next = currentSourceFormState();
      next.offset = 0;
      navigateSourceListState(next);
    });
  }
  if (els.sourceCatalog.order) {
    els.sourceCatalog.order.addEventListener("change", () => {
      const next = currentSourceFormState();
      next.offset = 0;
      navigateSourceListState(next);
    });
  }
  if (els.sourceCatalog.pageSize) {
    els.sourceCatalog.pageSize.addEventListener("change", () => {
      const next = currentSourceFormState();
      next.offset = 0;
      navigateSourceListState(next);
    });
  }

  renderRoute({ scroll: false });
  if (!state.hasData && !state.loading) {
    loadDashboard();
  }
}

if (els.reloadButton) {
  els.reloadButton.addEventListener("click", handleReload);
}

initialize();
