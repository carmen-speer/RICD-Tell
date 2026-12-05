"""
Strain test 1, field check (protocols/strain_test_1_protocol.md).

Run after the protocol was committed and before any value is read. It
records only which files exist and which fields and item codes they hold:
no amount, rate or count of dollars is read, printed or written. Its
purpose is to fix the exact sources and item codes the test will use, so
the test script is written against real layouts rather than guessed ones.

What it checks:
  Census     for each fiscal year 2005 to 2024, the state-and-local
             public-use pages and their links; the "state by level/type
             of government" summary file (statetypepu), whose 35-character
             records carry a state code, a level code (2 = state
             government), an item code and an amount. Recorded per year:
             the file's URL and SHA-256, record count, record lengths,
             the level codes present, and every item code present for
             state governments with the number of states reporting it.
             Amounts (positions 9-32) are never parsed.
  BEA        the regional bulk file SAINC.zip: the files inside it, the
             header of the state personal income and population table
             (SAINC1), its line codes and descriptions, and how many
             areas it lists. No value column is read.
  BLS        the public API (version 1, no key): whether one state's
             unemployment-rate series answers, and which period codes it
             returns. No rate is recorded.

Writes data/strain_test_1/field_check.json.

Usage (GitHub Actions only, via strain_test_1_field_check.yml):
    cd src
    python strain_test_1_field_check.py
"""
from __future__ import annotations

import csv
import datetime
import hashlib
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "data" / "strain_test_1"
FIRST_FY, LAST_FY = 2005, 2024
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
TIMEOUT = 120

PAGES = (
    "https://www.census.gov/data/datasets/{y}/econ/local/public-use-datasets.html",
    "https://www.census.gov/data/tables/{y}/econ/gov-finances/summary-tables.html",
)
FALLBACKS = (
    "https://www2.census.gov/govs/local/{yy}statetypepu.zip",
    "https://www2.census.gov/programs-surveys/gov-finances/datasets/{y}/public-use-datasets/{yy}statetypepu.zip",
    "https://www2.census.gov/programs-surveys/gov-finances/datasets/{y}/public-use-datasets/{y}_State_Type_Summary_Detail.zip",
)
HREF = re.compile(r'href="([^"#]+)"', re.I)
FILE_EXT = re.compile(r"\.(zip|txt|xls|xlsx|csv|pdf)$", re.I)

BEA_URL = "https://apps.bea.gov/regional/zip/SAINC.zip"
BLS_URL = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
BLS_PROBE = "LAUST010000000000003"   # Alabama, unemployment rate, not seasonally adjusted


def get(url: str, **kw) -> requests.Response | None:
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, **kw)
    except requests.RequestException as exc:
        print(f"  {url}: {type(exc).__name__}")
        return None
    return r


def absolute(href: str) -> str:
    if href.startswith("//"):
        return "https:" + href
    if href.startswith("/"):
        return "https://www.census.gov" + href
    return href


def census_year(fy: int) -> dict:
    yy = f"{fy % 100:02d}"
    rec: dict = {"pages": {}, "links": [], "statetype file": None}
    links = []
    for p in PAGES:
        url = p.format(y=fy)
        r = get(url)
        rec["pages"][url] = r.status_code if r is not None else "no response"
        if r is not None and r.status_code == 200:
            for h in HREF.findall(r.text):
                h = absolute(h)
                if FILE_EXT.search(h) and h not in links:
                    links.append(h)
    rec["links"] = links
    candidates = [h for h in links if re.search(r"state.?type", h, re.I) and h.lower().endswith((".zip", ".txt"))]
    candidates += [f.format(y=fy, yy=yy) for f in FALLBACKS]
    tried = {}
    for url in candidates:
        r = get(url)
        tried[url] = r.status_code if r is not None else "no response"
        if r is None or r.status_code != 200 or len(r.content) < 1000:
            continue
        body = r.content
        sha = hashlib.sha256(body).hexdigest()
        if url.lower().endswith(".zip"):
            try:
                z = zipfile.ZipFile(io.BytesIO(body))
            except zipfile.BadZipFile:
                tried[url] = "not a zip"
                continue
            names = z.namelist()
            txt = [n for n in names if n.lower().endswith(".txt")]
            if not txt:
                tried[url] = f"zip without a .txt: {names}"
                continue
            raw = z.read(txt[0]).decode("latin-1")
            inner = txt[0]
        else:
            raw, inner, names = body.decode("latin-1"), None, None
        lines = [ln.rstrip("\r\n") for ln in raw.splitlines() if ln.strip()]
        lengths = Counter(len(ln) for ln in lines)
        levels = Counter(ln[2:3] for ln in lines if len(ln) >= 7)
        items = defaultdict(set)
        years = Counter()
        for ln in lines:
            if len(ln) >= 7 and ln[2:3] == "2":
                items[ln[4:7]].add(ln[0:2])
            if len(ln) >= 35:
                years[ln[33:35]] += 1
        rec["statetype file"] = {
            "url": url, "sha256": sha, "zip contents": names, "file read": inner,
            "records": len(lines), "record lengths": dict(lengths.most_common()),
            "level codes (position 3)": dict(levels.most_common()),
            "survey year codes (positions 34-35)": dict(years.most_common()),
            "state codes with level 2": sorted({ln[0:2] for ln in lines if len(ln) >= 7 and ln[2:3] == "2"}),
            "item codes for state governments (number of state codes reporting)":
                {k: len(v) for k, v in sorted(items.items())},
        }
        break
    rec["statetype URLs tried"] = tried
    return rec


