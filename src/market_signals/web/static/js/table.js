// Tabelas ordenáveis e filtráveis (ADR-005). Só reordena e esconde linhas já renderizadas pelo
// servidor; não calcula nenhum valor (RN-037). Valores de ordenação vêm de data-sort-value.
(function () {
  "use strict";

  function cellValue(row, index, kind) {
    var cell = row.cells[index];
    if (!cell) return null;
    var raw = cell.hasAttribute("data-sort-value") ? cell.getAttribute("data-sort-value") : cell.textContent.trim();
    if (raw === "" || raw === null) return null;
    if (kind === "number") {
      var n = parseFloat(raw);
      return isNaN(n) ? null : n;
    }
    return raw.toLocaleLowerCase("pt-BR");
  }

  function sortTable(table, th) {
    var index = Array.prototype.indexOf.call(th.parentNode.children, th);
    var kind = th.getAttribute("data-sort") || "text";
    var ascending = th.getAttribute("aria-sort") !== "ascending";
    table.querySelectorAll("th[aria-sort]").forEach(function (h) { h.removeAttribute("aria-sort"); });
    th.setAttribute("aria-sort", ascending ? "ascending" : "descending");
    Array.prototype.forEach.call(table.tBodies, function (body) {
      var rows = Array.prototype.filter.call(body.rows, function (r) { return !r.classList.contains("group-row"); });
      rows.sort(function (a, b) {
        var va = cellValue(a, index, kind), vb = cellValue(b, index, kind);
        if (va === null && vb === null) return 0;
        if (va === null) return 1;   // sem dados sempre no fim
        if (vb === null) return -1;
        if (va < vb) return ascending ? -1 : 1;
        if (va > vb) return ascending ? 1 : -1;
        return 0;
      });
      rows.forEach(function (r) { body.appendChild(r); });
    });
  }

  function applyFilters(table) {
    var filters = document.querySelectorAll('[data-filter-table="' + table.id + '"]');
    var search = document.querySelector('[data-search-table="' + table.id + '"]');
    var term = search ? search.value.trim().toLocaleLowerCase("pt-BR") : "";
    Array.prototype.forEach.call(table.tBodies, function (body) {
      var visibleInBody = 0;
      Array.prototype.forEach.call(body.rows, function (row) {
        if (row.classList.contains("group-row")) return;
        var ok = true;
        filters.forEach(function (f) {
          var attr = f.getAttribute("data-filter-attr");
          if (f.value && row.getAttribute("data-" + attr) !== f.value) ok = false;
        });
        if (ok && term && row.textContent.toLocaleLowerCase("pt-BR").indexOf(term) === -1) ok = false;
        row.hidden = !ok;
        if (ok) visibleInBody += 1;
      });
      Array.prototype.forEach.call(body.querySelectorAll("tr.group-row"), function (g) { g.hidden = visibleInBody === 0; });
    });
  }

  document.querySelectorAll("table[data-sortable]").forEach(function (table) {
    table.querySelectorAll("th[data-sort]").forEach(function (th) {
      th.tabIndex = 0;
      th.addEventListener("click", function () { sortTable(table, th); });
      th.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); sortTable(table, th); }
      });
    });
    document.querySelectorAll('[data-filter-table="' + table.id + '"], [data-search-table="' + table.id + '"]').forEach(function (el) {
      el.addEventListener("input", function () { applyFilters(table); });
      el.addEventListener("change", function () { applyFilters(table); });
    });
  });

  document.querySelectorAll("tr[data-href]").forEach(function (row) {
    row.style.cursor = "pointer";
    row.addEventListener("click", function (e) {
      if (e.target.closest("a")) return;
      window.location.href = row.getAttribute("data-href");
    });
  });
})();
