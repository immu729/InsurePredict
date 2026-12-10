import {curveChart, trendChart} from "./charts.js";

const paths = {
  overview: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
  person: '<circle cx="12" cy="7" r="4"/><path d="M4 21v-2a5 5 0 0 1 5-5h6a5 5 0 0 1 5 5v2"/>',
  layers: '<path d="m12 2 10 5-10 5L2 7l10-5Zm-10 10 10 5 10-5M2 17l10 5 10-5"/>',
  graph: '<path d="M3 3v17h18M8 16v-3m5 3V9m5 7V5"/>',
  history: '<path d="M3 12a9 9 0 1 1 3 6.7M3 12V6m0 6h6m3-5v5l3 2"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8h.01"/>',
  code: '<path d="m8 6-6 6 6 6m8-12 6 6-6 6m-3-15-2 18"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  arrow: '<path d="M5 12h14m-6-6 6 6-6 6"/>',
  pulse: '<path d="M2 12h5l3-7 4 14 3-7h5"/>',
  check: '<circle cx="12" cy="12" r="9"/><path d="m8 12 2.5 2.5 5-5"/>',
  minus: '<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
  car: '<path d="m5 9 2-4h10l2 4m-15 0h16l1 3v5H3v-5l1-3Zm1 8v2m14-2v2M7 13h.01M17 13h.01"/>',
  upload: '<path d="M12 16V4m-5 5 5-5 5 5M4 15v5h16v-5"/>',
  download: '<path d="M12 4v12m-5-5 5 5 5-5M4 17v3h16v-3"/>',
};
const icon = (name, size = 18) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name]}</svg>`;
const nav = [
  ["Workspace", [
    ["/", "Overview", "overview"], ["/individual", "Individual Prediction", "person"],
    ["/batch", "Batch Prediction", "layers"], ["/model", "Model Analytics", "graph"],
    ["/history", "Prediction History", "history"],
  ]],
  ["Resources", [["/about", "About Project", "info"]]],
];
const page = location.pathname;
const title = nav.flatMap(([, items]) => items).find(([url]) => page === url)?.[1] ?? "Overview";
const main = document.querySelector("main");
const $ = (selector, root = document) => root.querySelector(selector);
const html = value => String(value ?? "").replace(/[&<>"']/g, match => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[match]);
const number = value => new Intl.NumberFormat("en").format(value);
const pct = value => value == null ? "—" : `${(value * 100).toFixed(1)}%`;
const decimal = value => value == null ? "—" : value.toFixed(3);
const date = value => new Intl.DateTimeFormat("en", {dateStyle: "medium", timeStyle: "short", timeZone: "UTC"}).format(new Date(value));

document.title = `${title} · InsurePredict`;
$("#breadcrumb").textContent = title;
$("#navigation").innerHTML = nav.map(([group, items]) => `<div class="nav-group"><div class="nav-label">${group}</div>
  ${items.map(([url, label, name]) => `<a class="nav-link" href="${url}" ${page === url ? 'aria-current="page"' : ""}>${icon(name, 17)}<span>${label}</span></a>`).join("")}</div>`).join("");
$("#mobile-toggle").innerHTML = icon("menu");
$("#docs-link").innerHTML = icon("code", 16);
$("#side-doc").insertAdjacentHTML("afterbegin", icon("code", 16));

function toggleMenu(open) {
  $("#sidebar").classList.toggle("open", open);
  $("#scrim").hidden = !open;
  $("#mobile-toggle").setAttribute("aria-expanded", String(open));
  if (open) $(".nav-link").focus();
}
$("#mobile-toggle").addEventListener("click", () => toggleMenu(!$("#sidebar").classList.contains("open")));
$("#scrim").addEventListener("click", () => { toggleMenu(false); $("#mobile-toggle").focus(); });
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && $("#sidebar").classList.contains("open")) {
    toggleMenu(false);
    $("#mobile-toggle").focus();
  }
});
fetch("/health").then(response => response.json()).then(updateStatus).catch(() => updateStatus({status: "degraded"}));

function updateStatus(status) {
  const ready = status.status === "ready";
  $("#top-status").innerHTML = `<span class="light ${ready ? "" : "offline"}"></span>${ready ? "Model online" : "Model unavailable"}`;
  $("#system-status").innerHTML = `<span class="light ${ready ? "" : "offline"}"></span><span>${ready ? "Model ready" : "Check model setup"}</span>`;
}

async function api(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Could not reach the server. Check your connection and try again.");
  }
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    const detail = payload.detail;
    const message = typeof detail === "string" ? detail : detail?.message ?? (Array.isArray(detail) ? "Check the highlighted input requirements." : "The request could not be completed.");
    const error = new Error(message);
    error.issues = Array.isArray(detail) ? detail.map(item => ({field: item.loc.at(-1), message: item.msg})) : detail?.issues;
    throw error;
  }
  return response.json();
}

function alert(error) {
  return `<div class="notice error" role="alert">${html(error.message)}
    ${error.issues?.length ? `<ul>${error.issues.map(issue => `<li>${issue.row ? `Row ${issue.row} · ` : ""}${issue.field ? `${html(issue.field)}: ` : ""}${html(issue.message)}</li>`).join("")}</ul>` : ""}
  </div>`;
}

const heading = (description, action = "") => `<div class="page-head"><div><h1>${title}</h1><p>${description}</p></div>${action}</div>`;
const panelHead = (name, sub, action = "") => `<div class="panel-head"><div><h2>${name}</h2>${sub ? `<p>${sub}</p>` : ""}</div>${action}</div>`;
const buttonLink = (url, text, symbol, kind = "primary") => `<a class="button ${kind}" href="${url}">${icon(symbol, 15)}${text}</a>`;
const demoNotice = total => total ? `<div class="notice">${icon("info", 14)} This workspace includes ${number(total)} scores from synthetic customer profiles. History labels each as Demo.</div>` : "";
const stat = (name, value, note, symbol, color = "") => `<article class="card stat"><div class="stat-top"><span class="stat-icon ${color}">${icon(symbol, 17)}</span>${name}</div><strong class="stat-number">${value}</strong><span class="stat-note">${note}</span></article>`;
const badge = prediction => `<span class="pill ${prediction ? "positive" : ""}">${prediction ? "Interested" : "Not interested"}</span>`;
const metricTiles = metrics => `<div class="model-overview">${[
  ["ROC–AUC", decimal(metrics.roc_auc)], ["PR–AUC (AP)", decimal(metrics.pr_auc)],
  ["F1 score", decimal(metrics.f1)], ["Recall", pct(metrics.recall)],
].map(([label, value]) => `<div>${label}<strong>${value}</strong></div>`).join("")}</div>`;

function trendMarkup(records) {
  return `${trendChart(records.trend)}<div class="chart-legend"><span class="key">All predictions</span><span class="key" style="--key:#8aa5f7">Interested</span><span>Daily totals · UTC</span></div>`;
}

function overviewDistribution(records, segment = "outcome") {
  if (segment === "vehicle") {
    const ages = [["< 1 Year", "Under 1 year"], ["1-2 Year", "1–2 years"], ["> 2 Years", "Over 2 years"]];
    const max = Math.max(1, ...Object.values(records.vehicle_age));
    return `<div class="importance" style="min-height:176px;align-content:center">
      ${ages.map(([name, label]) => {
        const count = records.vehicle_age[name] ?? 0;
        return `<div class="bar-row"><span>${label}</span><span class="bar-track" aria-hidden="true"><i style="width:${count / max * 100}%"></i></span><span class="bar-value">${number(count)}</span></div>`;
      }).join("")}</div>`;
  }
  return `<div class="donut-layout"><div class="donut ${records.total ? "" : "empty"}" style="--portion:${records.interest_rate * 100}%">
    <div class="donut-inner"><strong>${number(records.total)}</strong><span>Total scores</span></div></div>
    <div class="distribution"><div><span class="key">Interested</span><strong>${number(records.interested)}</strong></div>
    <div><span class="key" style="--key:#dce6fd">Not interested</span><strong>${number(records.not_interested)}</strong></div></div></div>`;
}

async function overview() {
  main.innerHTML = heading("Vehicle insurance cross-sell activity and model performance.", buttonLink("/individual", "New prediction", "plus")) + `
    <section class="hero"><div><span class="eyebrow">${icon("pulse", 14)} Vehicle insurance cross-sell</span>
      <h2>Find customers likely<br>to express interest</h2>
      <p>Score individual profiles or a campaign list to prioritize vehicle insurance outreach.</p>
      <a class="button" href="/batch">Score a CSV ${icon("arrow", 14)}</a>
    </div></section><div id="overview-data" aria-live="polite"><p class="loading">Loading prediction records…</p></div>`;
  const [records, model] = await Promise.allSettled([api("/analytics"), api("/model/metrics")]);
  $("#overview-data").innerHTML = (records.status === "fulfilled" ? `
    ${demoNotice(records.value.demo)}
    <div class="grid stats">
      ${stat("Total predictions", number(records.value.total), "All saved scores", "layers")}
      ${stat("Predicted interested", number(records.value.interested), "At or above threshold", "check", "green")}
      ${stat("Predicted not interested", number(records.value.not_interested), "Below threshold", "minus", "slate")}
      ${stat("Predicted interest rate", pct(records.value.interest_rate), "Share of saved predictions", "target", "violet")}
    </div>
    <div class="grid chart-grid">
      <section class="card panel">${panelHead("Prediction trends", "Daily scoring volume and predicted interest", '<label><span class="sr-only">Date range</span><select class="select-small" id="days"><option value="7">Last 7 days</option><option value="30">Last 30 days</option></select></label>')}
        <div id="trend-chart">${trendMarkup(records.value)}</div>
      </section>
      <section class="card panel">${panelHead("Customer distribution", "Breakdown of saved profiles", '<label><span class="sr-only">Distribution by</span><select class="select-small" id="segment"><option value="outcome">By outcome</option><option value="vehicle">By vehicle age</option></select></label>')}
        <div id="segment-chart">${overviewDistribution(records.value)}</div>
      </section>
    </div>` : alert(records.reason)) + `
    <section class="card panel">${panelHead("Model performance", model.status === "fulfilled" ? `${html(model.value.info.model)} · Held-out test set · ${number(model.value.info.test_rows)} customers` : "Held-out test set", buttonLink("/model", "Model analytics", "arrow", "quiet"))}
    ${model.status === "fulfilled" ? metricTiles(model.value.metrics) : alert(model.reason)}</section>`;
  $("#segment")?.addEventListener("change", event => {
    $("#segment-chart").innerHTML = overviewDistribution(records.value, event.currentTarget.value);
  });
  $("#days")?.addEventListener("change", async event => {
    const days = event.currentTarget.value;
    $("#trend-chart").setAttribute("aria-busy", "true");
    try {
      const result = await api(`/analytics?days=${days}`);
      if ($("#days").value === days) $("#trend-chart").innerHTML = trendMarkup(result);
    } catch (error) {
      if ($("#days").value === days) $("#trend-chart").innerHTML = alert(error);
    } finally {
      if ($("#days").value === days) $("#trend-chart").removeAttribute("aria-busy");
    }
  });
}

const input = (key, label, placeholder, min, max, step = 1, note = "") => `<label class="field">${label}<input required type="number" name="${key}" min="${min}" max="${max}" step="${step}" placeholder="${placeholder}">${note ? `<small>${note}</small>` : ""}</label>`;
const select = (key, label, values) => `<label class="field">${label}<select required name="${key}"><option value="">Select an option</option>${values.map(([value, text]) => `<option value="${html(value)}">${html(text)}</option>`).join("")}</select></label>`;
const yesNo = [[1, "Yes"], [0, "No"]];
const syntheticCustomer = {
  Gender: "Female", Age: 44, Driving_License: 1, Region_Code: 28, Previously_Insured: 0,
  Vehicle_Age: "1-2 Year", Vehicle_Damage: "Yes", Annual_Premium: 34000, Policy_Sales_Channel: 26, Vintage: 170,
};

function individual() {
  main.innerHTML = heading("Estimate the likelihood that a customer will express interest in vehicle insurance.") + `
    <div class="grid form-layout">
    <form id="individual-form" class="card panel">
      <div id="form-error" aria-live="polite"></div>
      <fieldset><legend class="fieldset-heading"><span class="section-icon">${icon("person", 16)}</span><h2>Customer information</h2></legend>
        <div class="fields">
          ${select("Gender", "Gender", [["Female", "Female"], ["Male", "Male"]])}
          ${input("Age", "Customer age", "e.g. 44", 18, 100)}
          ${select("Driving_License", "Driving licence", yesNo)}
          ${input("Region_Code", "Region code", "0–52", 0, 52)}
          ${input("Vintage", "Customer tenure (days)", "e.g. 170", 0, 3650)}
          ${input("Policy_Sales_Channel", "Policy sales channel", "1–163", 1, 163)}
        </div>
      </fieldset>
      <fieldset><legend class="fieldset-heading"><span class="section-icon">${icon("car", 16)}</span><h2>Vehicle and policy information</h2></legend>
        <div class="fields">
          ${select("Vehicle_Age", "Vehicle age", [["< 1 Year", "Under 1 year"], ["1-2 Year", "1–2 years"], ["> 2 Years", "Over 2 years"]])}
          ${select("Vehicle_Damage", "Previous vehicle damage", [["Yes", "Yes"], ["No", "No"]])}
          ${select("Previously_Insured", "Previously insured", yesNo)}
          ${input("Annual_Premium", "Annual premium", "e.g. 34000", 0, 1000000, "any", "Use the source dataset’s currency units.")}
        </div>
      </fieldset>
      <div class="form-actions">
        <button id="score" class="button primary" type="submit">${icon("pulse", 16)} Run prediction</button>
        <button id="example" class="button secondary" type="button">Fill synthetic example</button>
      </div>
    </form>
    <section class="card panel" id="prediction-result" aria-live="polite">
      ${panelHead("Prediction result", "Interest probability and individual factors")}
      <div class="result-placeholder"><span class="section-icon">${icon("target", 22)}</span><p>Run a prediction to see how the model scored the profile.</p></div>
    </section>
    </div>`;
  const form = $("#individual-form");
  $("#example").addEventListener("click", () => {
    for (const [key, value] of Object.entries(syntheticCustomer)) form.elements[key].value = value;
  });
  form.addEventListener("submit", async event => {
    event.preventDefault();
    const inputs = Object.fromEntries(new FormData(form));
    const isDemo = Object.entries(syntheticCustomer).every(([key, value]) => inputs[key] === String(value));
    const submit = $("#score");
    submit.disabled = true;
    submit.textContent = "Scoring…";
    $("#form-error").replaceChildren();
    $("#prediction-result").setAttribute("aria-busy", "true");
    try {
      const result = await api(isDemo ? "/predict?demo=true" : "/predict", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(inputs)});
      $("#prediction-result").innerHTML = `${panelHead("Prediction result", "Estimated probability of expressing interest")}
        ${badge(result.predicted_class)}<div class="score">${pct(result.probability)}</div>
        <p class="meta">${result.source === "demo" ? "Synthetic example · " : ""}Decision threshold ${pct(result.threshold)} · Model ${html(result.model_version)}</p>
        <h3 style="margin-top:18px">Factors affecting this score</h3>
        <ul class="factor-list">${result.explanation.map(factor => {
          const effect = factor.probability_delta * 100;
          const describe = value => ["Driving_License", "Previously_Insured"].includes(factor.feature) ? (value ? "Yes" : "No") : value;
          return `<li><strong>${html(factor.label)}</strong><span class="${effect >= 0 ? "effect-up" : "effect-down"}">${effect >= 0 ? "+" : ""}${effect.toFixed(1)} pp</span>
            <small>${html(describe(factor.value))} compared with reference ${html(describe(factor.reference))}</small></li>`;
        }).join("")}</ul>
        <p class="muted">Each factor shows the score change from its reference value while holding other inputs fixed. Changes may interact and do not establish causation.</p>`;
    } catch (error) {
      $("#form-error").innerHTML = alert(error);
    } finally {
      submit.disabled = false;
      submit.innerHTML = `${icon("pulse", 16)} Run prediction`;
      $("#prediction-result").removeAttribute("aria-busy");
    }
  });
}

function downloadCsv(rows, filename) {
  const csv = rows.map(row => row.map(cell => `"${String(cell ?? "").replaceAll('"', '""')}"`).join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob([csv], {type: "text/csv;charset=utf-8"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