def bea() -> dict:
    r = get(BEA_URL)
    if r is None or r.status_code != 200:
        return {"url": BEA_URL, "status": r.status_code if r is not None else "no response"}
    z = zipfile.ZipFile(io.BytesIO(r.content))
    names = z.namelist()
    out = {"url": BEA_URL, "sha256": hashlib.sha256(r.content).hexdigest(), "files": names}
    sainc1 = [n for n in names if re.match(r"SAINC1__ALL_AREAS_.*\.csv$", n, re.I)]
    if not sainc1:
        out["SAINC1"] = "not found"
        return out
    text = z.read(sainc1[0]).decode("latin-1")
    rows = csv.reader(io.StringIO(text))
    header = next(rows)
    out["SAINC1"] = {"file": sainc1[0], "header": header}
    lc = header.index("LineCode") if "LineCode" in header else None
    ds = header.index("Description") if "Description" in header else None
    gf = header.index("GeoFIPS") if "GeoFIPS" in header else None
    lines, areas = {}, set()
    for row in rows:
        if lc is None or len(row) <= max(lc, ds or 0, gf or 0):
            continue
        lines[row[lc]] = row[ds] if ds is not None else ""
        if gf is not None:
            areas.add(row[gf].strip().strip('"'))
    out["SAINC1"]["line codes"] = lines
    out["SAINC1"]["areas listed"] = len(areas)
    return out


def bls() -> dict:
    try:
        r = requests.post(BLS_URL, json={"seriesid": [BLS_PROBE], "startyear": "2004", "endyear": "2013"},
                          headers=HEADERS, timeout=TIMEOUT)
    except requests.RequestException as exc:
        return {"url": BLS_URL, "status": type(exc).__name__}
    out = {"url": BLS_URL, "probe series": BLS_PROBE, "HTTP status": r.status_code}
    try:
        j = r.json()
    except ValueError:
        out["response"] = "not JSON"
        return out
    out["API status"] = j.get("status")
    out["messages"] = j.get("message")
    series = (j.get("Results") or {}).get("series") or []
    if series:
        data = series[0].get("data") or []
        out["data points"] = len(data)
        out["period codes"] = sorted({d.get("period") for d in data})
        out["years"] = sorted({d.get("year") for d in data})
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    result = {
        "note": ("Field check for strain test 1 (protocols/strain_test_1_protocol.md), run after the protocol was "
                 "committed. Files, fields and item codes only: no amount, rate or dollar value was read."),
        "written at (UTC)": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "census, by fiscal year": {},
    }
    for fy in range(FIRST_FY, LAST_FY + 1):
        print(f"Census {fy}")
        result["census, by fiscal year"][str(fy)] = census_year(fy)
    print("BEA")
    result["bea"] = bea()
    print("BLS")
    result["bls"] = bls()
    found = [y for y, v in result["census, by fiscal year"].items() if v["statetype file"]]
    result["summary"] = {
        "census years with a statetype file": found,
        "census years without one": [y for y in result["census, by fiscal year"] if y not in found],
    }
    (OUT / "field_check.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result["summary"], indent=1))


if __name__ == "__main__":
    main()
