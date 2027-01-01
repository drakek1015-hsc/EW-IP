const CATEGORY_META = [
  { key: "지상신호수집", img: "assets/EW-IP-GROUND-ELINT, COMMINT, SIGINT.webp" },
  { key: "지상전자공격", img: "assets/EW-IP-GROUND-HPM.webp" },
  { key: "함정전자전", img: "assets/EW-IP-NAVAL.webp" },
  { key: "유인기", img: "assets/EW-IP-AIR.webp" },
  { key: "무인기", img: "assets/EW-IP-UAV.webp" },
  { key: "드론", img: "assets/EW-IP-DRONE.webp" },
  { key: "위성", img: "assets/EW-IP-SPACE.webp" },
];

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

const REGIONS = ["북미", "남중국해", "중동", "유럽"];
const SOURCE_TYPES = ["매체", "기관", "업체"];

let articles = [];
let stats = {};
let sources = [];
let activeCategory = "지상신호수집";

function normalizeRegion(region) {
  if (!region) return "북미";
  if (region.includes("남중국해")) return "남중국해";
  if (region.includes("중동")) return "중동";
  if (region.includes("유럽")) return "유럽";
  return "북미";
}

function switchTab(tabId, btn) {
  document.querySelectorAll(".tab").forEach((el) => (el.style.display = "none"));
  document.getElementById(tabId).style.display = "block";
  document.querySelectorAll(".menu button").forEach((b) => b.classList.remove("active"));
  if (btn) btn.classList.add("active");
}

function renderCard(a) {
  const country = a.country || "미상";
  const city = a.city ? `(${a.city})` : "";
  return `
    <article class="card">
      <div class="meta">${a.date} · ${a.category} · ${country}${city} · ${a.source_name}(${a.source_type})</div>
      <div class="row"><strong>누가:</strong> ${a.who}</div>
      <div class="row"><strong>무엇을:</strong> ${a.what}</div>
      <div class="row"><strong>무슨일:</strong> ${a.event_detail}</div>
      <div class="row"><strong>해외수출 시사점:</strong> ${a.export_implication}</div>
      <div class="row"><strong>국내영업 시사점:</strong> ${a.domestic_implication}</div>
      <a class="origin-btn" href="${a.url}" target="_blank" rel="noopener noreferrer" title="기사 원문 열기">📄 기사원문</a>
    </article>
  `;
}

function renderBriefing() {
  const input = document.getElementById("briefingDate");
  const targetDate = input.value;
  const daily = articles.filter((a) => a.date === targetDate);
  const cumulative = stats[targetDate] ?? articles.filter((a) => a.date <= targetDate).length;

  document.getElementById("briefingSummary").textContent =
    `${targetDate} 기준 · 당일 ${daily.length}건 / 누적 ${cumulative}건`;

  const listEl = document.getElementById("briefingList");
  listEl.innerHTML = daily.length
    ? daily.map(renderCard).join("")
    : `<div class="card">${targetDate} 일자 등록 기사 없음</div>`;
}

function renderCountryMapBars() {
  const box = document.getElementById("mapBox");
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

function renderStats() {
  const entries = Object.entries(stats).sort((a, b) => a[0].localeCompare(b[0]));
  const maxVal = Math.max(1, ...entries.map((e) => Number(e[1])));
  document.getElementById("statsBoard").innerHTML = entries.map(([date, count]) => {
    const widthPct = (Number(count) / maxVal) * 100;
    return `
      <div class="card">
        <div class="stat-row">
          <strong style="min-width:110px;">${date}</strong>
          <div class="stat-bar" style="width:${widthPct}%"></div>
          <span><strong>${count}건</strong></span>
        </div>
      </div>
    `;
  }).join("");
}

function renderSources() {
  const panels = REGIONS.map((region) => {
    const regionItems = sources.filter((s) => normalizeRegion(s.region) === region);
    const typeBlocks = SOURCE_TYPES.map((type) => {
      const list = regionItems.filter((s) => s.type === type);
      const lis = list.map((s) =>
        `<li>[${s.country || "기타"}] ${s.name} <a class="origin-btn" href="${s.url}" target="_blank" rel="noopener noreferrer">접속</a></li>`
      ).join("");
      return `
        <div class="type-block">
          <div class="type-title">${type} (${list.length})</div>
          <ul>${lis || "<li>등록 없음</li>"}</ul>
        </div>
      `;
    }).join("");
    return `<div class="region-panel"><h3>${region} (${regionItems.length})</h3>${typeBlocks}</div>`;
  }).join("");

  document.getElementById("sourcesBoard").innerHTML = `<div class="region-grid">${panels}</div>`;
}

async function boot() {
  [articles, stats, sources] = await Promise.all([
    fetch("data/articles.json").then((r) => r.json()).catch(() => []),
    fetch("data/stats.json").then((r) => r.json()).catch(() => ({})),
    fetch("data/sources.json").then((r) => r.json()).catch(() => []),
  ]);

  const dateInput = document.getElementById("briefingDate");
  const latestDate = articles[0]?.date || "2026-12-31";
  dateInput.value = latestDate;
  dateInput.addEventListener("change", renderBriefing);

  renderBriefing();
  renderCountryMapBars();
  document.getElementById("mapArticles").innerHTML = articles.map(renderCard).join("");
  renderCategories();
  renderStats();
  renderSources();
}

boot();
