import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from inspiration.calendar_cn import get_calendar_meta
from inspiration.fetcher import (
    backfill_missing_quotes,
    build_api_configs,
    call_api,
    parse_bing_response,
    parse_poem_response,
)
from inspiration.renderer import render_daily_card
from inspiration.storage import load_all_data, save_api_feeds, save_month_data


class CalendarTests(unittest.TestCase):
    def test_solar_terms_and_festivals(self):
        solstice = get_calendar_meta("2026-12-22")
        self.assertEqual(solstice["solar_term"], "冬至")
        self.assertIn("🌿 冬至", solstice["badges"])

        eve = get_calendar_meta("2027-02-05")
        self.assertIn("🧨 除夕", eve["badges"])

        spring = get_calendar_meta("2027-02-06")
        self.assertIn("🏮 春节", spring["badges"])
        self.assertIn("丁未羊年", spring["lunar_text"])

        new_year = get_calendar_meta("2027-01-01")
        self.assertIn("🎉 元旦", new_year["badges"])


class FetcherTests(unittest.TestCase):
    def test_parse_bing_builds_clean_1080p_and_4k_urls(self):
        payload = {
            "images": [
                {
                    "urlbase": "/th?id=OHR.TestScene_ZH-CN123",
                    "url": "/th?id=OHR.TestScene_ZH-CN123_1920x1080.jpg&rf=LaDigue",
                    "title": "雪峰晨曦",
                    "copyright": "阿尔卑斯山脉 (© Jane Doe/Getty)",
                }
            ]
        }
        res = parse_bing_response(payload, "2027-01-02")
        self.assertEqual(res["story"], "阿尔卑斯山脉")
        self.assertEqual(res["author"], "© Jane Doe/Getty")
        self.assertEqual(res["url_1080p"], "https://cn.bing.com/th?id=OHR.TestScene_ZH-CN123_1920x1080.jpg")
        self.assertEqual(res["url_4k"], "https://cn.bing.com/th?id=OHR.TestScene_ZH-CN123_UHD.jpg")

    def test_parse_poem_rejects_empty_content(self):
        with self.assertRaises(ValueError):
            parse_poem_response({"data": {"origin": {"content": []}}}, "2027-01-02")

    def test_call_api_deduplicates_with_backoff(self):
        responses = [
            {"hitokoto": "重复的句子", "from": "A", "from_who": "X", "type": "d"},
            {"hitokoto": "全新的句子", "from": "B", "from_who": "Y", "type": "i"},
        ]
        idx = {"i": 0}
        sleeps: list[float] = []

        def fake_get(url, headers=None, timeout=15):
            r = responses[idx["i"]]
            idx["i"] += 1
            return r

        cfg = [c for c in build_api_configs("2027-01-02") if c["key"] == "hitokoto"][0]
        res = call_api(
            cfg,
            seen_hitokoto={"重复的句子"},
            seen_poems=set(),
            get_json_fn=fake_get,
            sleep_fn=sleeps.append,
        )
        self.assertEqual(res["content"], "全新的句子")
        self.assertEqual(res["category"], "诗词")
        self.assertEqual(len(sleeps), 1)

    def test_call_api_retries_and_uses_fallback_url(self):
        called_urls: list[str] = []
        sleeps: list[float] = []

        def fake_get(url, headers=None, timeout=15):
            called_urls.append(url)
            if url.startswith("https://"):
                raise RuntimeError("TLS handshake error")
            return {
                "content": "Keep going.",
                "note": "继续前行。",
                "tts": "https://example.com/a.mp3",
                "fenxiang_img": "https://example.com/a.png",
            }

        cfg = [c for c in build_api_configs("2027-01-02") if c["key"] == "quote"][0]
        res = call_api(cfg, set(), set(), get_json_fn=fake_get, sleep_fn=sleeps.append)
        self.assertEqual(res["english"], "Keep going.")
        self.assertTrue(called_urls[0].startswith("https://"))
        self.assertTrue(called_urls[1].startswith("http://"))
        self.assertEqual(len(sleeps), 1)

    def test_backfill_missing_quotes(self):
        records = {
            "2026-10-28": {"date": "2026-10-28", "quote": None, "bing": None, "hitokoto": None, "poem": None},
            "2026-10-29": {"date": "2026-10-29", "quote": {"english": "Already here", "chinese": "已有"}, "bing": None, "hitokoto": None, "poem": None},
        }

        def fake_get(url, headers=None, timeout=15):
            self.assertIn("date=2026-10-28", url)
            return {"content": "Recovered quote.", "note": "已回填句子。", "tts": "", "fenxiang_img": ""}

        touched = backfill_missing_quotes(records, get_json_fn=fake_get, sleep_fn=lambda _: None)
        self.assertEqual(touched, {"2026-10"})
        self.assertEqual(records["2026-10-28"]["quote"]["english"], "Recovered quote.")


class StorageAndRendererTests(unittest.TestCase):
    def test_feeds_and_long_poem_folding(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            month_records = {
                "2027-01-01": {
                    "date": "2027-01-01",
                    "quote": {"english": "Hello", "chinese": "你好", "tts_url": "", "img_url": ""},
                    "bing": {
                        "title": "雪山",
                        "story": "阿尔卑斯",
                        "author": "© Test",
                        "url_1080p": "https://cn.bing.com/a_1920x1080.jpg",
                        "url_4k": "https://cn.bing.com/a_UHD.jpg",
                    },
                    "hitokoto": {"content": "一叶知秋", "from": "淮南子", "from_who": "", "category": "文学"},
                    "poem": {
                        "title": "长诗测试",
                        "dynasty": "唐代",
                        "author": "李白",
                        "content": "\n".join(f"第{i}句诗。" for i in range(1, 13)),
                        "summary": "第1句诗。",
                        "tags": ["山水"],
                    },
                }
            }
            save_month_data("2027-01", month_records, base_dir=base)
            reloaded = load_all_data(base_dir=base)
            self.assertEqual(list(reloaded.keys()), ["2027-01-01"])

            manifest = save_api_feeds(reloaded, base_dir=base)
            self.assertEqual(manifest["stats"]["totalDays"], 1)
            self.assertEqual(manifest["insights"]["topPoets"][0]["name"], "李白")
            self.assertTrue((base / "data" / "index.json").is_file())
            self.assertTrue((base / "data" / "latest.json").is_file())

            rss = ET.fromstring((base / "data" / "feed.xml").read_text(encoding="utf-8"))
            self.assertEqual(rss.tag, "rss")
            self.assertEqual(len(rss.findall("./channel/item")), 1)

            card = render_daily_card(reloaded["2027-01-01"])
            self.assertIn("<details>", card)
            self.assertIn("🎉 元旦", card)


if __name__ == "__main__":
    unittest.main()
