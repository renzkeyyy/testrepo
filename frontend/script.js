const watchlistEl = document.getElementById("watchlist");
const subtitleEl = document.getElementById("subtitle");
const footerCountEl = document.getElementById("footer-count");
const dayLabelEl = document.getElementById("day-label");
const dateValueEl = document.getElementById("date-value");
const sortSelect = document.getElementById("sort-select");

const historyDatePicker = document.getElementById("history-date-picker");
const datePickerTrigger = document.querySelector(".date-picker-trigger");
const resetLatestBtn = document.getElementById("reset-latest-btn");
const dateSessionSub = document.getElementById("date-session-sub");
const eyebrowEl = document.querySelector("#watchlist-view .eyebrow");

const closeXBtn = document.getElementById("close-x");
const gotItBtn = document.getElementById("got-it-btn");
const detailCloseBtn = document.getElementById("detail-close-btn");

const watchlistView = document.getElementById("watchlist-view");
const detailView = document.getElementById("detail-view");
const backToListBtn = document.getElementById("back-to-list-btn");

const tabChartBtn = document.getElementById("tab-chart");
const tabTableBtn = document.getElementById("tab-table");
const chartPanel = document.getElementById("chart-panel");
const tablePanel = document.getElementById("table-panel");

const detailTickerEl = document.getElementById("detail-ticker");
const detailTitleEl = document.getElementById("detail-title");
const detailPriceEl = document.getElementById("detail-price");
const detailChangeEl = document.getElementById("detail-change");

const kpiHighEl = document.getElementById("kpi-high");
const kpiLowEl = document.getElementById("kpi-low");
const kpiAvgEl = document.getElementById("kpi-avg");
const kpiReturnEl = document.getElementById("kpi-return");
const sessionRangeSelect = document.getElementById("session-range-select");
const historyTbodyEl = document.getElementById("history-tbody");

const canvas = document.getElementById("trend-canvas");
const ctx = canvas.getContext("2d");
const tooltipEl = document.getElementById("chart-tooltip");
const panLeftBtn = document.getElementById("pan-left-btn");
const panRightBtn = document.getElementById("pan-right-btn");
const zoomInBtn = document.getElementById("zoom-in-btn");
const zoomOutBtn = document.getElementById("zoom-out-btn");
const zoomResetBtn = document.getElementById("zoom-reset-btn");
const zoomLevelLabel = document.getElementById("zoom-level-label");

let allStocks = [];
let activeStock = null;
let selectedSessionDays = 30;
let zoomFactor = 1.0;
let panOffset = 0;
let isDragging = false;
let dragStartX = 0;
let hoveredIndex = -1;
let renderedPoints = [];
let selectedDateStr = null;
let liveStatusText = "UPDATED";

const LOCAL_FALLBACK = [
  { symbol: "ACR", name: "Alsons Consolidated Resources", price: 0.84, change: 15.07 },
  { symbol: "DNL", name: "D and L Industries DNL", price: 3.40, change: -0.58 },
  { symbol: "EW", name: "East West Banking Corporation", price: 9.74, change: 2.21 },
  { symbol: "FGEN", name: "First Gen Corporation", price: 19.70, change: 0.51 },
  { symbol: "MEG", name: "Megaworld", price: 2.30, change: -1.29 },
  { symbol: "MONDE", name: "Monde Nissin Corporation", price: 8.45, change: 1.20 },
  { symbol: "MRSGI", name: "Metro Retail Stores Group", price: 1.32, change: -0.75 },
  { symbol: "SECB", name: "Security Bank", price: 76.50, change: 0.66 },
  { symbol: "URC", name: "Universal Robina Corporation", price: 88.20, change: -0.90 },
  { symbol: "AUB", name: "Asia United Bank", price: 62.00, change: 0.81 },
  { symbol: "BNCOM", name: "Bank of Commerce", price: 7.15, change: 0.00 },
  { symbol: "MWC", name: "Manila Water Corporation", price: 26.80, change: 1.52 },
  { symbol: "FLI", name: "Filinvest Land", price: 0.74, change: -1.33 },
].map((item) => ({
  ...item,
  history: Array.from({ length: 90 }, (_, idx) => {
    const d = new Date();
    d.setDate(d.getDate() - (89 - idx));
    const factor = 1 + ((idx - 89) * 0.0025);
    const close = +(item.price * factor).toFixed(item.price < 5 ? 3 : 2);
    return {
      date: d.toISOString().slice(0, 10),
      close,
      change: idx === 89 ? item.change : +((Math.sin(idx + item.price) * 1.4).toFixed(2)),
    };
  }),
}));

