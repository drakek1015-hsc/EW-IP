const CUTOFF_DATE = "2026-01-01";

const CATEGORY_META = [
  { key: "지상신호수집", platform: "지상", img: "assets/EW-IP-GROUND-ELINT, COMMINT, SIGINT.webp" },
  { key: "지상전자공격", platform: "지상", img: "assets/EW-IP-GROUND-HPM.webp" },
  { key: "함정전자전", platform: "함정", img: "assets/EW-IP-NAVAL.webp" },
  { key: "유인기", platform: "유인기", img: "assets/EW-IP-AIR.webp" },
  { key: "무인기", platform: "무인기", img: "assets/EW-IP-UAV.webp" },
  { key: "드론", platform: "드론", img: "assets/EW-IP-DRONE.webp" },
  { key: "위성", platform: "위성", img: "assets/EW-IP-SPACE.webp" },
];

const CAT_IMG_MAP = Object.fromEntries(CATEGORY_META.map((c) => [c.key, c.img]));
const CAT_PLATFORM_MAP = Object.fromEntries(CATEGORY_META.map((c) => [c.key, c.platform]));
const PLATFORMS = ["지상", "함정", "유인기", "무인기", "드론", "위성"];
const REGIONS = ["북미", "남중국해", "중동", "유럽"];
const SOURCE_TYPES = ["매체", "기관", "업체"];

const COUNTRY_COORDS = {
  "대한민국": [35.9, 127.8],
  "미국": [39.8, -98.5],
  "이스라엘": [31.5, 34.8],
  "아랍에미리트": [24.4, 54.4],
  "사우디아라비아": [24.7, 46.7],
  "튀르키예": [39.9, 32.9],
  "싱가포르": [1.35, 103.8],
  "필리핀": [14.6, 121.0],
  "베트남": [21.0, 105.8],
  "말레이시아": [3.1, 101.7],
  "일본": [36.2, 138.2],
  "대만": [23.7, 121.0],
  "중국": [35.8, 104.2],
  "홍콩": [22.3, 114.2],
  "영국": [54.0, -2.0],
  "프랑스": [46.6, 2.2],
  "독일": [51.2, 10.4],
  "이탈리아": [41.9, 12.5],
  "스웨덴": [60.1, 18.6],
  "스페인": [40.4, -3.7],
  "폴란드": [52.0, 19.1],
  "벨기에": [50.8, 4.3],
  "스위스": [46.8, 8.2],
};

let articles = [];
let stats = {};
let sources = [];
let activeCategory = "지상신호수집";

function normalizeRegion(region) {
  if (!region) return "북미";
  if (region.includes("남중국해") || region.includes("아시아")) return "남중국해";
  if (region.includes("중동")) return "중동";
  if (region.includes("유럽")) return "유럽";
  return "북미";
}

function getPlatform(article) {
  return article.platform || CAT_PLATFORM_MAP[article.category] || "지상";
}

window.switchTab = function switchTab(tabId, btn) {
  document.querySelectorAll(".tab").forEach((el) => {
    el.style.display = "none";
  });
  const target = document.getElementById(tabId);
  if (target) target.style.display = "block";
  document.querySelectorAll(".menu button").forEach((b) => b.classList.remove("active"));
  if (btn) btn.classList.add("active");
};

function renderCard(a) {
  const country = a.country || "미상";
  const city = a.city ? `(${a.city})` : "";
  return `
    <article class="card">
      <div class="meta">${a.date} · ${a.category} · ${country}${city} · ${a.source_name}(${a.source_type})</div>
      <div class="row"><strong>누가:</strong> ${a.who || ""}</div>
      <div class="row"><strong>무엇을:</strong> ${a.what || ""}</div>
      <div class="row"><strong>무슨일:</strong> ${a.event_detail || ""}</div>
      <div class="row"><strong>해외수출 시사점:</strong> ${a.export_implication || ""}</div>
      <div class="row"><strong>국내영업 시사점:</strong> ${a.domestic_implication || ""}</div>
      <a class="origin-btn" href="${a.url || "#"}" target="_blank" rel="noopener noreferrer" title="기사 원문 열기">기사원문</a>
    </article>
  `;
}

