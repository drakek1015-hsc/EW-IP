import datetime
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse
import feedparser
import requests
from bs4 import BeautifulSoup

SOURCES_PATH = Path("data/sources.json")
REPORT_PATH = Path("data/sources_check_report.json")

NEWS_HINTS = (
    "/news", "/press", "/release", "/story", "/stories",
    "/media", "/insight", "/article", "/elcWrf",
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9,ko;q=0.8",
}


def check_one(src: dict) -> dict:
    name = src.get("name", "미상")
    mode = (src.get("mode") or "rss").lower()
    url = (src.get("url") or "").strip()
    base = {
        "name": name,
        "name_en": src.get("name_en", name),
        "region": src.get("region", ""),
        "country": src.get("country", ""),
        "type": src.get("type", ""),
        "mode": mode,
        "url": url,
    }

    try:
        resp = requests.get(url, timeout=15, headers=HEADERS, allow_redirects=True)
        status = resp.status_code
        final_url = resp.url
        content_type = (resp.headers.get("Content-Type") or "").split(";")[0].strip()

        if mode == "html":
            soup = BeautifulSoup(resp.text, "html.parser")
            host = urlparse(final_url).netloc.lower()
            links = set()
            for a in soup.find_all("a", href=True):
                href = urljoin(final_url, a["href"].strip())
                p = urlparse(href)
                if p.scheme in ("http", "https") and host in p.netloc.lower():
                    if any(h in p.path.lower() for h in NEWS_HINTS):
                        links.add(href)
            ok = 200 <= status < 400 and len(links) > 0
            return {
                **base,
                "ok": ok,
                "status": status,
                "final_url": final_url,
                "content_type": content_type,
                "candidate_count": len(links),
                "error": "" if ok else ("no_news_links" if status < 400 else f"http_{status}"),
            }

        feed = feedparser.parse(resp.content)
        entries = getattr(feed, "entries", []) or []
        ok = 200 <= status < 400 and len(entries) > 0
        return {
            **base,
            "ok": ok,
            "status": status,
            "final_url": final_url,
            "content_type": content_type,
            "candidate_count": len(entries),
            "error": "" if ok else ("empty_feed" if status < 400 else f"http_{status}"),
        }
    except Exception as exc:
        return {
            **base,
            "ok": False,
            "status": None,
            "final_url": url,
            "content_type": "",
            "candidate_count": 0,
            "error": str(exc)[:200],
        }


def main():
    sources = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    results = []
    ok_count = 0

    for src in sources:
        res = check_one(src)
        results.append(res)
        if res["ok"]:
            ok_count += 1
        mark = "OK " if res["ok"] else "NG "
        print(
            f"{mark} [{res['mode'].upper():4s}] {str(res['status']):>4s} "
            f"cnt={res['candidate_count']:3d} | {res['region']} | {res['name']} | {res['error']}"
        )

    report = {
        "checked_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "total": len(results),
        "ok": ok_count,
        "ng": len(results) - ok_count,
        "results": results,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[요약] 전체={report['total']}, 정상={report['ok']}, 실패/후보0={report['ng']}")


if __name__ == "__main__":
    main()