function batch() {
  main.innerHTML = heading("Upload customer profiles and export their model scores.", buttonLink("/predict/template.csv", "Download CSV template", "download", "secondary")) + `
    <section class="card panel gap-after">
      ${panelHead("Upload customer CSV", "UTF-8 CSV · 2 MiB maximum · Up to 1,000 customers")}
      <form id="batch-form">
        <div class="upload" id="drop-zone"><span class="section-icon">${icon("upload", 17)}</span>
          <label for="csv-file"><strong>Choose a CSV file or drop it here</strong></label>
          <input id="csv-file" name="file" type="file" accept=".csv,text/csv" required>
          <p class="muted">The template includes one synthetic customer row.</p>
        </div>
        <div id="batch-error" aria-live="polite"></div>
        <button type="submit" class="button primary" id="batch-score">${icon("pulse", 16)} Score customers</button>
      </form>
    </section>
    <div id="batch-results" aria-live="polite"></div>`;
  const file = $("#csv-file");
  const zone = $("#drop-zone");
  for (const type of ["dragover", "dragleave", "drop"]) {
    zone.addEventListener(type, event => {
      event.preventDefault();
      zone.classList.toggle("drag", type === "dragover");
      if (type === "drop" && event.dataTransfer.files.length === 1) file.files = event.dataTransfer.files;
      else if (type === "drop") $("#batch-error").innerHTML = alert(new Error("Choose one CSV file."));
    });
  }
  $("#batch-form").addEventListener("submit", async event => {
    event.preventDefault();
    const button = $("#batch-score");
    $("#batch-error").replaceChildren();
    if (!file.files[0]?.name.toLowerCase().endsWith(".csv") || file.files[0].size > 2 * 1024 * 1024) {
      $("#batch-error").innerHTML = alert(new Error("Choose a CSV file that is 2 MiB or smaller."));
      return;
    }
    button.disabled = true;
    button.textContent = "Scoring customers…";
    try {
      showBatch(await api("/predict/batch", {method: "POST", body: new FormData(event.currentTarget)}));
    } catch (error) {
      $("#batch-error").innerHTML = alert(error);
    } finally {
      button.disabled = false;
      button.innerHTML = `${icon("pulse", 16)} Score customers`;
    }
  });
}