function renderBriefing() {
  const input = document.getElementById("briefingDate");
  if (!input) return;
  const targetDate = input.value || CUTOFF_DATE;
  const daily = articles.filter((a) => a.date === targetDate);
  const cumulative = stats[targetDate] ?? articles.filter((a) => a.date <= targetDate).length;

  document.getElementById("briefingSummary").textContent =
    `${targetDate} 기준 · 당일 ${daily.length}건 / 누적 ${cumulative}건`;
  document.getElementById("briefingList").innerHTML = daily.length
    ? daily.map(renderCard).join("")
    : `<div class="card">${targetDate} 일자 등록 기사 없음</div>`;
}

function getWeekKey(dateStr) {
  const [y, m, d] = (dateStr || CUTOFF_DATE).split("-").map(Number);
  const dt = new Date(Date.UTC(y || 2026, (m || 1) - 1, d || 1));
  const day = dt.getUTCDay() || 7;
  const monday = new Date(dt);
  monday.setUTCDate(dt.getUTCDate() - day + 1);
  const sunday = new Date(monday);
  sunday.setUTCDate(monday.getUTCDate() + 6);
  const fmt = (x) => x.toISOString().slice(0, 10);
  return { key: fmt(monday), label: `${fmt(monday)} ~ ${fmt(sunday)}` };
}

function renderWeeklyBriefing(weekKey) {
  const weekItems = articles
    .filter((a) => getWeekKey(a.date).key === weekKey)
    .sort((a, b) => (a.date || "").localeCompare(b.date || ""));

  const board = document.getElementById("weeklyComicBoard");
  const summaryEl = document.getElementById("weeklySummary");
  if (!board || !summaryEl) return;

  if (!weekItems.length) {
    summaryEl.textContent = "선택 주차 기사 0건";
    board.innerHTML = `<div class="card">해당 주차 취합 기사 없음</div>`;
    return;
  }

  const label = getWeekKey(weekKey).label;
  summaryEl.textContent = `${label} · 총 ${weekItems.length}컷`;

  const panelsHtml = weekItems.map((a, idx) => {
    const imgSrc = CAT_IMG_MAP[a.category] || "assets/EW-IP.webp";
    return `
      <article class="comic-panel">
        <div class="panel-num">${idx + 1}</div>
        <div class="panel-meta">${a.date} · ${a.category} · ${a.country || "미상"} · ${a.source_name}</div>
        <img class="panel-art" src="${imgSrc}" alt="${a.category}">
        <div class="speech-bubble">${a.who || ""} — ${a.what || ""}</div>
        <div class="panel-detail">${a.event_detail || ""}</div>
        <div class="panel-stamps">
          <div class="stamp"><strong>해외수출</strong>${a.export_implication || ""}</div>
          <div class="stamp"><strong>국내영업</strong>${a.domestic_implication || ""}</div>
        </div>
        <a class="panel-link" href="${a.url || "#"}" target="_blank" rel="noopener noreferrer">원문</a>
      </article>
    `;
  }).join("");

  board.innerHTML = `
    <div class="comic-sheet">
      <div class="comic-header">
        <div class="comic-title">전자전 인텔리전스 주간 카툰 리포트 (${label})</div>
        <span class="comic-badge">주간 ${weekItems.length}건 취합</span>
      </div>
      <div class="comic-grid">${panelsHtml}</div>
    </div>
  `;
}

function initWeeklySelector() {
  const select = document.getElementById("weeklySelect");
  if (!select) return;
  const weeks = new Map();
  for (const a of articles) {
    const info = getWeekKey(a.date);
    if (!weeks.has(info.key)) weeks.set(info.key, info.label);
  }
  const sorted = [...weeks.entries()].sort((a, b) => b[0].localeCompare(a[0]));
  select.innerHTML = sorted.map(([key, label]) => `<option value="${key}">${label}</option>`).join("");
  if (sorted.length) {
    select.value = sorted[0][0];
    renderWeeklyBriefing(sorted[0][0]);
  } else {
    document.getElementById("weeklySummary").textContent = "취합 데이터 없음";
    document.getElementById("weeklyComicBoard").innerHTML = `<div class="card">주간 취합 대상 기사 없음</div>`;
  }
  select.addEventListener("change", () => renderWeeklyBriefing(select.value));
}

