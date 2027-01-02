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

NON_EW_NOISE_TERMS = [
    "반부패", "부패", "숙청", "문학예술", "문화예술", "주식", "증시", "배당",
    "기상레이더", "항공관제", "진수식", "선박건조", "조선소", "산소시스템",
    "우주관광", "기상위성", "지구관측", "발사체회수", "우주정거장", "군비통제",
    "corruption", "anti-corruption", "stock market", "earnings", "box office",
    "weather radar", "air traffic control", "shipyard", "launch ceremony",
    "space tourism", "weather satellite", "earth observation", "iss crew", "ipo",
    "arms control", "oxygen system", "dam ",
]

EW_CORE_TERMS = [
    "electronic warfare", "electronic attack", "electronic protection", "electronic support",
    "elint", "comint", "sigint", "masint",
    "jamming", "jammer", "anti-jam", "anti-jamming",
    "spoofing", "gnss spoofing", "gps spoofing",
    "radar warning receiver", "electronic countermeasures", "electronic support measures",
    "ea-18g", "growler", "ec-37b", "ea-37b", "compass call",
    "electromagnetic spectrum operations", "emso", "spectrum warfare", "spectrum dominance",
    "high-power microwave", "directed energy", "rf jamming", "signal intelligence",
    "satellite jamming", "space electronic warfare", "counterspace",
    "ew suite", "ew pod", "ew system", "self-protection pod", "chaff and flare",
    "sead", "dead", "suppression of enemy air defenses",
    "anti-radiation missile", "harm missile", "agm-88",
    "전자전", "전자공격", "전자보호", "전자지원", "신호정보", "신호수집",
    "통신감청", "재밍", "재머", "항재밍", "스푸핑", "기만체계", "전파방해",
    "전자기스펙트럼", "고출력마이크로파", "지향성에너지", "대레이더미사일",
    "위성재밍", "대우주전", "우주전자전", "방공망제압",
]

EW_ABBR_RE = re.compile(
    r"\b(ew|elint|comint|sigint|emso|rwr|esm|ecm|eccm|hpm|sead|dead|c-uas|epw)\b",
    flags=re.IGNORECASE,
)

PLATFORM_EW_CONTEXT_RE = re.compile(
    r"\b("
    r"jam|jammer|jamming|anti-jam|anti-jamming|spoof|spoofing|deception|"
    r"elint|comint|sigint|emso|rwr|esm|ecm|eccm|hpm|ew|"
    r"electronic warfare|electronic attack|electronic protection|electronic support|"
    r"counter-uas|c-uas|high-power microwave|anti-radiation|"
    r"전자전|전자공격|전자보호|전자지원|신호정보|신호수집|재밍|재머|항재밍|스푸핑|전파방해|기만|고출력마이크로파"
    r")\b",
    flags=re.IGNORECASE,
)

PLATFORM_TERMS = [
    "fighter", "aircraft", "uav", "drone", "uas", "counter-uas", "c-uas",
    "naval", "warship", "destroyer", "frigate", "submarine",
    "radar", "radars", "aesa",
    "space", "satellite", "satellites", "orbit", "orbital",
    "유인기", "전투기", "무인기", "드론", "대드론",
    "함정", "군함", "구축함", "호위함", "잠수함", "레이다", "레이더",
    "우주", "위성", "궤도", "군집위성",
]


def is_ew_article(title: str, summary: str) -> bool:
    text = f"{title} {summary}".lower()
    if any(term in text for term in NON_EW_NOISE_TERMS):
        return False
    if any(term in text for term in EW_CORE_TERMS) or EW_ABBR_RE.search(text):
        return True
    if any(p in text for p in PLATFORM_TERMS):
        return bool(PLATFORM_EW_CONTEXT_RE.search(text))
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
    raise RuntimeError("사용 가능한 Gemini 모델을 찾지 못했습니다.")


def analyze_article(
    client: genai.Client,
    model_name: str,
    title: str,
    summary: str,
    default_country: str,
    default_region: str,
) -> dict:
    prompt = f"""
다음 기사가 군사 전자전(EW·신호정보·재밍·스푸핑·레이더경보·대드론 전자공격·전자기스펙트럼전)과 직접 관련 있는지 판정하고 JSON으로만 응답하라.

엄격한 제외 기준(하나라도 해당하면 is_ew는 반드시 false):
- 일반 정치·부패단속·숙청·문화예술·외교행사·단순 경제/주식/IPO/군비통제 기사
- 유인기·무인기·드론·대드론 기사라도 재밍·스푸핑·신호정보·전자공격·전파방해·전자전장비(EW/ESM/ECM/RWR)와 무관한 일반 기체/조달/비행/물리 요격 기사
- 함정·레이다 기사라도 건조·진수·기항·기상/관제·단순 탐지/물리 요격만 다루고 재밍·항재밍(ECCM)·스푸핑·기만·전자지원(ESM)·전자공격(ECM)·신호정보와 무관한 기사
- 우주·위성 기사라도 발사·궤도·통신·기상/관측·탐사·잔해만 다루고 재밍·스푸핑·항재밍·전자공격·신호정보·대우주 전자전과 무관한 기사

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
    for attempt in range(4):
        try:
            res = client.models.generate_content(model=model_name, contents=prompt)
            parsed = extract_json_object(res.text or "")
            break
        except Exception as exc:
            last_exc = exc
            msg = str(exc)
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "503" in msg:
                retry_match = re.search(r"retryDelay['\"]?\s*[:=]\s*['\"]?(\d+)", msg)
                wait_sec = float(retry_match.group(1)) + 1.5 if retry_match else 12.0 * (attempt + 1)
                time.sleep(min(wait_sec, 65.0))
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


def main():
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY 환경변수가 비어 있습니다.")

    max_new = int(os.environ.get("MAX_NEW_ARTICLES", "60"))
    sleep_sec = float(os.environ.get("GEMINI_SLEEP_SEC", "4.5"))

    client = genai.Client(api_key=api_key)
    model_name = resolve_working_model(client)

    kst = datetime.timezone(datetime.timedelta(hours=9))
    today_str = datetime.datetime.now(kst).strftime("%Y-%m-%d")

    sources = load_json(SOURCES_PATH, [])
    existing = [a for a in load_json(DATA_PATH, []) if (a.get("date") or "") >= CUTOFF_DATE]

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
                "source_name_en": src.get("name_en", src.get("name", "Unknown")),
                "source_title": title.strip(),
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