function showBatch(result) {
  const fields = [["row", "CSV row"], ["predicted_class", "Prediction"], ["probability", "Interest probability"]];
  let sort = "row";
  let reverse = false;
  const output = $("#batch-results");
  output.innerHTML = `<section class="card panel">${panelHead("Batch results", `${number(result.count)} saved customer scores · Batch ${html(result.batch_id)}`, `<button class="button secondary" id="batch-export">${icon("download", 15)} Export scores</button>`)}
    <div class="table-scroll"><table><thead><tr>${fields.map(([key, label]) => `<th data-field="${key}" scope="col"><button data-sort="${key}">${label} <span aria-hidden="true">↕</span></button></th>`).join("")}<th scope="col">Model version</th></tr></thead><tbody id="batch-body"></tbody></table></div></section>`;
  const sorted = () => [...result.predictions].sort((a, b) => (reverse ? -1 : 1) * (a[sort] - b[sort]) || a.row - b.row);
  const render = () => {
    for (const th of output.querySelectorAll("th[data-field]")) {
      th.removeAttribute("aria-sort");
      const active = th.dataset.field === sort;
      if (active) th.setAttribute("aria-sort", reverse ? "descending" : "ascending");
      $("span", th).textContent = active ? (reverse ? "↓" : "↑") : "↕";
    }
    $("#batch-body").innerHTML = sorted().map(row => `<tr><td>${row.row}</td><td>${badge(row.predicted_class)}</td><td>${pct(row.probability)}</td><td>${html(row.model_version)}</td></tr>`).join("");
  };
  for (const button of output.querySelectorAll("[data-sort]")) {
    button.addEventListener("click", () => {
      const key = button.dataset.sort;
      reverse = key === sort ? !reverse : false;
      sort = key;
      render();
    });
  }
  $("#batch-export").addEventListener("click", () => {
    const columns = ["row", "id", "predicted_class", "probability", "threshold", "model_version", "timestamp", "batch_id"];
    downloadCsv([columns, ...sorted().map(row => columns.map(column => row[column]))], "insurepredict-batch.csv");
  });
  render();
}

