"""HTTP fetching, API parsing, deduplication, and historical backfill."""

from __future__ import annotations

import datetime
import json
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any
from zoneinfo import ZoneInfo

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None  # type: ignore[assignment]

TIMEZONE = ZoneInfo("Asia/Shanghai")

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}

HITOKOTO_TYPE_MAP = {
    "a": "动画",
    "b": "漫画",
    "c": "游戏",
    "d": "文学",
    "e": "原创",
    "f": "网络",
    "g": "其他",
    "h": "影视",
    "i": "诗词",
    "j": "网易云",
    "k": "哲学",
    "l": "机灵",
}


def get_today_str() -> str:
    """Return current date in Asia/Shanghai as YYYY-MM-DD."""
    return datetime.datetime.now(TIMEZONE).strftime("%Y-%m-%d")


def http_get_json(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 15,
    verify_ssl: bool = True,
) -> dict[str, Any]:
    """Fetch JSON over HTTP/HTTPS with SSL verification enabled by default."""
    req_headers = {**DEFAULT_HEADERS, **(headers or {})}

    if requests is not None:
        response = requests.get(
            url,
            headers=req_headers,
            timeout=timeout,
            verify=verify_ssl,
            allow_redirects=True,
        )
        response.raise_for_status()
        response.encoding = response.apparent_encoding or "utf-8"
        return response.json()

    ctx = ssl.create_default_context() if verify_ssl else ssl._create_unverified_context()
    req = urllib.request.Request(url, headers=req_headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)


def parse_quote_response(res: dict[str, Any], target_date: str) -> dict[str, Any]:
    english = (res.get("content") or "").strip()
    chinese = (res.get("note") or "").strip()
    if not english and not chinese:
        raise ValueError("每日一句返回内容为空")
    return {
        "type": "每日一句",
        "english": english,
        "chinese": chinese,
        "tts_url": (res.get("tts") or "").strip(),
        "img_url": (res.get("fenxiang_img") or "").strip(),
        "date": target_date,
    }


def parse_bing_response(res: dict[str, Any], target_date: str = "") -> dict[str, Any]:
    images = res.get("images") or []
    if not images:
        raise ValueError("必应壁纸返回空列表")
    img_info = images[0]
    url_path = (img_info.get("url") or "").strip()
    urlbase = (img_info.get("urlbase") or "").strip()
    full_copyright = (img_info.get("copyright") or "").strip()
    title = (img_info.get("title") or "").strip() or "今日必应壁纸"

    story = full_copyright
    author = ""
    m = re.match(r"^(.*?)\s*[\(（](©.*?)[\)）]\s*$", full_copyright)
    if m:
        story = m.group(1).strip()
        author = m.group(2).strip()

    if urlbase.startswith("/"):
        url_1080p = f"https://cn.bing.com{urlbase}_1920x1080.jpg"
        url_4k = f"https://cn.bing.com{urlbase}_UHD.jpg"
    else:
        clean_path = url_path.split("&")[0] if "&" in url_path else url_path
        url_1080p = f"https://cn.bing.com{clean_path}" if clean_path.startswith("/") else clean_path
        url_4k = url_1080p

    return {
        "type": "必应壁纸",
        "title": title,
        "story": story,
        "author": author,
        "copyright": full_copyright,
        "url_1080p": url_1080p,
        "url_4k": url_4k,
        "date": target_date or get_today_str(),
    }


def parse_hitokoto_response(res: dict[str, Any], target_date: str) -> dict[str, Any]:
    content = (res.get("hitokoto") or "").strip()
    if not content:
        raise ValueError("每日一言正文为空")
    return {
        "type": "每日一言",
        "content": content,
        "from": (res.get("from") or "").strip(),
        "from_who": (res.get("from_who") or "").strip(),
        "category": HITOKOTO_TYPE_MAP.get(res.get("type", ""), ""),
        "date": target_date,
    }


def parse_poem_response(res: dict[str, Any], target_date: str = "") -> dict[str, Any]:
    data = res.get("data") or {}
    origin = data.get("origin") or {}
    raw_lines = origin.get("content") or []
    content = "\n".join(str(line).strip() for line in raw_lines if line).strip()
    if not content:
        raise ValueError("诗词正文为空")

    return {
        "type": "每日诗词",
        "title": (origin.get("title") or "无题").strip(),
        "dynasty": (origin.get("dynasty") or "古诗").strip(),
        "author": (origin.get("author") or "佚名").strip(),
        "content": content,
        "summary": (data.get("content") or "").strip(),
        "tags": [str(t).strip() for t in (data.get("matchTags") or []) if t],
        "date": target_date or get_today_str(),
    }