function formatPeso(val) {
  const num = Number(val || 0);
  return num < 5 ? num.toFixed(3) : num.toFixed(2);
}

function toLocalISODate(dateObj) {
  const y = dateObj.getFullYear();
  const m = String(dateObj.getMonth() + 1).padStart(2, "0");
  const d = String(dateObj.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function updateDateCardDisplay(isoDateStr) {
  const days = ["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"];
  const targetDate = isoDateStr ? new Date(`${isoDateStr}T00:00:00`) : new Date();
  dayLabelEl.textContent = days[targetDate.getDay()];
  dateValueEl.textContent = targetDate.toLocaleDateString("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
  });

  if (historyDatePicker) {
    historyDatePicker.max = toLocalISODate(new Date());
    if (isoDateStr) historyDatePicker.value = isoDateStr;
  }
}

function setTodayDate() {
  updateDateCardDisplay(selectedDateStr);
}

function getStocksForSelectedDate() {
  if (!selectedDateStr) return allStocks;

  return allStocks.map((stock) => {
    const history = stock.history || [];
    if (!history.length) return stock;

    let matched = history.find((h) => h.date === selectedDateStr);
    if (!matched) {
      const priorDays = history.filter((h) => h.date <= selectedDateStr);
      matched = priorDays.length ? priorDays[priorDays.length - 1] : history[0];
    }

    return {
      ...stock,
      price: matched.close,
      change: matched.change,
      matchedDate: matched.date,
    };
  });
}

function getSortedStocks() {
  const copy = [...getStocksForSelectedDate()];
  const mode = sortSelect.value;
  if (mode === "gain") return copy.sort((a, b) => b.change - a.change);
  if (mode === "loss") return copy.sort((a, b) => a.change - b.change);
  if (mode === "price-desc") return copy.sort((a, b) => b.price - a.price);
  if (mode === "alpha") return copy.sort((a, b) => a.name.localeCompare(b.name));
  return copy;
}

function renderWatchlist() {
  const stocks = getSortedStocks();
  const badgeEl = document.getElementById("status-badge");

  if (selectedDateStr) {
    const sampleDate = stocks[0]?.matchedDate || selectedDateStr;
    eyebrowEl.textContent = "HISTORICAL CLOSING PRICES";
    subtitleEl.textContent = `Showing closing prices for ${stocks.length} companies on ${sampleDate}.`;
    dateSessionSub.textContent = sampleDate === selectedDateStr ? "Historical session snapshot" : `Nearest session: ${sampleDate}`;
    resetLatestBtn.classList.remove("hidden");
    if (badgeEl) badgeEl.textContent = `ARCHIVE · ${sampleDate}`;
  } else {
    eyebrowEl.textContent = "DAILY CLOSING PRICES";
    subtitleEl.textContent = `Latest traded prices for the ${stocks.length} companies on your watchlist.`;
    dateSessionSub.textContent = "Philippine market session";
    resetLatestBtn.classList.add("hidden");
    if (badgeEl) badgeEl.textContent = liveStatusText;
  }

  footerCountEl.textContent = `Scroll to view all ${stocks.length} companies`;

  watchlistEl.innerHTML = stocks
    .map((stock) => {
      const change = Number(stock.change || 0);
      const price = formatPeso(stock.price);
      const pillClass = change > 0 ? "up" : change < 0 ? "down" : "flat";
      const arrow = change > 0 ? "&uarr;" : change < 0 ? "&darr;" : "&bull;";
      const sign = change > 0 ? "+" : "";

      return `
        <div class="stock-row">
          <div class="company-info">
            <span class="ticker-pill">${stock.symbol}</span>
            <span class="company-name">${stock.name}</span>
          </div>
          <div class="price-cell">&#8369;${price}</div>
          <div class="change-cell">
            <button class="change-pill ${pillClass}" data-symbol="${stock.symbol}" title="Click to inspect ${stock.symbol} chart &amp; statistics">
              ${arrow} ${sign}${change.toFixed(2)}%
            </button>
          </div>
        </div>
      `;
    })
    .join("");

  document.querySelectorAll(".change-pill").forEach((btn) => {
    btn.addEventListener("click", () => openCompanyStats(btn.getAttribute("data-symbol")));
  });
}

function getScopedHistory(stock) {
  const full = stock?.history || [];
  if (!full.length) return [];
  return full.slice(-selectedSessionDays);
}

function refreshDetailMetrics() {
  if (!activeStock) return;

  const history = getScopedHistory(activeStock);
  const closes = history.map((h) => Number(h.close));
  const high = closes.length ? Math.max(...closes) : activeStock.price;
  const low = closes.length ? Math.min(...closes) : activeStock.price;
  const avg = closes.length ? closes.reduce((acc, v) => acc + v, 0) / closes.length : activeStock.price;
  const firstClose = closes.length ? closes[0] : activeStock.price;
  const lastClose = closes.length ? closes[closes.length - 1] : activeStock.price;
  const periodReturn = firstClose ? ((lastClose - firstClose) / firstClose) * 100 : 0;

  detailTickerEl.textContent = `PSE: ${activeStock.symbol}`;
  detailTitleEl.innerHTML = `${activeStock.name} <span class="title-muted">— Equity Trend Overview</span>`;
  detailPriceEl.textContent = `₱${formatPeso(activeStock.price)}`;

  const chg = Number(activeStock.change || 0);
  detailChangeEl.textContent = `${chg > 0 ? "+" : ""}${chg.toFixed(2)}%`;
  detailChangeEl.className = `detail-change ${chg > 0 ? "up" : chg < 0 ? "down" : "flat"}`;

  kpiHighEl.textContent = `₱${formatPeso(high)}`;
  kpiLowEl.textContent = `₱${formatPeso(low)}`;
  kpiAvgEl.textContent = `₱${formatPeso(avg)}`;
  kpiReturnEl.textContent = `${periodReturn >= 0 ? "+" : ""}${periodReturn.toFixed(2)}%`;
  kpiReturnEl.style.color = periodReturn >= 0 ? "#266117" : "#b83333";

  historyTbodyEl.innerHTML = [...history]
    .reverse()
    .map((row) => {
      const diffAvg = avg ? ((row.close - avg) / avg) * 100 : 0;
      const chgColor = row.change > 0 ? "#266117" : row.change < 0 ? "#b83333" : "#5c7065";
      return `
        <tr>
          <td><strong>${row.date}</strong></td>
          <td class="right">₱${formatPeso(row.close)}</td>
          <td class="right" style="color:${chgColor}; font-weight:700;">${row.change > 0 ? "+" : ""}${Number(row.change).toFixed(2)}%</td>
          <td class="right">${diffAvg >= 0 ? "+" : ""}${diffAvg.toFixed(2)}%</td>
        </tr>
      `;
    })
    .join("");
}

function openCompanyStats(symbol) {
  const stock = allStocks.find((s) => s.symbol === symbol);
  if (!stock) return;

  activeStock = stock;
  zoomFactor = 1.0;
  panOffset = 0;
  hoveredIndex = -1;
  zoomLevelLabel.textContent = "1.0×";

  refreshDetailMetrics();
  watchlistView.classList.remove("active");
  detailView.classList.add("active");
  switchDetailTab("chart");
  drawChart();
}

function switchDetailTab(tabName) {
  if (tabName === "chart") {
    tabChartBtn.classList.add("active");
    tabTableBtn.classList.remove("active");
    chartPanel.classList.add("active");
    tablePanel.classList.remove("active");
    drawChart();
  } else {
    tabTableBtn.classList.add("active");
    tabChartBtn.classList.remove("active");
    tablePanel.classList.add("active");
    chartPanel.classList.remove("active");
  }
}
function drawChart() {
  if (!activeStock) return;
  const fullData = getScopedHistory(activeStock);
  if (!fullData.length) return;

  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  const width = rect.width || 808;
  const height = rect.height || 232;

  if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(height * dpr)) {
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
  }

  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, width, height);

  const visibleCount = Math.max(4, Math.round(fullData.length / zoomFactor));
  const maxStart = Math.max(0, fullData.length - visibleCount);
  panOffset = Math.max(0, Math.min(maxStart, panOffset));

  const startIdx = maxStart - panOffset;
  const visibleData = fullData.slice(startIdx, startIdx + visibleCount);

  const padLeft = 58;
  const padRight = 18;
  const padTop = 14;
  const padBottom = 26;
  const gap = 12;
  const mainChartHeight = 132;
  const subTop = padTop + mainChartHeight + gap;
  const subChartHeight = height - subTop - padBottom;
  const chartWidth = width - padLeft - padRight;

  const closes = visibleData.map((d) => d.close);
  const rawMin = Math.min(...closes);
  const rawMax = Math.max(...closes);
  const pricePad = Math.max((rawMax - rawMin) * 0.16, rawMax * 0.01 || 0.02);
  const minP = rawMin - pricePad;
  const maxP = rawMax + pricePad;

  const getX = (idx) => {
    if (visibleData.length === 1) return padLeft + chartWidth / 2;
    return padLeft + (idx / (visibleData.length - 1)) * chartWidth;
  };
  const getY = (price) => padTop + (1 - (price - minP) / (maxP - minP)) * mainChartHeight;

  ctx.strokeStyle = "#edf2ec";
  ctx.lineWidth = 1;
  ctx.fillStyle = "#6b7d72";
  ctx.font = "600 10.5px Segoe UI, sans-serif";
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";

  for (let i = 0; i <= 4; i++) {
    const ratio = i / 4;
    const y = padTop + ratio * mainChartHeight;
    const priceVal = maxP - ratio * (maxP - minP);

    ctx.beginPath();
    ctx.moveTo(padLeft, y);
    ctx.lineTo(width - padRight, y);
    ctx.stroke();

    ctx.fillText(`₱${formatPeso(priceVal)}`, padLeft - 8, y);
  }

  const areaGrad = ctx.createLinearGradient(0, padTop, 0, padTop + mainChartHeight);
  areaGrad.addColorStop(0, "rgba(20, 46, 32, 0.18)");
  areaGrad.addColorStop(1, "rgba(20, 46, 32, 0.01)");

  ctx.beginPath();
  visibleData.forEach((pt, idx) => {
    const x = getX(idx);
    const y = getY(pt.close);
    if (idx === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.lineTo(getX(visibleData.length - 1), padTop + mainChartHeight);
  ctx.lineTo(getX(0), padTop + mainChartHeight);
  ctx.closePath();
  ctx.fillStyle = areaGrad;
  ctx.fill();

  ctx.beginPath();
  ctx.strokeStyle = "#65a30d";
  ctx.lineWidth = 1.6;
  ctx.setLineDash([4, 3]);
  visibleData.forEach((pt, idx) => {
    const globalIdx = startIdx + idx;
    const sliceStart = Math.max(0, globalIdx - 4);
    const subset = fullData.slice(sliceStart, globalIdx + 1);
    const maVal = subset.reduce((sum, item) => sum + item.close, 0) / subset.length;
    const x = getX(idx);
    const y = getY(maVal);
    if (idx === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();
  ctx.setLineDash([]);

  ctx.beginPath();
  ctx.strokeStyle = "#142e20";
  ctx.lineWidth = 2.4;
  ctx.lineJoin = "round";
  renderedPoints = [];

  visibleData.forEach((pt, idx) => {
    const x = getX(idx);
    const y = getY(pt.close);
    renderedPoints.push({ x, y, data: pt });
    if (idx === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();

  renderedPoints.forEach((pt, idx) => {
    const isHovered = idx === hoveredIndex;
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, isHovered ? 5.5 : 3.0, 0, Math.PI * 2);
    ctx.fillStyle = isHovered ? "#65a30d" : "#142e20";
    ctx.fill();
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = "#ffffff";
    ctx.stroke();
  });

  const subMid = subTop + subChartHeight / 2;
  const maxAbsChg = Math.max(1.5, ...visibleData.map((d) => Math.abs(d.change)));

  ctx.strokeStyle = "#e2e8e0";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(padLeft, subMid);
  ctx.lineTo(width - padRight, subMid);
  ctx.stroke();

  ctx.fillStyle = "#78847c";
  ctx.font = "600 9.5px Segoe UI, sans-serif";
  ctx.textAlign = "right";
  ctx.fillText("% CHG", padLeft - 8, subMid);

  const barW = Math.min(14, Math.max(3, (chartWidth / visibleData.length) * 0.45));
  visibleData.forEach((pt, idx) => {
    const x = getX(idx) - barW / 2;
    const barH = (Math.abs(pt.change) / maxAbsChg) * (subChartHeight / 2 - 2);
    ctx.fillStyle = pt.change >= 0 ? "rgba(61, 107, 36, 0.65)" : "rgba(194, 65, 65, 0.65)";
    if (pt.change >= 0) {
      ctx.fillRect(x, subMid - barH, barW, Math.max(2, barH));
    } else {
      ctx.fillRect(x, subMid, barW, Math.max(2, barH));
    }
  });

  ctx.fillStyle = "#78847c";
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  const labelStep = Math.max(1, Math.floor(visibleData.length / 5));
  visibleData.forEach((pt, idx) => {
    if (idx % labelStep === 0 || idx === visibleData.length - 1) {
      ctx.fillText(pt.date.slice(5), getX(idx), subTop + subChartHeight + 4);
    }
  });

  // Horizontal scroll position track when zoomed in
  if (maxStart > 0) {
    const trackY = height - 4;
    const thumbRatio = visibleCount / fullData.length;
    const thumbW = Math.max(28, chartWidth * thumbRatio);
    const posRatio = startIdx / maxStart;
    const thumbX = padLeft + posRatio * (chartWidth - thumbW);

    ctx.fillStyle = "#e5ece2";
    ctx.fillRect(padLeft, trackY, chartWidth, 3);
    ctx.fillStyle = "#142e20";
    ctx.fillRect(thumbX, trackY, thumbW, 3);
  }

  if (hoveredIndex >= 0 && renderedPoints[hoveredIndex]) {
    const hp = renderedPoints[hoveredIndex];
    ctx.save();
    ctx.setLineDash([3, 3]);
    ctx.strokeStyle = "#142e20";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(hp.x, padTop);
    ctx.lineTo(hp.x, subTop + subChartHeight);
    ctx.stroke();
    ctx.restore();
  }

  ctx.restore();
}

function panChartBy(deltaSteps) {
  if (!activeStock) return;
  if (zoomFactor <= 1.0) {
    zoomFactor = 2.0;
    zoomLevelLabel.textContent = "2.0×";
  }
  panOffset += deltaSteps;
  drawChart();
}

canvas.addEventListener("mousemove", (e) => {
  const rect = canvas.getBoundingClientRect();
  const mouseX = e.clientX - rect.left;

  if (isDragging) {
    const deltaX = e.clientX - dragStartX;
    if (Math.abs(deltaX) > 10) {
      const step = Math.max(1, Math.round(Math.abs(deltaX) / 14));
      panOffset += deltaX > 0 ? step : -step;
      dragStartX = e.clientX;
      drawChart();
    }
    return;
  }

  if (!renderedPoints.length) return;

  let closestIdx = 0;
  let minDist = Infinity;
  renderedPoints.forEach((pt, idx) => {
    const d = Math.abs(pt.x - mouseX);
    if (d < minDist) {
      minDist = d;
      closestIdx = idx;
    }
  });

  if (minDist < 45) {
    hoveredIndex = closestIdx;
    const pt = renderedPoints[closestIdx];
    const c = pt.data.change;
    const chgColor = c > 0 ? "#a3e635" : c < 0 ? "#fca5a5" : "#e2e8f0";

    tooltipEl.innerHTML = `
      <div style="color:#a7b8ae; font-size:10px;">${pt.data.date}</div>
      <div>CLOSE: <strong>₱${formatPeso(pt.data.close)}</strong></div>
      <div>CHANGE: <strong style="color:${chgColor};">${c > 0 ? "+" : ""}${c.toFixed(2)}%</strong></div>
    `;
    tooltipEl.classList.remove("hidden");

    const leftPos = Math.min(rect.width - 145, Math.max(12, pt.x + 12));
    const topPos = Math.max(10, pt.y - 32);
    tooltipEl.style.left = `${leftPos}px`;
    tooltipEl.style.top = `${topPos}px`;
  } else {
    hoveredIndex = -1;
    tooltipEl.classList.add("hidden");
  }

  drawChart();
});

canvas.addEventListener("mouseleave", () => {
  hoveredIndex = -1;
  isDragging = false;
  tooltipEl.classList.add("hidden");
  drawChart();
});

canvas.addEventListener("mousedown", (e) => {
  isDragging = true;
  dragStartX = e.clientX;
  if (zoomFactor <= 1.0) {
    zoomFactor = 2.0;
    zoomLevelLabel.textContent = "2.0×";
    drawChart();
  }
});

window.addEventListener("mouseup", () => {
  isDragging = false;
});

canvas.addEventListener("wheel", (e) => {
  e.preventDefault();
  // Horizontal trackpad swipe or Shift + wheel scrolls left/right
  if (Math.abs(e.deltaX) > Math.abs(e.deltaY) || e.shiftKey) {
    const delta = e.deltaX !== 0 ? e.deltaX : e.deltaY;
    panChartBy(delta < 0 ? 2 : -2);
    return;
  }

  if (e.deltaY < 0) {
    zoomFactor = Math.min(4.0, +(zoomFactor + 0.5).toFixed(1));
  } else {
    zoomFactor = Math.max(1.0, +(zoomFactor - 0.5).toFixed(1));
  }
  zoomLevelLabel.textContent = `${zoomFactor.toFixed(1)}×`;
  drawChart();
});

if (panLeftBtn) panLeftBtn.addEventListener("click", () => panChartBy(3));
if (panRightBtn) panRightBtn.addEventListener("click", () => panChartBy(-3));

zoomInBtn.addEventListener("click", () => {
  zoomFactor = Math.min(4.0, +(zoomFactor + 0.5).toFixed(1));
  zoomLevelLabel.textContent = `${zoomFactor.toFixed(1)}×`;
  drawChart();
});

zoomOutBtn.addEventListener("click", () => {
  zoomFactor = Math.max(1.0, +(zoomFactor - 0.5).toFixed(1));
  zoomLevelLabel.textContent = `${zoomFactor.toFixed(1)}×`;
  drawChart();
});

zoomResetBtn.addEventListener("click", () => {
  zoomFactor = 1.0;
  panOffset = 0;
  zoomLevelLabel.textContent = "1.0×";
  drawChart();
});

if (sessionRangeSelect) {
  sessionRangeSelect.addEventListener("change", (e) => {
    selectedSessionDays = Number(e.target.value) || 30;
    zoomFactor = 1.0;
    panOffset = 0;
    hoveredIndex = -1;
    zoomLevelLabel.textContent = "1.0×";
    refreshDetailMetrics();
    drawChart();
  });
}

tabChartBtn.addEventListener("click", () => switchDetailTab("chart"));
tabTableBtn.addEventListener("click", () => switchDetailTab("table"));

backToListBtn.addEventListener("click", () => {
  detailView.classList.remove("active");
  watchlistView.classList.add("active");
});

sortSelect.addEventListener("change", renderWatchlist);

if (datePickerTrigger && historyDatePicker) {
  datePickerTrigger.addEventListener("click", () => {
    if (typeof historyDatePicker.showPicker === "function") {
      try {
        historyDatePicker.showPicker();
      } catch (_) {}
    }
  });

  historyDatePicker.addEventListener("change", (e) => {
    const picked = e.target.value;
    const todayStr = toLocalISODate(new Date());
    selectedDateStr = !picked || picked >= todayStr ? null : picked;
    updateDateCardDisplay(selectedDateStr);
    renderWatchlist();
  });
}

if (resetLatestBtn) {
  resetLatestBtn.addEventListener("click", () => {
    selectedDateStr = null;
    if (historyDatePicker) historyDatePicker.value = toLocalISODate(new Date());
    updateDateCardDisplay(null);
    renderWatchlist();
  });
}

function closePopup() {
  if (window.pywebview && window.pywebview.api) {
    window.pywebview.api.close_window();
  } else {
    window.close();
  }
}

closeXBtn.addEventListener("click", closePopup);
gotItBtn.addEventListener("click", closePopup);
detailCloseBtn.addEventListener("click", closePopup);

window.applyLiveUpdate = function (payload) {
  if (!payload || !Array.isArray(payload.stocks)) return;
  allStocks = payload.stocks;
  if (payload.status) liveStatusText = payload.status;

  if (!selectedDateStr) {
    renderWatchlist();
  }

  if (activeStock && detailView.classList.contains("active")) {
    const updated = allStocks.find((s) => s.symbol === activeStock.symbol);
    if (updated) {
      activeStock = updated;
      refreshDetailMetrics();
      drawChart();
    }
  }
};

function init() {
  setTodayDate();
  if (window.__INITIAL_STOCKS__ && Array.isArray(window.__INITIAL_STOCKS__.stocks)) {
    allStocks = window.__INITIAL_STOCKS__.stocks;
    if (window.__INITIAL_STOCKS__.status) {
      liveStatusText = window.__INITIAL_STOCKS__.status;
    }
  } else {
    allStocks = LOCAL_FALLBACK;
  }
  renderWatchlist();
}

init();