function history() {
  main.innerHTML = heading("Review and export scores saved by this workspace.") + `
  <section class="card panel">
    ${panelHead("Saved predictions", "Timestamps shown in UTC", '<a class="button secondary" id="history-export" href="/predictions/history/export">' + icon("download", 15) + ' Export CSV</a>')}
    <div class="controls">
      <input id="history-search" type="search" maxlength="100" aria-label="Search predictions" placeholder="Search prediction ID, batch ID or version">
      <select id="history-class" aria-label="Prediction outcome"><option value="">All outcomes</option><option value="1">Interested</option><option value="0">Not interested</option></select>
      <select id="history-source" aria-label="Prediction source"><option value="">All sources</option><option value="individual">Individual</option><option value="batch">Batch</option><option value="demo">Demo</option></select>
    </div>
    <div id="history-results" aria-live="polite"></div>
  </section>`;
  let offset = 0;
  let revision = 0;
  const limit = 20;
  let debounce;
  const container = $("#history-results");

  async function load() {
    const request = ++revision;
    const filters = new URLSearchParams();
    for (const [key, selector] of [["search", "#history-search"], ["predicted_class", "#history-class"], ["source", "#history-source"]]) {
      const value = $(selector).value.trim();
      if (value) filters.set(key, value);
    }
    $("#history-export").href = `/predictions/history/export?${filters}`;
    filters.set("offset", offset);
    filters.set("limit", limit);
    container.setAttribute("aria-busy", "true");
    try {
      const result = await api(`/predictions/history?${filters}`);
      if (request !== revision) return;
      if (!result.items.length) {
        container.innerHTML = '<p class="empty-message">No predictions match these filters.</p>';
        return;
      }
      container.innerHTML = `<div class="table-scroll"><table>
        <thead><tr>${["Prediction ID", "Timestamp", "Prediction", "Probability", "Source", "Model version"].map(name => `<th scope="col">${name}</th>`).join("")}</tr></thead>
        <tbody>${result.items.map(row => `<tr><td title="${html(row.id)}">${html(row.id.slice(0, 8))}</td><td>${date(row.timestamp)}</td>
          <td>${badge(row.predicted_class)}</td><td>${pct(row.probability)}</td>
          <td><span class="pill ${row.source === "demo" ? "demo" : ""}">${html(row.source[0].toUpperCase() + row.source.slice(1))}</span></td>
          <td>${html(row.model_version)}</td></tr>`).join("")}</tbody></table></div>
        <div class="pager"><span>${number(offset + 1)}–${number(offset + result.items.length)} of ${number(result.total)}</span>
          <div><button id="previous" class="button secondary" ${offset === 0 ? "disabled" : ""}>Previous</button>
          <button id="next" class="button secondary" ${offset + limit >= result.total ? "disabled" : ""}>Next</button></div></div>`;
      $("#previous").addEventListener("click", () => { offset -= limit; load(); });
      $("#next").addEventListener("click", () => { offset += limit; load(); });
    } catch (error) {
      if (request === revision) container.innerHTML = alert(error);
    } finally {
      if (request === revision) container.removeAttribute("aria-busy");
    }
  }
  $("#history-search").addEventListener("input", () => {
    clearTimeout(debounce);
    revision++;
    offset = 0;
    debounce = setTimeout(load, 250);
  });
  for (const filter of ["#history-class", "#history-source"]) {
    $(filter).addEventListener("change", () => { clearTimeout(debounce); offset = 0; load(); });
  }
  load();
}