function renderCountryMapBars() {
  const box = document.getElementById("mapBox");
  if (!box) return;
  box.querySelectorAll(".bar-pin").forEach((n) => n.remove());

  const grouped = {};
  for (const a of articles) {
    const country = a.country || "미상";
    if (!grouped[country]) {
      const coord = COUNTRY_COORDS[country] || [Number(a.lat) || 0, Number(a.lon) || 0];
      grouped[country] = { country, lat: coord[0], lon: coord[1], items: [] };
    }
    grouped[country].items.push(a);
  }

  Object.values(grouped).forEach((g) => {
    const leftPct = ((g.lon + 180) / 360) * 100;
    const topPct = ((90 - g.lat) / 180) * 100;
    const heightPx = Math.min(44, Math.max(10, 8 + g.items.length * 6));
    const pin = document.createElement("div");
    pin.className = "bar-pin";
    pin.style.left = `${leftPct}%`;
    pin.style.top = `${topPct}%`;
    pin.style.height = `${heightPx}px`;
    pin.innerHTML = `<span class="bar-count">${g.country} ${g.items.length}</span>`;
    pin.addEventListener("click", () => {
      document.getElementById("mapArticles").innerHTML = g.items.map(renderCard).join("");
    });
    box.appendChild(pin);
  });
}

function renderCategories() {
  const grid = document.getElementById("categoryGrid");
  if (!grid) return;
  grid.innerHTML = CATEGORY_META.map((c) => {
    const count = articles.filter((a) => a.category === c.key).length;
    const activeClass = c.key === activeCategory ? "active" : "";
    return `
      <div class="cat-card ${activeClass}" data-cat="${c.key}">
        <img src="${c.img}" alt="${c.key}">
        <div><strong>${c.key}</strong></div>
        <div>${count}건</div>
      </div>
    `;
  }).join("");

  grid.querySelectorAll(".cat-card").forEach((card) => {
    card.addEventListener("click", () => {
      activeCategory = card.dataset.cat;
      renderCategories();
      renderCategoryArticles();
    });
  });
  renderCategoryArticles();
}

function renderCategoryArticles() {
  const list = articles.filter((a) => a.category === activeCategory);
  document.getElementById("categoryArticles").innerHTML =
    list.length ? list.map(renderCard).join("") : `<div class="card">${activeCategory} 등록 기사 없음</div>`;
}

function renderBarCard(title, pairs) {
  const maxVal = Math.max(1, ...pairs.map(([, v]) => v));
  const rows = pairs.map(([label, val]) => {
    const pct = (val / maxVal) * 100;
    return `
      <div class="bar-row">
        <strong>${label}</strong>
        <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
        <span><strong>${val}건</strong></span>
      </div>
    `;
  }).join("");
  return `<div class="stats-card"><h3>${title}</h3>${rows}</div>`;
}

function initStatsSelector() {
  const select = document.getElementById("statsDate");
  if (!select) return;
  const dateSet = new Set([
    ...Object.keys(stats).filter((d) => d >= CUTOFF_DATE),
    ...articles.map((a) => a.date),
  ]);
  const dates = [...dateSet].sort((a, b) => b.localeCompare(a));
  if (!dates.length) dates.push(CUTOFF_DATE);

  select.innerHTML = dates.map((d) => `<option value="${d}">${d}</option>`).join("");
  select.value = dates[0];
  select.addEventListener("change", renderStats);
  renderStats();
}

