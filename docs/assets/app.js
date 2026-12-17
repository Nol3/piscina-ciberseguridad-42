/* Piscina de Ciberseguridad 42 — render del catálogo, filtros y ficha. Sin dependencias. */
(function () {
  "use strict";

  var data = window.PISCINA_DATA;
  if (!data || !Array.isArray(data.projects)) {
    console.error("Falta assets/projects.js (ejecuta scripts/build_site_data.py).");
    return;
  }

  var meta = data.meta || {};
  var repo = String(meta.repo || "").replace(/\/+$/, "");
  var branch = meta.branch || "main";
  var projects = data.projects.slice().sort(function (a, b) { return a.order - b.order; });
  var byId = {};
  projects.forEach(function (p) { byId[p.id] = p; });

  function esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function blobUrl(path) { return repo + "/blob/" + branch + "/" + String(path).split("/").map(encodeURIComponent).join("/"); }
  function treeUrl(path) { return repo + "/tree/" + branch + "/" + String(path).split("/").map(encodeURIComponent).join("/"); }

  /* Reescribe los enlaces al repo con la URL de data/projects.json */
  Array.prototype.forEach.call(document.querySelectorAll("[data-repo-link]"), function (a) {
    if (!repo) return;
    var href = a.getAttribute("href") || "";
    if (href.indexOf("https://github.com/") === 0 && meta.repoLabel) {
      a.setAttribute("href", href.replace("https://github.com/" + meta.repoLabel, repo));
    }
  });

  var ICONS = {
    spider: '<circle cx="12" cy="12" r="3.1"/><path d="M12 8.9V4.5M12 15.1v4.4M8.9 10.3 5.3 7.6M15.1 10.3l3.6-2.7M8.9 13.7l-3.6 2.7M15.1 13.7l3.6 2.7M7 12H3.2M21 12h-3.8"/>',
    key: '<circle cx="7.6" cy="12" r="3.6"/><path d="M11.2 12h9.3M16.2 12v3M19.4 12v2"/>',
    onion: '<path d="M12 3.8c1.7 1.5 1.7 3.1 0 4.6"/><circle cx="12" cy="14" r="6.4"/><circle cx="12" cy="14" r="3.4"/><path d="M12 3.8v3.2"/>',
    binary: '<rect x="4" y="6" width="5" height="12" rx="1.4"/><rect x="15" y="6" width="5" height="12" rx="1.4"/><path d="M12 4.5v15"/>',
    lock: '<rect x="5" y="10.6" width="14" height="9.4" rx="2"/><path d="M8.2 10.6V7.8a3.8 3.8 0 0 1 7.6 0v2.8"/><circle cx="12" cy="15.3" r="1.3"/>',
    radar: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><path d="M12 12l5.4-5.4"/><circle cx="12" cy="12" r="1.1" fill="currentColor" stroke="none"/>',
    network: '<circle cx="12" cy="5.2" r="2.1"/><circle cx="5.2" cy="18" r="2.1"/><circle cx="18.8" cy="18" r="2.1"/><path d="M10.9 7.1 6.2 16.1M13.1 7.1l4.7 9M7.3 18h9.4"/>',
    database: '<ellipse cx="12" cy="6.2" rx="6.8" ry="2.9"/><path d="M5.2 6.2v5.8c0 1.6 3 2.9 6.8 2.9s6.8-1.3 6.8-2.9V6.2M5.2 12v5.8c0 1.6 3 2.9 6.8 2.9s6.8-1.3 6.8-2.9V12"/>',
    book: '<path d="M5 5.6A2.6 2.6 0 0 1 7.6 3H19v14.4H7.6A2.6 2.6 0 0 0 5 20z"/><path d="M5 20a2.6 2.6 0 0 1 2.6-2.6H19"/>'
  };
  function icon(name) {
    var body = ICONS[name] || ICONS.book;
    return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + body + "</svg>";
  }

  /* ---------- Filtros ---------- */
  var filtersEl = document.getElementById("filters");
  var searchEl = document.getElementById("search");
  var gridEl = document.getElementById("project-grid");
  var countEl = document.getElementById("result-count");
  var emptyEl = document.getElementById("empty");
  var state = { tag: "all", q: "" };

  (data.filters || [{ id: "all", label: "Todos" }]).forEach(function (f) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "filter";
    b.dataset.filter = f.id;
    b.textContent = f.label;
    b.setAttribute("aria-pressed", f.id === "all" ? "true" : "false");
    b.addEventListener("click", function () {
      state.tag = f.id;
      Array.prototype.forEach.call(filtersEl.querySelectorAll(".filter"), function (x) {
        x.setAttribute("aria-pressed", String(x.dataset.filter === f.id));
      });
      applyFilters();
    });
    filtersEl.appendChild(b);
  });

  /* ---------- Tarjetas ---------- */
  var index = {};
  projects.forEach(function (p) {
    var card = document.createElement("article");
    card.className = "card";
    card.id = "card-" + p.id;
    card.dataset.tags = (p.tags || []).join(" ");
    card.dataset.id = p.id;
    card.style.setProperty("--accent", p.accent || "var(--accent)");
    index[p.id] = [p.name, p.domain, p.module, p.tagline, p.summary, (p.stack || []).join(" "),
      (p.highlights || []).join(" "), p.verified, p.verifiedDetail, (p.tags || []).join(" ")].join(" ").toLowerCase();

    var points = (p.highlights || []).slice(0, 2).map(function (h) {
      return "<li>" + esc(h) + "</li>";
    }).join("");
    var stack = (p.stack || []).slice(0, 4).map(function (s) {
      return "<li>" + esc(s) + "</li>";
    }).join("");
    var readme = p.docs && p.docs.length ? p.docs[0].path : (p.path + "/README.md");

    card.innerHTML =
      '<div class="card-top">' +
        '<span class="card-order">' + esc(String(p.order).padStart(2, "0")) + "</span>" +
        '<span class="card-module">' + esc(p.module) + "</span>" +
        '<span class="card-icon" aria-hidden="true">' + icon(p.icon) + "</span>" +
      "</div>" +
      '<h3 class="card-title">' + esc(p.name) + "</h3>" +
      '<p class="card-tagline">' + esc(p.tagline) + "</p>" +
      '<p class="card-summary">' + esc(p.summary) + "</p>" +
      '<ul class="card-points" aria-label="Puntos de interés">' + points + "</ul>" +
      '<ul class="chips" aria-label="Stack">' + stack + "</ul>" +
      '<div class="card-foot">' +
        '<span class="badge badge-ok"><span aria-hidden="true">✓</span>' + esc(p.verified) + "</span>" +
        '<div class="card-actions">' +
          '<button type="button" class="btn-mini" data-open="' + esc(p.id) + '" aria-haspopup="dialog">Ficha</button>' +
          (repo ? '<a class="btn-mini btn-mini-ghost" href="' + esc(blobUrl(readme)) + '" rel="noopener">README <span aria-hidden="true">↗</span></a>' : "") +
        "</div>" +
      "</div>";
    gridEl.appendChild(card);
  });

  function applyFilters() {
    var shown = 0;
    projects.forEach(function (p) {
      var card = document.getElementById("card-" + p.id);
      var tagOk = state.tag === "all" || (p.tags || []).indexOf(state.tag) !== -1;
      var qOk = !state.q || index[p.id].indexOf(state.q) !== -1;
      var ok = tagOk && qOk;
      card.hidden = !ok;
      if (ok) shown += 1;
    });
    var total = projects.length;
    countEl.textContent = "Mostrando " + shown + " de " + total + " proyectos" + (state.q ? " para «" + state.q + "»" : "");
    emptyEl.hidden = shown !== 0;
  }

  if (searchEl) {
    searchEl.addEventListener("input", function () {
      state.q = searchEl.value.trim().toLowerCase();
      applyFilters();
    });
  }
  applyFilters();

  /* ---------- Ruta ---------- */
  var routeEl = document.getElementById("route");
  projects.filter(function (p) { return p.kind === "module"; }).forEach(function (p) {
    var li = document.createElement("li");
    li.className = "route-step";
    li.style.setProperty("--accent", p.accent || "var(--accent)");
    li.innerHTML =
      '<span class="route-num">' + esc(String(p.order).padStart(2, "0")) + "</span>" +
      '<div class="route-text"><h3>' + esc(p.name) + "</h3><p>" + esc(p.tagline) + "</p></div>" +
      '<button type="button" class="btn-mini" data-open="' + esc(p.id) + '" aria-haspopup="dialog">Ficha</button>';
    routeEl.appendChild(li);
  });

  /* ---------- Ficha (diálogo) ---------- */
  var dialog = document.getElementById("detail");
  var bodyEl = document.getElementById("detail-body");
  var lastFocus = null;

  function openDetail(id) {
    var p = byId[id];
    if (!p || !dialog) return;
    lastFocus = document.activeElement;
    document.getElementById("detail-kicker").textContent = p.module + " · " + p.domain;
    document.getElementById("detail-title").textContent = p.name;
    document.getElementById("detail-tagline").textContent = p.tagline;

    var html = "";
    html += '<h3>Qué hace</h3><p>' + esc(p.summary) + "</p>";
    html += '<h3>Puntos de interés</h3><ul class="detail-list">' +
      (p.highlights || []).map(function (h) { return "<li>" + esc(h) + "</li>"; }).join("") + "</ul>";
    html += '<h3>Stack</h3><ul class="chips">' +
      (p.stack || []).map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("") + "</ul>";
    html += '<h3>Verificación</h3><p class="detail-verified"><strong>✓ ' + esc(p.verified) + "</strong> — " +
      esc(p.verifiedDetail) + "</p>";
    if (p.metrics && p.metrics.length) {
      html += '<div class="metrics">' + p.metrics.map(function (m) {
        return '<div class="metric"><strong>' + esc(m[0]) + "</strong><span>" + esc(m[1]) + "</span></div>";
      }).join("") + "</div>";
    }
    if (p.docs && p.docs.length) {
      html += '<h3>Documentación</h3><ul class="doc-links">' + p.docs.map(function (d) {
        return '<li><a href="' + esc(blobUrl(d.path)) + '" rel="noopener"><span>' + esc(d.label) +
          '</span><span aria-hidden="true">↗</span></a></li>';
      }).join("") + "</ul>";
    }
    html += '<div class="detail-actions">' +
      (repo ? '<a class="btn btn-primary" href="' + esc(treeUrl(p.path)) + '" rel="noopener">Ver código en GitHub</a>' +
        '<a class="btn btn-ghost" href="' + esc(blobUrl(p.docs && p.docs.length ? p.docs[0].path : p.path + "/README.md")) + '" rel="noopener">Leer README</a>' : "") +
      "</div>";
    bodyEl.innerHTML = html;
    bodyEl.scrollTop = 0;

    if (typeof dialog.showModal === "function") dialog.showModal();
    else dialog.setAttribute("open", "");
    document.body.classList.add("modal-open");
    var closeBtn = document.getElementById("detail-close");
    if (closeBtn) closeBtn.focus();
  }

  function closeDetail() {
    if (!dialog) return;
    if (dialog.open) {
      if (typeof dialog.close === "function") dialog.close();
      else dialog.removeAttribute("open");
    }
    document.body.classList.remove("modal-open");
    if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
  }

  document.addEventListener("click", function (ev) {
    var opener = ev.target.closest ? ev.target.closest("[data-open]") : null;
    if (opener) {
      ev.preventDefault();
      openDetail(opener.getAttribute("data-open"));
    }
  });
  if (dialog) {
    var closeBtn = document.getElementById("detail-close");
    if (closeBtn) closeBtn.addEventListener("click", closeDetail);
    dialog.addEventListener("click", function (ev) { if (ev.target === dialog) closeDetail(); });
    dialog.addEventListener("close", function () {
      document.body.classList.remove("modal-open");
      if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
    });
    dialog.addEventListener("cancel", function () {
      document.body.classList.remove("modal-open");
    });
  }
})();
