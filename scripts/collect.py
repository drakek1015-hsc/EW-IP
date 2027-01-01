import datetime
import json
import os
import re
from pathlib import Path
import feedparser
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
    "전자전",
    "신호수집",
    "전자공격",
    "재밍",
    "전파탐지",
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


def analyze_article(title: str, summary: str) -> dict:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""
다음 전자전 관련 기사를 분석하여 순수 한글 JSON으로만 응답하라.
규칙:
1. 영어 알파벳 및 영문 약어 절대 금지.
2. 문장은 '~했습니다', '~이다' 대신 명사형·개조식 함축 문구 사용.
3. category는 반드시 다음 중 하나: {CATEGORIES}
4. event_detail은 주체·대상·수단·결과·운용환경을 상세히 정리.
5. dedup_key는 중복 비교용 핵심 한글 키(20자 이내).

제목: {title}
요약: {summary}

출력 JSON 형식:
{{
  "category": "지상신호수집",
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

    return {
        "category": category,
        "city": pure_korean(parsed.get("city", "미상")) or "미상",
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
        key = item.get("dedup_key") or f"{item.get('city','')}_{item.get('what','')}"
        if key not in by_key or item.get("date", "9999-99-99") < by_key[key].get("date", "9999-99-99"):
            by_key[key] = item

    for src in sources:
        url = src.get("url", "")
        if not url.startswith("http"):
            continue
        feed = feedparser.parse(url)
        entries = getattr(feed, "entries", [])
        if not entries:
            continue

        for entry in entries[:20]:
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
                analyzed = analyze_article(title, summary)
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
        key=lambda x: (x.get("date", ""), x.get("city", "")),
        reverse=True,
    )
    save_json(DATA_PATH, final_articles)

    stats = load_json(STATS_PATH, {})
    stats[today_str] = len(final_articles)
    save_json(STATS_PATH, dict(sorted(stats.items())))


if __name__ == "__main__":
    main()
