#!/usr/bin/env python3
"""Build holidays.json (public holidays of all countries and regions) from the open-source `holidays` library.

Only the holiday data is written. If the result looks wrong, the script stops and the published file stays as it is.
"""
import datetime as dt
import json
import pathlib
import re
import sys
import warnings

import holidays

warnings.filterwarnings("ignore")
HERE = pathlib.Path(__file__).parent
OUT = HERE / "holidays.json"
ZH = json.loads((HERE / "names-zh.json").read_text("utf-8"))

# Extra categories that businesses really observe, limited to the names given (None = all of them)
EXTRA = {
    "BR": ("optional", {"Carnival", "Corpus Christi"}),
    "JP": ("bank", None),
    "SE": ("de_facto", None),
    "HK": ("optional", None),
    "IE": ("optional", None),
}
# Shorter names used instead of the library's
RENAME = {
    ("TW", "National Day"): "Double Tenth Day",
    ("TW", "Founding Day of the Republic of China"): "New Year's Day",
}
# A regional holiday counts for the whole country when at least this share of the regions has it
REGION_SHARE = 0.6


def language(cls):
    langs = cls.supported_languages or ()
    return next((x for x in ("en_US", "en_GB") if x in langs), None)


def collect(code, years):
    """{date: (name, is_workday)}"""
    cls = holidays.country_holidays(code)
    lang = language(cls)

    def load(**kw):
        return holidays.country_holidays(code, years=years, language=lang, **kw)

    national = load()
    days = {d: (n, False) for d, n in national.items()}
    for d in getattr(national, "weekend_workdays", None) or ():
        if d.year in years:
            days[d] = ("Make-up workday", True)
    if code in EXTRA:
        category, names = EXTRA[code]
        for d, n in load(categories=(category,)).items():
            if d not in days and (names is None or n in names):
                days[d] = (n, False)
    regions = list(cls.subdivisions or ())
    if len(regions) > 1:
        seen = {}
        for r in regions:
            for d, n in load(subdiv=r).items():
                if d not in days:
                    seen.setdefault(d, []).append(n)
        for d, names in seen.items():
            if len(names) >= REGION_SHARE * len(regions):
                days[d] = (max(sorted(set(names)), key=names.count), False)
    for (c, old), new in RENAME.items():
        if c == code:
            days = {d: (n.replace(old, new), w) for d, (n, w) in days.items()}
    return days


def split_name(raw):
    """English and Chinese name; Chinese is "" when a part has no translation."""
    en, zh = [], []
    for part in raw.split("; "):
        part = part.strip()
        if part.startswith("Day off (substituted from"):
            en.append("Day off (moved from a weekend)")
            zh.append("调休休息")
            continue
        if part == "Make-up workday":
            en.append(part)
            zh.append("调休上班")
            continue
        m = re.match(r"^(.*?)\s*\((observed|estimated|observed, estimated|in lieu)\)$", part)
        base, note = (m.group(1), m.group(2)) if m else (part, "")
        observed = "observed" in note or "in lieu" in note
        alternative = re.match(r"^Alternative holiday for (.*)$", base)
        if alternative:
            base, observed = alternative.group(1), True
        en.append(base + (" (observed)" if observed else ""))
        cn = ZH.get(base, "")
        zh.append(cn + ("（补休）" if cn and observed else ""))
    en = list(dict.fromkeys(en))
    return "; ".join(en), "、".join(dict.fromkeys(zh)) if all(zh) else ""


def build(today):
    years = range(today.year - 1, today.year + 5)
    names, index, countries = [], {}, {}
    for code in sorted(holidays.list_supported_countries(include_aliases=False)):
        out = {}
        for d, (raw, work) in sorted(collect(code, years).items()):
            if d.year not in years:
                continue
            pair = split_name(raw)
            if pair not in index:
                index[pair] = len(names)
                names.append(list(pair))
            out.setdefault(str(d.year), []).append([d.strftime("%m%d"), index[pair]] + ([1] if work else []))
        if out:
            countries[code] = out
    return {"format": 1, "source": f"holidays {holidays.__version__}", "years": [years[0], years[-1]],
            "names": names, "countries": countries}


def check(data, today):
    c, y = data["countries"], str(today.year)
    problems = []
    if len(c) < 240:
        problems.append(f"only {len(c)} countries")
    for code in ("US", "CN", "GB", "DE", "IN", "AE", "SA", "BR", "JP", "KR", "MY", "TH", "VN", "TR", "ZA"):
        n = len(c.get(code, {}).get(y, []))
        if not 5 <= n <= 60:
            problems.append(f"{code} {y}: {n} days")
    for code, ys in c.items():
        for year, days in ys.items():
            if len(days) > 130:
                problems.append(f"{code} {year}: {len(days)} days")
    return problems


def main():
    today = dt.date.today()
    data = build(today)
    problems = check(data, today)
    if problems:
        sys.exit("Not published: " + "; ".join(problems))
    old = json.loads(OUT.read_text("utf-8")) if OUT.exists() else {}
    if {k: v for k, v in old.items() if k != "generated"} == data:
        print("No change")
        return
    data = {"format": data["format"], "generated": today.isoformat(), **{k: v for k, v in data.items() if k != "format"}}
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8")
    print(f"{len(data['countries'])} countries, {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
