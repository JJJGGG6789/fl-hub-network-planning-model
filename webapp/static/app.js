// Florida Hub Network Planning System - frontend (vanilla JS, no build step)
const HUB_COLORS = { "Miami": "#1F4E78", "Orlando": "#4C8DC0", "Tampa": "#7FB2D9", "Jacksonville": "#B7D3E8" };
const FALLBACK_COLORS = ["#5B8DEF", "#2E7D32", "#C77800", "#7E57C2", "#00897B", "#AD1457", "#6D4C41"];
function hubColor(city, idx = 0) { return HUB_COLORS[city] || FALLBACK_COLORS[idx % FALLBACK_COLORS.length]; }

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
const PAGES = ["dashboard", "data", "volume", "costparams", "ranking", "routes", "map", "reports", "settings"];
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
    <div class="kpi-card"><div class="label">综合建议首选Hub（价格·里程·发车路线）</div><div class="value">${top.city}</div><div class="sub">综合得分 ${top.score.toFixed(3)}</div></div>
    <div class="kpi-card"><div class="label">该Hub月总成本(中价场景)</div><div class="value">${fmtCur(top.total_cost.mid)}</div><div class="sub">单票成本 $${top.per_ticket_cost.mid.toFixed(2)}</div></div>
    <div class="kpi-card"><div class="label">全网月总票数</div><div class="value">${fmtNum(top.total_ticket)}</div><div class="sub">M1 = W1-W4 之和</div></div>
    <div class="kpi-card"><div class="label">干线周所需车次</div><div class="value">${freqWeekly.linehaul_freq} 班</div><div class="sub">${freqWeekly.linehaul_lines > 1 ? `<span class="badge warn">已自动拆为${freqWeekly.linehaul_lines}条线路</span>` : '<span class="badge ok">1条线路达标</span>'}</div></div>
  `;

  destroyChart("dash");
  const ctx = document.getElementById("chart-dash");
  charts.dash = new Chart(ctx, {
    type: "bar",
    data: {
      labels: ranking.map(r => r.city),
      datasets: [{ label: "月总成本 ($)", data: ranking.map(r => r.total_cost.mid), backgroundColor: ranking.map((r, i) => hubColor(r.city, i)) }]
    },
    options: { plugins: { legend: { display: false } }, scales: { y: { ticks: { callback: v => "$" + (v/1000) + "k" } } } }
  });

  const anyWarn = freqWeekly.rows.some(r => r.lines > 1) || freqWeekly.linehaul_lines > 1;
  document.getElementById("feas-note").innerHTML = anyWarn
    ? `<p class="note">⚠ 当前假设货量下，干线周所需车次为 ${freqWeekly.linehaul_freq} 班，超过「每条线路最多7班/周」的单线路上限（合计货量 ${fmtNum(freqWeekly.total_ticket)} 票）。系统已自动拆分为 ${freqWeekly.linehaul_lines} 条并行干线线路，班次可行——但线路数越多运营越复杂，仍建议结合真实货量评估更大运力车型。</p>`
    : `<p class="muted">当前假设货量下，所有线路班次均在7班/周以内，单线路即可满足，运力可行。</p>`;
};

// ================================================================
// 2. Data management
// ================================================================
RENDERERS.data = async function () {
  const root = document.getElementById("page-data");
  root.innerHTML = `<h1 class="page-title">数据管理</h1><p class="page-sub">候选Hub参数 · 目的地网点 · 支线里程矩阵</p>
    <div class="panel"><h2>候选Hub城市参数</h2>
      <div class="toolbar">
        <input type="text" id="new-hub-city" placeholder="Hub城市名称">
        <input type="text" id="new-hub-county" placeholder="County">
        <input type="number" id="new-hub-lat" placeholder="Lat" step="0.0001" style="width:90px;">
        <input type="number" id="new-hub-lng" placeholder="Lng" step="0.0001" style="width:90px;">
        <input type="number" id="new-hub-linehaul" placeholder="干线里程" value="400" style="width:95px;">
        <input type="number" id="new-hub-mileage" placeholder="默认支线里程" value="100" style="width:115px;">
        <button class="btn" id="add-hub-btn">+ 新增候选Hub</button>
      </div>
      <div id="hubs-table"></div>
    </div>
    <div class="panel"><h2>目的地网点清单</h2>
      <div class="toolbar">
        <input type="text" id="new-dest-city" placeholder="城市名称">
        <input type="text" id="new-dest-county" placeholder="County">
        <input type="number" id="new-dest-lat" placeholder="Lat" step="0.0001" style="width:90px;">
        <input type="number" id="new-dest-lng" placeholder="Lng" step="0.0001" style="width:90px;">
        <button class="btn" id="add-dest-btn">+ 新增目的地</button>
      </div>
      <div id="dest-table"></div>
    </div>
    <div class="panel"><h2>支线里程矩阵（单程英里）</h2><div class="note">黄底=占位假设，可直接在表格中修改并自动保存</div><div id="mileage-table"></div></div>`;

  const [hubs, dests, mileage] = await Promise.all([get("/api/hubs"), get("/api/destinations"), get("/api/mileage")]);

  // Hub table
  const hubHead = `<tr><th class="left">城市</th><th>County</th><th>Lat</th><th>Lng</th><th>仓库面积(sqft)</th><th>仓租($/sqft/月)</th><th>员工人数</th><th>时薪($)</th><th>周工时</th><th>操作</th></tr>`;
  const hubRows = hubs.map(h => `<tr data-id="${h.id}">
    <td class="left">${h.city}</td>
    <td><input class="f-county" value="${h.county||''}"></td>
    <td><input class="f-lat" type="number" step="0.0001" value="${h.lat ?? ''}"></td>
    <td><input class="f-lng" type="number" step="0.0001" value="${h.lng ?? ''}"></td>
    <td><input class="f-sqft" type="number" value="${h.warehouse_sqft}"></td>
    <td><input class="f-rent" type="number" step="0.01" value="${h.rent_per_sqft}"></td>
    <td><input class="f-hc" type="number" value="${h.headcount}"></td>
    <td><input class="f-wage" type="number" step="0.5" value="${h.hourly_wage}"></td>
    <td><input class="f-hrs" type="number" value="${h.weekly_hours}"></td>
    <td><button class="btn secondary save-hub">保存</button> <button class="btn danger del-hub">删除</button></td>
  </tr>`).join("");
  document.getElementById("hubs-table").innerHTML = `<table><thead>${hubHead}</thead><tbody>${hubRows}</tbody></table>`;
  document.getElementById("add-hub-btn").addEventListener("click", async () => {
    const city = document.getElementById("new-hub-city").value.trim();
    const county = document.getElementById("new-hub-county").value.trim();
    const lat = parseFloat(document.getElementById("new-hub-lat").value);
    const lng = parseFloat(document.getElementById("new-hub-lng").value);
    const linehaulMiles = parseFloat(document.getElementById("new-hub-linehaul").value) || 400;
    const defaultMileage = parseFloat(document.getElementById("new-hub-mileage").value) || 100;
    if (!city) return toast("请输入Hub城市名称");
    await post("/api/hubs", {
      city,
      county,
      lat: Number.isFinite(lat) ? lat : null,
      lng: Number.isFinite(lng) ? lng : null,
      linehaul_miles: linehaulMiles,
      miles: defaultMileage,
      warehouse_sqft: 50000,
      rent_per_sqft: 0.75,
      headcount: 20,
      hourly_wage: 18,
      weekly_hours: 40,
    });
    toast("已新增候选Hub：" + city);
    RENDERERS.data();
  });
  document.querySelectorAll(".save-hub").forEach(btn => btn.addEventListener("click", async (e) => {
    const tr = e.target.closest("tr"); const id = tr.dataset.id;
    await put(`/api/hubs/${id}`, {
      county: tr.querySelector(".f-county").value,
      lat: parseFloat(tr.querySelector(".f-lat").value),
      lng: parseFloat(tr.querySelector(".f-lng").value),
      warehouse_sqft: parseFloat(tr.querySelector(".f-sqft").value),
      rent_per_sqft: parseFloat(tr.querySelector(".f-rent").value),
      headcount: parseFloat(tr.querySelector(".f-hc").value),
      hourly_wage: parseFloat(tr.querySelector(".f-wage").value),
      weekly_hours: parseFloat(tr.querySelector(".f-hrs").value),
    });
    toast("已保存 " + tr.querySelector("td").textContent);
  }));
  document.querySelectorAll(".del-hub").forEach(btn => btn.addEventListener("click", async (e) => {
    const tr = e.target.closest("tr");
    const city = tr.querySelector("td").textContent.trim();
    if (!confirm(`确认删除候选Hub ${city}？将同时删除该Hub的里程矩阵和干线数据。`)) return;
    await del(`/api/hubs/${tr.dataset.id}`);
    toast("已删除候选Hub：" + city);
    RENDERERS.data();
  }));

  // Destinations table
  const destRows = dests.map(d => `<tr data-id="${d.id}">
    <td class="left">${d.city}</td>
    <td><input class="d-county" value="${d.county||''}"></td>
    <td><input class="d-lat" type="number" step="0.0001" value="${d.lat ?? ''}"></td>
    <td><input class="d-lng" type="number" step="0.0001" value="${d.lng ?? ''}"></td>
    <td><button class="btn secondary save-dest">保存</button></td>
    <td><button class="btn danger del-dest">删除</button></td>
  </tr>`).join("");
  document.getElementById("dest-table").innerHTML = `<table><thead><tr><th class="left">城市</th><th>County</th><th>Lat</th><th>Lng</th><th>保存</th><th>删除</th></tr></thead><tbody>${destRows}</tbody></table>`;
  document.querySelectorAll(".save-dest").forEach(btn => btn.addEventListener("click", async (e) => {
    const tr = e.target.closest("tr");
    await put(`/api/destinations/${tr.dataset.id}`, {
      county: tr.querySelector(".d-county").value,
      lat: parseFloat(tr.querySelector(".d-lat").value),
      lng: parseFloat(tr.querySelector(".d-lng").value),
    });
    toast("目的地坐标已保存");
  }));
  document.querySelectorAll(".del-dest").forEach(btn => btn.addEventListener("click", async (e) => {
    const tr = e.target.closest("tr");
    if (!confirm("确认删除该目的地？将同时删除其里程与货量数据。")) return;
    await del(`/api/destinations/${tr.dataset.id}`);
    toast("已删除"); RENDERERS.data();
  }));
  document.getElementById("add-dest-btn").addEventListener("click", async () => {
    const city = document.getElementById("new-dest-city").value.trim();
    const county = document.getElementById("new-dest-county").value.trim();
    const lat = parseFloat(document.getElementById("new-dest-lat").value);
    const lng = parseFloat(document.getElementById("new-dest-lng").value);
    if (!city) return toast("请输入城市名称");
    await post("/api/destinations", { city, county, lat: Number.isFinite(lat) ? lat : null, lng: Number.isFinite(lng) ? lng : null, miles: 100, base_ticket: 100, growth_rate: 0.01 });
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
// 口径统一：只有一套周序列(W1-W12)，可选逐周手动覆盖；"月"(M1-M3)不再单独预测，
// 而是固定=连续4周之和（结算月，非日历月），由后端 calc.py 统一派生，避免和Excel各算各的。
RENDERERS.volume = async function () {
  const root = document.getElementById("page-volume");
  root.innerHTML = `<h1 class="page-title">货量假设与预测</h1><p class="page-sub">周维度 W1-W12（基准值×(1+增长率)^期数，可逐周手动覆盖）；月维度 M1-M3 = 连续4周之和，自动派生不可单独编辑</p>
    <div class="toolbar">
      <label>视图：</label>
      <select id="vol-period"><option value="weekly">周 W1-W12（可编辑）</option><option value="monthly">月 M1-M3（自动汇总，只读）</option></select>
      <label>目的地趋势图：</label>
      <select id="vol-dest"></select>
      <button class="btn" id="vol-add-dest">+ 新增目的地</button>
    </div>
    <div class="panel"><h2 id="vol-chart-title">目的地趋势</h2><canvas id="chart-vol" height="80"></canvas></div>
    <div class="panel" id="vol-panel"><h2 id="vol-table-title">明细表</h2><div id="vol-table"></div></div>`;

  const periodSel = document.getElementById("vol-period");
  const destSel = document.getElementById("vol-dest");
  let full = null;

  function seriesFor(period) { return period === "weekly" ? full.weekly.rows : full.monthly.rows; }

  async function reload() { full = await get("/api/volume"); }

  function renderWeekly() {
    document.getElementById("vol-table-title").textContent = "周度明细（黄底=手动实际值，覆盖预测；留空则自动按基准值×(1+增长率)预测）";
    const rows = full.weekly.rows;
    const weekHeaders = rows[0] ? rows[0].series.map((_, i) => `<th>W${i+1}</th>`).join("") : "";
    const head = `<tr><th class="left">目的地</th><th>基准周票数</th><th>增长率</th>${weekHeaders}<th>操作</th></tr>`;
    const body = rows.map(r => `<tr data-dest="${r.dest_id}">
      <td class="left">${r.city}</td>
      <td><input class="v-base" type="number" value="${r.base_ticket}"></td>
      <td><input class="v-growth" type="number" step="0.001" value="${r.growth_rate}"></td>
      ${r.series.map((v, i) => `<td><input class="v-week ${r.manual[i] !== null ? 'is-manual' : ''}" data-week="${i+1}" type="number" value="${fmtNum(v)}"></td>`).join("")}
      <td><button class="btn secondary v-save">保存基准</button> <button class="btn secondary v-clear">清除手动值</button> <button class="btn danger v-delete">删除</button></td>
    </tr>`).join("");
    document.getElementById("vol-table").innerHTML = `<table><thead>${head}</thead><tbody>${body}</tbody></table>`;

    document.querySelectorAll(".v-save").forEach(btn => btn.addEventListener("click", async (e) => {
      const tr = e.target.closest("tr");
      await put(`/api/volume/weekly/${tr.dataset.dest}`, {
        base_ticket: parseFloat(tr.querySelector(".v-base").value),
        growth_rate: parseFloat(tr.querySelector(".v-growth").value),
      });
      toast("基准值已保存"); await reload(); renderWeekly(); drawChart();
    }));
    document.querySelectorAll(".v-week").forEach(inp => inp.addEventListener("change", async (e) => {
      const tr = e.target.closest("tr");
      await put(`/api/volume/manual/${tr.dataset.dest}/${inp.dataset.week}`, { ticket: parseFloat(inp.value) });
      toast("已设为手动实际值"); await reload(); renderWeekly(); drawChart();
    }));
    document.querySelectorAll(".v-clear").forEach(btn => btn.addEventListener("click", async (e) => {
      const tr = e.target.closest("tr");
      for (let w = 1; w <= 12; w++) await put(`/api/volume/manual/${tr.dataset.dest}/${w}`, { ticket: null });
      toast("已清除手动值，恢复预测"); await reload(); renderWeekly(); drawChart();
    }));
    document.querySelectorAll(".v-delete").forEach(btn => btn.addEventListener("click", async (e) => {
      const tr = e.target.closest("tr");
      const city = tr.querySelector("td.left").textContent.trim();
      if (!confirm(`确认删除 ${city}？该地址的货量和里程也会同步删除。`)) return;
      await del(`/api/destinations/${tr.dataset.dest}`);
      toast("目的地已删除"); await reload(); render();
    }));
  }

  function renderMonthly() {
    document.getElementById("vol-table-title").textContent = "月度明细（只读，= 对应4周周度数据之和：M1=W1-W4，M2=W5-W8，M3=W9-W12）";
    const rows = full.monthly.rows;
    const monthHeaders = rows[0] ? rows[0].series.map((_, i) => `<th>M${i+1}</th>`).join("") : "";
    const head = `<tr><th class="left">目的地</th>${monthHeaders}</tr>`;
    const body = rows.map(r => `<tr><td class="left">${r.city}</td>${r.series.map(v => `<td>${fmtNum(v)}</td>`).join("")}</tr>`).join("");
    document.getElementById("vol-table").innerHTML = `<table><thead>${head}</thead><tbody>${body}</tbody></table>`;
  }

  function drawChart() {
    const period = periodSel.value;
    const rows = seriesFor(period);
    if (!rows.length) return;
    const destId = parseInt(destSel.value) || rows[0].dest_id;
    const row = rows.find(r => r.dest_id === destId) || rows[0];
    document.getElementById("vol-chart-title").textContent = `${row.city} — ${period === 'weekly' ? '周' : '月'}度趋势`;
    destroyChart("vol");
    const ctx = document.getElementById("chart-vol");
    charts.vol = new Chart(ctx, {
      type: "line",
      data: { labels: row.series.map((_, i) => (period==='weekly'?'W':'M')+(i+1)),
        datasets: [{ label: "票数", data: row.series, borderColor: "#1F4E78", backgroundColor: "rgba(31,78,120,.15)", fill: true, tension: .25 }] },
      options: { plugins: { legend: { display: false } } }
    });
  }

  function render() {
    const currentDest = destSel.value;
    destSel.innerHTML = full.weekly.rows.map(r => `<option value="${r.dest_id}">${r.city}</option>`).join("");
    if (currentDest && [...destSel.options].some(o => o.value === currentDest)) destSel.value = currentDest;
    if (periodSel.value === "weekly") renderWeekly(); else renderMonthly();
    drawChart();
  }

  periodSel.addEventListener("change", render);
  destSel.addEventListener("change", drawChart);
  document.getElementById("vol-add-dest").addEventListener("click", async () => {
    const city = prompt("请输入新增目的地城市名称：");
    if (!city) return;
    const county = prompt("请输入County（可留空）：") || "";
    await post("/api/destinations", { city, county, miles: 100, base_ticket: 100, growth_rate: 0.01 });
    toast("目的地已新增，可继续填写货量与里程");
    await reload(); render();
  });
  await reload();
  render();
};

// ================================================================
// 4. Cost parameters
// ================================================================
RENDERERS.costparams = async function () {
  const root = document.getElementById("page-costparams");
  const params = await get("/api/params");
  const pmap = {}; params.forEach(p => pmap[p.key] = p);

  root.innerHTML = `<h1 class="page-title">成本参数设置</h1><p class="page-sub">车辆容量 · 支线单价 · 干线三场景单价 · 综合评分权重（价格/里程/发车路线）</p>
    <div class="grid2">
      <div class="panel"><h2>基础参数</h2><div id="basic-params"></div></div>
      <div class="panel"><h2>综合得分权重（价格·里程·发车路线，建议合计=100%）</h2><div id="weight-params"></div></div>
    </div>
    <button class="btn" id="save-params">保存全部参数</button>`;

  const basicKeys = [
    ["capacity", "车辆容量(票/车，53尺挂车)"],
    ["spoke_rate", "支线单价($/mile)"],
    ["scenario_low", "干线场景1-低价($/mile)"],
    ["scenario_mid", "干线场景2-中价($/mile，默认)"],
    ["scenario_high", "干线场景3-高价($/mile)"],
    ["max_trips_per_week", "每条线路每周最多班次（超出自动拆线）"],
    ["weeks_per_month", "仓租/人工 月↔周换算周数"],
  ];
  const weightKeys = [
    ["weight_price", "价格权重（总成本，中价场景）"],
    ["weight_mileage", "里程权重（平均支线里程）"],
    ["weight_route", "发车路线权重（全网行驶总里程，越少越优）"],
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
  root.innerHTML = `<h1 class="page-title">Hub排名对比</h1><p class="page-sub">评估标准：价格(总成本) · 里程(平均支线里程) · 发车路线(全网行驶总里程) · 三种干线场景敏感性分析</p>
    <div class="toolbar">
      <label>时间维度：</label>
      <select id="rk-period"><option value="monthly" selected>月</option><option value="weekly">周</option></select>
      <label>期数：</label><input type="number" id="rk-idx" value="1" min="1" style="width:70px;">
      <label>价格场景：</label>
      <select id="rk-scenario"><option value="mid" selected>中价 $3.5/mile</option><option value="low">低价 $2.5/mile</option><option value="high">高价 $4.0/mile</option></select>
      <label>排序方式：</label>
      <select id="rk-mode"><option value="score" selected>综合评分</option><option value="cost">最低价格</option><option value="mileage">最短平均里程</option><option value="route">最短发车路线</option></select>
      <button class="btn" id="rk-refresh">刷新</button>
    </div>
    <div class="panel"><h2>三场景总成本对比</h2><canvas id="chart-rk" height="80"></canvas></div>
    <div class="panel"><h2>综合排名明细</h2><div id="rk-table"></div></div>
    <div class="panel"><h2 id="rk-conclusion-title">最终建议</h2><div id="rk-conclusion"></div></div>`;

  async function load() {
    const period = document.getElementById("rk-period").value;
    const idx = document.getElementById("rk-idx").value || 1;
    const scenario = document.getElementById("rk-scenario").value;
    const mode = document.getElementById("rk-mode").value;
    const scenarioLabel = {low: "低价$2.5", mid: "中价$3.5", high: "高价$4.0"}[scenario];
    const modeLabel = {score: "综合评分", cost: "最低价格", mileage: "最短平均里程", route: "最短发车路线"}[mode];
    const rk = await get(`/api/ranking?period=${period}&idx=${idx}&scenario=${scenario}&mode=${mode}`);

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

    const head = `<tr><th class="left">Hub</th><th>价格：总成本-低</th><th>价格：总成本-中</th><th>价格：总成本-高</th>
      <th>单票成本(中，参考)</th><th>里程：平均支线里程</th><th>发车路线：全网行驶总里程</th><th>需要线路数(参考)</th><th>综合得分</th><th>综合排名</th></tr>`;
    const minMiles = Math.min(...rk.map(x => x.total_miles_driven));
    const rows = rk.map(r => `<tr>
      <td class="left"><b>${r.city}</b></td>
      <td>${fmtCur(r.total_cost.low)}</td><td>${fmtCur(r.total_cost.mid)}</td><td>${fmtCur(r.total_cost.high)}</td>
      <td>$${r.per_ticket_cost.mid.toFixed(2)}</td><td>${fmtNum(r.avg_mileage,1)} mi</td>
      <td>${r.total_miles_driven > minMiles ? `<span class="badge warn">${fmtNum(r.total_miles_driven)} mi</span>` : `<span class="badge ok">${fmtNum(r.total_miles_driven)} mi</span>`}</td>
      <td>${r.total_lines} 条</td>
      <td>${r.score.toFixed(3)}</td><td><b>${r.rank}</b></td>
    </tr>`).join("");
    document.getElementById("rk-table").innerHTML = `<table><thead>${head}</thead><tbody>${rows}</tbody></table>`;

    const top = rk[0];
    const reason = mode === "score"
      ? `综合得分最高（${top.score.toFixed(3)}）`
      : mode === "cost"
        ? `${scenarioLabel}场景下总成本最低（${fmtCur(top.total_cost[scenario])}）`
        : mode === "mileage"
          ? `平均支线里程最短（${fmtNum(top.avg_mileage,1)} mi）`
          : `全网发车路线行驶总里程最短（${fmtNum(top.total_miles_driven)} mi）`;
    document.getElementById("rk-conclusion").innerHTML =
      `<p><b>${top.city}</b> 当前排序方式为 <b>${modeLabel}</b>，${reason}，建议作为当前筛选条件下的首选Hub。价格场景：${scenarioLabel}；请结合实际里程、货量和合同报价复核。</p>`;
  }
  document.getElementById("rk-refresh").addEventListener("click", load);
  ["rk-period", "rk-scenario", "rk-mode"].forEach(id => document.getElementById(id).addEventListener("change", load));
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

    const head = `<tr><th class="left">目的地</th><th>里程(mi)</th><th>预测票数</th><th>所需车次</th><th>建议线路数</th><th>线路成本($)</th></tr>`;
    const rows = freq.rows.map(r => {
      const miles = mmap[r.dest_id] || 0;
      const cost = miles * spokeRateParam * r.freq;
      return { city: r.city, miles, ticket: r.ticket, freq: r.freq, lines: r.lines, cost };
    });
    lastRows = rows;
    const bodyHtml = rows.map(r => `<tr>
      <td class="left">${r.city}</td><td>${fmtNum(r.miles,1)}</td><td>${fmtNum(r.ticket)}</td><td>${r.freq}</td>
      <td>${r.lines > 1 ? `<span class="badge warn">自动拆为${r.lines}条</span>` : '<span class="badge ok">1条</span>'}</td>
      <td>${fmtCur(r.cost)}</td></tr>`).join("");
    const totalCost = rows.reduce((s, r) => s + r.cost, 0);
    const lhRow = `<tr><td class="left"><b>Hub进货干线</b></td><td>-</td><td>${fmtNum(freq.total_ticket)}</td><td>${freq.linehaul_freq}</td>
      <td>${freq.linehaul_lines > 1 ? `<span class="badge warn">自动拆为${freq.linehaul_lines}条</span>` : '<span class="badge ok">1条</span>'}</td><td>-</td></tr>`;
    document.getElementById("rt-table").innerHTML = `<table><thead>${head}</thead><tbody>${bodyHtml}${lhRow}
      <tr><td class="left"><b>支线合计</b></td><td></td><td></td><td></td><td></td><td><b>${fmtCur(totalCost)}</b></td></tr>
      </tbody></table>`;
  }

  document.getElementById("rt-refresh").addEventListener("click", load);
  document.getElementById("rt-hub").addEventListener("change", load);
  document.getElementById("rt-period").addEventListener("change", load);
  document.getElementById("rt-export").addEventListener("click", () => {
    let csv = "目的地,里程(mi),预测票数,所需车次,建议线路数,线路成本($)\n";
    lastRows.forEach(r => { csv += `${r.city},${r.miles},${r.ticket.toFixed(1)},${r.freq},${r.lines},${r.cost.toFixed(2)}\n`; });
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
// 7. Route heat map + routing optimizer
// ================================================================
RENDERERS.map = async function () {
  const root = document.getElementById("page-map");
  root.innerHTML = `<h1 class="page-title">路线热力图</h1><p class="page-sub">可自选出发点和途径点，自动生成节省价格/路程的支线运输方案，并评估货量、车次和线路数</p>
    <div class="toolbar">
      <label>候选Hub：</label><select id="map-hub"></select>
      <label>时间维度：</label><select id="map-period"><option value="weekly">周</option><option value="monthly" selected>月</option></select>
      <label>期数：</label><input type="number" id="map-idx" value="1" min="1" style="width:70px;">
      <label>地图点击：</label>
      <select id="map-click-mode"><option value="origin">设置出发点</option><option value="waypoint">添加途径点</option></select>
      <label><input type="checkbox" id="map-show-spoke" checked> 显示派送线</label>
      <label><input type="checkbox" id="map-show-linehaul" checked> 显示干线/途径线</label>
      <label><input type="checkbox" id="map-show-zcta" checked> ZIP块区</label>
      <button class="btn secondary" id="map-load-zcta">加载当前视野ZIP</button>
      <button class="btn" id="map-refresh">生成方案</button>
      <button class="btn secondary" id="map-clear-points">清空自选点</button>
    </div>
    <div class="toolbar map-addressbar">
      <label>出发点地址：</label><input type="text" id="map-origin-address" placeholder="例如：8300 NW 33rd St, Doral, FL" class="map-address-input">
      <button class="btn" id="map-set-origin-address">设置出发点</button>
      <label>途径点地址：</label><input type="text" id="map-waypoint-address" placeholder="例如：Orlando, FL" class="map-address-input">
      <button class="btn secondary" id="map-add-waypoint-address">添加途径点</button>
    </div>
    <div class="map-layout">
      <div id="network-map"></div>
      <div class="map-side">
        <h2>路线方案</h2>
        <div id="map-stats"><p class="muted">加载中...</p></div>
        <div class="map-legend">
          <span><i class="legend-dot" style="background:#1F4E78"></i>出发点/Hub</span>
          <span><i class="legend-dot" style="background:#7E57C2"></i>途径点</span>
          <span><i class="legend-dot" style="background:#FF8F00"></i>派送线</span>
          <span><i class="legend-dot" style="background:#1565C0"></i>干线/途径线</span>
          <span><i class="legend-dot" style="background:#C00000"></i>货量热力</span>
          <span><i class="legend-dot" style="background:#23A6D5"></i>ZIP/ZCTA服务区</span>
        </div>
        <h3>自选出发点/途径点</h3>
        <p class="muted">可输入美国地址设置节点，也可选择点击模式后直接点地图或ZIP块区。彩色ZIP块区按最近出发点/途径点划分服务范围。</p>
        <div id="custom-origin-box"><p class="muted">出发点：当前候选Hub</p></div>
        <div id="waypoint-box"><p class="muted">途径点：暂无</p></div>
      </div>
    </div>
    <div class="panel"><h2>派送方案明细</h2><div id="route-plan-table"><p class="muted">生成中...</p></div></div>`;

  if (typeof L === "undefined") {
    document.getElementById("network-map").innerHTML = `<div style="padding:24px;color:#C00000;">地图组件 Leaflet 未加载。请确认浏览器可访问 CDN，或后续改为本地离线地图包。</div>`;
    return;
  }

  const [hubs, dests, mileage, linehaul, params] = await Promise.all([
    get("/api/hubs"), get("/api/destinations"), get("/api/mileage"), get("/api/linehaul"), get("/api/params"),
  ]);
  const pmap = {}; params.forEach(p => pmap[p.key] = p.value);
  const spokeRate = pmap.spoke_rate || 3.5;
  const maxTrips = pmap.max_trips_per_week || 7;
  const roadFactor = 1.22; // straight-line to road-mile approximation for custom map points

  const hubSel = document.getElementById("map-hub");
  hubSel.innerHTML = hubs.map(h => `<option value="${h.id}">${h.city}</option>`).join("");
  let customOrigin = null;
  let waypoints = [];
  let map = null;
  let layers = [];
  let zctaLayer = null;
  let zctaPoints = [];
  let zctaStatus = "尚未加载ZIP块区";
  const zctaService = "/api/zcta";
  const zoneColors = ["#23A6D5", "#8B5CF6", "#22C55E", "#F59E0B", "#EF4444", "#14B8A6", "#3B82F6", "#EC4899"];

  function latlng(o) {
    const lat = Number(o.lat), lng = Number(o.lng);
    return Number.isFinite(lat) && Number.isFinite(lng) ? [lat, lng] : null;
  }
  function haversineMiles(a, b) {
    const R = 3958.8;
    const toRad = d => d * Math.PI / 180;
    const lat1 = toRad(Number(a.lat)), lat2 = toRad(Number(b.lat));
    const dLat = lat2 - lat1, dLng = toRad(Number(b.lng) - Number(a.lng));
    const x = Math.sin(dLat/2)**2 + Math.cos(lat1)*Math.cos(lat2)*Math.sin(dLng/2)**2;
    return 2 * R * Math.asin(Math.sqrt(x)) * roadFactor;
  }
  function clearLayers() { layers.forEach(layer => layer.remove()); layers = []; }
  function add(layer) { layer.addTo(map); layers.push(layer); return layer; }
  function htmlEscape(s) {
    return String(s ?? "").replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[ch]));
  }
  function nearestZctaPoint(latlng) {
    if (!zctaPoints.length) return null;
    const clicked = { lat: latlng.lat, lng: latlng.lng };
    let best = null, bestDist = Infinity;
    zctaPoints.forEach(z => {
      const d = haversineMiles(clicked, z);
      if (d < bestDist) { best = z; bestDist = d; }
    });
    return best && bestDist <= 80 ? best : null;
  }

  function applySelectedPoint(point, labelPrefix = "地图点") {
    const mode = document.getElementById("map-click-mode").value;
    if (mode === "origin") {
      customOrigin = { city: point.city || (labelPrefix === "ZIP" ? `ZIP ${point.zip}` : "自选出发点"), lat: point.lat, lng: point.lng, zip: point.zip || "", address: point.address || "" };
      toast(`已设置出发点：${customOrigin.city}`);
    } else {
      const wp = { key: "wp" + Date.now(), city: point.city || (labelPrefix === "ZIP" ? `ZIP ${point.zip}` : "途径点" + (waypoints.length + 1)), lat: point.lat, lng: point.lng, zip: point.zip || "", address: point.address || "", type: "waypoint" };
      waypoints.push(wp);
      toast(`已添加途径点：${wp.city}`);
    }
    renderPointBoxes();
    renderMap();
  }

  async function geocodeAddress(inputId, mode) {
    const input = document.getElementById(inputId);
    const query = input.value.trim();
    if (!query) return toast("请输入地址");
    try {
      const data = await get(`/api/geocode?q=${encodeURIComponent(query)}`);
      const point = {
        city: data.address || query,
        address: query,
        lat: Number(data.lat),
        lng: Number(data.lng),
      };
      if (!Number.isFinite(point.lat) || !Number.isFinite(point.lng)) throw new Error("地址缺少经纬度");
      const clickMode = document.getElementById("map-click-mode");
      const oldMode = clickMode.value;
      clickMode.value = mode;
      applySelectedPoint(point, "地址");
      clickMode.value = oldMode;
      if (map) map.setView([point.lat, point.lng], 9);
    } catch (e) {
      toast("地址解析失败：" + e.message);
    }
  }
  function linesNeeded(freq) { return Math.ceil((freq || 0) / maxTrips); }

  function orderWaypoints(origin, points) {
    const remaining = [...points];
    const ordered = [];
    let cur = origin;
    while (remaining.length) {
      let bestIdx = 0, bestDist = Infinity;
      remaining.forEach((p, i) => {
        const d = haversineMiles(cur, p);
        if (d < bestDist) { bestDist = d; bestIdx = i; }
      });
      const next = remaining.splice(bestIdx, 1)[0];
      ordered.push(next);
      cur = next;
    }
    return ordered;
  }

  function buildPlan(origin, freqNow, selectedHub, useCustom) {
    const destById = {}; dests.forEach(d => { destById[d.id] = d; });
    const mileageByDest = {};
    mileage.filter(m => m.hub_id === selectedHub.id).forEach(m => { mileageByDest[m.dest_id] = m.miles; });
    const destRows = freqNow.rows.map(r => ({ ...r, ...(destById[r.dest_id] || {}) })).filter(r => latlng(r));
    const orderedWps = orderWaypoints(origin, waypoints);
    const stops = [{ key: "origin", name: origin.city, lat: origin.lat, lng: origin.lng, type: "origin" }, ...orderedWps.map(wp => ({ ...wp, name: wp.city }))];

    const directMiles = destRows.reduce((sum, r) => {
      const dist = (!useCustom && mileageByDest[r.dest_id]) ? mileageByDest[r.dest_id] : haversineMiles(origin, r);
      return sum + dist * r.freq;
    }, 0);

    const groups = stops.map(s => ({ ...s, rows: [], tickets: 0, trucks: 0, localMiles: 0 }));
    destRows.forEach(r => {
      let best = groups[0], bestDist = Infinity;
      groups.forEach(g => {
        const d = haversineMiles(g, r);
        if (d < bestDist) { bestDist = d; best = g; }
      });
      const costDist = (best.key === "origin" && !useCustom && mileageByDest[r.dest_id]) ? mileageByDest[r.dest_id] : bestDist;
      best.rows.push({ ...r, dist: costDist });
      best.tickets += r.ticket;
      best.trucks += r.freq;
      best.localMiles += costDist * r.freq;
    });

    let transferMiles = 0;
    let transferTruckMiles = 0;
    const trunkSegments = [];
    let current = origin;
    orderedWps.forEach((wp, idx) => {
      const remainingTrucks = groups.slice(idx + 1).reduce((s, g) => s + g.trucks, 0);
      const d = haversineMiles(current, wp);
      transferMiles += d;
      transferTruckMiles += d * Math.max(1, remainingTrucks);
      trunkSegments.push({ from: current.city, to: wp.city, miles: d, trucks: remainingTrucks, cost: d * Math.max(1, remainingTrucks) * spokeRate });
      current = wp;
    });

    const localMiles = groups.reduce((s, g) => s + g.localMiles, 0);
    const planMiles = localMiles + transferTruckMiles;
    const directCost = directMiles * spokeRate;
    const planCost = planMiles * spokeRate;
    return { destRows, orderedWps, groups, trunkSegments, directMiles, planMiles, directCost, planCost, transferMiles, localMiles };
  }

  function currentZoneNodes(origin) {
    return [{ key: "origin", name: origin.city, lat: origin.lat, lng: origin.lng }, ...waypoints.map((wp, i) => ({ ...wp, key: "wp" + i, name: wp.city }))].filter(latlng);
  }

  function zctaCenter(feature) {
    const p = feature.properties || {};
    const lat = parseFloat(p.INTPTLAT), lng = parseFloat(p.INTPTLON);
    return Number.isFinite(lat) && Number.isFinite(lng) ? { lat, lng } : null;
  }

  function zoneIndexForPoint(point, origin) {
    const nodes = currentZoneNodes(origin);
    let bestIdx = 0, bestDist = Infinity;
    nodes.forEach((node, idx) => {
      const d = haversineMiles(point, node);
      if (d < bestDist) { bestDist = d; bestIdx = idx; }
    });
    return bestIdx;
  }

  function zctaStyle(feature, origin) {
    const center = zctaCenter(feature);
    const idx = center ? zoneIndexForPoint(center, origin) : 0;
    const color = zoneColors[idx % zoneColors.length];
    return { color, weight: 1.6, opacity: 0.9, fillColor: color, fillOpacity: 0.28 };
  }

  function restyleZctaLayer(origin) {
    if (zctaLayer && origin) zctaLayer.setStyle(f => zctaStyle(f, origin));
  }

  function numberedIcon(number, color) {
    return L.divIcon({
      className: "zone-marker-wrap",
      html: `<div class="zone-marker" style="border-color:${color};color:${color};">${number}</div>`,
      iconSize: [30, 30],
      iconAnchor: [15, 15],
    });
  }

  async function loadZctaLayer() {
    if (!map) return;
    let b = map.getBounds();
    let west = b.getWest(), south = b.getSouth(), east = b.getEast(), north = b.getNorth();
    let scopeNote = "当前视野";
    if ((east - west) > 10 || (north - south) > 8) {
      const selectedHub = hubs.find(h => h.id === parseInt(hubSel.value)) || hubs[0];
      const center = customOrigin || selectedHub;
      west = Number(center.lng) - 1.5; east = Number(center.lng) + 1.5;
      south = Number(center.lat) - 1.1; north = Number(center.lat) + 1.1;
      scopeNote = `${center.city}周边`;
    }
    const params = new URLSearchParams({
      bbox: `${west},${south},${east},${north}`,
      limit: "300",
    });
    zctaStatus = `正在加载${scopeNote}ZIP块区...`;
    renderPointBoxes();
    try {
      const res = await fetch(`${zctaService}?${params.toString()}`);
      if (!res.ok) throw new Error("HTTP " + res.status);
      const geo = await res.json();
      if (zctaLayer) zctaLayer.remove();
      zctaPoints = (geo.features || []).map(f => {
        const p = f.properties || {};
        const lat = parseFloat(p.INTPTLAT), lng = parseFloat(p.INTPTLON);
        if (!Number.isFinite(lat) || !Number.isFinite(lng)) return null;
        return { lat, lng, zip: p.ZCTA5 || p.GEOID || "ZIP" };
      }).filter(Boolean);
      const selectedHub = hubs.find(h => h.id === parseInt(hubSel.value)) || hubs[0];
      const origin = customOrigin || selectedHub;
      zctaLayer = L.geoJSON(geo, {
        style: f => zctaStyle(f, origin),
        onEachFeature: (feature, layer) => {
          const p = feature.properties || {};
          const zip = p.ZCTA5 || p.GEOID || "ZIP";
          const lat = parseFloat(p.INTPTLAT), lng = parseFloat(p.INTPTLON);
          layer.bindPopup(`<b>ZIP/ZCTA ${zip}</b><br>人口: ${fmtNum(p.POP100 || 0)}<br>点击该块区可作为出发点/途径点`);
          if ((geo.features || []).length <= 350) {
            layer.bindTooltip(zip, { permanent: true, direction: "center", className: "zip-label" });
          }
          layer.on("click", (e) => {
            L.DomEvent.stopPropagation(e);
            const center = Number.isFinite(lat) && Number.isFinite(lng) ? { lat, lng } : { lat: e.latlng.lat, lng: e.latlng.lng };
            applySelectedPoint({ ...center, zip }, "ZIP");
          });
        }
      }).addTo(map);
      zctaStatus = `已加载 ${geo.features?.length || 0} 个ZIP/ZCTA块区（${scopeNote}，如需更多请移动/放大后重载）`;
      try { if (zctaLayer && zctaLayer.getBounds().isValid()) map.fitBounds(zctaLayer.getBounds().pad(0.08)); } catch (_) {}
      renderPointBoxes();
    } catch (e) {
      zctaStatus = "ZIP块区加载失败：" + e.message;
      toast(zctaStatus);
      renderPointBoxes();
    }
  }

  function renderPointBoxes() {
    document.getElementById("custom-origin-box").innerHTML = customOrigin
      ? `<div class="map-stat"><span>出发点</span><b>${htmlEscape(customOrigin.city)}</b></div><div class="map-stat"><span>经纬度</span><b>${customOrigin.lat.toFixed(4)}, ${customOrigin.lng.toFixed(4)}</b></div>${customOrigin.address ? `<p class="muted">输入地址：${htmlEscape(customOrigin.address)}</p>` : ""}<p class="muted">已启用自选出发点；点击"清空自选点"可恢复候选Hub。</p>`
      : `<p class="muted">出发点：当前候选Hub。切换为"设置出发点"后点击地图即可替换。</p>`;
    document.getElementById("waypoint-box").innerHTML = (waypoints.length
      ? waypoints.map((p, i) => `<div class="map-stat"><span>途径点 ${i+1}</span><b>${htmlEscape(p.city)}<br>${p.lat.toFixed(4)}, ${p.lng.toFixed(4)}</b></div>${p.address ? `<p class="muted">输入地址：${htmlEscape(p.address)}</p>` : ""}`).join("")
      : `<p class="muted">途径点：暂无</p>`) + `<div class="map-stat"><span>ZIP块区</span><b>${zctaStatus}</b></div>`;
  }

  async function renderMap() {
    const period = document.getElementById("map-period").value;
    const idx = document.getElementById("map-idx").value || 1;
    const [freqNow, rankNow] = await Promise.all([
      get(`/api/frequency?period=${period}&idx=${idx}`), get(`/api/ranking?period=${period}&idx=${idx}`),
    ]);
    const selectedHub = hubs.find(h => h.id === parseInt(hubSel.value)) || hubs[0];
    const useCustom = !!customOrigin;
    const origin = useCustom ? customOrigin : selectedHub;
    const originLL = latlng(origin);
    if (!originLL) {
      document.getElementById("map-stats").innerHTML = `<p class="note">当前出发点缺少经纬度，请在数据管理中补充 Lat/Lng，或在地图上设置出发点。</p>`;
      return;
    }

    if (!map) {
      map = L.map("network-map", { preferCanvas: true }).setView([28.2, -82.0], 6);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 12, attribution: "&copy; OpenStreetMap contributors" }).addTo(map);
      map.on("click", (e) => {
        const snapped = document.getElementById("map-show-zcta")?.checked ? nearestZctaPoint(e.latlng) : null;
        if (snapped) applySelectedPoint(snapped, "ZIP");
        else applySelectedPoint({ lat: e.latlng.lat, lng: e.latlng.lng }, "地图点");
      });
    }
    setTimeout(() => map.invalidateSize(), 50);
    clearLayers();
    if (zctaLayer && !document.getElementById("map-show-zcta").checked) zctaLayer.remove();
    if (zctaLayer && document.getElementById("map-show-zcta").checked) zctaLayer.addTo(map);
    restyleZctaLayer(origin);

    const plan = buildPlan(origin, freqNow, selectedHub, useCustom);
    const maxTicket = Math.max(1, ...freqNow.rows.map(r => r.ticket));

    add(L.marker(originLL, { icon: numberedIcon(1, zoneColors[0]) }).bindPopup(`<b>${htmlEscape(origin.city)}</b><br>出发点`));
    hubs.forEach((h, i) => {
      const ll = latlng(h); if (!ll || (h.id === selectedHub.id && !useCustom)) return;
      add(L.circleMarker(ll, { radius: 6, color: "#5B8DEF", fillColor: hubColor(h.city, i), fillOpacity: .65, weight: 1 }).bindPopup(`<b>${h.city}</b><br>候选Hub`));
    });
    plan.orderedWps.forEach((wp, i) => {
      add(L.marker(latlng(wp), { icon: numberedIcon(i + 2, zoneColors[(i + 1) % zoneColors.length]) }).bindPopup(`<b>途径点 ${i+1}</b><br>${htmlEscape(wp.city)}<br>${wp.lat.toFixed(4)}, ${wp.lng.toFixed(4)}`));
    });

    if (document.getElementById("map-show-linehaul").checked) {
      const atlanta = { city: "Atlanta", lat: 33.7490, lng: -84.3880 };
      add(L.polyline([latlng(atlanta), originLL], { color: "#1565C0", weight: 4, opacity: .55, dashArray: "8 8" }).bindPopup(`<b>干线</b><br>Atlanta → ${origin.city}<br>${freqNow.linehaul_freq}班 / ${freqNow.linehaul_lines}条线`));
      add(L.circleMarker(latlng(atlanta), { radius: 7, color: "#1565C0", fillColor: "#1565C0", fillOpacity: .85 }).bindPopup("<b>Atlanta, GA</b><br>代表跨州转运中心"));
      let cur = origin;
      plan.orderedWps.forEach(wp => {
        add(L.polyline([latlng(cur), latlng(wp)], { color: "#7E57C2", weight: 4, opacity: .75 }).bindPopup(`<b>途径运输</b><br>${cur.city} → ${wp.city}`));
        cur = wp;
      });
    }

    plan.groups.forEach((g, gi) => {
      g.rows.forEach(r => {
        const dLL = latlng(r);
        const radius = Math.max(10000, (5 + 22 * Math.sqrt(r.ticket / maxTicket)) * 1300);
        const hot = r.lines > 1 ? "#C00000" : "#E67E22";
        add(L.circle(dLL, { radius, color: hot, fillColor: hot, fillOpacity: .22, weight: 1 }).bindPopup(`<b>${r.city}</b><br>票数: ${fmtNum(r.ticket)}<br>车次: ${r.freq}<br>归属: ${g.name}`));
        add(L.circleMarker(dLL, { radius: 4, color: "#333", fillColor: "#fff", fillOpacity: 1, weight: 1 }));
        if (document.getElementById("map-show-spoke").checked) {
          add(L.polyline([latlng(g), dLL], { color: gi === 0 ? "#FF8F00" : "#2E7D32", weight: 1.5, opacity: .38 }));
        }
      });
    });

    const selectedRank = rankNow.find(r => r.hub_id === selectedHub.id);
    const savedMiles = plan.directMiles - plan.planMiles;
    const savedCost = plan.directCost - plan.planCost;
    document.getElementById("map-stats").innerHTML = `
      <div class="map-stat"><span>出发点</span><b>${origin.city}</b></div>
      <div class="map-stat"><span>途径点</span><b>${waypoints.length} 个</b></div>
      <div class="map-stat"><span>总票数</span><b>${fmtNum(freqNow.total_ticket)}</b></div>
      <div class="map-stat"><span>干线车次/线路</span><b>${freqNow.linehaul_freq}班 / ${freqNow.linehaul_lines}条</b></div>
      <div class="map-stat"><span>直送支线里程</span><b>${fmtNum(plan.directMiles)} mi</b></div>
      <div class="map-stat"><span>优化方案里程</span><b>${fmtNum(plan.planMiles)} mi</b></div>
      <div class="map-stat"><span>预计节省</span><b>${savedMiles >= 0 ? fmtNum(savedMiles) + " mi / " + fmtCur(savedCost) : "增加 " + fmtNum(Math.abs(savedMiles)) + " mi"}</b></div>
      <div class="map-stat"><span>排名参考</span><b>${selectedRank && !useCustom ? "#" + selectedRank.rank + " · " + selectedRank.score.toFixed(3) : "自选方案"}</b></div>`;

    const rowsHtml = plan.groups.map((g, i) => `<tr>
      <td class="left">${i === 0 ? "出发点直配" : "途径点 " + i}</td><td class="left">${g.name}</td>
      <td>${g.rows.length}</td><td>${fmtNum(g.tickets)}</td><td>${g.trucks}</td><td>${linesNeeded(g.trucks)}</td>
      <td>${fmtNum(g.localMiles)} mi</td><td>${fmtCur(g.localMiles * spokeRate)}</td>
      <td class="left">${g.rows.slice(0, 8).map(r => r.city).join(", ")}${g.rows.length > 8 ? "..." : ""}</td>
    </tr>`).join("");
    const trunkHtml = plan.trunkSegments.length ? plan.trunkSegments.map(s => `<tr><td class="left">途径运输</td><td class="left">${s.from} → ${s.to}</td><td>-</td><td>-</td><td>${s.trucks}</td><td>${linesNeeded(s.trucks)}</td><td>${fmtNum(s.miles * Math.max(1, s.trucks))} mi</td><td>${fmtCur(s.cost)}</td><td class="left">先把后续目的地货量送到途径点，再做局部派送</td></tr>`).join("") : "";
    document.getElementById("route-plan-table").innerHTML = `<table><thead><tr><th class="left">类型</th><th class="left">节点/线路</th><th>目的地数</th><th>票数</th><th>车次</th><th>线路数</th><th>估算里程</th><th>估算成本</th><th class="left">覆盖城市</th></tr></thead><tbody>${trunkHtml}${rowsHtml}<tr><td class="left"><b>合计</b></td><td></td><td>${plan.destRows.length}</td><td>${fmtNum(freqNow.total_ticket)}</td><td></td><td></td><td><b>${fmtNum(plan.planMiles)} mi</b></td><td><b>${fmtCur(plan.planCost)}</b></td><td class="left">对比直送：${savedMiles >= 0 ? "节省" : "增加"} ${fmtNum(Math.abs(savedMiles))} mi / ${fmtCur(Math.abs(savedCost))}</td></tr></tbody></table>`;

    try { map.fitBounds(L.featureGroup(layers).getBounds().pad(0.12)); } catch (_) {}
  }

  renderPointBoxes();
  document.getElementById("map-refresh").addEventListener("click", renderMap);
  document.getElementById("map-load-zcta").addEventListener("click", loadZctaLayer);
  document.getElementById("map-set-origin-address").addEventListener("click", () => geocodeAddress("map-origin-address", "origin"));
  document.getElementById("map-add-waypoint-address").addEventListener("click", () => geocodeAddress("map-waypoint-address", "waypoint"));
  document.getElementById("map-origin-address").addEventListener("keydown", e => { if (e.key === "Enter") geocodeAddress("map-origin-address", "origin"); });
  document.getElementById("map-waypoint-address").addEventListener("keydown", e => { if (e.key === "Enter") geocodeAddress("map-waypoint-address", "waypoint"); });
  document.getElementById("map-clear-points").addEventListener("click", () => { customOrigin = null; waypoints = []; renderPointBoxes(); renderMap(); });
  ["map-hub", "map-period", "map-show-spoke", "map-show-linehaul", "map-show-zcta"].forEach(id => document.getElementById(id).addEventListener("change", renderMap));
  await renderMap();
};

// ================================================================
// 8. Reports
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
      <tr><td class="left">黄色底色输入框（货量页）</td><td class="left">手动实际票数，覆盖预测值；留空则自动按基准值×(1+增长率)预测</td></tr>
      <tr><td class="left">表格中的可编辑输入框</td><td class="left">修改后自动保存至数据库，所有下游计算（成本、排名）会自动重新生效</td></tr>
      </tbody></table>
    </div>
    <div class="panel"><h2>数据来源说明</h2>
      <table><thead><tr><th class="left">数据项</th><th class="left">状态</th></tr></thead><tbody>
      <tr><td class="left">仓租($/sqft/月)、人工时薪($/hr)</td><td class="left">已替换为2025-2026市场调研估算值（Miami/Orlando/Tampa行业报告 + Indeed地区薪资均值，Jacksonville时薪缺少城市级样本，按周边及全州水平推算），非合同报价，仍建议用实际报价核实</td></tr>
      <tr><td class="left">员工人数、仓库面积</td><td class="left">运营假设占位值，需业务方按实际编制确定</td></tr>
      <tr><td class="left">支线/干线里程</td><td class="left">占位估算值，等待实测公路里程替换</td></tr>
      <tr><td class="left">货量</td><td class="left">可在"货量预测"页逐周填入手动实际值；未填的周次继续用基准值+增长率预测</td></tr>
      </tbody></table>
    </div>
    <div class="panel"><h2>关于</h2>
      <p class="muted">Florida Hub Network Planning System v1.1<br>
      对应设计文档：FL_Hub_Network_Planning_Model_设计蓝图_v1.docx<br>
      后端：Python标准库(http.server + sqlite3)，前端：原生JS + Chart.js，无需安装第三方依赖。<br>
      v1.1更新：仓租/人工替换为市场调研值；周/月货量口径统一（月=4周之和，不再独立预测）；货量支持逐周手动填写；超7班/周自动拆分为多条线路；Hub评分改为价格/里程/发车路线三维度。</p>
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
