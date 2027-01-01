import datetime
import json
import os
import re
from pathlib import Path
import feedparser
import requests
from google import genai

DATA_PATH = Path("data/articles.json")
STATS_PATH = Path("data/stats.json")
SOURCES_PATH = Path("data/sources.json")
CUTOFF_DATE = "2026-12-31"

CATEGORIES = [
    "지상신호수집",
    "지상전자공격",
    "함정전자전",
    "유인기",
    "무인기",
    "드론",
    "위성",
]

REGIONS = ["북미", "남중국해", "중동", "유럽"]

EW_KEYWORDS = [
    "electronic warfare",
    "ew",
    "elint",
    "comint",
    "sigint",
    "hpm",
    "jamming",
    "radar warning",
    "spectrum",
    "counter-uas",
    "전자전",
    "신호수집",
    "전자공격",
    "재밍",
    "전파탐지",
    "대드론",
]


def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def pure_korean(text: str) -> str:
    if not isinstance(text, str):
        return ""
    cleaned = re.sub(r"[A-Za-z]+", "", text)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ,·/")
    return cleaned


def normalize_region(region: str) -> str:
    if not region:
        return "북미"
    if "남중국해" in region or "아시아" in region:
        return "남중국해"
    if "중동" in region:
        return "중동"
    if "유럽" in region:
        return "유럽"
    return "북미"


def fetch_feed_entries(url: str) -> list:
    try:
        resp = requests.get(
            url,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0 (compatible; EW-IP-Collector/1.0)"},
        )
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)
        entries = getattr(feed, "entries", [])
        return list(entries[:20]) if entries else []
    except Exception:
        return []


def analyze_article(title: str, summary: str, default_country: str, default_region: str) -> dict:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""
다음 전자전 관련 기사를 분석하여 순수 한글 JSON으로만 응답하라.
규칙:
1. 영어 알파벳 및 영문 약어 절대 금지.
2. 문장은 '~했습니다', '~이다' 대신 명사형·개조식 함축 문구 사용.
3. category는 반드시 다음 중 하나: {CATEGORIES}
4. region은 반드시 다음 중 하나: {REGIONS}
5. country는 기사 발생 또는 발표 국가명(한글). 모르면 {default_country} 사용.
6. event_detail은 주체·대상·수단·결과·운용환경을 매우 상세히 정리.
7. dedup_key는 중복 비교용 핵심 한글 키(20자 이내).

제목: {title}
요약: {summary}

출력 JSON 형식:
{{
  "category": "지상신호수집",
  "region": "{default_region}",
  "country": "{default_country}",
  "city": "도시명",
  "lat": 37.5665,
  "lon": 126.978,
  "who": "주체",
  "what": "체계 또는 대상",
  "event_detail": "상세 내용",
  "export_implication": "해외수출 시사점",
  "domestic_implication": "국내영업 시사점",
  "dedup_key": "중복비교키"
}}
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    raw = (response.text or "").strip()
    raw = re.sub(r"^```json\s*|\s*```$", "", raw).strip()
    parsed = json.loads(raw)

    category = parsed.get("category", "지상신호수집")
    if category not in CATEGORIES:
        category = "지상신호수집"

    region = normalize_region(parsed.get("region", default_region))
    country = pure_korean(parsed.get("country", default_country)) or default_country or "미상"

    return {
        "category": category,
        "region": region,
        "country": country,
        "city": pure_korean(parsed.get("city", "")) or "미상",
        "lat": float(parsed.get("lat", 0.0)),
        "lon": float(parsed.get("lon", 0.0)),
        "who": pure_korean(parsed.get("who", "미상")) or "미상",
        "what": pure_korean(parsed.get("what", "전자전체계")) or "전자전체계",
        "event_detail": pure_korean(parsed.get("event_detail", "")),
        "export_implication": pure_korean(parsed.get("export_implication", "")),
        "domestic_implication": pure_korean(parsed.get("domestic_implication", "")),
        "dedup_key": pure_korean(parsed.get("dedup_key", title[:15])) or "일반건",
    }


def main():
    kst = datetime.timezone(datetime.timedelta(hours=9))
    today_str = datetime.datetime.now(kst).strftime("%Y-%m-%d")

    sources = load_json(SOURCES_PATH, [])
    existing = load_json(DATA_PATH, [])
    existing = [a for a in existing if a.get("date", "") >= CUTOFF_DATE]

    by_key = {}
    for item in existing:
        key = item.get("dedup_key") or f"{item.get('country', '')}_{item.get('what', '')}"
        if key not in by_key or item.get("date", "9999-99-99") < by_key[key].get("date", "9999-99-99"):
            by_key[key] = item

    for src in sources:
        url = src.get("url", "")
        if not url.startswith("http"):
            continue

        default_country = src.get("country", "미상")
        default_region = normalize_region(src.get("region", "북미"))

        entries = fetch_feed_entries(url)
        for entry in entries:
            title = entry.get("title", "")
            summary = entry.get("summary", "")
            link = entry.get("link", url)
            if not any(kw in f"{title} {summary}".lower() for kw in EW_KEYWORDS):
                continue

            pub_date = today_str
            parsed_time = entry.get("published_parsed") or entry.get("updated_parsed")
            if parsed_time:
                pub_date = datetime.date(*parsed_time[:3]).isoformat()
            if pub_date < CUTOFF_DATE:
                continue

            try:
                analyzed = analyze_article(title, summary, default_country, default_region)
            except Exception:
                continue

            record = {
                "date": pub_date,
                "source_name": src.get("name", "미상"),
                "source_type": src.get("type", "매체"),
                "url": link,
                **analyzed,
            }
            key = record["dedup_key"]
            if key not in by_key or record["date"] < by_key[key]["date"]:
                by_key[key] = record

    final_articles = sorted(
        by_key.values(),
        key=lambda x: (x.get("date", ""), x.get("country", ""), x.get("city", "")),
        reverse=True,
    )
    save_json(DATA_PATH, final_articles)

    stats = load_json(STATS_PATH, {})
    stats[today_str] = len(final_articles)
    save_json(STATS_PATH, dict(sorted(stats.items())))


if __name__ == "__main__":
    main()
