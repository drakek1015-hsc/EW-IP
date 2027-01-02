import datetime
import json
import os
import re
import time
from pathlib import Path
import feedparser
import requests
from google import genai

DATA_PATH = Path("data/articles.json")
STATS_PATH = Path("data/stats.json")
SOURCES_PATH = Path("data/sources.json")
CUTOFF_DATE = "2026-12-01"

MODEL_CANDIDATES = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]

CATEGORY_PLATFORM = {
    "지상신호수집": "지상",
    "지상전자공격": "지상",
    "함정전자전": "함정",
    "유인기": "유인기",
    "무인기": "무인기",
    "드론": "드론",
    "위성": "위성",
}
CATEGORIES = list(CATEGORY_PLATFORM.keys())
REGIONS = ["북미", "남중국해", "중동", "유럽"]

EW_KEYWORDS = [
    "electronic warfare", "electronic attack", "electronic protection", "electronic support",
    "elint", "comint", "sigint", "hpm", "high-power microwave",
    "jamming", "jammer", "anti-jam", "spoofing", "gnss spoofing",
    "radar warning", "rwr", "esm", "ecm", "eccm", "ea-18g", "ec-37b", "ea-37b",
    "electromagnetic spectrum", "spectrum dominance", "spectrum warfare",
    "counter-uas", "c-uas", "directed energy", "rf warfare",
    "전자전", "전자공격", "전자보호", "전자지원", "신호정보", "신호수집",
    "통신감청", "재밍", "재머", "항재밍", "스푸핑", "기만", "전파탐지",
    "전파방해", "전자기스펙트럼", "대드론", "고출력마이크로파", "지향성에너지",
]

EW_WORD_BOUNDARY_RE = re.compile(
    r"\b(ew|ea|ep|es|elint|comint|sigint|hpm|rwr|esm|ecm|eccm|c-uas|rf)\b",
    flags=re.IGNORECASE,
)


def is_ew_article(title: str, summary: str) -> bool:
    text = f"{title} {summary}".lower()
    if any(kw in text for kw in EW_KEYWORDS):
        return True
    if EW_WORD_BOUNDARY_RE.search(text):
        return True
    return False


def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"[JSON오류] {path}: {exc}")
        return default


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def pure_korean(text: str) -> str:
    if not isinstance(text, str):
        return ""
    cleaned = re.sub(r"[A-Za-z]+", "", text)
    return re.sub(r"\s{2,}", " ", cleaned).strip(" ,·/")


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


def safe_float(value, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def extract_json_object(text: str) -> dict:
    cleaned = (text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE).strip()
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    payload = match.group(0) if match else cleaned
    return json.loads(payload)


def fetch_feed_entries(name: str, url: str) -> list:
    try:
        resp = requests.get(
            url,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0 (compatible; EW-IP-Collector/1.0)"},
        )
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)
        entries = getattr(feed, "entries", [])
        print(f"[피드] {name}: 상태={resp.status_code}, 항목={len(entries)}건")
        return list(entries[:20]) if entries else []
    except Exception as exc:
        print(f"[피드오류] {name}: {exc}")
        return []


def resolve_working_model(client: genai.Client) -> str:
    env_model = (os.environ.get("GEMINI_MODEL") or "").strip()
    candidates = ([env_model] if env_model else []) + [
        m for m in MODEL_CANDIDATES if m != env_model
    ]

    for model_name in candidates:
        try:
            client.models.generate_content(model=model_name, contents='{"ok": true}')
            print(f"[모델확정] {model_name}")
            return model_name
        except Exception as exc:
            print(f"[모델건너뜀] {model_name}: {exc}")

    raise RuntimeError("사용 가능한 Gemini 모델을 찾지 못했습니다. GEMINI_MODEL 또는 키 권한을 확인하세요.")


