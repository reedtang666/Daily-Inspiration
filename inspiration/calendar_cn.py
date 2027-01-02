"""Traditional Chinese lunar calendar, 24 solar terms, and festival engine (1900-2100)."""

from __future__ import annotations

import datetime

WEEKDAY_MAP = {
    0: "星期一",
    1: "星期二",
    2: "星期三",
    3: "星期四",
    4: "星期五",
    5: "星期六",
    6: "星期日",
}

LUNAR_INFO = [
    0x04BD8, 0x04AE0, 0x0A570, 0x054D5, 0x0D260, 0x0D950, 0x16554, 0x056A0, 0x09AD0, 0x055D2,
    0x04AE0, 0x0A5B6, 0x0A4D0, 0x0D250, 0x1D255, 0x0B540, 0x0D6A0, 0x0ADA2, 0x095B0, 0x14977,
    0x04970, 0x0A4B0, 0x0B4B5, 0x06A50, 0x06D40, 0x1AB54, 0x02B60, 0x09570, 0x052F2, 0x04970,
    0x06566, 0x0D4A0, 0x0EA50, 0x06E95, 0x05AD0, 0x02B60, 0x186E3, 0x092E0, 0x1C8D7, 0x0C950,
    0x0D4A0, 0x1D8A6, 0x0B550, 0x056A0, 0x1A5B4, 0x025D0, 0x092D0, 0x0D2B2, 0x0A950, 0x0B557,
    0x06CA0, 0x0B550, 0x15355, 0x04DA0, 0x0A5D0, 0x14573, 0x052D0, 0x0A9A8, 0x0E950, 0x06AA0,
    0x0AEA6, 0x0AB50, 0x04B60, 0x0AAE4, 0x0A570, 0x05260, 0x0F263, 0x0D950, 0x05B57, 0x056A0,
    0x096D0, 0x04DD5, 0x04AD0, 0x0A4D0, 0x0D4D4, 0x0D250, 0x0D558, 0x0B540, 0x0B5A0, 0x195A6,
    0x095B0, 0x049B0, 0x0A974, 0x0A4B0, 0x0B27A, 0x06A50, 0x06D40, 0x0AF46, 0x0AB60, 0x09570,
    0x04AF5, 0x04970, 0x064B0, 0x074A3, 0x0EA50, 0x06B58, 0x05AC0, 0x0AB60, 0x096D5, 0x092E0,
    0x0C960, 0x0D954, 0x0D4A0, 0x0DA50, 0x07552, 0x056A0, 0x0ABB7, 0x025D0, 0x092D0, 0x0CAB5,
    0x0A950, 0x0B4A0, 0x0BAA4, 0x0AD50, 0x055D9, 0x04BA0, 0x0A5B0, 0x15176, 0x052B0, 0x0A930,
    0x07954, 0x06AA0, 0x0AD50, 0x05B52, 0x04B60, 0x0A6E6, 0x0A4E0, 0x0D260, 0x0EA65, 0x0D530,
    0x05AA0, 0x076A3, 0x096D0, 0x04AFB, 0x04AD0, 0x0A4D0, 0x1D0B6, 0x0D250, 0x0D520, 0x0DD45,
    0x0B5A0, 0x056D0, 0x055B2, 0x049B0, 0x0A577, 0x0A4B0, 0x0AA50, 0x1B255, 0x06D20, 0x0ADA0,
    0x14B63, 0x09370, 0x049F8, 0x04970, 0x064B0, 0x168A6, 0x0EA50, 0x06AA0, 0x1A6C4, 0x0AAE0,
    0x092E0, 0x0D2E3, 0x0C960, 0x0D557, 0x0D4A0, 0x0DA50, 0x05D55, 0x056A0, 0x0A6D0, 0x055D4,
    0x052D0, 0x0A9B8, 0x0A950, 0x0B4A0, 0x0B6A6, 0x0AD50, 0x055A0, 0x0ABA4, 0x0A5B0, 0x052B0,
    0x0B273, 0x06930, 0x07337, 0x06AA0, 0x0AD50, 0x14B55, 0x04B60, 0x0A570, 0x054E4, 0x0D160,
    0x0E968, 0x0D520, 0x0DAA0, 0x16AA6, 0x056D0, 0x04AE0, 0x0A9D4, 0x0A2D0, 0x0D150, 0x0F252,
    0x0D520,
]

TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DI_ZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
ZODIAC = ["鼠", "牛", "虎", "兔", "龙", "蛇", "马", "羊", "猴", "鸡", "狗", "猪"]
LUNAR_MONTH_NAMES = ["正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "冬", "腊"]
LUNAR_DAY_PREFIX = ["初", "十", "廿", "三"]
LUNAR_DAY_DIGIT = ["十", "一", "二", "三", "四", "五", "六", "七", "八", "九"]

SOLAR_TERMS_C21 = [
    ("小寒", 1, 5.4055), ("大寒", 1, 20.12),
    ("立春", 2, 3.87),   ("雨水", 2, 18.73),
    ("惊蛰", 3, 5.63),   ("春分", 3, 20.646),
    ("清明", 4, 4.81),   ("谷雨", 4, 20.1),
    ("立夏", 5, 5.52),   ("小满", 5, 21.04),
    ("芒种", 6, 5.678),  ("夏至", 6, 21.37),
    ("小暑", 7, 7.108),  ("大暑", 7, 22.83),
    ("立秋", 8, 7.5),    ("处暑", 8, 23.13),
    ("白露", 9, 7.646),  ("秋分", 9, 23.042),
    ("寒露", 10, 8.318), ("霜降", 10, 23.438),
    ("立冬", 11, 7.438), ("小雪", 11, 22.36),
    ("大雪", 12, 7.18),  ("冬至", 12, 21.94),
]

SOLAR_TERM_ADJUST = {
    (2026, "雨水"): -1,
    (2084, "春分"): 1,
    (2008, "小满"): 1,
    (2016, "立秋"): 1,
    (2089, "霜降"): 1,
    (2089, "立冬"): 1,
    (1978, "小雪"): 1,
    (2021, "冬至"): -1,
}

LUNAR_FESTIVALS = {
    (1, 1): "🏮 春节",
    (1, 15): "🏮 元宵节",
    (2, 2): "🐉 龙抬头",
    (5, 5): "🌿 端午节",
    (7, 7): "🌌 七夕节",
    (7, 15): "🕯️ 中元节",
    (8, 15): "🌕 中秋节",
    (9, 9): "🏔️ 重阳节",
    (12, 8): "🥣 腊八节",
    (12, 23): "🍬 北方小年",
    (12, 24): "🍬 南方小年",
}

SOLAR_FESTIVALS = {
    (1, 1): "🎉 元旦",
    (2, 14): "🌹 情人节",
    (3, 8): "🌸 妇女节",
    (5, 1): "🛠️ 劳动节",
    (5, 4): "🌱 青年节",
    (6, 1): "🎈 儿童节",
    (9, 10): "🏫 教师节",
    (10, 1): "🇨🇳 国庆节",
    (10, 24): "💻 程序员节",
}


def _lunar_leap_month(y: int) -> int:
    return LUNAR_INFO[y - 1900] & 0xF


def _lunar_leap_days(y: int) -> int:
    if _lunar_leap_month(y):
        return 30 if (LUNAR_INFO[y - 1900] & 0x10000) else 29
    return 0


def _lunar_month_days(y: int, m: int) -> int:
    return 30 if (LUNAR_INFO[y - 1900] & (0x10000 >> m)) else 29


def _lunar_year_days(y: int) -> int:
    return sum(_lunar_month_days(y, m) for m in range(1, 13)) + _lunar_leap_days(y)


def solar_to_lunar(dt: datetime.date) -> tuple[int, int, int, bool]:
    """Convert Gregorian date to (lunar_year, lunar_month, lunar_day, is_leap)."""
    offset = (dt - datetime.date(1900, 1, 31)).days
    year = 1900
    while year < 2100:
        days = _lunar_year_days(year)
        if offset < days:
            break
        offset -= days
        year += 1

    leap = _lunar_leap_month(year)
    months = []
    for m in range(1, 13):
        months.append((m, False, _lunar_month_days(year, m)))
        if m == leap:
            months.append((m, True, _lunar_leap_days(year)))

    for m, is_leap, days in months:
        if offset < days:
            return year, m, offset + 1, is_leap
        offset -= days
    return year, 12, 1, False


def format_lunar_day(day: int) -> str:
    if day == 10:
        return "初十"
    if day == 20:
        return "二十"
    if day == 30:
        return "三十"
    return LUNAR_DAY_PREFIX[day // 10] + LUNAR_DAY_DIGIT[day % 10]


def get_solar_term(dt: datetime.date) -> str:
    """Return solar term name if dt lands on one, else empty string."""
    if not (2000 <= dt.year <= 2099):
        return ""
    y = dt.year % 100
    for name, m, c in SOLAR_TERMS_C21:
        if m == dt.month:
            leap_cnt = (y - 1) // 4 if m <= 2 else y // 4
            day = int(y * 0.2422 + c) - leap_cnt + SOLAR_TERM_ADJUST.get((dt.year, name), 0)
            if day == dt.day:
                return name
    return ""


def get_calendar_meta(date_str: str) -> dict:
    """Return weekday, lunar text, solar term, and festival badges for YYYY-MM-DD."""
    try:
        dt = datetime.date.fromisoformat(date_str)
    except ValueError:
        return {"weekday": "", "lunar_text": "", "solar_term": "", "badges": []}

    weekday = WEEKDAY_MAP.get(dt.weekday(), "")
    ly, lm, ld, is_leap = solar_to_lunar(dt)

    gan = TIAN_GAN[(ly - 4) % 10]
    zhi = DI_ZHI[(ly - 4) % 12]
    zodiac = ZODIAC[(ly - 4) % 12]
    leap_prefix = "闰" if is_leap else ""
    lunar_month_str = f"{leap_prefix}{LUNAR_MONTH_NAMES[lm - 1]}月"
    lunar_day_str = format_lunar_day(ld)
    lunar_text = f"{gan}{zhi}{zodiac}年 {lunar_month_str}{lunar_day_str}"

    badges: list[str] = []
    term = get_solar_term(dt)
    if term:
        badges.append(f"🌿 {term}")

    next_ly, next_lm, next_ld, next_leap = solar_to_lunar(dt + datetime.timedelta(days=1))
    if not next_leap and (next_lm, next_ld) == (1, 1):
        badges.append("🧨 除夕")
    elif not is_leap and (lm, ld) in LUNAR_FESTIVALS:
        badges.append(LUNAR_FESTIVALS[(lm, ld)])

    if (dt.month, dt.day) in SOLAR_FESTIVALS:
        badges.append(SOLAR_FESTIVALS[(dt.month, dt.day)])

    return {
        "weekday": weekday,
        "lunar_text": lunar_text,
        "solar_term": term,
        "badges": badges,
    }
