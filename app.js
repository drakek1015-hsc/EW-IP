const CATEGORY_META = [
  { key: "지상신호수집", img: "assets/EW-IP-GROUND-ELINT, COMMINT, SIGINT.webp" },
  { key: "지상전자공격", img: "assets/EW-IP-GROUND-HPM.webp" },
  { key: "함정전자전", img: "assets/EW-IP-NAVAL.webp" },
  { key: "유인기", img: "assets/EW-IP-AIR.webp" },
  { key: "무인기", img: "assets/EW-IP-UAV.webp" },
  { key: "드론", img: "assets/EW-IP-DRONE.webp" },
  { key: "위성", img: "assets/EW-IP-SPACE.webp" },
];

let articles = [];
let stats = {};
let sources = [];
let activeCategory = "지상신호수집";

function switchTab(tabId, btn) {
  document.querySelectorAll(".tab").forEach((el) => (el.style.display = "none"));
  document.getElementById(tabId).style.display = "block";
  document.querySelectorAll(".menu button").forEach((b) => b.classList.remove("active"));
  if (btn) btn.classList.add("active");
}

function renderCard(a) {
  return `
    <article class="card">
      <div class="meta">${a.date} · ${a.category} · ${a.city} · ${a.source_name}(${a.source_type})</div>
      <div class="row"><strong>누가:</strong> ${a.who}</div>
      <div class="row"><strong>무엇을:</strong> ${a.what}</div>
      <div class="row"><strong>무슨일:</strong> ${a.event_detail}</div>
      <div class="row"><strong>해외수출 시사점:</strong> ${a.export_implication}</div>
      <div class="row"><strong>국내영업 시사점:</strong> ${a.domestic_implication}</div>
      <a class="origin-btn" href="${a.url}" target="_blank" rel="noopener noreferrer" title="기사 원문 열기">📄 기사원문</a>
    </article>
  `;
}

function renderMapBars() {
  const box = document.getElementById("mapBox");
  box.querySelectorAll(".bar-pin").forEach((n) => n.remove());

  const grouped = {};
  for (const a of articles) {
    const key = `${a.city}|${a.lat}|${a.lon}`;
    if (!grouped[key]) grouped[key] = { city: a.city, lat: Number(a.lat), lon: Number(a.lon), items: [] };
    grouped[key].items.push(a);
  }

  Object.values(grouped).forEach((g) => {
    const leftPct = ((g.lon + 180) / 360) * 100;
    const topPct = ((90 - g.lat) / 180) * 100;
    const pin = document.createElement("div");
    pin.className = "bar-pin";
    pin.style.left = `${leftPct}%`;
    pin.style.top = `${topPct}%`;
    pin.style.height = `${Math.min(130, 22 + g.items.length * 16)}px`;
    pin.innerHTML = `<span class="bar-count">${g.city} ${g.items.length}</span>`;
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
  const groups = ["매체", "기관", "업체"];
  document.getElementById("sourcesBoard").innerHTML = groups.map((type) => {
    const items = sources.filter((s) => s.type === type);
    const lis = items.map((s) =>
      `<li>[${s.region || "기타"} · ${s.country || "기타"}] ${s.name} — <a class="origin-btn" href="${s.url}" target="_blank" rel="noopener noreferrer">🔗 접속</a></li>`
    ).join("");
    return `<div class="card"><h3>${type} (${items.length})</h3><ul>${lis || "<li>등록 대상 없음</li>"}</ul></div>`;
  }).join("");
}

async function boot() {
  [articles, stats, sources] = await Promise.all([
    fetch("data/articles.json").then((r) => r.json()).catch(() => []),
    fetch("data/stats.json").then((r) => r.json()).catch(() => ({})),
    fetch("data/sources.json").then((r) => r.json()).catch(() => []),
  ]);

  renderMapBars();
  document.getElementById("mapArticles").innerHTML = articles.map(renderCard).join("");
  renderCategories();
  renderStats();
  renderSources();
}

boot();
