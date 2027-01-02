const EXCLUDED_STATS_DATES = new Set(["2026-01-01"]);

const COUNTRY_KO_MAP = {
  미국: "미국",
  한국: "한국",
  영국: "영국",
  프랑스: "프랑스",
  독일: "독일",
  스페인: "스페인",
  이탈리아: "이탈리아",
  중국: "중국",
  일본: "일본",
};

const SOURCE_TYPE_EN_MAP = {
  매체: "Media",
  정부: "Government",
  기관: "Agency",
  기관간행물: "Publication",
  연구소: "Think Tank",
  업체: "Company",
};

const state = {
  articles: [],
  stats: {},
  sources: [],
  selectedDate: null,
};

function getKstToday() {
  const now = new Date();
  const kst = new Date(now.getTime() + 9 * 60 * 60 * 1000);
  return kst.toISOString().slice(0, 10);
}

function filterStatsEntries(statsObj) {
  return Object.entries(statsObj || {})
    .filter(([date]) => !EXCLUDED_STATS_DATES.has(date))
    .sort(([a], [b]) => a.localeCompare(b));
}

function toCountryKo(country) {
  const raw = (country || "").trim();
  return COUNTRY_KO_MAP[raw] || raw || "기타";
}

function toSourceEn(src) {
  return src?.name_en || src?.name || "Unknown Source";
}

function toSourceTypeEn(type) {
  const raw = (type || "").trim();
  return SOURCE_TYPE_EN_MAP[raw] || raw || "Media";
}

function setupTabs() {
  const buttons = document.querySelectorAll(".tab-btn");
  const panels = document.querySelectorAll(".tab-panel");
  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      buttons.forEach((b) => b.classList.toggle("active", b === btn));
      panels.forEach((p) => p.classList.toggle("active", p.id === `tab-${target}`));
    });
  });
}

function renderDailyBriefing(requestedDate = null) {
  const allArticles = state.articles;
  const todayKst = getKstToday();

  const availableDates = Array.from(
    new Set(
      allArticles
        .map((a) => (a.date || "").trim())
        .filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d))
    )
  ).sort((a, b) => b.localeCompare(a));

  const selectedDate =
    requestedDate ||
    state.selectedDate ||
    (availableDates.includes(todayKst) ? todayKst : availableDates[0] || todayKst);
  state.selectedDate = selectedDate;

  const dateInput = document.getElementById("briefing-date-input");
  const chipsEl = document.getElementById("briefing-date-chips");
  const badgeEl = document.getElementById("global-summary-badge");
  const listEl = document.getElementById("briefing-list");

  if (dateInput) {
    dateInput.value = selectedDate;
    dateInput.onchange = (e) => {
      if (e.target.value) renderDailyBriefing(e.target.value);
    };
  }

  if (chipsEl) {
    const chipDates = Array.from(new Set([todayKst, ...availableDates])).sort((a, b) =>
      b.localeCompare(a)
    );
    chipsEl.innerHTML = chipDates
      .map((d) => {
        const count = allArticles.filter((a) => a.date === d).length;
        const active = d === selectedDate;
        const label = d === todayKst ? `${d} · 당일` : d;
        return `<button type="button" class="date-chip ${active ? "active" : ""}" data-date="${d}"><span>${label}</span><strong>${count}</strong></button>`;
      })
      .join("");

    chipsEl.querySelectorAll(".date-chip").forEach((btn) => {
      btn.addEventListener("click", () => renderDailyBriefing(btn.dataset.date));
    });
  }

  const dayArticles = allArticles.filter((a) => a.date === selectedDate);
  if (badgeEl) {
    badgeEl.textContent = `${selectedDate} 기준 · 당일 ${dayArticles.length}건 / 누적 ${allArticles.length}건`;
  }

  if (!listEl) return;
  if (!dayArticles.length) {
    listEl.innerHTML = `<div class="empty-card">${selectedDate} 날짜로 수집된 전자전 기사가 없습니다. 다른 날짜를 클릭해 보세요.</div>`;
    return;
  }

  listEl.innerHTML = dayArticles
    .map(
      (a) => `
      <article class="briefing-card">
        <div class="card-meta">${a.date || ""} · ${a.category || ""} · ${a.country || ""}${a.city ? `(${a.city})` : ""} · ${a.source_name || ""}</div>
        <p><strong>누가:</strong> ${a.who || "미상"}</p>
        <p><strong>무엇을:</strong> ${a.what || "미상"}</p>
        <p><strong>무슨일:</strong> ${a.event_detail || ""}</p>
        <p><strong>해외수출 시사점:</strong> ${a.export_implication || "해당 없음"}</p>
        <p><strong>국내영업 시사점:</strong> ${a.domestic_implication || "해당 없음"}</p>
        ${a.url ? `<a class="source-link" href="${a.url}" target="_blank" rel="noopener">기사원문</a>` : ""}
      </article>
    `
    )
    .join("");
}

