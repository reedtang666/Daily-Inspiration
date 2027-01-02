"""Data persistence, analytics manifest (index.json), latest.json, and RSS feed."""

from __future__ import annotations

import datetime
import glob
import json
import os
from collections import Counter
from html import escape
from pathlib import Path
from typing import Any

from inspiration.calendar_cn import get_calendar_meta

DATA_DIR = "data"
ARCHIVE_DIR = "archives"
SITE_URL = "https://reedtang666.github.io/Daily-Inspiration/"
REPO_URL = "https://github.com/reedtang666/Daily-Inspiration"


def ensure_dirs(base_dir: Path | str = ".") -> None:
    root = Path(base_dir)
    (root / DATA_DIR).mkdir(parents=True, exist_ok=True)
    (root / ARCHIVE_DIR).mkdir(parents=True, exist_ok=True)


def _is_month_file(path: str) -> bool:
    stem = Path(path).stem
    return len(stem) == 7 and stem[4] == "-" and stem[:4].isdigit() and stem[5:].isdigit()


def load_all_data(base_dir: Path | str = ".") -> dict[str, dict[str, Any]]:
    """Load all monthly data/YYYY-MM.json records sorted ascending by date."""
    ensure_dirs(base_dir)
    data_glob = str(Path(base_dir) / DATA_DIR / "*.json")
    all_records: dict[str, dict[str, Any]] = {}
    for path in sorted(glob.glob(data_glob)):
        if not _is_month_file(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                month_data = json.load(f)
            if isinstance(month_data, dict):
                all_records.update(month_data)
        except Exception as exc:
            print(f"⚠️ 读取数据文件 {path} 失败: {exc}")
    return dict(sorted(all_records.items(), key=lambda x: x[0]))


def _write_json(path: Path, payload: Any, *, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        if compact:
            json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        else:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")


def save_month_data(
    year_month: str,
    month_records: dict[str, dict[str, Any]],
    base_dir: Path | str = ".",
) -> None:
    ensure_dirs(base_dir)
    sorted_records = dict(sorted(month_records.items(), key=lambda x: x[0]))
    file_path = Path(base_dir) / DATA_DIR / f"{year_month}.json"
    _write_json(file_path, sorted_records)


def save_all_data(all_records: dict[str, dict[str, Any]], base_dir: Path | str = ".") -> None:
    grouped: dict[str, dict[str, dict[str, Any]]] = {}
    for dt, rec in all_records.items():
        grouped.setdefault(dt[:7], {})[dt] = rec
    for ym, recs in grouped.items():
        save_month_data(ym, recs, base_dir=base_dir)


def _enrich_record(record: dict[str, Any]) -> dict[str, Any]:
    cal = get_calendar_meta(record["date"])
    return {
        **record,
        "calendar": cal,
    }


def _build_rss_feed(all_records: dict[str, dict[str, Any]], sorted_dates_desc: list[str]) -> str:
    items_xml: list[str] = []
    for dt in sorted_dates_desc[:14]:
        rec = all_records[dt]
        cal = get_calendar_meta(dt)
        parts: list[str] = []

        bing = rec.get("bing") or {}
        if bing.get("url_1080p"):
            b_title = bing.get("title", "必应壁纸")
            parts.append(f'<p><img src="{escape(bing["url_1080p"])}" alt="{escape(b_title)}" /></p>')
            if bing.get("story"):
                parts.append(f"<p><strong>{escape(b_title)}</strong> — {escape(bing['story'])}</p>")

        quote = rec.get("quote") or {}
        if quote.get("english") or quote.get("chinese"):
            parts.append(
                f"<blockquote><strong>{escape(quote.get('english', ''))}</strong><br/>"
                f"{escape(quote.get('chinese', ''))}</blockquote>"
            )

        hitokoto = rec.get("hitokoto") or {}
        if hitokoto.get("content"):
            src = " · ".join(p for p in (hitokoto.get("from_who"), hitokoto.get("from")) if p)
            suffix = f" —— {escape(src)}" if src else ""
            parts.append(f"<p>「{escape(hitokoto['content'])}」{suffix}</p>")

        poem = rec.get("poem") or {}
        if poem.get("title"):
            poem_html = "<br/>".join(escape(line) for line in (poem.get("content") or "").splitlines()[:6])
            parts.append(
                f"<p><strong>《{escape(poem['title'])}》</strong> · 〔{escape(poem.get('dynasty', ''))}〕"
                f"{escape(poem.get('author', ''))}<br/>{poem_html}</p>"
            )

        headline = poem.get("title") or bing.get("title") or "每日灵感"
        title_text = f"{dt} · {cal['lunar_text']} · {headline}"
        pub_dt = datetime.datetime.strptime(dt, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)
        pub_rfc2822 = pub_dt.strftime("%a, %d %b %Y 01:00:00 +0000")

        items_xml.append(
            "    <item>\n"
            f"      <title>{escape(title_text)}</title>\n"
            f"      <link>{escape(f'{SITE_URL}?date={dt}')}</link>\n"
            f'      <guid isPermaLink="false">daily-inspiration-{escape(dt)}</guid>\n'
            f"      <pubDate>{pub_rfc2822}</pubDate>\n"
            f"      <description>{escape(''.join(parts))}</description>\n"
            "    </item>"
        )

    last_build = datetime.datetime.now(datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        "    <title>Daily Inspiration · 每日灵感合集</title>\n"
        f"    <link>{SITE_URL}</link>\n"
        f'    <atom:link href="{SITE_URL}data/feed.xml" rel="self" type="application/rss+xml" />\n'
        "    <description>必应 4K 壁纸 · 每日一句 · 每日一言 · 每日诗词 · 传统历法节气</description>\n"
        "    <language>zh-CN</language>\n"
        f"    <lastBuildDate>{last_build}</lastBuildDate>\n"
        f"    <generator>Daily-Inspiration ({REPO_URL})</generator>\n"
        + "\n".join(items_xml)
        + "\n  </channel>\n"
        "</rss>\n"
    )


def save_api_feeds(all_records: dict[str, dict[str, Any]], base_dir: Path | str = ".") -> dict[str, Any]:
    """Generate data/index.json (manifest + analytics), data/latest.json, and data/feed.xml."""
    ensure_dirs(base_dir)
    data_root = Path(base_dir) / DATA_DIR
    sorted_dates_desc = sorted(all_records.keys(), reverse=True)
    updated_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    months_seen: list[str] = []
    month_counts: dict[str, dict[str, int]] = {}
    poet_counter: Counter[str] = Counter()
    dynasty_counter: Counter[str] = Counter()
    category_counter: Counter[str] = Counter()
    date_entries: list[dict[str, Any]] = []

    total_quotes = 0
    total_hitokoto = 0
    total_poems = 0
    total_bing = 0

    for dt in sorted_dates_desc:
        rec = all_records[dt]
        ym = dt[:7]
        if ym not in month_counts:
            months_seen.append(ym)
            month_counts[ym] = {"days": 0, "quotes": 0, "hitokoto": 0, "poems": 0, "bing": 0}
        month_counts[ym]["days"] += 1

        has_q = bool(rec.get("quote"))
        has_h = bool(rec.get("hitokoto"))
        has_p = bool(rec.get("poem"))
        has_b = bool(rec.get("bing"))

        if has_q:
            total_quotes += 1
            month_counts[ym]["quotes"] += 1
        if has_h:
            total_hitokoto += 1
            month_counts[ym]["hitokoto"] += 1
            cat = (rec["hitokoto"].get("category") or "").strip() or "未分类"
            category_counter[cat] += 1
        if has_p:
            total_poems += 1
            month_counts[ym]["poems"] += 1
            author = (rec["poem"].get("author") or "").strip()
            dynasty = (rec["poem"].get("dynasty") or "").strip()
            if author:
                poet_counter[author] += 1
            if dynasty:
                dynasty_counter[dynasty] += 1
        if has_b:
            total_bing += 1
            month_counts[ym]["bing"] += 1

        cal = get_calendar_meta(dt)
        score = int(has_q) + int(has_h) + int(has_p) + int(has_b)
        date_entries.append(
            {
                "date": dt,
                "month": ym,
                "lunar": cal["lunar_text"],
                "solarTerm": cal["solar_term"],
                "badges": cal["badges"],
                "score": score,
                "hasBing": has_b,
            }
        )

    # Calculate current & longest streak
    sorted_asc = [datetime.date.fromisoformat(d) for d in sorted(all_records.keys())]
    longest_streak = 0
    current_streak = 0
    prev_d: datetime.date | None = None
    run = 0
    for d in sorted_asc:
        if prev_d and (d - prev_d).days == 1:
            run += 1
        else:
            run = 1
        longest_streak = max(longest_streak, run)
        prev_d = d
    current_streak = run

    index_payload = {
        "version": 2,
        "updatedAt": updated_at,
        "latestDate": sorted_dates_desc[0] if sorted_dates_desc else "",
        "oldestDate": sorted_dates_desc[-1] if sorted_dates_desc else "",
        "stats": {
            "totalDays": len(sorted_dates_desc),
            "currentStreak": current_streak,
            "longestStreak": longest_streak,
            "totalQuotes": total_quotes,
            "totalHitokoto": total_hitokoto,
            "totalPoems": total_poems,
            "totalBing": total_bing,
        },
        "months": [
            {"month": ym, **month_counts[ym]}
            for ym in months_seen
        ],
        "insights": {
            "topPoets": [{"name": k, "count": v} for k, v in poet_counter.most_common(12)],
            "dynasties": [{"name": k, "count": v} for k, v in dynasty_counter.most_common(10)],
            "categories": [{"name": k, "count": v} for k, v in category_counter.most_common(12)],
        },
        "dates": date_entries,
    }
    _write_json(data_root / "index.json", index_payload, compact=False)

    if sorted_dates_desc:
        latest_dt = sorted_dates_desc[0]
        latest_payload = {
            "updatedAt": updated_at,
            **_enrich_record(all_records[latest_dt]),
        }
        _write_json(data_root / "latest.json", latest_payload, compact=False)

    rss_xml = _build_rss_feed(all_records, sorted_dates_desc)
    (data_root / "feed.xml").write_text(rss_xml, encoding="utf-8")

    return index_payload
