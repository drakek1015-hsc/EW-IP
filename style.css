:root {
  --bg: #07111f;
  --panel: #0e2038;
  --line: #23456e;
  --text: #e8f1fb;
  --accent: #38bdf8;
}

* { box-sizing: border-box; }

body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: "Malgun Gothic", "Apple SD Gothic Neo", sans-serif;
}

.banner img {
  width: 100%;
  max-height: 240px;
  object-fit: cover;
  display: block;
}

.menu {
  display: flex;
  gap: 8px;
  padding: 12px 20px;
  background: #0b192c;
  border-bottom: 1px solid var(--line);
  flex-wrap: wrap;
}

.menu button {
  background: var(--panel);
  color: var(--text);
  border: 1px solid var(--line);
  padding: 8px 14px;
  border-radius: 6px;
  cursor: pointer;
  font-weight: 700;
}

.menu button.active,
.menu button:hover {
  border-color: var(--accent);
  color: var(--accent);
}

.wrap {
  max-width: 1320px;
  margin: 0 auto;
  padding: 20px;
}

.briefing-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}

.briefing-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.briefing-controls input[type="date"],
.briefing-controls select {
  background: var(--panel);
  color: var(--text);
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 6px 10px;
  font-weight: 700;
}

.summary-chip {
  background: #123257;
  color: #bae6fd;
  padding: 6px 12px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 700;
}

.map-box {
  position: relative;
  width: 100%;
  border: 1px solid var(--line);
  border-radius: 10px;
  overflow: hidden;
  background: #050c16;
}

.map-box img {
  width: 100%;
  display: block;
}

.bar-pin {
  position: absolute;
  transform: translate(-50%, -100%);
  width: 8px;
  min-height: 8px;
  max-height: 44px;
  background: linear-gradient(180deg, #7dd3fc, #0284c7);
  border: 1px solid #ffffff;
  border-radius: 2px 2px 0 0;
  cursor: pointer;
}

.bar-count {
  position: absolute;
  top: -16px;
  left: 50%;
  transform: translateX(-50%);
  font-size: 10px;
  font-weight: 700;
  color: #e0f2fe;
  background: rgba(7, 17, 31, 0.88);
  padding: 0 4px;
  border-radius: 3px;
  white-space: nowrap;
  pointer-events: none;
}

.cat-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(175px, 1fr));
  gap: 12px;
  margin-bottom: 20px;
}

.cat-card {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 10px;
  text-align: center;
  cursor: pointer;
}

.cat-card.active { border-color: var(--accent); }

.cat-card img {
  width: 100%;
  height: 115px;
  object-fit: contain;
  background: #ffffff;
  border-radius: 6px;
  margin-bottom: 8px;
}

.comic-sheet {
  background: #f8fafc;
  color: #0f172a;
  border: 4px solid #0f172a;
  border-radius: 12px;
  padding: 18px;
  box-shadow: 8px 8px 0 #1e293b;
}

.comic-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 3px solid #0f172a;
  padding-bottom: 10px;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 8px;
}

.comic-title { font-size: 20px; font-weight: 900; }

.comic-badge {
  background: #0284c7;
  color: #ffffff;
  font-weight: 800;
  font-size: 12px;
  padding: 4px 10px;
  border: 2px solid #0f172a;
  border-radius: 999px;
}

.comic-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
  gap: 14px;
}

.comic-panel {
  position: relative;
  background: #ffffff;
  border: 3px solid #0f172a;
  border-radius: 8px;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.panel-num {
  position: absolute;
  top: -10px;
  left: -10px;
  width: 28px;
  height: 28px;
  background: #facc15;
  color: #0f172a;
  border: 2px solid #0f172a;
  border-radius: 50%;
  font-weight: 900;
  font-size: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.panel-meta { font-size: 12px; font-weight: 800; color: #0369a1; padding-left: 16px; }
.panel-art { width: 100%; height: 150px; object-fit: contain; background: #f1f5f9; border: 2px solid #0f172a; border-radius: 6px; }
.speech-bubble { background: #fef9c3; border: 2px solid #0f172a; border-radius: 10px; padding: 9px 11px; font-size: 13px; font-weight: 700; }
.panel-detail { font-size: 12.5px; line-height: 1.5; color: #1e293b; background: #e2e8f0; border-radius: 6px; padding: 8px; }
.panel-stamps { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; font-size: 11.5px; }
.stamp { border: 2px dashed #0f172a; border-radius: 6px; padding: 5px 6px; background: #ffffff; }
.stamp strong { display: block; color: #be123c; margin-bottom: 2px; }
.panel-link { align-self: flex-end; background: #0f172a; color: #f8fafc; text-decoration: none; font-size: 12px; font-weight: 700; padding: 4px 10px; border-radius: 4px; }

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
  gap: 14px;
  margin-bottom: 16px;
}

.stats-card {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 14px;
}

.stats-card h3 {
  margin: 0 0 12px;
  font-size: 15px;
  color: var(--accent);
  border-bottom: 1px solid var(--line);
  padding-bottom: 6px;
}

.bar-row {
  display: grid;
  grid-template-columns: 115px 1fr 54px;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
  font-size: 13px;
}

.bar-track {
  height: 18px;
  background: #07111f;
  border: 1px solid var(--line);
  border-radius: 4px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #0284c7, #38bdf8);
}

.region-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
  gap: 14px;
}

.region-panel {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 14px;
}

.region-panel h3 {
  margin: 0 0 10px;
  color: var(--accent);
  border-bottom: 1px solid var(--line);
  padding-bottom: 6px;
}

.type-block { margin-bottom: 12px; }
.type-title { font-size: 13px; font-weight: 700; color: #93c5fd; margin-bottom: 6px; }
.type-block ul { margin: 0; padding-left: 16px; }
.type-block li { margin-bottom: 6px; font-size: 13px; display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }

.count-pill {
  background: #1e3a5f;
  color: #e0f2fe;
  border: 1px solid #38bdf8;
  border-radius: 999px;
  padding: 1px 8px;
  font-size: 11px;
  font-weight: 700;
}

.card {
  background: var(--panel);
  border: 1px solid var(--line);
  border-left: 4px solid var(--accent);
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 12px;
}

.meta { font-size: 13px; color: #93c5fd; margin-bottom: 8px; font-weight: 700; }
.row { margin: 5px 0; line-height: 1.55; }

.origin-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border-radius: 5px;
  background: #123257;
  color: #e0f2fe;
  text-decoration: none;
  font-size: 12px;
  font-weight: 700;
}
