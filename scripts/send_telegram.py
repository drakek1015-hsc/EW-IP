import datetime
import json
import os
from pathlib import Path
import requests

DATA_PATH = Path("data/articles.json")
CUTOFF_DATE = "2026-01-01"


def send_chunk(token: str, chat_id: str, text: str):
    resp = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
        timeout=30,
    )
    resp.raise_for_status()


def main():
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    kst = datetime.timezone(datetime.timedelta(hours=9))
    today = datetime.datetime.now(kst).strftime("%Y-%m-%d")

    articles = [a for a in json.loads(DATA_PATH.read_text(encoding="utf-8")) if a.get("date", "") >= CUTOFF_DATE]
    daily = [a for a in articles if a.get("date") == today]

    if not daily:
        send_chunk(token, chat_id, f"[{today} 일간브리핑]\n신규 전자전 기사 없음 (누적 {len(articles)}건)")
        return

    blocks = [f"[{today} 일간브리핑] 당일 {len(daily)}건 / 누적 {len(articles)}건"]
    for idx, a in enumerate(daily, 1):
        blocks.append(
            f"{idx}. [{a['category']}] {a.get('country', '미상')}({a.get('city', '미상')}) · {a['source_name']}({a['source_type']})\n"
            f"- 누가: {a['who']}\n"
            f"- 무엇을: {a['what']}\n"
            f"- 무슨일: {a['event_detail']}\n"
            f"- 해외수출 시사점: {a['export_implication']}\n"
            f"- 국내영업 시사점: {a['domestic_implication']}\n"
            f"- 원문: {a['url']}"
        )

    current = ""
    for block in blocks:
        candidate = f"{current}\n\n{block}".strip()
        if len(candidate) > 3800:
            send_chunk(token, chat_id, current)
            current = block
        else:
            current = candidate
    if current:
        send_chunk(token, chat_id, current)


if __name__ == "__main__":
    main()