async function analyticsPage() {
  main.innerHTML = heading("Compare candidate models and inspect the selected model’s held-out results.", `<a class="button secondary" href="/model/metrics" download="insurepredict-evaluation.json">${icon("download", 15)} Evaluation JSON</a>`) + '<div id="model-results" aria-live="polite"><p class="loading">Loading the model report…</p></div>';
  try {
    const report = await api("/model/metrics");
    const {info, metrics, comparison, feature_importance: importance} = report;
    const [[tn, fp], [fn, tp]] = metrics.confusion_matrix;
    const max = Math.max(.001, ...importance.map(row => Math.abs(row.importance)));
    $("#model-results").innerHTML = `
      <section class="card panel gap-after">${panelHead(html(info.model), `Model ${html(info.version)} · ${number(info.test_rows)} held-out customers`, `<span class="pill">Threshold ${pct(info.threshold)}</span>`)}
      ${metricTiles(metrics)}
      <div class="chart-legend"><span>Accuracy ${pct(metrics.accuracy)}</span><span>Precision ${pct(metrics.precision)}</span><span>Positive prevalence ${pct(metrics.prevalence)}</span></div></section>
      <section class="card panel gap-after">${panelHead("Candidate comparison", "Mean stratified validation results · Selection by average precision")}
      <div class="table-scroll"><table><thead><tr>${["Model", "PR–AUC (AP)", "Fold SD", "ROC–AUC", "Best parameters"].map(label => `<th scope="col">${label}</th>`).join("")}</tr></thead>
      <tbody>${comparison.map(row => `<tr><td><strong>${html(row.model)}</strong> ${row.model === info.model ? '<span class="pill positive">Selected</span>' : ""}</td>
        <td>${decimal(row.pr_auc)}</td><td>${decimal(row.pr_auc_std)}</td><td>${decimal(row.roc_auc)}</td>
        <td>${html(Object.entries(row.parameters).map(([key, value]) => `${key} = ${value}`).join(", "))}</td></tr>`).join("")}</tbody></table></div></section>
      <div class="grid equal gap-after">
        <section class="card panel">${panelHead("ROC curve", `Area under curve ${decimal(metrics.roc_auc)}`)}
          ${curveChart(metrics.roc_curve, "False positive rate", "True positive rate", "diagonal", "Receiver operating characteristic curve")}</section>
        <section class="card panel">${panelHead("Precision–recall curve", `Average precision ${decimal(metrics.pr_auc)} · Baseline ${pct(metrics.prevalence)}`)}
          ${curveChart(metrics.precision_recall_curve, "Recall", "Precision", metrics.prevalence, "Precision-recall curve")}</section>
      </div>
      <div class="grid equal gap-after">
        <section class="card panel">${panelHead("Confusion matrix", `Decisions at the ${pct(info.threshold)} classification threshold`)}
          <div class="matrix" role="table" aria-label="Confusion matrix">
            <div role="row" style="display:contents"><span role="columnheader">Actual / predicted</span><span role="columnheader">Not interested</span><span role="columnheader">Interested</span></div>
            <div role="row" style="display:contents"><span role="rowheader">Not interested</span><strong role="cell" class="good" title="True negatives">${number(tn)}</strong><strong role="cell" title="False positives">${number(fp)}</strong></div>
            <div role="row" style="display:contents"><span role="rowheader">Interested</span><strong role="cell" title="False negatives">${number(fn)}</strong><strong role="cell" class="good" title="True positives">${number(tp)}</strong></div>
          </div>
        </section>
        <section class="card panel">${panelHead("Probability calibration", `Brier score ${decimal(metrics.calibration.brier)} · Before calibration ${decimal(metrics.calibration.uncalibrated_brier)}`)}
          ${curveChart(metrics.calibration.curve, "Predicted probability", "Observed interest rate", "diagonal", "Calibration reliability curve")}</section>
      </div>
      <section class="card panel">${panelHead("Global feature importance", "Mean change in average precision when a feature is shuffled in the calibration sample.")}
        <div class="importance">${importance.map(row => `<div class="bar-row"><span>${html(row.label)}</span><span class="bar-track" aria-hidden="true"><i class="${row.importance < 0 ? "negative" : ""}" style="width:${Math.abs(row.importance) / max * 100}%"></i></span><span class="bar-value">${row.importance.toFixed(4)}</span></div>`).join("")}</div>
      </section>`;
  } catch (error) {
    $("#model-results").innerHTML = alert(error);
  }
}

