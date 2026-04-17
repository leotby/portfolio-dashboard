// Frontend logic: handles all API calls to the backend, state management, and chart rendering

// ============================================================
// CONFIG
// ============================================================

const API_BASE = 'http://127.0.0.1:8000';

// ============================================================
// STATE
// ============================================================

let chartInstance  = null;
let benchmarkData  = {};  // { ticker: { ticker, name, dates, values } }

const DEFAULT_PORTFOLIO = [
  { ticker: 'SPY',  weight: 40 },
  { ticker: 'QQQ',  weight: 20 },
  { ticker: 'ACWI', weight: 20 },
  { ticker: 'AGG',  weight: 20 },
];

// ============================================================
// DOM REFERENCES
// ============================================================

const startDateInput   = document.getElementById('start-date');
const endDateInput     = document.getElementById('end-date');
const periodPresets    = document.getElementById('period-presets');
const assetSelect      = document.getElementById('asset-select');
const btnAddAsset      = document.getElementById('btn-add-asset');
const btnNormalize     = document.getElementById('btn-normalize');
const assetList        = document.getElementById('asset-list');
const weightTotal      = document.getElementById('weight-total');
const btnRefresh       = document.getElementById('btn-refresh');
const btnRefreshText   = document.getElementById('btn-refresh-text');
const btnAnalyze       = document.getElementById('btn-analyze');
const btnAnalyzeText   = document.getElementById('btn-analyze-text');
const statusBar        = document.getElementById('status-bar');

const valTotalReturn   = document.getElementById('val-total-return');
const valAnnReturn     = document.getElementById('val-ann-return');
const valVolatility    = document.getElementById('val-volatility');
const valSharpe        = document.getElementById('val-sharpe');
const valDrawdown      = document.getElementById('val-drawdown');

const perfChart          = document.getElementById('perf-chart');
const chartPlaceholder   = document.getElementById('chart-placeholder');
const benchmarkControls  = document.getElementById('benchmark-controls');

// ============================================================
// API CALLS
// ============================================================