function renderSourcesTab() {
  const container = document.getElementById("sources-view");
  if (!container) return;

  const groupedByCountry = new Map();
  for (const src of state.sources) {
    const countryKo = toCountryKo(src.country);
    if (!groupedByCountry.has(countryKo)) groupedByCountry.set(countryKo, []);
    groupedByCountry.get(countryKo).push(src);
  }

  const articlesBySource = new Map();
  for (const art of state.articles) {
    const keys = [art.source_name, art.source_name_en].filter(Boolean);
    for (const k of new Set(keys)) {
      if (!articlesBySource.has(k)) articlesBySource.set(k, []);
      articlesBySource.get(k).push(art);
    }
  }

  container.innerHTML = "";
  for (const [countryKo, srcList] of groupedByCountry.entries()) {
    const section = document.createElement("section");
    section.className = "country-source-group";

    const countryTotal = srcList.reduce((sum, s) => {
      const items = articlesBySource.get(s.name) || articlesBySource.get(s.name_en) || [];
      return sum + items.length;
    }, 0);

    section.innerHTML = `
      <h3 class="country-heading">${countryKo} <span class="badge">${countryTotal} items</span></h3>
      <div class="source-chip-list"></div>
    `;

    const chipList = section.querySelector(".source-chip-list");
    const detailPanel = document.createElement("div");
    detailPanel.className = "source-articles-panel hidden";

    for (const src of srcList) {
      const sourceEn = toSourceEn(src);
      const typeEn = toSourceTypeEn(src.type);
      const statusEn = src.collect_enabled === false ? "Disabled" : "Active";
      const items = articlesBySource.get(src.name) || articlesBySource.get(src.name_en) || [];

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "source-name-btn";
      btn.innerHTML = `<span>${sourceEn}</span><small>${typeEn} · ${statusEn}</small><strong>${items.length}</strong>`;

      btn.addEventListener("click", () => {
        const isSameActive = btn.classList.contains("active");
        container.querySelectorAll(".source-name-btn").forEach((b) => b.classList.remove("active"));
        if (isSameActive) {
          detailPanel.classList.add("hidden");
          detailPanel.innerHTML = "";
          return;
        }
        btn.classList.add("active");
        detailPanel.classList.remove("hidden");
        detailPanel.innerHTML = items.length
          ? `<div class="panel-header"><strong>${countryKo} · ${sourceEn}</strong><span>${items.length} items</span></div>
             <ul class="source-article-list">
               ${items
                 .map(
                   (a) => `
                   <li>
                     <span class="mono">${a.date || ""}</span>
                     <span>${a.source_title || a.url || "EW Article"}</span>
                     ${a.url ? `<a href="${a.url}" target="_blank" rel="noopener">Original</a>` : ""}
                   </li>`
                 )
                 .join("")}
             </ul>`
          : `<p class="empty-msg">No collected items for ${sourceEn} (${statusEn}).</p>`;
      });

      chipList.appendChild(btn);
    }

    section.appendChild(detailPanel);
    container.appendChild(section);
  }
}

function renderStatsTab() {
  const container = document.getElementById("stats-view");
  if (!container) return;

  const entries = filterStatsEntries(state.stats);
  if (!entries.length) {
    container.innerHTML = `<p class="empty-msg">표시할 누적 통계 데이터가 없습니다.</p>`;
    return;
  }

  const maxVal = Math.max(...entries.map(([, v]) => Number(v) || 0), 1);
  const latestVal = Number(entries[entries.length - 1][1]) || 0;

  const rowsHtml = entries
    .map(([date, count], idx) => {
      const val = Number(count) || 0;
      const prev = idx > 0 ? Number(entries[idx - 1][1]) || 0 : val;
      const diff = idx > 0 ? val - prev : 0;
      const diffText = idx === 0 ? "-" : diff > 0 ? `+${diff}` : `${diff}`;
      const widthPct = Math.round((val / maxVal) * 100);
      return `
        <tr>
          <td class="mono">${date}</td>
          <td class="num"><strong>${val}</strong>건</td>
          <td class="num ${diff > 0 ? "pos" : diff < 0 ? "neg" : ""}">${diffText}</td>
          <td><div class="bar-track"><div class="bar-fill" style="width:${widthPct}%"></div></div></td>
        </tr>
      `;
    })
    .join("");

  container.innerHTML = `
    <div class="stats-kpi-grid">
      <div class="kpi-card"><span>현재 기사 수</span><strong>${state.articles.length}건</strong></div>
      <div class="kpi-card"><span>최근 집계 누적</span><strong>${latestVal}건</strong></div>
      <div class="kpi-card"><span>집계 일수(26-01-01 제외)</span><strong>${entries.length}일</strong></div>
    </div>
    <div class="stats-table-wrap">
      <table class="stats-table">
        <thead><tr><th>날짜</th><th>누적 건수</th><th>전일 대비</th><th>추이 바</th></tr></thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    </div>
  `;
}

async function init() {
  setupTabs();
  try {
    const [articlesRes, statsRes, sourcesRes] = await Promise.all([
      fetch("./data/articles.json", { cache: "no-store" }),
      fetch("./data/stats.json", { cache: "no-store" }),
      fetch("./data/sources.json", { cache: "no-store" }),
    ]);
    state.articles = articlesRes.ok ? await articlesRes.json() : [];
    state.stats = statsRes.ok ? await statsRes.json() : {};
    state.sources = sourcesRes.ok ? await sourcesRes.json() : [];
  } catch (err) {
    console.error("데이터 로드 실패:", err);
  }

  renderDailyBriefing(getKstToday());
  renderSourcesTab();
  renderStatsTab();
}

init();
