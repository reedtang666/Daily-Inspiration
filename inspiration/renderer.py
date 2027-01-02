"""Markdown renderer for archives/YYYY-MM.md, quotes.md, and README.md board."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from inspiration.calendar_cn import get_calendar_meta
from inspiration.storage import ARCHIVE_DIR, SITE_URL, ensure_dirs

QUOTES_MD_PATH = "quotes.md"
README_MD_PATH = "README.md"


def render_daily_card(record: dict[str, Any], heading_level: str = "##") -> str:
    """Render a single day's inspiration record as Markdown."""
    dt = record["date"]
    cal = get_calendar_meta(dt)
    weekday = cal["weekday"]
    lunar_text = cal["lunar_text"]
    badges = cal["badges"]

    meta_parts = [p for p in (weekday, lunar_text) if p]
    title_suffix = f" · {' · '.join(meta_parts)}" if meta_parts else ""
    badge_suffix = " &nbsp;" + " ".join(f"`{b}`" for b in badges) if badges else ""
    sub_heading = "#" + heading_level

    lines = [f"{heading_level} 🗓️ {dt}{title_suffix}{badge_suffix}", ""]

    quote = record.get("quote")
    bing = record.get("bing")
    hitokoto = record.get("hitokoto")
    poem = record.get("poem")

    if not quote and not bing and not hitokoto and not poem:
        lines.append("> ⚠️ 今日暂无数据（接口调用失败）")
        lines.append("")
        return "\n".join(lines)

    if bing and bing.get("url_1080p"):
        b_title = bing.get("title", "今日必应壁纸")
        b_story = bing.get("story") or bing.get("copyright", "")
        b_author = bing.get("author", "")
        u_1080 = bing.get("url_1080p", "")
        u_4k = bing.get("url_4k") or u_1080

        lines.extend(
            [
                f"{sub_heading} 🌄 必应每日壁纸",
                "",
                "<table>",
                "<tr>",
                '<td width="55%" align="center" valign="middle">',
                f'<img src="{u_1080}" alt="{b_title} ({dt})" width="420" />',
                "</td>",
                '<td width="45%" valign="middle">',
                "",
                f"**📍 {b_title}**",
                "",
            ]
        )
        if b_story:
            lines.extend([f"> {b_story}", ""])
        if b_author:
            lines.extend([f"📷 *{b_author}*", ""])
        lines.extend(
            [
                f"[🖼️ 1080P 高清壁纸]({u_1080}) &nbsp;｜&nbsp; [💎 4K 原图 (UHD)]({u_4k})",
                "",
                "</td>",
                "</tr>",
                "</table>",
                "",
            ]
        )

    if quote:
        eng = quote.get("english", "")
        chn = quote.get("chinese", "")
        tts = quote.get("tts_url", "")
        img = quote.get("img_url", "")

        lines.extend(
            [
                f"{sub_heading} 📚 每日一句",
                "",
                "<table>",
                "<tr>",
                '<td width="65%" valign="middle">',
                "",
                f"> **{eng}**",
                ">",
                f"> {chn}",
                "",
            ]
        )
        action_links = []
        if tts:
            action_links.append(f"[🎧 点击收听原声]({tts})")
        if img:
            action_links.append(f"[🖼️ 查看高清日签]({img})")
        if action_links:
            lines.extend([" &nbsp;｜&nbsp; ".join(action_links), ""])
        lines.append("</td>")
        if img:
            lines.extend(
                [
                    '<td width="35%" align="center" valign="middle">',
                    f'<img src="{img}" alt="每日一句 ({dt})" width="240" />',
                    "</td>",
                ]
            )
        lines.extend(["</tr>", "</table>", ""])

    if hitokoto:
        content = hitokoto.get("content", "")
        source = hitokoto.get("from", "")
        author = hitokoto.get("from_who", "")
        category = hitokoto.get("category", "")

        cat_badge = f" `{category}`" if category else ""
        lines.extend([f"{sub_heading} 💬 每日一言{cat_badge}", "", f"> 「 {content} 」"])

        if source or author:
            sign_parts = []
            if author:
                sign_parts.append(author)
            if source:
                sign_parts.append(f"《{source}》")
            lines.extend([">", f'> <p align="right">—— {" · ".join(sign_parts)}</p>'])
        lines.append("")

    if poem:
        title = poem.get("title", "")
        dynasty = poem.get("dynasty", "")
        author = poem.get("author", "")
        content = poem.get("content", "")
        summary = poem.get("summary", "")
        tags = poem.get("tags") or []

        tag_str = " ".join(f"`#{t}`" for t in tags) if tags else ""
        tag_suffix = f" &nbsp;{tag_str}" if tag_str else ""

        lines.extend(
            [
                f"{sub_heading} 📜 每日诗词{tag_suffix}",
                "",
                f"**《{title}》** · 〔{dynasty}〕{author}",
                "",
            ]
        )

        if summary:
            lines.extend([f"✨ **名句摘录**：「 *{summary}* 」", ""])

        poem_lines = [line.strip() for line in content.splitlines() if line.strip()]
        if len(poem_lines) <= 10:
            for pl in poem_lines:
                lines.append(f"> {pl}  ")
            lines.append("")
        else:
            for pl in poem_lines[:6]:
                lines.append(f"> {pl}  ")
            lines.append("")
            rest_lines = poem_lines[6:]
            lines.extend(
                [
                    f"<details><summary>📖 展开阅读余下 {len(rest_lines)} 句（全诗共 {len(poem_lines)} 句）</summary>",
                    "",
                ]
            )
            for pl in rest_lines:
                lines.append(f"> {pl}  ")
            lines.extend(["", "</details>", ""])

    return "\n".join(lines)


