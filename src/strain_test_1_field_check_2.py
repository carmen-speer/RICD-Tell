"""
Strain test 1, field check 2 (protocols/strain_test_1_protocol.md).

The first field check (data/strain_test_1/field_check.json) found the
Census state-by-type summary file for fiscal 2005 to 2015 only; for 2016 to
2024 the Census pages link an individual unit file instead. It also showed
that the item codes split long-term debt by purpose (44T, 49U), not into
full faith and credit against nonguaranteed. This check reads, again
without reading any amount:

  1. each individual unit file, fiscal 2012 to 2024 (2012 to 2015 overlap
     the summary file, so the two can later be compared): the files inside
     each zip, their formats (fixed-width lengths or CSV headers), and,
     where the documented fixed-width layout holds (government code in
     positions 1-14, type code 0 = state government in position 3, item
     code in positions 15-17), every item code present for state
     governments with the number of states reporting it;
  2. the row labels (text cells only, never numbers) of the Census summary
     tables linked for fiscal 2012, 2015, 2016 and 2019, to see whether any
     published table splits state debt into full faith and credit and
     nonguaranteed.

Writes data/strain_test_1/field_check_2.json.

Usage (GitHub Actions only, via strain_test_1_field_check_2.yml):
    cd src
    python strain_test_1_field_check_2.py
"""
from __future__ import annotations

import datetime
import hashlib
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl
import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "data" / "strain_test_1"
FIRST = OUT / "field_check.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
TIMEOUT = 300
IU_YEARS = range(2012, 2025)
TABLE_YEARS = ("2012", "2015", "2016", "2019")
DEBT_WORDS = re.compile(r"faith|guarant|debt|bond|offset|cash and securit|holding", re.I)


def get(url: str) -> requests.Response | None:
    try:
        return requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    except requests.RequestException as exc:
        print(f"  {url}: {type(exc).__name__}")
        return None


def text_member(z: zipfile.ZipFile, name: str) -> dict:
    raw = z.read(name).decode("latin-1")
    lines = [ln.rstrip("\r\n") for ln in raw.splitlines() if ln.strip()]
    rec: dict = {"lines": len(lines)}
    if lines and lines[0].count(",") >= 2:
        rec["format"] = "CSV"
        rec["header (first line)"] = lines[0][:500]
        return rec
    rec["format"] = "fixed width"
    rec["line lengths"] = dict(Counter(len(ln) for ln in lines).most_common(8))
    items, types = defaultdict(set), Counter()
    for ln in lines:
        if len(ln) >= 17 and ln[:14].replace(" ", "0").isalnum():
            types[ln[2:3]] += 1
            if ln[2:3] == "0":
                items[ln[14:17]].add(ln[0:2])
    rec["type codes (position 3)"] = dict(types.most_common(12))
    if items:
        rec["item codes for state governments, documented layout (number of state codes reporting)"] = \
            {k: len(v) for k, v in sorted(items.items())}
    return rec


def iu_year(fy: int, links: list[str]) -> dict:
    cands = [h for h in links if re.search(r"individual.?unit", h, re.I) and h.lower().endswith(".zip")]
    rec: dict = {"candidates": cands}
    for url in cands:
        r = get(url)
        if r is None or r.status_code != 200:
            rec[url] = r.status_code if r is not None else "no response"
            continue
        z = zipfile.ZipFile(io.BytesIO(r.content))
        rec["url"], rec["sha256"] = url, hashlib.sha256(r.content).hexdigest()
        rec["zip contents"] = {n: z.getinfo(n).file_size for n in z.namelist()}
        rec["members read"] = {}
        for n in z.namelist():
            if n.lower().endswith((".txt", ".dat", ".csv")):
                rec["members read"][n] = text_member(z, n)
            elif n.lower().endswith(".zip"):
                inner = zipfile.ZipFile(io.BytesIO(z.read(n)))
                rec["zip contents"][n] = {m: inner.getinfo(m).file_size for m in inner.namelist()}
                for m in inner.namelist():
                    if m.lower().endswith((".txt", ".dat", ".csv")):
                        rec["members read"][f"{n}/{m}"] = text_member(inner, m)
        break
    return rec


def table_labels(url: str) -> dict:
    r = get(url)
    if r is None or r.status_code != 200:
        return {"status": r.status_code if r is not None else "no response"}
    try:
        wb = openpyxl.load_workbook(io.BytesIO(r.content), read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001
        return {"status": f"not read: {type(exc).__name__}"}
    out = {"sha256": hashlib.sha256(r.content).hexdigest(), "sheets": {}}
    for ws in wb.worksheets:
        labels, hits = [], []
        for row in ws.iter_rows(max_col=3, values_only=True):
            for v in row:
                if isinstance(v, str) and v.strip():
                    s = v.strip()
                    labels.append(s)
                    if DEBT_WORDS.search(s):
                        hits.append(s)
        out["sheets"][ws.title] = {"text cells": len(labels), "debt and holdings labels": hits[:80]}
    return out


def main() -> None:
    first = json.loads(FIRST.read_text(encoding="utf-8"))["census, by fiscal year"]
    result = {
        "note": ("Field check 2 for strain test 1, run after the protocol and field check 1 were committed. "
                 "Files, formats, item codes and text labels only: no amount was read."),
        "written at (UTC)": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "individual unit files, by fiscal year": {},
        "summary table labels": {},
    }
    for fy in IU_YEARS:
        print(f"Individual unit file {fy}")
        result["individual unit files, by fiscal year"][str(fy)] = iu_year(fy, first[str(fy)]["links"])
    for y in TABLE_YEARS:
        for h in first[y]["links"]:
            if re.search(r"slsstab", h, re.I) and h.lower().endswith(".xlsx"):
                print(f"Table {h}")
                result["summary table labels"][h] = table_labels(h)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "field_check_2.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
