import argparse
import datetime
import json
from pathlib import Path

DEFAULT_SOURCES_PATH = Path("data/sources.json")
DEFAULT_REPORT_PATH = Path("data/sources_check_report.json")


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_lookup(report_data: dict):
    results = report_data.get("results") if isinstance(report_data, dict) else report_data
    if not isinstance(results, list):
        raise ValueError("sources_check_report.json 형식이 올바르지 않습니다. 'results' 배열이 필요합니다.")

    by_name_url = {}
    by_url = {}
    by_name = {}

    for item in results:
        if not isinstance(item, dict):
            continue
        ok = bool(item.get("ok", False))
        name = (item.get("name") or "").strip()
        url = (item.get("url") or "").strip()

        if name and url:
            by_name_url[(name, url)] = ok
        if url:
            by_url[url] = ok
        if name:
            by_name[name] = ok

    return by_name_url, by_url, by_name


def resolve_ok(src: dict, by_name_url: dict, by_url: dict, by_name: dict):
    name = (src.get("name") or "").strip()
    url = (src.get("url") or "").strip()

    if (name, url) in by_name_url:
        return by_name_url[(name, url)], "name+url"
    if url in by_url:
        return by_url[url], "url"
    if name in by_name:
        return by_name[name], "name"
    return None, "missing"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="sources_check_report.json의 ok 결과를 바탕으로 data/sources.json의 collect_enabled를 갱신합니다."
    )
    parser.add_argument("--sources", type=Path, default=DEFAULT_SOURCES_PATH, help="대상 sources.json 경로")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT_PATH, help="점검 리포트 JSON 경로")
    parser.add_argument(
        "--strict-missing",
        action="store_true",
        help="리포트에 없는 소스는 collect_enabled를 false로 설정 (기본: 기존 값 유지)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="파일을 저장하지 않고 변경 내역만 출력",
    )
    args = parser.parse_args()

    if not args.sources.exists():
        raise FileNotFoundError(f"소스 파일을 찾을 수 없습니다: {args.sources}")
    if not args.report.exists():
        raise FileNotFoundError(f"리포트 파일을 찾을 수 없습니다: {args.report}")

    sources = load_json(args.sources)
    report_data = load_json(args.report)
    by_name_url, by_url, by_name = build_lookup(report_data)

    enabled_count = 0
    disabled_count = 0
    missing_count = 0
    changed_count = 0

    for src in sources:
        old_enabled = bool(src.get("collect_enabled", False))
        matched_ok, match_type = resolve_ok(src, by_name_url, by_url, by_name)

        if matched_ok is None:
            missing_count += 1
            new_enabled = False if args.strict_missing else old_enabled
        else:
            new_enabled = matched_ok

        if new_enabled != old_enabled:
            changed_count += 1
            print(f"[변경] {src.get('name', '미상')}: {old_enabled} -> {new_enabled} (매칭={match_type})")

        src["collect_enabled"] = new_enabled
        if match_type != "missing":
            src["last_checked_at"] = (
                report_data.get("checked_at_utc")
                if isinstance(report_data, dict) and report_data.get("checked_at_utc")
                else datetime.datetime.now(datetime.timezone.utc).isoformat()
            )
            src["last_check_ok"] = matched_ok

        if new_enabled:
            enabled_count += 1
        else:
            disabled_count += 1

    if not args.dry_run:
        save_json(args.sources, sources)

    mode_label = "DRY-RUN" if args.dry_run else "SAVED"
    print(
        f"\n[{mode_label}] 전체={len(sources)}곳 | 활성(true)={enabled_count}곳 | "
        f"비활성(false)={disabled_count}곳 | 미매칭={missing_count}곳 | 변경={changed_count}곳"
    )


if __name__ == "__main__":
    main()