async function apiGetSnapshotStatus() {
  const res = await fetch(`${API_BASE}/snapshot/status`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

async function apiRefresh(tickers, startDate, endDate) {
  const res = await fetch(`${API_BASE}/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ tickers, start_date: startDate, end_date: endDate }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  return data;
}

async function apiBenchmark(ticker) {
  const res = await fetch(`${API_BASE}/benchmark`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ticker }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  return data;
}

async function apiAnalyze(weights) {
  const res = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ weights }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  return data;
}

// ============================================================
// UI UPDATES
// ============================================================

// --- Period presets ---

function toISODate(date) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function applyPreset(period) {
  const today = new Date();
  const end = toISODate(today);
  let start;

  switch (period) {
    case 'YTD': {
      start = `${today.getFullYear()}-01-01`;
      break;
    }
    case '1M': {
      const d = new Date(today);
      d.setMonth(d.getMonth() - 1);
      start = toISODate(d);
      break;
    }
    case '6M': {
      const d = new Date(today);
      d.setMonth(d.getMonth() - 6);
      start = toISODate(d);
      break;
    }
    case '1Y': {
      const d = new Date(today);
      d.setFullYear(d.getFullYear() - 1);
      start = toISODate(d);
      break;
    }
    case '3Y': {
      const d = new Date(today);
      d.setFullYear(d.getFullYear() - 3);
      start = toISODate(d);
      break;
    }
    case '5Y': {
      const d = new Date(today);
      d.setFullYear(d.getFullYear() - 5);
      start = toISODate(d);
      break;
    }
    default:
      return;
  }

  startDateInput.value = start;
  endDateInput.value   = end;

  // Update active state
  periodPresets.querySelectorAll('.btn-preset').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.period === period);
  });
}

function clearPresetActive() {
  periodPresets.querySelectorAll('.btn-preset').forEach(btn => {
    btn.classList.remove('active');
  });
}

// --- Status bar ---

function setStatus(message, type = 'idle') {
  statusBar.textContent = message;
  statusBar.className = `status-bar status-${type}`;
}

// --- Weight total indicator ---

function getAssetRows() {
  return [...assetList.querySelectorAll('.asset-row')];
}

function updateWeightTotal() {
  const rows = getAssetRows();
  const total = rows.reduce((sum, row) => {
    const input = row.querySelector('.asset-weight-input');
    return sum + (parseFloat(input.value) || 0);
  }, 0);

  const rounded = Math.round(total * 10) / 10;
  weightTotal.textContent = `${rounded}%`;

  if (Math.abs(rounded - 100) < 0.01) {
    weightTotal.classList.remove('invalid');
  } else {
    weightTotal.classList.add('invalid');
  }
}

// --- Asset list ---

function addAssetRow(ticker, weight) {
  const row = document.createElement('div');
  row.className = 'asset-row';

  const tickerEl = document.createElement('div');
  tickerEl.className = 'asset-ticker';
  tickerEl.textContent = ticker.toUpperCase();

  const weightInput = document.createElement('input');
  weightInput.type = 'number';
  weightInput.className = 'asset-weight-input';
  weightInput.min = '0';
  weightInput.max = '100';
  weightInput.step = '1';
  weightInput.value = weight;
  weightInput.addEventListener('input', updateWeightTotal);

  const removeBtn = document.createElement('button');
  removeBtn.className = 'btn-remove';
  removeBtn.title = `Remove ${ticker}`;
  removeBtn.textContent = '×';
  removeBtn.addEventListener('click', () => {
    row.remove();
    updateWeightTotal();
  });

  row.appendChild(tickerEl);
  row.appendChild(weightInput);
  row.appendChild(removeBtn);
  assetList.appendChild(row);
  updateWeightTotal();
}

// --- Metric cards ---

function formatPct(value) {
  return (value * 100).toFixed(2) + '%';
}

function formatRatio(value) {
  return value.toFixed(2);
}

function setMetric(el, rawValue, formatter, lowerIsBetter = false) {
  const formatted = formatter(rawValue);
  el.textContent = formatted;

  el.classList.remove('neutral', 'positive', 'negative');
  const isPositive = lowerIsBetter ? rawValue < 0 : rawValue > 0;
  const isNegative = lowerIsBetter ? rawValue > 0 : rawValue < 0;

  if (isPositive) el.classList.add('positive');
  else if (isNegative) el.classList.add('negative');
  else el.classList.add('neutral');
}

function resetMetrics() {
  [valTotalReturn, valAnnReturn, valVolatility, valSharpe, valDrawdown].forEach(el => {
    el.textContent = '—';
    el.className = 'metric-value neutral';
  });
}

function populateMetrics(metrics) {
  setMetric(valTotalReturn, metrics.total_return,          formatPct,   false);
  setMetric(valAnnReturn,   metrics.annualized_return,     formatPct,   false);
  setMetric(valVolatility,  metrics.annualized_volatility, formatPct,   true);
  setMetric(valSharpe,      metrics.sharpe_ratio,          formatRatio, false);
  setMetric(valDrawdown,    metrics.max_drawdown,          formatPct,   false);
}

// --- Chart ---

const BENCHMARK_COLORS = ['#f59e0b', '#22c55e', '#a855f7'];

function renderChart(dates, values, benchmarks = {}) {
  chartPlaceholder.classList.add('hidden');

  const ctx = perfChart.getContext('2d');

  // Portfolio gradient fill
  const gradient = ctx.createLinearGradient(0, 0, 0, 340);
  gradient.addColorStop(0, 'rgba(79, 142, 247, 0.25)');
  gradient.addColorStop(1, 'rgba(79, 142, 247, 0.00)');

  if (chartInstance) {
    chartInstance.destroy();
  }

  // Portfolio dataset
  const datasets = [{
    label: 'Portfolio',
    data: values,
    borderColor: '#4f8ef7',
    borderWidth: 2,
    backgroundColor: gradient,
    fill: true,
    pointRadius: 0,
    pointHoverRadius: 4,
    pointHoverBackgroundColor: '#4f8ef7',
    tension: 0.1,
  }];

  // Benchmark datasets
  Object.values(benchmarks).forEach((bm, i) => {
    const color = BENCHMARK_COLORS[i % BENCHMARK_COLORS.length];
    datasets.push({
      label: bm.name,
      data: bm.values,
      borderColor: color,
      borderWidth: 1.5,
      borderDash: [4, 3],
      backgroundColor: 'transparent',
      fill: false,
      pointRadius: 0,
      pointHoverRadius: 4,
      pointHoverBackgroundColor: color,
      tension: 0.1,
    });
  });

  const hasBenchmarks = Object.keys(benchmarks).length > 0;

  chartInstance = new Chart(ctx, {
    type: 'line',
    data: { labels: dates, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: 'index',
        intersect: false,
      },
      plugins: {
        legend: {
          display: hasBenchmarks,
          labels: {
            color: '#94a3b8',
            font: { family: 'Inter', size: 11 },
            boxWidth: 24,
            boxHeight: 2,
            padding: 16,
            usePointStyle: false,
          },
        },
        tooltip: {
          backgroundColor: '#1a1d27',
          borderColor: '#2d3148',
          borderWidth: 1,
          titleColor: '#94a3b8',
          bodyColor: '#f1f5f9',
          titleFont: { family: 'Inter', size: 11 },
          bodyFont: { family: 'Inter', size: 13, weight: '600' },
          padding: 10,
          callbacks: {
            title: items => items[0].label,
            label: item => ` ${item.dataset.label}: ${item.raw.toFixed(2)}`,
          },
        },
      },
      scales: {
        x: {
          ticks: {
            color: '#94a3b8',
            font: { family: 'Inter', size: 11 },
            maxTicksLimit: 8,
            maxRotation: 0,
          },
          grid: { color: '#2d3148', drawBorder: false },
          border: { display: false },
        },
        y: {
          ticks: {
            color: '#94a3b8',
            font: { family: 'Inter', size: 11 },
            callback: value => value.toFixed(0),
          },
          grid: { color: '#2d3148', drawBorder: false },
          border: { display: false },
        },
      },
    },
  });
}

// --- Benchmark loading ---

async function loadBenchmarks(portfolioDates, portfolioValues, checkedTickers) {
  benchmarkData = {};

  await Promise.all(checkedTickers.map(async ticker => {
    try {
      const result = await apiBenchmark(ticker);
      benchmarkData[ticker] = result;
    } catch (err) {
      setStatus(`⚠ Benchmark ${ticker} unavailable: ${err.message}`, 'error');
    }
  }));

  renderChart(portfolioDates, portfolioValues, benchmarkData);
}

// --- Asset dropdown ---

const CATEGORY_ORDER = [
  'Equities US',
  'Equities Europe',
  'Equities EM & Asia',
  'Fixed Income',
  'Commodities',
  'Alternatives',
  'Benchmarks',
];

function populateAssetDropdown(assets) {
  // Group assets by category
  const groups = {};
  assets.forEach(asset => {
    if (!groups[asset.category]) groups[asset.category] = [];
    groups[asset.category].push(asset);
  });

  assetSelect.innerHTML = '';

  // Placeholder
  const placeholder = document.createElement('option');
  placeholder.value = '';
  placeholder.disabled = true;
  placeholder.selected = true;
  placeholder.textContent = 'Select an asset…';
  assetSelect.appendChild(placeholder);

  // Insert optgroups in defined order
  CATEGORY_ORDER.forEach(category => {
    if (!groups[category]) return;
    const group = document.createElement('optgroup');
    group.label = category;
    groups[category].forEach(asset => {
      const opt = document.createElement('option');
      opt.value = asset.ticker;
      opt.textContent = `${asset.name} (${asset.ticker})`;
      group.appendChild(opt);
    });
    assetSelect.appendChild(group);
  });
}

// --- Weight normalization ---

function normalizeWeights() {
  const rows = getAssetRows();
  const inputs = rows.map(row => row.querySelector('.asset-weight-input'));
  const values = inputs.map(inp => parseFloat(inp.value) || 0);
  const total = values.reduce((a, b) => a + b, 0);

  if (total === 0) {
    setStatus('Cannot normalize: all weights are zero.', 'error');
    return;
  }

  inputs.forEach((inp, i) => {
    inp.value = Math.round((values[i] / total) * 1000) / 10;  // 1 decimal place
  });

  updateWeightTotal();
}

// --- Button loading state ---

function setRefreshLoading(loading) {
  btnRefresh.disabled = loading;
  btnRefreshText.textContent = loading ? 'Fetching data…' : 'Refresh Market Data';
}

function setAnalyzeLoading(loading) {
  btnAnalyze.disabled = loading;
  btnAnalyzeText.textContent = loading ? 'Computing…' : 'Analyze Portfolio';
}

// ============================================================
// EVENT LISTENERS
// ============================================================

// Period preset buttons
periodPresets.querySelectorAll('.btn-preset').forEach(btn => {
  btn.addEventListener('click', () => applyPreset(btn.dataset.period));
});

// Clear active preset on manual date edit
startDateInput.addEventListener('input', clearPresetActive);
endDateInput.addEventListener('input', clearPresetActive);

// Add asset
btnAddAsset.addEventListener('click', () => {
  const ticker = assetSelect.value;
  if (!ticker) return;

  // Prevent duplicates
  const existing = [...assetList.querySelectorAll('.asset-ticker')]
    .map(el => el.textContent);
  if (existing.includes(ticker)) {
    setStatus(`${ticker} is already in the portfolio.`, 'error');
    return;
  }

  addAssetRow(ticker, 0);
  assetSelect.value = '';
});

// Normalize weights
btnNormalize.addEventListener('click', normalizeWeights);

// Refresh market data
btnRefresh.addEventListener('click', async () => {
  const tickers = [...assetList.querySelectorAll('.asset-ticker')]
    .map(el => el.textContent);

  if (tickers.length === 0) {
    setStatus('Add at least one asset before refreshing.', 'error');
    return;
  }

  const startDate = startDateInput.value;
  const endDate   = endDateInput.value;

  if (!startDate || !endDate) {
    setStatus('Please set both start and end dates.', 'error');
    return;
  }

  if (startDate >= endDate) {
    setStatus('Start date must be before end date.', 'error');
    return;
  }

  setRefreshLoading(true);
  setStatus('Fetching market data…', 'loading');

  try {
    const data = await apiRefresh(tickers, startDate, endDate);
    const fetched = new Date(data.fetched_at).toLocaleString();
    let msg = `Data refreshed — ${data.trading_days} trading days loaded · ${fetched}`;
    if (data.warnings.length > 0) {
      msg += ` · ⚠ ${data.warnings.length} warning(s)`;
    }
    setStatus(msg, 'success');
  } catch (err) {
    setStatus(`Refresh failed: ${err.message}`, 'error');
  } finally {
    setRefreshLoading(false);
  }
});

// Analyze portfolio
btnAnalyze.addEventListener('click', async () => {
  const rows = getAssetRows();

  if (rows.length === 0) {
    setStatus('No assets in portfolio.', 'error');
    return;
  }

  // Check weight sum
  const total = rows.reduce((sum, row) => {
    return sum + (parseFloat(row.querySelector('.asset-weight-input').value) || 0);
  }, 0);

  if (Math.abs(total - 100) > 0.01) {
    setStatus(`Weights must sum to 100%. Current total: ${total.toFixed(1)}%`, 'error');
    return;
  }

  // Build weights dict (decimals)
  const weights = {};
  rows.forEach(row => {
    const ticker = row.querySelector('.asset-ticker').textContent;
    const pct    = parseFloat(row.querySelector('.asset-weight-input').value) || 0;
    weights[ticker] = pct / 100;
  });

  setAnalyzeLoading(true);
  setStatus('Running portfolio analysis…', 'loading');

  try {
    const data = await apiAnalyze(weights);
    const { dates, values } = data.cumulative_performance;

    populateMetrics(data.metrics);

    // Render portfolio line immediately, then overlay benchmarks
    const checkedTickers = [...benchmarkControls.querySelectorAll('input[type="checkbox"]:checked')]
      .map(cb => cb.value);

    if (checkedTickers.length > 0) {
      renderChart(dates, values);  // render portfolio first
      await loadBenchmarks(dates, values, checkedTickers);
    } else {
      renderChart(dates, values);
    }

    setStatus('Analysis complete.', 'success');
  } catch (err) {
    setStatus(`Analysis failed: ${err.message}`, 'error');
  } finally {
    setAnalyzeLoading(false);
  }
});

// ============================================================
// INIT
// ============================================================

async function init() {
  // Apply default period preset
  applyPreset('1Y');

  // Load default portfolio
  DEFAULT_PORTFOLIO.forEach(({ ticker, weight }) => addAssetRow(ticker, weight));

  // Populate asset dropdown from /assets
  try {
    const data = await fetch(`${API_BASE}/assets`).then(r => r.json());
    populateAssetDropdown(data.assets);
  } catch {
    assetSelect.innerHTML = '<option value="" disabled selected>Failed to load assets</option>';
  }

  // Check snapshot status on load
  try {
    const status = await apiGetSnapshotStatus();
    if (status.snapshot_loaded) {
      const fetched = new Date(status.fetched_at).toLocaleString();
      setStatus(`Snapshot loaded · Fetched at ${fetched}`, 'success');
    } else {
      setStatus('No data loaded. Click Refresh Market Data.', 'idle');
    }
  } catch {
    setStatus('Could not reach backend. Is the server running?', 'error');
  }
}

init();