def fetch_jinrishici_token(
    get_json_fn=http_get_json,
) -> str:
    """Fetch a session token from Jinrishici so recommendation history is respected."""
    try:
        res = get_json_fn("https://v2.jinrishici.com/token", headers=DEFAULT_HEADERS, timeout=10)
        return (res.get("data") or "").strip()
    except Exception:
        return ""


def build_api_configs(target_date: str, poem_token: str = "") -> list[dict[str, Any]]:
    """Build API configs for a specific YYYY-MM-DD date."""
    quote_url = f"https://open.iciba.com/dsapi/?date={urllib.parse.quote(target_date)}"
    poem_headers = dict(DEFAULT_HEADERS)
    if poem_token:
        poem_headers["X-User-Token"] = poem_token

    configs: list[dict[str, Any]] = [
        {
            "name": "每日一句",
            "key": "quote",
            "url": quote_url,
            "fallback_urls": [f"http://open.iciba.com/dsapi/?date={urllib.parse.quote(target_date)}"],
            "retry_count": 3,
            "dedup": False,
            "headers": dict(DEFAULT_HEADERS),
            "parser": lambda res: parse_quote_response(res, target_date),
        },
    ]

    # Bing HPImageArchive idx=0 always returns today's image; avoid mislabeling on historical backfills
    if target_date == get_today_str():
        configs.append(
            {
                "name": "必应壁纸",
                "key": "bing",
                "url": "https://cn.bing.com/HPImageArchive.aspx?format=js&idx=0&n=1&mkt=zh-CN",
                "fallback_urls": [],
                "retry_count": 3,
                "dedup": False,
                "headers": dict(DEFAULT_HEADERS),
                "parser": lambda res: parse_bing_response(res, target_date),
            }
        )

    configs.extend(
        [
            {
                "name": "每日一言",
                "key": "hitokoto",
                "url": "https://v1.hitokoto.cn/",
                "fallback_urls": [],
                "retry_count": 3,
                "dedup": True,
                "max_dedup_attempts": 6,
                "headers": dict(DEFAULT_HEADERS),
                "parser": lambda res: parse_hitokoto_response(res, target_date),
            },
            {
                "name": "每日诗词",
                "key": "poem",
                "url": "https://v2.jinrishici.com/one.json",
                "fallback_urls": [],
                "retry_count": 3,
                "dedup": True,
                "max_dedup_attempts": 8,
                "headers": poem_headers,
                "parser": lambda res: parse_poem_response(res, target_date),
            },
        ]
    )
    return configs


def build_seen_sets(all_records: dict[str, dict], exclude_date: str = "") -> tuple[set[str], set[str]]:
    """Build seen Hitokoto contents and Poem title+author keys for deduplication."""
    seen_hitokoto: set[str] = set()
    seen_poems: set[str] = set()
    for dt, rec in all_records.items():
        if dt == exclude_date:
            continue
        h = rec.get("hitokoto")
        if h and h.get("content"):
            seen_hitokoto.add(h["content"].strip())
        p = rec.get("poem")
        if p and p.get("title"):
            seen_poems.add(f"{p.get('title', '')}_{p.get('author', '')}")
    return seen_hitokoto, seen_poems


def call_api(
    api_config: dict[str, Any],
    seen_hitokoto: set[str],
    seen_poems: set[str],
    *,
    get_json_fn=http_get_json,
    sleep_fn=time.sleep,
) -> dict[str, Any] | None:
    """Call an API with exponential backoff, fallback URLs, and history deduplication."""
    api_name = api_config["name"]
    api_key = api_config["key"]
    urls = [api_config["url"], *(api_config.get("fallback_urls") or [])]
    headers = api_config.get("headers") or DEFAULT_HEADERS
    parser = api_config["parser"]
    max_retries = int(api_config.get("retry_count", 3))
    enable_dedup = bool(api_config.get("dedup", False))
    max_dedup_attempts = int(api_config.get("max_dedup_attempts", 6)) if enable_dedup else 1

    last_valid_result: dict[str, Any] | None = None

    for dedup_attempt in range(1, max_dedup_attempts + 1):
        fetched_this_round = False

        for retry in range(1, max_retries + 1):
            url = urls[min(retry - 1, len(urls) - 1)]
            try:
                data = get_json_fn(url, headers=headers, timeout=15)
                result = parser(data)
                last_valid_result = result
                fetched_this_round = True

                if enable_dedup and dedup_attempt < max_dedup_attempts:
                    if api_key == "hitokoto" and result.get("content") in seen_hitokoto:
                        print(f"🔄 {api_name} 抽中历史重复内容，退避重抽 ({dedup_attempt}/{max_dedup_attempts - 1})...")
                        sleep_fn(0.8)
                        break
                    if api_key == "poem":
                        poem_id = f"{result.get('title', '')}_{result.get('author', '')}"
                        if poem_id in seen_poems:
                            print(f"🔄 {api_name}《{result.get('title')}》已收录过，退避重抽 ({dedup_attempt}/{max_dedup_attempts - 1})...")
                            sleep_fn(0.8)
                            break

                print(f"✅ {api_name} 调用成功")
                return result
            except Exception as exc:
                error_msg = str(exc)[:80]
                if retry < max_retries:
                    delay = min(1.5 * (2 ** (retry - 1)), 8.0)
                    print(f"❌ {api_name} 调用失败（第 {retry} 次）：{error_msg}，{delay:.1f}s 后重试...")
                    sleep_fn(delay)
                else:
                    print(f"❌ {api_name} 重试 {max_retries} 次后仍失败：{error_msg}")
                    return last_valid_result

        if not fetched_this_round:
            break

    if last_valid_result:
        print(f"✅ {api_name} 调用成功（使用兜底结果）")
    return last_valid_result