def analyze_article(
    client: genai.Client,
    model_name: str,
    title: str,
    summary: str,
    default_country: str,
    default_region: str,
) -> dict:
    prompt = f"""
다음 기사가 군사 전자전(EW·신호정보·재밍·스푸핑·레이더경보·대드론·전자기스펙트럼전)과 직접 관련 있는지 판정하고 JSON으로만 응답하라.
일반 정치·부패단속·문화예술·외교행사·단순 경제/주식 기사는 반드시 is_ew를 false로 설정하라.

규칙:
1. 영어 알파벳 및 영문 약어 절대 금지(JSON 키와 is_ew 불리언 제외).
2. 문장은 '~했습니다', '~이다' 대신 명사형·개조식 함축 문구 사용.
3. category는 반드시 다음 중 하나: {CATEGORIES}
4. region은 반드시 다음 중 하나: {REGIONS}
5. country는 기사 발생 또는 발표 국가명(한글). 모르면 {default_country} 사용.
6. event_detail은 주체·대상·수단·결과·운용환경을 상세히 정리.
7. dedup_key는 중복 비교용 핵심 한글 키(20자 이내).

제목: {title}
요약: {summary[:1200]}

출력 JSON 형식:
{{
  "is_ew": true,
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
    last_exc = None
    for attempt in range(3):
        try:
            res = client.models.generate_content(model=model_name, contents=prompt)
            parsed = extract_json_object(res.text or "")
            break
        except Exception as exc:
            last_exc = exc
            msg = str(exc)
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "503" in msg:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    else:
        raise last_exc

    is_ew = bool(parsed.get("is_ew", False))
    category = parsed.get("category", "지상신호수집")
    if category not in CATEGORY_PLATFORM:
        category = "지상신호수집"
    region = normalize_region(parsed.get("region", default_region))
    country = pure_korean(parsed.get("country", default_country)) or default_country or "미상"

    return {
        "is_ew": is_ew,
        "category": category,
        "platform": CATEGORY_PLATFORM[category],
        "region": region,
        "country": country,
        "city": pure_korean(parsed.get("city", "")) or "미상",
        "lat": safe_float(parsed.get("lat"), 0.0),
        "lon": safe_float(parsed.get("lon"), 0.0),
        "who": pure_korean(parsed.get("who", "미상")) or "미상",
        "what": pure_korean(parsed.get("what", "전자전체계")) or "전자전체계",
        "event_detail": pure_korean(parsed.get("event_detail", "")),
        "export_implication": pure_korean(parsed.get("export_implication", "")),
        "domestic_implication": pure_korean(parsed.get("domestic_implication", "")),
        "dedup_key": pure_korean(parsed.get("dedup_key", title[:15])) or "일반건",
    }


def build_record_key(record: dict) -> str:
    dedup = (record.get("dedup_key") or "").strip()
    url = (record.get("url") or "").strip()
    if dedup and url:
        return f"{dedup}::{url}"
    return dedup or url or f"{record.get('date', '')}_{record.get('source_name', '')}_{record.get('what', '')}"


def prune_existing_articles(client: genai.Client, model_name: str, articles: list, sleep_sec: float) -> list:
    kept = []
    removed = 0
    for item in articles:
        title = f"{item.get('what', '')} {item.get('who', '')}"
        summary = f"{item.get('event_detail', '')} {item.get('export_implication', '')}"
        try:
            analyzed = analyze_article(
                client,
                model_name,
                title,
                summary,
                item.get("country", "미상"),
                item.get("region", "북미"),
            )
            if sleep_sec > 0:
                time.sleep(sleep_sec)
            if analyzed["is_ew"]:
                cleaned = {k: v for k, v in item.items()}
                cleaned.update({k: v for k, v in analyzed.items() if k != "is_ew"})
                kept.append(cleaned)
            else:
                removed += 1
        except Exception as exc:
            print(f"[정리보류] {item.get('what', '')[:30]}: {exc}")
            kept.append(item)
    print(f"[기존정리] 제거={removed}건, 유지={len(kept)}건")
    return kept


def main():
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY 환경변수가 비어 있습니다. GitHub Secrets를 확인하세요.")

    max_new = int(os.environ.get("MAX_NEW_ARTICLES", "60"))
    sleep_sec = float(os.environ.get("GEMINI_SLEEP_SEC", "0.7"))
    prune_non_ew = (os.environ.get("PRUNE_NON_EW") or "").strip().lower() in {"1", "true", "yes"}

    client = genai.Client(api_key=api_key)
    model_name = resolve_working_model(client)
    print(
        f"[설정] 기준일={CUTOFF_DATE}, 모델={model_name}, "
        f"1회 신규 상한={max_new}건, 기존정리={prune_non_ew}"
    )

    kst = datetime.timezone(datetime.timedelta(hours=9))
    today_str = datetime.datetime.now(kst).strftime("%Y-%m-%d")

    sources = load_json(SOURCES_PATH, [])
    existing = [a for a in load_json(DATA_PATH, []) if (a.get("date") or "") >= CUTOFF_DATE]
    if prune_non_ew and existing:
        existing = prune_existing_articles(client, model_name, existing, sleep_sec)

    by_key = {}
    existing_urls = set()
    for item in existing:
        key = build_record_key(item)
        if item.get("url"):
            existing_urls.add(item["url"].strip())
        if key not in by_key or (item.get("date") or "9999-99-99") < (by_key[key].get("date") or "9999-99-99"):
            by_key[key] = item

    matched_count = 0
    filtered_out_count = 0
    added_count = 0
    ai_error_count = 0
    stop_collecting = False

    for src in sources:
        if stop_collecting:
            break
        if src.get("collect_enabled") is False:
            continue
        url = (src.get("url") or "").strip()
        if not url.startswith("http"):
            continue
        default_country = src.get("country", "미상")
        default_region = normalize_region(src.get("region", "북미"))

        for entry in fetch_feed_entries(src.get("name", "미상"), url):
            if added_count >= max_new:
                stop_collecting = True
                break

            title = entry.get("title", "")
            summary = entry.get("summary", "")
            link = (entry.get("link") or url).strip()
            if not is_ew_article(title, summary):
                continue

            matched_count += 1
            pub_date = today_str
            parsed_time = entry.get("published_parsed") or entry.get("updated_parsed")
            if parsed_time:
                try:
                    pub_date = datetime.date(*parsed_time[:3]).isoformat()
                except Exception:
                    pub_date = today_str
            if pub_date < CUTOFF_DATE:
                continue

            if link in existing_urls:
                continue

            try:
                analyzed = analyze_article(
                    client, model_name, title, summary, default_country, default_region
                )
                if sleep_sec > 0:
                    time.sleep(sleep_sec)
            except Exception as exc:
                ai_error_count += 1
                print(f"[AI오류] {src.get('name', '미상')} - {title[:40]}: {exc}")
                continue

            if not analyzed.pop("is_ew", False):
                filtered_out_count += 1
                continue

            record = {
                "date": pub_date,
                "source_name": src.get("name", "미상"),
                "source_type": src.get("type", "매체"),
                "url": link,
                **analyzed,
            }
            key = build_record_key(record)
            if key not in by_key or record["date"] < by_key[key]["date"]:
                by_key[key] = record
                existing_urls.add(link)
                added_count += 1

    final_articles = sorted(
        by_key.values(),
        key=lambda x: (x.get("date", ""), x.get("country", ""), x.get("city", "")),
        reverse=True,
    )
    save_json(DATA_PATH, final_articles)

    stats = load_json(STATS_PATH, {})
    stats[today_str] = len(final_articles)
    save_json(STATS_PATH, dict(sorted(stats.items())))
    print(
        f"[완료] 매칭={matched_count}건, 비전자전제외={filtered_out_count}건, "
        f"신규/갱신={added_count}건, AI오류={ai_error_count}건, 누적={len(final_articles)}건"
    )


if __name__ == "__main__":
    main()