function renderStats() {
  const select = document.getElementById("statsDate");
  if (!select) return;
  const targetDate = select.value || CUTOFF_DATE;
  const cumulativeItems = articles.filter((a) => a.date <= targetDate);
  const totalCount = stats[targetDate] ?? cumulativeItems.length;

  document.getElementById("statsSummary").textContent = `${targetDate} 누적 ${totalCount}건`;

  const dailyEntries = Object.entries(stats)
    .filter(([d]) => d >= CUTOFF_DATE)
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([d, c]) => [d, Number(c)]);

  const platformPairs = PLATFORMS.map((p) => [
    p,
    cumulativeItems.filter((a) => getPlatform(a) === p).length,
  ]);
  const regionPairs = REGIONS.map((r) => [
    r,
    cumulativeItems.filter((a) => normalizeRegion(a.region) === r).length,
  ]);
  const categoryPairs = CATEGORY_META.map((c) => [
    c.key,
    cumulativeItems.filter((a) => a.category === c.key).length,
  ]);

  document.getElementById("statsBoard").innerHTML = `
    <div class="stats-grid">
      ${renderBarCard("플랫폼별 누적 건수", platformPairs)}
      ${renderBarCard("권역별 누적 건수", regionPairs)}
      ${renderBarCard("구분별 누적 건수", categoryPairs)}
      ${renderBarCard("일일 누적 추이 비교", dailyEntries.length ? dailyEntries : [[targetDate, totalCount]])}
    </div>
  `;
}

function renderSources() {
  const board = document.getElementById("sourcesBoard");
  if (!board) return;
  const countBySource = {};
  for (const a of articles) {
    const key = a.source_name || "미상";
    countBySource[key] = (countBySource[key] || 0) + 1;
  }

  const panels = REGIONS.map((region) => {
    const regionItems = sources.filter((s) => normalizeRegion(s.region) === region);
    const regionArticles = regionItems.reduce((acc, s) => acc + (countBySource[s.name] || 0), 0);

    const typeBlocks = SOURCE_TYPES.map((type) => {
      const list = regionItems.filter((s) => s.type === type);
      const typeArticles = list.reduce((acc, s) => acc + (countBySource[s.name] || 0), 0);
      const lis = list.map((s) => {
        const cnt = countBySource[s.name] || 0;
        return `
          <li>
            <span>[${s.country || "기타"}] ${s.name} <span class="count-pill">${cnt}건</span></span>
            <a class="origin-btn" href="${s.url}" target="_blank" rel="noopener noreferrer">접속</a>
          </li>
        `;
      }).join("");
      return `
        <div class="type-block">
          <div class="type-title">${type} (${list.length}곳 · 기사 ${typeArticles}건)</div>
          <ul>${lis || "<li>등록 없음</li>"}</ul>
        </div>
      `;
    }).join("");

    return `
      <div class="region-panel">
        <h3>${region} (${regionItems.length}곳 · 기사 ${regionArticles}건)</h3>
        ${typeBlocks}
      </div>
    `;
  }).join("");

  board.innerHTML = `<div class="region-grid">${panels}</div>`;
}

async function safeJson(url, fallback) {
  try {
    const res = await fetch(`${url}?v=${Date.now()}`);
    if (!res.ok) return fallback;
    return await res.json();
  } catch {
    return fallback;
  }
}

async function boot() {
  const [rawArticles, rawStats, rawSources] = await Promise.all([
    safeJson("data/articles.json", []),
    safeJson("data/stats.json", {}),
    safeJson("data/sources.json", []),
  ]);

  articles = Array.isArray(rawArticles)
    ? rawArticles.filter((a) => (a.date || "") >= CUTOFF_DATE)
    : [];
  stats = rawStats && typeof rawStats === "object"
    ? Object.fromEntries(Object.entries(rawStats).filter(([d]) => d >= CUTOFF_DATE))
    : {};
  sources = Array.isArray(rawSources) ? rawSources : [];

  const dateInput = document.getElementById("briefingDate");
  const latestDate = articles[0]?.date || CUTOFF_DATE;
  if (dateInput) {
    dateInput.value = latestDate;
    dateInput.addEventListener("change", renderBriefing);
  }

  renderBriefing();
  initWeeklySelector();
  renderCountryMapBars();
  const mapArticles = document.getElementById("mapArticles");
  if (mapArticles) mapArticles.innerHTML = articles.map(renderCard).join("");
  renderCategories();
  initStatsSelector();
  renderSources();
}

window.addEventListener("DOMContentLoaded", boot);