def collect_daily_record(
    target_date: str,
    all_records: dict[str, dict],
    *,
    get_json_fn=http_get_json,
    sleep_fn=time.sleep,
) -> dict[str, Any]:
    """Collect all 4 daily API items for target_date."""
    seen_hitokoto, seen_poems = build_seen_sets(all_records, exclude_date=target_date)
    poem_token = fetch_jinrishici_token(get_json_fn=get_json_fn)
    configs = build_api_configs(target_date, poem_token=poem_token)
    record: dict[str, Any] = {
        "date": target_date,
        "quote": None,
        "bing": None,
        "hitokoto": None,
        "poem": None,
    }

    for api in configs:
        res = call_api(
            api,
            seen_hitokoto,
            seen_poems,
            get_json_fn=get_json_fn,
            sleep_fn=sleep_fn,
        )
        if res:
            record[api["key"]] = {k: v for k, v in res.items() if k not in ("type", "date")}

    return record


def backfill_recent_bing_wallpapers(
    all_records: dict[str, dict],
    *,
    get_json_fn=http_get_json,
) -> set[str]:
    """Backfill missing Bing 4K wallpapers for up to the past ~15 days."""
    updated_months: set[str] = set()
    for idx in (0, 7):
        url = f"https://cn.bing.com/HPImageArchive.aspx?format=js&idx={idx}&n=8&mkt=zh-CN"
        try:
            data = get_json_fn(url, headers=DEFAULT_HEADERS, timeout=15)
            for img in data.get("images") or []:
                enddate = img.get("enddate", "")
                if len(enddate) == 8:
                    dt_str = f"{enddate[:4]}-{enddate[4:6]}-{enddate[6:8]}"
                    if dt_str in all_records and not all_records[dt_str].get("bing"):
                        parsed = parse_bing_response({"images": [img]}, dt_str)
                        all_records[dt_str]["bing"] = {
                            k: v for k, v in parsed.items() if k not in ("type", "date")
                        }
                        updated_months.add(dt_str[:7])
        except Exception as exc:
            print(f"⚠️ 回填必应近期壁纸 (idx={idx}) 跳过: {str(exc)[:60]}")

    if updated_months:
        print(f"🌄 已自动补全必应 4K 壁纸，涉及月份: {', '.join(sorted(updated_months))}")
    return updated_months


def backfill_missing_quotes(
    all_records: dict[str, dict],
    *,
    get_json_fn=http_get_json,
    sleep_fn=time.sleep,
) -> set[str]:
    """Backfill any historical dates missing daily English quote via iciba ?date=YYYY-MM-DD."""
    missing_dates = sorted(dt for dt, rec in all_records.items() if not rec.get("quote"))
    updated_months: set[str] = set()
    if not missing_dates:
        return updated_months

    print(f"🔍 发现 {len(missing_dates)} 天缺失每日一句，开始尝试按日期回填...")
    for dt in missing_dates:
        filled = False
        for scheme in ("https", "http"):
            url = f"{scheme}://open.iciba.com/dsapi/?date={urllib.parse.quote(dt)}"
            try:
                raw = get_json_fn(url, headers=DEFAULT_HEADERS, timeout=15)
                parsed = parse_quote_response(raw, dt)
                all_records[dt]["quote"] = {
                    k: v for k, v in parsed.items() if k not in ("type", "date")
                }
                updated_months.add(dt[:7])
                print(f"  ✅ 回填成功: {dt}")
                filled = True
                break
            except Exception as exc:
                print(f"  ⚠️ 回填 {dt} ({scheme}) 失败: {str(exc)[:50]}")
        if not filled:
            print(f"  ❌ 未能回填 {dt}")
        sleep_fn(0.4)

    return updated_months