async function about() {
  main.innerHTML = heading("Business context, methodology and project provenance.") + `
    <div class="grid equal">
      <section class="card panel prose"><h2>Business problem</h2>
        <p>Insurers can use response probabilities to prioritize outreach to existing customers for a vehicle insurance offer. The model predicts whether a customer would express purchase interest.</p>
        <p>Campaign teams can use scores alongside consent, contact rules, and customer preferences.</p></section>
      <section class="card panel prose"><h2>Dataset</h2>
        <p>The historical cross-sell dataset contains 381,109 labeled records in the original CSV. Its target, Response, marks interest as 1 and no interest as 0. Customer IDs are excluded from features.</p>
        <p>The notebook’s source is a public mirror of the <a href="https://www.kaggle.com/datasets/annantkumarsingh/health-insurance-cross-sell-prediction-data">Health Insurance Cross Sell Prediction dataset</a>, listed under CC0.</p></section>
      <section class="card panel prose"><h2>Machine learning workflow</h2>
        <p>Validated data goes through grouped stratified splits. Fold-local imputation, encoding, scaling, and class weighting are fit on training data. Logistic regression and random forest compete on average precision.</p>
        <p>A separate split sets the probability calibration and decision threshold. A frozen test set supplies the final reported metrics.</p></section>
      <section class="card panel prose"><h2>System architecture</h2>
        <p>Python, pandas and scikit-learn train a versioned Joblib pipeline. FastAPI and Pydantic serve predictions to this dashboard. SQLite stores scores and model metadata.</p>
        <div class="pipeline"><span>CSV / MongoDB</span> → <span>Training</span> → <span>Joblib</span> → <span>FastAPI</span> → <span>Dashboard + SQLite</span></div></section>
      <section class="card panel prose"><h2>Limitations</h2>
        <ul><li>Historical interest is a proxy for conversion. Campaign performance and calibration can shift over time.</li>
        <li>Demographic and geographic fields may reflect historic bias. Review subgroup behavior before campaign use.</li>
        <li>Feature perturbations describe model sensitivity. Correlated features can make their effects difficult to interpret.</li></ul></section>
      <section class="card panel prose"><h2>Project attribution</h2>
        <p>Adapted from Vehicle-Insurance-Domain by Dipan Mondal, © 2025, released under the MIT License.</p>
        <p>This revision replaces the credential-dependent workflow with local training and storage, a calibrated model comparison, batch scoring, explainability, and a responsive analytics interface.</p>
        <p><a href="/docs">Read the interactive API documentation</a></p></section>
    </div>`;
}

const renderPage = {"/": overview, "/individual": individual, "/batch": batch, "/model": analyticsPage, "/history": history, "/about": about};
Promise.resolve().then(renderPage[page] ?? overview).catch(error => { main.innerHTML = heading("Vehicle insurance prediction workspace.") + alert(error); });