def build_archive_summary_table(all_records: dict[str, dict], link_prefix: str = "archives/") -> str:
    grouped: dict[str, list[dict]] = {}
    for dt, rec in all_records.items():
        grouped.setdefault(dt[:7], []).append(rec)

    lines = [
        "| 月份 | 收录天数 | 每日一句 | 每日一言 | 每日诗词 | 必应壁纸 | 归档直达 |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for ym in sorted(grouped.keys(), reverse=True):
        recs = grouped[ym]
        days_cnt = len(recs)
        q_cnt = sum(1 for r in recs if r.get("quote"))
        h_cnt = sum(1 for r in recs if r.get("hitokoto"))
        p_cnt = sum(1 for r in recs if r.get("poem"))
        b_cnt = sum(1 for r in recs if r.get("bing"))
        lines.append(
            f"| **{ym}** | {days_cnt} 天 | {q_cnt} 篇 | {h_cnt} 条 | {p_cnt} 首 | {b_cnt} 张 | [📂 查看 {ym} 归档]({link_prefix}{ym}.md) |"
        )
    return "\n".join(lines)


def render_monthly_archive_file(
    year_month: str,
    month_records: dict[str, dict],
    base_dir: Path | str = ".",
) -> None:
    ensure_dirs(base_dir)
    recs_desc = [month_records[dt] for dt in sorted(month_records.keys(), reverse=True)]
    days_cnt = len(recs_desc)
    q_cnt = sum(1 for r in recs_desc if r.get("quote"))
    h_cnt = sum(1 for r in recs_desc if r.get("hitokoto"))
    p_cnt = sum(1 for r in recs_desc if r.get("poem"))
    b_cnt = sum(1 for r in recs_desc if r.get("bing"))

    lines = [
        f"# 🗓️ {year_month} 每日灵感归档",
        "",
        f"> [🌐 在线灵感站]({SITE_URL}) &nbsp;｜&nbsp; [⬅️ 返回仓库首页](../README.md) &nbsp;｜&nbsp; [📖 返回当月精选合集](../quotes.md)",
        "",
        f"本月共打卡 **{days_cnt}** 天，累计收录每日一句 **{q_cnt}** 篇、每日一言 **{h_cnt}** 条、每日诗词 **{p_cnt}** 首、必应壁纸 **{b_cnt}** 张。",
        "",
        "---",
        "",
    ]

    for idx, rec in enumerate(recs_desc):
        lines.append(render_daily_card(rec, heading_level="##"))
        if idx < len(recs_desc) - 1:
            lines.extend(["---", ""])

    archive_path = Path(base_dir) / ARCHIVE_DIR / f"{year_month}.md"
    archive_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def render_quotes_md(all_records: dict[str, dict], base_dir: Path | str = ".") -> None:
    if not all_records:
        return

    latest_date = max(all_records.keys())
    current_ym = latest_date[:7]
    total_days = len(all_records)
    total_quotes = sum(1 for r in all_records.values() if r.get("quote"))
    total_hitokoto = sum(1 for r in all_records.values() if r.get("hitokoto"))
    total_poems = sum(1 for r in all_records.values() if r.get("poem"))
    total_bing = sum(1 for r in all_records.values() if r.get("bing"))

    current_month_records = [
        rec
        for dt, rec in sorted(all_records.items(), key=lambda x: x[0], reverse=True)
        if dt.startswith(current_ym)
    ]

    lines = [
        "# ✨ 每日灵感合集（Daily Inspiration）",
        "",
        f"> 🌐 在线网页版（支持音频播放、全库搜索、热力图）：{SITE_URL}  ",
        "> ⏰ 自动更新于 GitHub Actions（北京时间每天 08:23 执行）  ",
        f"> 📊 累计打卡 **{total_days}** 天 · 每日一句 **{total_quotes}** 篇 · 每日一言 **{total_hitokoto}** 条 · 每日诗词 **{total_poems}** 首 · 必应壁纸 **{total_bing}** 张  ",
        "> 💡 为保证最佳阅读体验，本页仅展示**当月最新内容（按日期倒序）**，历史月份请通过下方归档表查阅。",
        "",
        "## 🗂️ 历史月度归档索引",
        "",
        build_archive_summary_table(all_records, link_prefix="archives/"),
        "",
        "---",
        "",
        f"## 📅 {current_ym} 当月灵感记录（共 {len(current_month_records)} 天）",
        "",
    ]

    for idx, rec in enumerate(current_month_records):
        lines.append(render_daily_card(rec, heading_level="###"))
        if idx < len(current_month_records) - 1:
            lines.extend(["---", ""])

    (Path(base_dir) / QUOTES_MD_PATH).write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def update_readme(all_records: dict[str, dict], base_dir: Path | str = ".") -> None:
    readme_path = Path(base_dir) / README_MD_PATH
    if not all_records or not readme_path.exists():
        return

    latest_date = max(all_records.keys())
    latest_rec = all_records[latest_date]
    total_days = len(all_records)
    total_poems = sum(1 for r in all_records.values() if r.get("poem"))
    cal = get_calendar_meta(latest_date)
    lunar_badge_text = cal["lunar_text"].replace(" ", "_").replace("-", "--")

    board_lines = [
        "<!-- TODAY_BOARD_START -->",
        '<div align="center">',
        "",
        f"![累计打卡](https://img.shields.io/badge/累计打卡-{total_days}_天-1c1917?style=flat-square&logo=github) "
        f"![收录诗词](https://img.shields.io/badge/收录诗词-{total_poems}_首-1c1917?style=flat-square&logo=bookstack) "
        f"![农历岁次](https://img.shields.io/badge/岁次-{lunar_badge_text}-292524?style=flat-square) "
        f"![最近更新](https://img.shields.io/badge/最近更新-{latest_date.replace('-', '--')}-991b1b?style=flat-square)",
        "",
        f"**[🌐 在线灵感站]({SITE_URL})** &nbsp;·&nbsp; "
        "**[🌟 今日看板](#-今日灵感看板)** &nbsp;·&nbsp; "
        "**[📅 当月合集](quotes.md)** &nbsp;·&nbsp; "
        "**[🗂️ 历史归档](#️-历史月度归档)** &nbsp;·&nbsp; "
        f"**[📡 JSON API]({SITE_URL}data/latest.json)** &nbsp;·&nbsp; "
        f"**[📰 RSS 订阅]({SITE_URL}data/feed.xml)**",
        "",
        "</div>",
        "",
        "---",
        "",
        "## 🌟 今日灵感看板",
        "",
        render_daily_card(latest_rec, heading_level="###").rstrip(),
        "",
        "---",
        "",
        "## 🗂️ 历史月度归档",
        "",
        f"> 🌐 推荐直接访问 **[在线灵感站]({SITE_URL})**（支持英文原声播放、403+ 天全文搜索、随机抽签与数据热力图）；完整结构化数据存储于 [`data/`](data/)，按月归档存储于 [`archives/`](archives/)。",
        "",
        build_archive_summary_table(all_records, link_prefix="archives/"),
        "<!-- TODAY_BOARD_END -->",
    ]
    board_block = "\n".join(board_lines)

    readme_text = readme_path.read_text(encoding="utf-8")
    if "<!-- TODAY_BOARD_START -->" in readme_text and "<!-- TODAY_BOARD_END -->" in readme_text:
        pattern = re.compile(r"<!-- TODAY_BOARD_START -->.*?<!-- TODAY_BOARD_END -->", re.S)
        new_readme = pattern.sub(board_block, readme_text)
    else:
        target = "## ✨ 核心功能"
        if target in readme_text:
            new_readme = readme_text.replace(target, f"{board_block}\n\n{target}", 1)
        else:
            new_readme = readme_text + "\n\n" + board_block + "\n"

    readme_path.write_text(new_readme, encoding="utf-8")


def render_all_views(all_records: dict[str, dict], base_dir: Path | str = ".") -> None:
    grouped: dict[str, dict[str, dict]] = {}
    for dt, rec in all_records.items():
        grouped.setdefault(dt[:7], {})[dt] = rec

    for ym, m_recs in sorted(grouped.items()):
        render_monthly_archive_file(ym, m_recs, base_dir=base_dir)

    render_quotes_md(all_records, base_dir=base_dir)
    update_readme(all_records, base_dir=base_dir)
