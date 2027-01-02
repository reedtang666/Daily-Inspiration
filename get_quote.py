"""CLI entry point for Daily-Inspiration daily collector, archiver, and feed builder."""

from __future__ import annotations

import argparse
import os
import re
import sys

from pathlib import Path
from inspiration.calendar_cn import get_calendar_meta
from inspiration.fetcher import (
    backfill_missing_quotes,
    backfill_recent_bing_wallpapers,
    collect_daily_record,
    get_today_str,
)
from inspiration.renderer import QUOTES_MD_PATH, render_all_views
from inspiration.storage import (
    load_all_data,
    save_all_data,
    save_api_feeds,
    save_month_data,
)


def migrate_from_legacy_quotes_md() -> dict[str, dict]:
    """Extract legacy flat quotes.md entries into monthly data/*.json files."""
    if not os.path.exists(QUOTES_MD_PATH):
        print("⚠️ quotes.md 不存在，跳过迁移")
        return {}

    with open(QUOTES_MD_PATH, "r", encoding="utf-8") as f:
        text = f.read()

    blocks = re.split(r"^## (\d{4}-\d{2}-\d{2}) 每日内容汇总\n", text, flags=re.M)[1:]
    if not blocks:
        print("ℹ️ quotes.md 已是新版格式或不包含旧版汇总块")
        return load_all_data()

    migrated: dict[str, dict] = load_all_data()
    count = 0

    for i in range(0, len(blocks), 2):
        dt = blocks[i].strip()
        body = blocks[i + 1]
        rec = migrated.get(
            dt, {"date": dt, "quote": None, "bing": None, "hitokoto": None, "poem": None}
        )

        m_quote = re.search(
            r"### 📚 每日一句\n- 英文：(.*?)\n- 中文翻译：(.*?)\n- 英文播放：\[点击收听\]\((.*?)\)\n- 分享图片：!\[每日一句\]\((.*?)\)",
            body,
            re.S,
        )
        if m_quote:
            rec["quote"] = {
                "english": m_quote.group(1).strip(),
                "chinese": m_quote.group(2).strip(),
                "tts_url": m_quote.group(3).strip(),
                "img_url": m_quote.group(4).strip(),
            }

        m_hitokoto = re.search(r"### 💬 每日一言\n> (.*?)(?=\n\n### |\n*$)", body, re.S)
        if m_hitokoto:
            existing_h = rec.get("hitokoto") or {}
            rec["hitokoto"] = {
                "content": m_hitokoto.group(1).strip(),
                "from": existing_h.get("from", ""),
                "from_who": existing_h.get("from_who", ""),
                "category": existing_h.get("category", ""),
            }

        m_poem = re.search(
            r"### 📜 每日诗词\n- 标题：(.*?)\n- 朝代/作者：(.*?) · (.*?)\n- 内容：\n```\n(.*?)\n```",
            body,
            re.S,
        )
        if m_poem:
            existing_p = rec.get("poem") or {}
            rec["poem"] = {
                "title": m_poem.group(1).strip(),
                "dynasty": m_poem.group(2).strip(),
                "author": m_poem.group(3).strip(),
                "content": m_poem.group(4).strip(),
                "summary": existing_p.get("summary", ""),
                "tags": existing_p.get("tags", []),
            }

        migrated[dt] = rec
        count += 1

    save_all_data(migrated)
    print(f"✅ 成功从旧版 quotes.md 迁移 {count} 天的历史数据到 data/*.json")
    return dict(sorted(migrated.items(), key=lambda x: x[0]))


def main() -> None:
    os.chdir(Path(__file__).resolve().parent)
    parser = argparse.ArgumentParser(description="Daily Inspiration 每日灵感采集与归档工具")
    parser.add_argument("--date", help="指定采集或补抓日期 (YYYY-MM-DD, Asia/Shanghai)")
    parser.add_argument(
        "--migrate",
        action="store_true",
        help="将旧版 quotes.md 历史数据迁移到 data/*.json 并重新生成所有归档与看板",
    )
    parser.add_argument(
        "--render-only",
        action="store_true",
        help="仅根据现有 data/*.json 重新渲染 Markdown、JSON 索引与 RSS（不调用 API）",
    )
    parser.add_argument(
        "--backfill-quotes",
        action="store_true",
        help="按日期尝试回填所有缺失每日一句的历史记录",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅测试采集，不写盘",
    )
    args = parser.parse_args()

    if args.migrate:
        all_records = migrate_from_legacy_quotes_md()
        save_api_feeds(all_records)
        render_all_views(all_records)
        print("🎉 历史数据迁移、归档、JSON 索引与 RSS 渲染全部完成！")
        return

    all_records = load_all_data()

    if args.render_only:
        save_api_feeds(all_records)
        render_all_views(all_records)
        print("🎉 所有 Markdown 视图、JSON 索引与 RSS 已重新生成！")
        return

    if args.backfill_quotes:
        touched_months = backfill_missing_quotes(all_records)
        for ym in touched_months:
            m_recs = {dt: rec for dt, rec in all_records.items() if dt.startswith(ym)}
            save_month_data(ym, m_recs)
        save_api_feeds(all_records)
        render_all_views(all_records)
        print(f"🎉 回填完成，共更新 {len(touched_months)} 个月份的数据与全部视图！")
        return

    target_date = (args.date or "").strip() or get_today_str()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", target_date):
        print(f"❌ 非法日期格式: {target_date}（应为 YYYY-MM-DD）", file=sys.stderr)
        sys.exit(1)

    print(f"📢 开始采集 {target_date} 每日灵感内容...")
    today_record = collect_daily_record(target_date, all_records)

    if args.dry_run:
        ok = sum(1 for k in ("quote", "bing", "hitokoto", "poem") if today_record.get(k))
        print(f"🧪 Dry run 完成：{target_date} 成功获取 {ok}/4 项内容（未写入文件）")
        return

    existing_today = all_records.get(target_date, {})
    merged_record = {
        "date": target_date,
        "quote": today_record.get("quote") or existing_today.get("quote"),
        "bing": today_record.get("bing") or existing_today.get("bing"),
        "hitokoto": today_record.get("hitokoto") or existing_today.get("hitokoto"),
        "poem": today_record.get("poem") or existing_today.get("poem"),
    }
    all_records[target_date] = merged_record

    touched_months = {target_date[:7]}
    touched_months |= backfill_recent_bing_wallpapers(all_records)

    for ym in touched_months:
        m_recs = {dt: rec for dt, rec in all_records.items() if dt.startswith(ym)}
        save_month_data(ym, m_recs)

    save_api_feeds(all_records)
    render_all_views(all_records)

    success_cnt = sum(
        1 for k in ("quote", "bing", "hitokoto", "poem") if merged_record.get(k) is not None
    )
    print(f"✅ 所有操作完成！{target_date} 成功记录 {success_cnt}/4 个接口内容")


if __name__ == "__main__":
    main()
