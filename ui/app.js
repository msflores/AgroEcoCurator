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
  pendingList: document.getElementById("pending-list")
};

const state = {
  data: null,
  hasData: false,
  loading: false,
  reloading: false,
  cooldown: 0,
  cooldownTimer: null,
  lastSuccessfulLoad: null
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
  flag: "Sinalizado (automatizada)",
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

if (els.reloadButton) {
  els.reloadButton.addEventListener("click", handleReload);
}

loadDashboard();
