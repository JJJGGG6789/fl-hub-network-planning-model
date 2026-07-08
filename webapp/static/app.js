// Florida Hub Network Planning System - frontend (vanilla JS, no build step)
const HUB_COLORS = { "Miami": "#1F4E78", "Orlando": "#4C8DC0", "Tampa": "#7FB2D9", "Jacksonville": "#B7D3E8" };

function fmtCur(v) { return "$" + Math.round(v).toLocaleString("en-US"); }
function fmtNum(v, d = 0) { return Number(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }); }
function toast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg; t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 2200);
}

async function api(path, opts) {
  const res = await fetch(path, opts);
  if (!res.ok) { const e = await res.json().catch(()=>({error: res.statusText})); throw new Error(e.error || res.statusText); }
  return res.json();
}
const get = (path) => api(path);
const put = (path, body) => api(path, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
const post = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
const del = (path) => api(path, { method: "DELETE" });

function el(html) { const d = document.createElement("div"); d.innerHTML = html.trim(); return d.firstElementChild; }

// ---------------- navigation ----------------
const PAGES = ["dashboard", "data", "volume", "costparams", "ranking", "routes", "reports", "settings"];
const RENDERERS = {};
let charts = {};
function destroyChart(key) { if (charts[key]) { charts[key].destroy(); delete charts[key]; } }

function activate(page) {
  document.querySelectorAll("#nav .tab").forEach(t => t.classList.toggle("active", t.dataset.page === page));
  document.querySelectorAll(".page").forEach(p => p.classList.toggle("active", p.id === "page-" + page));
  location.hash = page;
  if (RENDERERS[page]) RENDERERS[page]();
}
document.querySelectorAll("#nav .tab").forEach(t => t.addEventListener("click", () => activate(t.dataset.page)));

// ================================================================
// 1. Dashboard
// ================================================================
RENDERERS.dashboard = async function () {
  const root = document.getElementById("page-dashboard");
  root.innerHTML = `<h1 class="page-title">总览 Dashboard</h1><p class="page-sub">关键指标一览 · 基于当前假设数据</p>
    <div class="card-row" id="kpi-row"><p class="muted">加载中...</p></div>
    <div class="panel"><h2>四城市月总成本对比（默认中价场景 $3.5/mile）</h2><canvas id="chart-dash" height="90"></canvas></div>
    <div class="panel"><h2>班次可行性提示</h2><div id="feas-note"></div></div>`;

  const [ranking, freqWeekly] = await Promise.all([
    get("/api/ranking?period=monthly&idx=1"),
    get("/api/frequency?period=weekly&idx=1"),
  ]);
  const top = ranking[0];
  const kpiRow = document.getElementById("kpi-row");
  kpiRow.innerHTML = `
    <div class="kpi-card"><div class="label">综合建议首选Hub</div><div class="value">${top.city}</div><div class="sub">综合得分 ${top.score.toFixed(3)}</div></div>
    <div class="kpi-card"><div class="label">该Hub月总成本(中价场景)</div><div class="value">${fmtCur(top.total_cost.mid)}</div><div class="sub">单票成本 $${top.per_ticket_cost.mid.toFixed(2)}</div></div>
    <div class="kpi-card"><div class="label">全网月总票数</div><div class="value">${fmtNum(top.total_ticket)}</div><div class="sub">来自05_货量预测(M1)</div></div>
    <div class="kpi-card"><div class="label">干线周所需车次</div><div class="value">${freqWeekly.linehaul_freq} 班</div><div class="sub">${freqWeekly.linehaul_warning ? '<span class="badge warn">⚠ 超过7班/周上限</span>' : '<span class="badge ok">达标</span>'}</div></div>
  `;

  destroyChart("dash");
  const ctx = document.getElementById("chart-dash");
  charts.dash = new Chart(ctx, {
    type: "bar",
    data: {
      labels: ranking.map(r => r.city),
      datasets: [{ label: "月总成本 ($)", data: ranking.map(r => r.total_cost.mid), backgroundColor: ranking.map(r => HUB_COLORS[r.city]) }]
    },
    options: { plugins: { legend: { display: false } }, scales: { y: { ticks: { callback: v => "$" + (v/1000) + "k" } } } }
  });

  const anyWarn = freqWeekly.rows.some(r => r.warning) || freqWeekly.linehaul_warning;
  document.getElementById("feas-note").innerHTML = anyWarn
    ? `<p class="note">⚠ 当前假设货量下，干线周所需车次为 ${freqWeekly.linehaul_freq} 班，超过「每条线路最多7班/周」的运力上限（合计货量 ${fmtNum(freqWeekly.total_ticket)} 票）。建议：拆分为多条干线线路，或评估更大运力车型。</p>`
    : `<p class="muted">当前假设货量下，所有线路班次均在7班/周以内，运力可行。</p>`;
};

// ================================================================
// 2. Data management
// ================================================================
RENDERERS.data = async function () {
  const root = document.getElementById("page-data");
  root.innerHTML = `<h1 class="page-title">数据管理</h1><p class="page-sub">候选Hub参数 · 目的地网点 · 支线里程矩阵</p>
    <div class="panel"><h2>候选Hub城市参数</h2><div id="hubs-table"></div></div>
    <div class="panel"><h2>目的地网点清单</h2>
      <div class="toolbar">
        <input type="text" id="new-dest-city" placeholder="城市名称">
        <input type="text" id="new-dest-county" placeholder="County">
        <button class="btn" id="add-dest-btn">+ 新增目的地</button>
      </div>
      <div id="dest-table"></div>
    </div>
    <div class="panel"><h2>支线里程矩阵（单程英里）</h2><div class="note">黄底=占位假设，可直接在表格中修改并自动保存</div><div id="mileage-table"></div></div>`;

  const [hubs, dests, mileage] = await Promise.all([get("/api/hubs"), get("/api/destinations"), get("/api/mileage")]);

  // Hub table
  const hubHead = `<tr><th class="left">城市</th><th>County</th><th>仓库面积(sqft)</th><th>仓租($/sqft/月)</th><th>员工人数</th><th>时薪($)</th><th>周工时</th><th></th></tr>`;
  const hubRows = hubs.map(h => `<tr data-id="${h.id}">
    <td class="left">${h.city}</td>
    <td><input class="f-county" value="${h.county||''}"></td>
    <td><input class="f-sqft" type="number" value="${h.warehouse_sqft}"></td>
    <td><input class="f-rent" type="number" step="0.01" value="${h.rent_per_sqft}"></td>
    <td><input class="f-hc" type="number" value="${h.headcount}"></td>
    <td><input class="f-wage" type="number" step="0.5" value="${h.hourly_wage}"></td>
    <td><input class="f-hrs" type="number" value="${h.weekly_hours}"></td>
    <td><button class="btn secondary save-hub">保存</button></td>
  </tr>`).join("");
  document.getElementById("hubs-table").innerHTML = `<table><thead>${hubHead}</thead><tbody>${hubRows}</tbody></table>`;
  document.querySelectorAll(".save-hub").forEach(btn => btn.addEventListener("click", async (e) => {
    const tr = e.target.closest("tr"); const id = tr.dataset.id;
    await put(`/api/hubs/${id}`, {
      county: tr.querySelector(".f-county").value,
      warehouse_sqft: parseFloat(tr.querySelector(".f-sqft").value),
      rent_per_sqft: parseFloat(tr.querySelector(".f-rent").value),
      headcount: parseFloat(tr.querySelector(".f-hc").value),
      hourly_wage: parseFloat(tr.querySelector(".f-wage").value),
      weekly_hours: parseFloat(tr.querySelector(".f-hrs").value),
    });
    toast("已保存 " + tr.querySelector("td").textContent);
  }));

  // Destinations table
  const destRows = dests.map(d => `<tr data-id="${d.id}">
    <td class="left">${d.city}</td><td>${d.county||''}</td>
    <td><button class="btn danger del-dest">删除</button></td>
  </tr>`).join("");
  document.getElementById("dest-table").innerHTML = `<table><thead><tr><th class="left">城市</th><th>County</th><th></th></tr></thead><tbody>${destRows}</tbody></table>`;
  document.querySelectorAll(".del-dest").forEach(btn => btn.addEventListener("click", async (e) => {
    const tr = e.target.closest("tr");
    if (!confirm("确认删除该目的地？将同时删除其里程与货量数据。")) return;
    await del(`/api/destinations/${tr.dataset.id}`);
    toast("已删除"); RENDERERS.data();
  }));
  document.getElementById("add-dest-btn").addEventListener("click", async () => {
    const city = document.getElementById("new-dest-city").value.trim();
    const county = document.getElementById("new-dest-county").value.trim();
    if (!city) return toast("请输入城市名称");
    await post("/api/destinations", { city, county, miles: 100, base_ticket: 100, growth_rate: 0.01 });
    toast("已新增 " + city); RENDERERS.data();
  });

  // Mileage matrix
  const hubList = hubs.map(h => h.city);
  const mmap = {};
  mileage.forEach(m => { mmap[m.dest_id] = mmap[m.dest_id] || {}; mmap[m.dest_id][m.hub_id] = m.miles; });
  const mHead = `<tr><th class="left">目的地</th>${hubs.map(h => `<th>${h.city}</th>`).join("")}</tr>`;
  const mRows = dests.map(d => `<tr><td class="left">${d.city}</td>${hubs.map(h => `
    <td><input type="number" data-dest="${d.id}" data-hub="${h.id}" class="mileage-input" value="${(mmap[d.id]||{})[h.id] ?? ''}"></td>`).join("")}</tr>`).join("");
  document.getElementById("mileage-table").innerHTML = `<table><thead>${mHead}</thead><tbody>${mRows}</tbody></table>`;
  document.querySelectorAll(".mileage-input").forEach(inp => inp.addEventListener("change", async () => {
    await put("/api/mileage", { dest_id: parseInt(inp.dataset.dest), hub_id: parseInt(inp.dataset.hub), miles: parseFloat(inp.value) });
    toast("里程已更新");
  }));
};

// ================================================================
// 3. Volume forecast
// ================================================================
RENDERERS.volume = async function () {
  const root = document.getElementById("page-volume");
  root.innerHTML = `<h1 class="page-title">货量假设与预测</h1><p class="page-sub">周维度 W1-W12 / 月维度 M1-M3，公式=基准值×(1+增长率)^期数</p>
    <div class="toolbar">
      <label>时间维度：</label>
      <select id="vol-period"><option value="weekly">周(W1-W12)</option><option value="monthly">月(M1-M3)</option></select>
      <label>目的地趋势图：</label>
      <select id="vol-dest"></select>
    </div>
    <div class="panel"><h2 id="vol-chart-title">目的地预测趋势</h2><canvas id="chart-vol" height="80"></canvas></div>
    <div class="panel"><h2>明细表（可编辑基准值与增长率）</h2><div id="vol-table"></div></div>`;

  const periodSel = document.getElementById("vol-period");
  const destSel = document.getElementById("vol-dest");

  async function load() {
    const period = periodSel.value;
    const data = await get(`/api/volume?period=${period}`);
    destSel.innerHTML = data.rows.map(r => `<option value="${r.dest_id}">${r.city}</option>`).join("");

    const head = `<tr><th class="left">目的地</th><th>基准${period==='weekly'?'周':'月'}票数</th><th>增长率</th>${data.rows[0].series.map((_, i) => `<th>${period==='weekly'?'W':'M'}${i+1}</th>`).join("")}<th></th></tr>`;
    const rows = data.rows.map(r => `<tr data-dest="${r.dest_id}">
      <td class="left">${r.city}</td>
      <td><input class="v-base" type="number" value="${r.base_ticket}"></td>
      <td><input class="v-growth" type="number" step="0.001" value="${r.growth_rate}"></td>
      ${r.series.map(v => `<td>${fmtNum(v)}</td>`).join("")}
      <td><button class="btn secondary v-save">保存</button></td>
    </tr>`).join("");
    document.getElementById("vol-table").innerHTML = `<table><thead>${head}</thead><tbody>${rows}</tbody></table>`;
    document.querySelectorAll(".v-save").forEach(btn => btn.addEventListener("click", async (e) => {
      const tr = e.target.closest("tr");
      await put(`/api/volume/${period}/${tr.dataset.dest}`, {
        base_ticket: parseFloat(tr.querySelector(".v-base").value),
        growth_rate: parseFloat(tr.querySelector(".v-growth").value),
      });
      toast("已保存"); load();
    }));
    drawChart(data);
  }

  function drawChart(data) {
    const period = periodSel.value;
    const destId = parseInt(destSel.value) || data.rows[0].dest_id;
    const row = data.rows.find(r => r.dest_id === destId) || data.rows[0];
    document.getElementById("vol-chart-title").textContent = `${row.city} — ${period === 'weekly' ? '周' : '月'}度预测趋势`;
    destroyChart("vol");
    const ctx = document.getElementById("chart-vol");
    charts.vol = new Chart(ctx, {
      type: "line",
      data: { labels: row.series.map((_, i) => (period==='weekly'?'W':'M')+(i+1)),
        datasets: [{ label: "预测票数", data: row.series, borderColor: "#1F4E78", backgroundColor: "rgba(31,78,120,.15)", fill: true, tension: .25 }] },
      options: { plugins: { legend: { display: false } } }
    });
  }

  periodSel.addEventListener("change", load);
  destSel.addEventListener("change", async () => { drawChart(await get(`/api/volume?period=${periodSel.value}`)); });
  await load();
};

// ================================================================
// 4. Cost parameters
// ================================================================
RENDERERS.costparams = async function () {
  const root = document.getElementById("page-costparams");
  const params = await get("/api/params");
  const pmap = {}; params.forEach(p => pmap[p.key] = p);

  root.innerHTML = `<h1 class="page-title">成本参数设置</h1><p class="page-sub">车辆容量 · 支线单价 · 干线三场景单价 · 综合评分权重</p>
    <div class="grid2">
      <div class="panel"><h2>基础参数</h2><div id="basic-params"></div></div>
      <div class="panel"><h2>综合得分权重（建议合计=100%）</h2><div id="weight-params"></div></div>
    </div>
    <button class="btn" id="save-params">保存全部参数</button>`;

  const basicKeys = [
    ["capacity", "车辆容量(票/车，53尺挂车)"],
    ["spoke_rate", "支线单价($/mile)"],
    ["scenario_low", "干线场景1-低价($/mile)"],
    ["scenario_mid", "干线场景2-中价($/mile，默认)"],
    ["scenario_high", "干线场景3-高价($/mile)"],
    ["max_trips_per_week", "每条线路每周最多班次"],
    ["weeks_per_month", "月度换算周数"],
  ];
  const weightKeys = [
    ["weight_cost", "总成本权重"],
    ["weight_perticket", "单票成本权重"],
    ["weight_mileage", "平均支线里程权重"],
    ["weight_feasibility", "班次可行性权重"],
  ];
  function rows(keys) {
    return keys.map(([k, label]) => `<div style="margin-bottom:10px;">
      <label style="display:block;font-size:12.5px;color:#555;margin-bottom:4px;">${label}</label>
      <input type="number" step="0.01" data-key="${k}" class="param-input" value="${pmap[k]?.value ?? 0}" style="width:160px;">
    </div>`).join("");
  }
  document.getElementById("basic-params").innerHTML = rows(basicKeys);
  document.getElementById("weight-params").innerHTML = rows(weightKeys);

  document.getElementById("save-params").addEventListener("click", async () => {
    const body = {};
    document.querySelectorAll(".param-input").forEach(inp => body[inp.dataset.key] = parseFloat(inp.value));
    await put("/api/params", body);
    toast("参数已保存，所有计算将自动重新生效");
  });
};

// ================================================================
// 5. Hub ranking / comparison
// ================================================================
RENDERERS.ranking = async function () {
  const root = document.getElementById("page-ranking");
  root.innerHTML = `<h1 class="page-title">Hub排名对比</h1><p class="page-sub">三种干线场景敏感性分析 + 综合得分建议</p>
    <div class="toolbar">
      <label>时间维度：</label>
      <select id="rk-period"><option value="monthly" selected>月</option><option value="weekly">周</option></select>
      <label>期数：</label><input type="number" id="rk-idx" value="1" min="1" style="width:70px;">
      <button class="btn" id="rk-refresh">刷新</button>
    </div>
    <div class="panel"><h2>三场景总成本对比</h2><canvas id="chart-rk" height="80"></canvas></div>
    <div class="panel"><h2>综合排名明细</h2><div id="rk-table"></div></div>
    <div class="panel"><h2 id="rk-conclusion-title">最终建议</h2><div id="rk-conclusion"></div></div>`;

  async function load() {
    const period = document.getElementById("rk-period").value;
    const idx = document.getElementById("rk-idx").value || 1;
    const rk = await get(`/api/ranking?period=${period}&idx=${idx}`);

    destroyChart("rk");
    const ctx = document.getElementById("chart-rk");
    charts.rk = new Chart(ctx, {
      type: "bar",
      data: {
        labels: rk.map(r => r.city),
        datasets: [
          { label: "场景1-低($2.5)", data: rk.map(r => r.total_cost.low), backgroundColor: "#B7D3E8" },
          { label: "场景2-中($3.5)", data: rk.map(r => r.total_cost.mid), backgroundColor: "#4C8DC0" },
          { label: "场景3-高($4.0)", data: rk.map(r => r.total_cost.high), backgroundColor: "#1F4E78" },
        ]
      },
      options: { scales: { y: { ticks: { callback: v => "$" + (v/1000) + "k" } } } }
    });

    const head = `<tr><th class="left">Hub</th><th>总成本-低</th><th>总成本-中</th><th>总成本-高</th>
      <th>单票成本(中)</th><th>平均支线里程</th><th>班次可行性</th><th>综合得分</th><th>综合排名</th></tr>`;
    const rows = rk.map(r => `<tr>
      <td class="left"><b>${r.city}</b></td>
      <td>${fmtCur(r.total_cost.low)}</td><td>${fmtCur(r.total_cost.mid)}</td><td>${fmtCur(r.total_cost.high)}</td>
      <td>$${r.per_ticket_cost.mid.toFixed(2)}</td><td>${fmtNum(r.avg_mileage,1)} mi</td>
      <td>${r.feasible ? '<span class="badge ok">达标</span>' : '<span class="badge warn">⚠预警</span>'}</td>
      <td>${r.score.toFixed(3)}</td><td><b>${r.rank}</b></td>
    </tr>`).join("");
    document.getElementById("rk-table").innerHTML = `<table><thead>${head}</thead><tbody>${rows}</tbody></table>`;

    const top = rk[0];
    document.getElementById("rk-conclusion").innerHTML =
      `<p><b>${top.city}</b> 综合得分最高（${top.score.toFixed(3)}），建议作为首选Hub城市（默认中价场景，请结合三场景敏感性与实际数据复核）。</p>`;
  }
  document.getElementById("rk-refresh").addEventListener("click", load);
  await load();
};

// ================================================================
// 6. Route planning
// ================================================================
RENDERERS.routes = async function () {
  const root = document.getElementById("page-routes");
  const hubs = await get("/api/hubs");
  root.innerHTML = `<h1 class="page-title">路线规划</h1><p class="page-sub">选定Hub后，展示到各目的地的建议班次与线路成本明细</p>
    <div class="toolbar">
      <label>候选Hub：</label>
      <select id="rt-hub">${hubs.map(h => `<option value="${h.id}">${h.city}</option>`).join("")}</select>
      <label>时间维度：</label>
      <select id="rt-period"><option value="weekly">周</option><option value="monthly">月</option></select>
      <label>期数：</label><input type="number" id="rt-idx" value="1" min="1" style="width:70px;">
      <button class="btn" id="rt-refresh">刷新</button>
      <button class="btn secondary" id="rt-export">导出CSV</button>
    </div>
    <div class="panel"><h2 id="rt-title">线路明细</h2><div id="rt-table"></div></div>`;

  let lastRows = [], lastHubCity = "";

  async function load() {
    const hubId = parseInt(document.getElementById("rt-hub").value);
    const period = document.getElementById("rt-period").value;
    const idx = document.getElementById("rt-idx").value || 1;
    const [mileage, freq, hubsData] = await Promise.all([
      get("/api/mileage"), get(`/api/frequency?period=${period}&idx=${idx}`), get("/api/hubs")
    ]);
    const hub = hubsData.find(h => h.id === hubId);
    lastHubCity = hub.city;
    document.getElementById("rt-title").textContent = `${hub.city} → 各目的地 路线明细（${period === 'weekly' ? '周' : '月'}）`;
    const spokeRateParam = (await get("/api/params")).find(p => p.key === "spoke_rate").value;

    const mrows = mileage.filter(m => m.hub_id === hubId);
    const mmap = {}; mrows.forEach(m => mmap[m.dest_id] = m.miles);

    const head = `<tr><th class="left">目的地</th><th>里程(mi)</th><th>预测票数</th><th>所需车次</th><th>超限预警</th><th>线路成本($)</th></tr>`;
    const rows = freq.rows.map(r => {
      const miles = mmap[r.dest_id] || 0;
      const cost = miles * spokeRateParam * r.freq;
      return { city: r.city, miles, ticket: r.ticket, freq: r.freq, warning: r.warning, cost };
    });
    lastRows = rows;
    const bodyHtml = rows.map(r => `<tr>
      <td class="left">${r.city}</td><td>${fmtNum(r.miles,1)}</td><td>${fmtNum(r.ticket)}</td><td>${r.freq}</td>
      <td>${r.warning ? '<span class="badge warn">⚠超限</span>' : '<span class="badge ok">正常</span>'}</td>
      <td>${fmtCur(r.cost)}</td></tr>`).join("");
    const totalCost = rows.reduce((s, r) => s + r.cost, 0);
    document.getElementById("rt-table").innerHTML = `<table><thead>${head}</thead><tbody>${bodyHtml}
      <tr><td class="left"><b>合计</b></td><td></td><td></td><td></td><td></td><td><b>${fmtCur(totalCost)}</b></td></tr>
      </tbody></table>`;
  }

  document.getElementById("rt-refresh").addEventListener("click", load);
  document.getElementById("rt-hub").addEventListener("change", load);
  document.getElementById("rt-period").addEventListener("change", load);
  document.getElementById("rt-export").addEventListener("click", () => {
    let csv = "目的地,里程(mi),预测票数,所需车次,超限预警,线路成本($)\n";
    lastRows.forEach(r => { csv += `${r.city},${r.miles},${r.ticket.toFixed(1)},${r.freq},${r.warning?'超限':'正常'},${r.cost.toFixed(2)}\n`; });
    downloadCsv(csv, `路线规划_${lastHubCity}.csv`);
  });
  await load();
};

function downloadCsv(csvContent, filename) {
  const blob = new Blob(["﻿" + csvContent], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a"); a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); document.body.removeChild(a); URL.revokeObjectURL(url);
}

// ================================================================
// 7. Reports
// ================================================================
RENDERERS.reports = async function () {
  const root = document.getElementById("page-reports");
  const hubs = await get("/api/hubs");
  root.innerHTML = `<h1 class="page-title">报表中心</h1><p class="page-sub">成本构成分析 · 周报/月报导出</p>
    <div class="toolbar">
      <label>候选Hub：</label>
      <select id="rp-hub">${hubs.map(h => `<option value="${h.id}">${h.city}</option>`).join("")}</select>
      <label>时间维度：</label>
      <select id="rp-period"><option value="weekly">周</option><option value="monthly" selected>月</option></select>
      <label>期数：</label><input type="number" id="rp-idx" value="1" min="1" style="width:70px;">
      <button class="btn" id="rp-refresh">刷新</button>
      <button class="btn secondary" id="rp-export">导出全量成本CSV</button>
    </div>
    <div class="grid2">
      <div class="panel"><h2 id="rp-pie-title">成本构成占比</h2><canvas id="chart-rp-pie"></canvas></div>
      <div class="panel"><h2>四城市成本明细</h2><div id="rp-table"></div></div>
    </div>`;

  let lastCost = [];
  async function load() {
    const hubId = parseInt(document.getElementById("rp-hub").value);
    const period = document.getElementById("rp-period").value;
    const idx = document.getElementById("rp-idx").value || 1;
    const cost = await get(`/api/cost?period=${period}&idx=${idx}`);
    lastCost = cost;
    const hub = cost.find(c => c.hub_id === hubId);

    document.getElementById("rp-pie-title").textContent = `${hub.city} 成本构成占比（${period==='weekly'?'周':'月'}，中价场景）`;
    destroyChart("rp-pie");
    charts["rp-pie"] = new Chart(document.getElementById("chart-rp-pie"), {
      type: "doughnut",
      data: {
        labels: ["仓租", "人工", "干线成本(中价)", "支线成本"],
        datasets: [{ data: [hub.rent, hub.labor, hub.linehaul_cost.mid, hub.spoke_total],
          backgroundColor: ["#1F4E78", "#4C8DC0", "#7FB2D9", "#DCE6F1"] }]
      },
      options: { plugins: { legend: { position: "bottom" } } }
    });

    const head = `<tr><th class="left">Hub</th><th>仓租</th><th>人工</th><th>支线成本</th><th>干线成本(中)</th><th>总成本(中)</th><th>单票成本(中)</th></tr>`;
    const rows = cost.map(c => `<tr><td class="left">${c.city}</td><td>${fmtCur(c.rent)}</td><td>${fmtCur(c.labor)}</td>
      <td>${fmtCur(c.spoke_total)}</td><td>${fmtCur(c.linehaul_cost.mid)}</td><td><b>${fmtCur(c.total_cost.mid)}</b></td>
      <td>$${c.per_ticket_cost.mid.toFixed(2)}</td></tr>`).join("");
    document.getElementById("rp-table").innerHTML = `<table><thead>${head}</thead><tbody>${rows}</tbody></table>`;
  }
  document.getElementById("rp-refresh").addEventListener("click", load);
  document.getElementById("rp-export").addEventListener("click", () => {
    let csv = "Hub,仓租,人工,支线成本,干线里程,干线车次,干线成本-低,干线成本-中,干线成本-高,总成本-低,总成本-中,总成本-高,单票成本-中\n";
    lastCost.forEach(c => {
      csv += `${c.city},${c.rent.toFixed(2)},${c.labor.toFixed(2)},${c.spoke_total.toFixed(2)},${c.linehaul_miles},${c.linehaul_freq},` +
        `${c.linehaul_cost.low.toFixed(2)},${c.linehaul_cost.mid.toFixed(2)},${c.linehaul_cost.high.toFixed(2)},` +
        `${c.total_cost.low.toFixed(2)},${c.total_cost.mid.toFixed(2)},${c.total_cost.high.toFixed(2)},${c.per_ticket_cost.mid.toFixed(2)}\n`;
    });
    downloadCsv(csv, "成本汇总报表.csv");
  });
  await load();
};

// ================================================================
// 8. Settings
// ================================================================
RENDERERS.settings = async function () {
  const root = document.getElementById("page-settings");
  root.innerHTML = `<h1 class="page-title">系统设置</h1><p class="page-sub">数据版本管理 · 颜色规范 · 关于</p>
    <div class="panel"><h2>数据管理</h2>
      <p class="muted">当前数据库文件：hub_model.db（SQLite，与本程序同目录）</p>
      <button class="btn danger" id="reset-btn">重置为默认假设数据</button>
    </div>
    <div class="panel"><h2>颜色/标记规范（与Excel模型一致）</h2>
      <table><thead><tr><th class="left">标记</th><th class="left">含义</th></tr></thead><tbody>
      <tr><td class="left">黄色底色/占位输入框</td><td class="left">关键假设，当前为占位数据，请替换为真实数据（仓租、人工、里程、货量）</td></tr>
      <tr><td class="left">表格中的可编辑输入框</td><td class="left">修改后自动保存至数据库，所有下游计算（成本、排名）会自动重新生效</td></tr>
      </tbody></table>
    </div>
    <div class="panel"><h2>关于</h2>
      <p class="muted">Florida Hub Network Planning System v1<br>
      对应设计文档：FL_Hub_Network_Planning_Model_设计蓝图_v1.docx<br>
      后端：Python标准库(http.server + sqlite3)，前端：原生JS + Chart.js，无需安装第三方依赖。</p>
    </div>`;
  document.getElementById("reset-btn").addEventListener("click", async () => {
    if (!confirm("确认重置？这将清除所有手动修改，恢复为初始假设数据。")) return;
    await post("/api/reset");
    toast("已重置为默认数据"); activate("dashboard");
  });
};

// ---------------- boot ----------------
const initial = location.hash.replace("#", "") || "dashboard";
activate(PAGES.includes(initial) ? initial : "dashboard");
