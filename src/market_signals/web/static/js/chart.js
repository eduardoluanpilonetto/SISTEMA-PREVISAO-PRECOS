// Gráfico de candles D1 com volume (US-097). Só desenha os dados armazenados que o servidor
// enviou: nenhum cálculo de preço, indicador ou interpolação é feito aqui.
(function () {
  "use strict";
  var dataEl = document.getElementById("grafico-dados");
  var box = document.getElementById("grafico");
  if (!dataEl || !box || !window.LightweightCharts) { return; }
  var LC = window.LightweightCharts;
  var payload = JSON.parse(dataEl.textContent);
  var css = getComputedStyle(document.documentElement);
  function color(name) { return css.getPropertyValue(name).trim(); }

  var priceFmt = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 8 });
  var chart = LC.createChart(box, {
    autoSize: true,
    layout: {
      background: { color: color("--surface") },
      textColor: color("--text-muted"),
      fontFamily: getComputedStyle(document.body).fontFamily,
      attributionLogo: true // exigência de atribuição da licença (ADR-005, página /sobre)
    },
    grid: { vertLines: { color: color("--border") }, horzLines: { color: color("--border") } },
    rightPriceScale: { borderColor: color("--border") },
    timeScale: { borderColor: color("--border"), timeVisible: false },
    crosshair: { mode: LC.CrosshairMode.Normal },
    localization: { locale: "pt-BR", priceFormatter: function (p) { return priceFmt.format(p); } }
  });

  var candles = chart.addSeries(LC.CandlestickSeries, {
    upColor: color("--pos"), downColor: color("--neg"), borderVisible: false,
    wickUpColor: color("--pos"), wickDownColor: color("--neg")
  });
  candles.priceScale().applyOptions({ scaleMargins: { top: 0.06, bottom: 0.26 } });
  var volume = chart.addSeries(LC.HistogramSeries, {
    priceFormat: { type: "volume" }, priceScaleId: "volume", lastValueVisible: false, priceLineVisible: false
  });
  chart.priceScale("volume").applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });

  var byTime = {};
  candles.setData(payload.candles.map(function (c) {
    byTime[c.time] = c;
    return { time: c.time, open: Number(c.open), high: Number(c.high), low: Number(c.low), close: Number(c.close) };
  }));
  volume.setData(payload.candles.map(function (c) {
    var up = Number(c.close) >= Number(c.open);
    return { time: c.time, value: Number(c.volume), color: up ? color("--pos") + "66" : color("--neg") + "66" };
  }));

  // Seletor de período: 1M, 6M, 1A, tudo (a partir do último candle armazenado).
  function setRange(code) {
    var all = payload.candles;
    if (code === "all" || all.length === 0) { chart.timeScale().fitContent(); return; }
    var last = new Date(all[all.length - 1].time + "T00:00:00Z");
    var months = { "1M": 1, "6M": 6, "1A": 12 }[code];
    var from = new Date(last); from.setUTCMonth(from.getUTCMonth() - months);
    chart.timeScale().setVisibleRange({ from: from.toISOString().slice(0, 10), to: all[all.length - 1].time });
  }
  document.querySelectorAll("[data-range]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      document.querySelectorAll("[data-range]").forEach(function (b) { b.classList.remove("is-active"); });
      btn.classList.add("is-active");
      setRange(btn.getAttribute("data-range"));
    });
  });
  setRange("1A");

  // Dica: data, OHLCV, fonte, available_at e "aproximado" — textos já formatados pelo servidor.
  var tip = document.getElementById("grafico-dica");
  function row(label, value) {
    var dt = document.createElement("dt"); dt.textContent = label;
    var dd = document.createElement("dd"); dd.textContent = value;
    return [dt, dd];
  }
  chart.subscribeCrosshairMove(function (param) {
    var key = param.time && (typeof param.time === "string" ? param.time :
      param.time.year + "-" + String(param.time.month).padStart(2, "0") + "-" + String(param.time.day).padStart(2, "0"));
    var c = key && byTime[key];
    if (!c || !param.point) { tip.style.display = "none"; return; }
    var t = c.tip;
    var dl = document.createElement("dl");
    [["Data", t.date], ["Abertura", t.open], ["Máxima", t.high], ["Mínima", t.low], ["Fechamento", t.close],
     ["Volume", t.volume], ["Fonte", t.source],
     ["Disponível em", t.available_at + (t.approximate ? " (aproximado)" : "")],
     ["Versão", String(t.version)]].forEach(function (p) {
      row(p[0], p[1]).forEach(function (el) { dl.appendChild(el); });
    });
    tip.replaceChildren(dl);
    tip.style.display = "block";
    var x = param.point.x + 16, y = param.point.y + 16;
    if (x + tip.offsetWidth > box.clientWidth) { x = param.point.x - tip.offsetWidth - 16; }
    if (y + tip.offsetHeight > box.clientHeight) { y = param.point.y - tip.offsetHeight - 16; }
    tip.style.left = Math.max(0, x) + "px";
    tip.style.top = Math.max(0, y) + "px";
  });
})();
