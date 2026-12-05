"""
Strain test 1 (protocols/strain_test_1_protocol.md, with Amendment 1):
does indefinite support land differently? Public colleges and their
states, fiscal 2005 to 2024.

The scored question: holding the dollars a state spends on chronically
short colleges fixed (the chronic load and the total support), does a state
whose colleges are carried past the transition window, still short (anchor
saturation), lose margin faster (Route A, the flow reading of Amendment
1.7) or return less to the residents who fund it (Route B)? One-sided tests
for beta < 0, wild cluster bootstrap by state, Holm across the two routes.

Everything is fixed in the protocol and Amendment 1. Sources:
  IPEDS    the frozen item-15 reader (src/ending types.py, imported
           unchanged) for gap coverage g and the short years; the committed
           item 23k payer file (data/grid_strain/college_payers.csv) for
           each college's state, local and federal payments; IPEDS F1A/F2
           student-grant lines (F1E03, F2C03) and F1A balance-sheet lines
           (F1A07, F1A10, F1A01, F1A04), captured from the same downloads
  Census   the state-by-level summary file (YYstatetypepu.txt), level 2,
           every fiscal year, at the URLs and SHA-256 recorded by the field
           checks; amounts in thousands of dollars
  BEA      SAINC1 (personal income, line 1; population, line 2)
  BLS      LAUS unemployment rate, not seasonally adjusted, monthly, API v1
  CPI-U    the fiscal-year deflators committed with item 23k

Writes data/strain_test_1/:
  state_years.csv   every measure for every state-year (DC included,
                    flagged; it is left out of the scored test)
  identity.csv      the section 5 decomposition, state by year
  college_coverage.json  how many colleges were read and classified
                    (state_years.csv, identity.csv and this file are written
                    before estimation, so a stop there still leaves them)
  downloads.json    every source: URL, SHA-256, download time
  results.json      estimates, recession range, bootstrap settings and
                    seed, power, secondary readings and the verdict
  run_error.json    only if the run stops: the reason and traceback, so a
                    stop can be read from the repository (removed on success)

Usage (GitHub Actions only, via strain_test_1.yml):
    cd src
    python strain_test_1.py
"""
from __future__ import annotations

import csv
import datetime
import hashlib
import importlib.util
import io
import json
import math
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "data" / "strain_test_1"
PAYERS = ROOT / "data" / "grid_strain" / "college_payers.csv"
GRID = ROOT / "data" / "grid_strain" / "results.json"
CLASSES = ROOT / "data" / "anchor efficiency" / "college classes.csv"
FC1 = OUT / "field_check.json"
FC2 = OUT / "field_check_2.json"

_e = importlib.util.spec_from_file_location("et", HERE / "ending types.py")
et = importlib.util.module_from_spec(_e)
_e.loader.exec_module(et)
_a = importlib.util.spec_from_file_location("ae", HERE / "anchor efficiency.py")
ae = importlib.util.module_from_spec(_a)
_a.loader.exec_module(ae)
s1, oc, num = et.s1, et.oc, et.num
# The shared header reader keeps only the columns its own items needed, and the state is not among them;
# without it no college can be placed in a state. Add the state columns before any header file is read.
oc.KEEP = tuple(dict.fromkeys(oc.KEEP + ("FIPS", "STABBR")))

FIRST_FY, LAST_FY = 2005, 2024
BASE_YEARS = range(2005, 2009)          # fixed denominator: fiscal 2005 to 2008 (section 4.3)
TAU_TR, MIN_OBS_WINDOW, M_RESET = 5, 4, 2
CHRONIC_RUN, MIN_YEARS = ae.CHRONIC_RUN, ae.MIN_YEARS   # 3 and 5, item 15c's committed settings
DRAWS, SEED, ALPHA = 9999, 20261205, 0.05
SHORT = "short beyond its anchors"
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}

# USPS: (state name, FIPS, Census state code). Census codes run alphabetically by name, DC = 09.
STATES = {
    "AL": ("Alabama", "01", "01"), "AK": ("Alaska", "02", "02"), "AZ": ("Arizona", "04", "03"),
    "AR": ("Arkansas", "05", "04"), "CA": ("California", "06", "05"), "CO": ("Colorado", "08", "06"),
    "CT": ("Connecticut", "09", "07"), "DE": ("Delaware", "10", "08"), "DC": ("District of Columbia", "11", "09"),
    "FL": ("Florida", "12", "10"), "GA": ("Georgia", "13", "11"), "HI": ("Hawaii", "15", "12"),
    "ID": ("Idaho", "16", "13"), "IL": ("Illinois", "17", "14"), "IN": ("Indiana", "18", "15"),
    "IA": ("Iowa", "19", "16"), "KS": ("Kansas", "20", "17"), "KY": ("Kentucky", "21", "18"),
    "LA": ("Louisiana", "22", "19"), "ME": ("Maine", "23", "20"), "MD": ("Maryland", "24", "21"),
    "MA": ("Massachusetts", "25", "22"), "MI": ("Michigan", "26", "23"), "MN": ("Minnesota", "27", "24"),
    "MS": ("Mississippi", "28", "25"), "MO": ("Missouri", "29", "26"), "MT": ("Montana", "30", "27"),
    "NE": ("Nebraska", "31", "28"), "NV": ("Nevada", "32", "29"), "NH": ("New Hampshire", "33", "30"),
    "NJ": ("New Jersey", "34", "31"), "NM": ("New Mexico", "35", "32"), "NY": ("New York", "36", "33"),
    "NC": ("North Carolina", "37", "34"), "ND": ("North Dakota", "38", "35"), "OH": ("Ohio", "39", "36"),
    "OK": ("Oklahoma", "40", "37"), "OR": ("Oregon", "41", "38"), "PA": ("Pennsylvania", "42", "39"),
    "RI": ("Rhode Island", "44", "40"), "SC": ("South Carolina", "45", "41"), "SD": ("South Dakota", "46", "42"),
    "TN": ("Tennessee", "47", "43"), "TX": ("Texas", "48", "44"), "UT": ("Utah", "49", "45"),
    "VT": ("Vermont", "50", "46"), "VA": ("Virginia", "51", "47"), "WA": ("Washington", "53", "48"),
    "WV": ("West Virginia", "54", "49"), "WI": ("Wisconsin", "55", "50"), "WY": ("Wyoming", "56", "51"),
}
BY_FIPS = {v[1]: k for k, v in STATES.items()}
BY_CENSUS = {v[2]: k for k, v in STATES.items()}
SCORED = [s for s in STATES if s != "DC"]
# A state's fiscal year k starts in month FY_START of calendar year k-1 (New York: April k-1 to March k).
FY_START = {s: 7 for s in STATES} | {"NY": 4, "TX": 9, "AL": 10, "MI": 10}

DOWNLOADS: dict = {}


def fetch(url: str, timeout: int = 900) -> bytes:
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    if r.status_code != 200:
        raise SystemExit(f"{url}: HTTP {r.status_code}. Nothing recorded.")
    DOWNLOADS[url] = {"sha256": hashlib.sha256(r.content).hexdigest(), "bytes": len(r.content),
                      "downloaded (UTC)": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    return r.content


def fiscal_months(state: str, fy: int) -> list[tuple[int, int]]:
    """(calendar year, month) pairs of a state's fiscal year fy."""
    start = FY_START[state]
    out, y, m = [], fy - 1, start
    for _ in range(12):
        out.append((y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def calendar_weights(state: str, fy: int) -> dict[int, float]:
    w: dict[int, float] = defaultdict(float)
    for y, _ in fiscal_months(state, fy):
        w[y] += 1 / 12
    return dict(w)


# ------------------------------------------------------------------ Census
def census() -> dict:
    """{fy: {USPS: {item: dollars}}} for state governments (level 2)."""
    fc1 = json.loads(FC1.read_text(encoding="utf-8"))["census, by fiscal year"]
    fc2 = json.loads(FC2.read_text(encoding="utf-8"))["individual unit files, by fiscal year"]
    out = {}
    odd: dict = {}
    problems: dict = {}
    for fy in range(FIRST_FY, LAST_FY + 1):
        yy = f"{fy % 100:02d}"
        if fy <= 2011:
            src = fc1[str(fy)]["statetype file"]
            url, want, inner = src["url"], src["sha256"], None
        else:
            src = fc2[str(fy)]
            url, want = src["url"], src["sha256"]
            inner = next(n for n in src["zip contents"] if n.lower().endswith(f"{yy}statetypepu.txt"))
        body = fetch(url)
        got = DOWNLOADS[url]["sha256"]
        if got != want:
            raise SystemExit(f"{url}: SHA-256 {got} differs from the field check's {want}; the file changed. Nothing recorded.")
        z = zipfile.ZipFile(io.BytesIO(body))
        name = inner or next(n for n in z.namelist() if n.lower().endswith(".txt"))
        text = z.read(name).decode("latin-1")
        raw: dict = defaultdict(lambda: defaultdict(float))
        blank: dict = defaultdict(int)
        for ln in text.splitlines():
            ln = ln.rstrip("\r\n")
            if len(ln) < 20 or ln[2:3] != "2":
                continue
            code = ln[0:2]
            if code == "00":
                continue
            if len(ln) >= 35 and ln[33:35].strip() not in (yy, ""):
                problems.setdefault(fy, []).append(f"{name}: survey year {ln[33:35]} in a fiscal {fy} file")
                break
            amt = ln[8:20].strip()
            if amt in ("", "."):
                # some early files mark an item with nothing reported by a blank or a lone "." (a missing-value
                # mark); either is read as no amount, and counted
                blank[amt or "blank"] += 1
                continue
            try:
                val = float(amt)
            except ValueError:
                odd.setdefault(fy, set()).add(amt)
                continue
            raw[code][ln[4:7]] += val * 1000.0      # thousands of dollars
        DOWNLOADS[url]["state-government records with no amount (nothing reported), by mark"] = dict(blank)
        # state codes: most files use the Census alphabetical codes (01-51, DC = 09); some use FIPS codes
        # (01-56, with 03, 07, 14, 43 and 52 unused). A code above 51 can only be FIPS; Census codes 03 and 43
        # can only be Census. A file showing neither signature stops the run.
        codes = set(raw)
        if codes & {"53", "54", "55", "56"} and not codes & {"03", "07", "14", "43"}:
            scheme, table = "FIPS", BY_FIPS
        elif codes & {"03", "43"} and not codes & {"52", "53", "54", "55", "56"}:
            scheme, table = "Census", BY_CENSUS
        else:
            problems.setdefault(fy, []).append(f"state codes fit neither scheme: {sorted(codes)}")
            continue
        DOWNLOADS[url]["state-code scheme"] = scheme
        rows = {table[c]: v for c, v in raw.items() if c in table}
        missing = [s for s in SCORED if s not in rows]   # DC is outside the scored test; Census files it as a state government in some years only
        DOWNLOADS[url]["District of Columbia filed as a state government"] = "DC" in rows
        if missing:
            problems.setdefault(fy, []).append(f"no state-government records for {missing}")
            continue
        taxes = sum(v for s in rows for k, v in rows[s].items() if k.startswith("T"))
        if not 2e11 < taxes < 5e12:      # unit check on the national total, fiscal 2005 to 2024
            problems.setdefault(fy, []).append(f"state taxes total {taxes:.3g}; the unit assumption fails")
            continue
        out[fy] = {s: dict(v) for s, v in rows.items()}
        print("Census", fy, flush=True)
    if odd or problems:   # every year is read first, so one run reports every problem at once
        raise SystemExit("Census files could not be read as planned. Unreadable amounts, by fiscal year: "
                         + json.dumps({k: sorted(v) for k, v in odd.items()})
                         + "; other problems, by fiscal year: " + json.dumps(problems) + ". Nothing recorded.")
    return out


def items(c: dict) -> dict:
    """Amendment 1.2: the state's accounts from item codes."""
    def tot(pred):
        return sum(v for k, v in c.items() if pred(k))
    def fn(k):
        return k[1:3] if k[1:3].isdigit() else None
    gen = (tot(lambda k: k[0] in "EFG" and fn(k) is not None and fn(k) not in ("87", "91", "92", "93", "94"))
           + tot(lambda k: k[0] == "J") + c.get("I89", 0.0) + tot(lambda k: k[0] in "MQS"))
    by_function = {
        "K-12 aid and spending (function 12)": tot(lambda k: k[0] in "EFGJMQS" and fn(k) == "12"),
        "public welfare (functions 67, 68, 74, 75, 77, 79)": tot(lambda k: k[0] in "EFGJMQS" and fn(k) in ("67", "68", "74", "75", "77", "79")),
    }
    return {
        "T": tot(lambda k: k[0] == "T"), "A": tot(lambda k: k[0] == "A"), "U": tot(lambda k: k[0] == "U"),
        "B": tot(lambda k: k[0] == "B"), "D": tot(lambda k: k[0] == "D"),
        "higher-ed charges": c.get("A16", 0.0) + c.get("A18", 0.0),
        "general expenditure": gen,
        "higher-ed institutional": sum(c.get(k, 0.0) for k in ("E16", "F16", "G16", "E18", "F18", "G18")),
        "higher-ed aid (M18+Q18+S18)": sum(c.get(k, 0.0) for k in ("M18", "Q18", "S18")),
        "I89": c.get("I89", 0.0),
        "W01": c.get("W01", 0.0), "W31": c.get("W31", 0.0), "W61": c.get("W61", 0.0),
        "44T": c.get("44T", 0.0), "49U": c.get("49U", 0.0), "64V": c.get("64V", 0.0),
        "by function": by_function,
    }


# ------------------------------------------------------------------ BEA and BLS
def bea() -> dict:
    body = fetch("https://apps.bea.gov/regional/zip/SAINC.zip")
    z = zipfile.ZipFile(io.BytesIO(body))
    name = next(n for n in z.namelist() if n.upper().startswith("SAINC1__ALL_AREAS") and n.lower().endswith(".csv"))
    rows = csv.reader(io.StringIO(z.read(name).decode("latin-1")))
    head = next(rows)
    out: dict = defaultdict(dict)
    for r in rows:
        if len(r) < len(head):
            continue
        d = dict(zip(head, r))
        geo = d["GeoFIPS"].strip().strip('"').strip()
        st = BY_FIPS.get(geo[:2]) if geo.endswith("000") else None
        if st is None or d["LineCode"].strip() not in ("1", "2"):
            continue
        key = "personal income" if d["LineCode"].strip() == "1" else "population"
        for y in range(FIRST_FY - 1, LAST_FY + 1):
            v = d.get(str(y), "").strip()
            try:
                val = float(v)
            except ValueError:
                continue
            out[st][(key, y)] = val * (1e6 if key == "personal income" else 1.0)
    return out


def bls() -> dict:
    series = {f"LAUST{STATES[s][1]}00000000000" + "03": s for s in SCORED}
    ids = list(series)
    out: dict = defaultdict(dict)
    for lo, hi in ((2003, 2012), (2013, 2022), (2023, 2025)):
        for i in range(0, len(ids), 25):
            batch = ids[i:i + 25]
            r = requests.post("https://api.bls.gov/publicAPI/v1/timeseries/data/",
                              json={"seriesid": batch, "startyear": str(lo), "endyear": str(hi)},
                              headers=HEADERS, timeout=300)
            j = r.json()
            if j.get("status") != "REQUEST_SUCCEEDED":
                raise SystemExit(f"BLS: {j.get('status')} {j.get('message')}. Nothing recorded.")
            DOWNLOADS[f"BLS API {lo}-{hi} batch {i // 25 + 1}"] = {"series": len(batch),
                                                               "downloaded (UTC)": datetime.datetime.now(datetime.timezone.utc).isoformat()}
            for s in j["Results"]["series"]:
                st = series[s["seriesID"]]
                for d in s["data"]:
                    if d["period"].startswith("M") and d["period"] != "M13":
                        try:
                            out[st][(int(d["year"]), int(d["period"][1:]))] = float(d["value"])
                        except ValueError:
                            pass
    return out


# ------------------------------------------------------------------ IPEDS
EXTRA: dict = defaultdict(dict)


def hook(orig):
    def table(name):
        t = orig(name)
        if t is None or "_" not in name or not name.startswith("F"):
            return t
        stem, form = name.split("_", 1)
        if form not in ("F1A", "F2") or len(stem) != 5:
            return t
        fy = 2000 + int(stem[3:5])
        for u, rows in t.items():
            r = rows[0]
            if form == "F1A":
                EXTRA[u][fy] = {"form": "F1A", "state student grants": num(r.get("F1E03")) or 0.0,
                                "debt": (num(r.get("F1A07")) or 0.0) + (num(r.get("F1A10")) or 0.0),
                                "holdings (approximate)": (num(r.get("F1A01")) or 0.0) + (num(r.get("F1A04")) or 0.0)}
            else:
                EXTRA[u][fy] = {"form": "F2", "state student grants": num(r.get("F2C03")) or 0.0}
        return t
    return table


def longest_run(years) -> int:
    return ae.longest_run(list(years))


def he_window(obs: dict[int, bool], k: int, strict: bool) -> bool:
    """Persistent high entropy, resource read-out (section 4.1, Definition 10.3a.23).
    obs: {fiscal year: short?} over observed years through k (real time)."""
    window = [y for y in range(k - TAU_TR + 1, k + 1)]
    seen = [y for y in window if y in obs]
    if len(seen) < MIN_OBS_WINDOW:
        return False
    if strict:
        return all(obs[y] for y in seen)
    # a departure (observed years not short) counts as a reset only if it runs at least M_RESET consecutive
    # observed years; a run is measured whole, including years before the window; one still running at k
    # with fewer than M_RESET years is undecided and, in real time, counted as high-entropy
    years = sorted(y for y in obs if y <= k)
    runs, cur = [], []
    for y in years:
        if not obs[y] and (not cur or y == cur[-1] + 1):
            cur.append(y)
        else:
            if cur:
                runs.append(cur)
            cur = [y] if not obs[y] else []
    if cur:
        runs.append(cur)
    for run in runs:
        if run[-1] >= window[0] and len(run) >= M_RESET:
            return False
    return True


def colleges(hd: dict, fin: dict, ef: dict) -> tuple[dict, dict]:
    """Per public college: state, level, series of (short?, observed), payers by year."""
    present = defaultdict(dict)
    for y, t in hd.items():
        for u, r in t.items():
            present[u][y] = r
    frame = {u: rows for u, rows in present.items() if any(oc.in_frame(r) for r in rows.values())}
    payers: dict = defaultdict(dict)
    with open(PAYERS, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["sector"] != "public":
                continue
            def g(c):
                try:
                    return float(r[c])
                except (TypeError, ValueError):
                    return 0.0
            payers[r["unitid"]][int(r["fiscal year"])] = {
                "state": g("paid by state (nominal $)"), "local": g("paid by local (nominal $)"),
                "federal": g("paid by federal (nominal $)")}
    full_record = {}
    with open(CLASSES, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            full_record[r["unitid"]] = r["class"]
    out = {}
    for u, rows in frame.items():
        latest = rows[max(rows)]
        if latest.get("CONTROL") != "1":
            continue
        st = BY_FIPS.get(s1.fips(latest.get("FIPS")).zfill(2))
        if st is None:
            continue
        level = oc.LEVEL.get(latest.get("SECTOR", ""), "other")
        ser = {}
        for fy in range(FIRST_FY, LAST_FY + 1):
            rec = et.year_record(u, fy, fin, ef, "public")
            if rec and rec["valid"] and rec["g"] is not None:
                ser[fy] = {"short": rec["state"] == SHORT, "W": rec["W"]}
        out[u] = {"state": st, "level": level, "series": ser, "payers": payers.get(u, {}),
                  "extra": EXTRA.get(u, {}), "full-record class": full_record.get(u, "")}
    return out, {"public colleges in frame": len(out)}


def college_year(c: dict, k: int, strict: bool = False) -> dict:
    obs = {y: v["short"] for y, v in c["series"].items() if y <= k}
    short_years = [y for y, s in obs.items() if s]
    chi = 1 if (len(obs) >= MIN_YEARS and longest_run(short_years) >= CHRONIC_RUN) else 0
    he = he_window(obs, k, strict)
    d = 0
    y = k
    while c["payers"].get(y, {}).get("state", 0.0) > 0:
        d, y = d + 1, y - 1
    short_throughout = he     # the resource read-out reads HE as membership in a chronic run covering the window
    nt = 1 if (he and short_throughout and d >= TAU_TR) else 0
    return {"chi": chi, "HE": int(he), "NT": nt}


# ------------------------------------------------------------------ estimation
def ols(X: np.ndarray, y: np.ndarray):
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ y
    return b, XtX_inv


def crv1(X, e, groups, XtX_inv):
    gs, gi = np.unique(groups, return_inverse=True)
    G = len(gs)
    n, p = X.shape
    S = np.zeros((G, p))
    np.add.at(S, gi, X * e[:, None])
    meat = S.T @ S
    c = G / (G - 1) * (n - 1) / (n - p)
    return c * XtX_inv @ meat @ XtX_inv


WEBB = np.array([-math.sqrt(1.5), -1.0, -math.sqrt(0.5), math.sqrt(0.5), 1.0, math.sqrt(1.5)])


def wild_cluster(X, y, groups, j, rng, draws=DRAWS):
    """Restricted wild cluster bootstrap (Webb weights) for H0: b_j = 0. Returns b, se, t,
    one-sided p for b < 0 and for b > 0."""
    b, XtX_inv = ols(X, y)
    e = y - X @ b
    V = crv1(X, e, groups, XtX_inv)
    se = math.sqrt(max(V[j, j], 0.0))
    t = b[j] / se if se > 0 else float("nan")
    Xr = np.delete(X, j, axis=1)
    br, _ = ols(Xr, y)
    fit_r, er = Xr @ br, y - Xr @ br
    gs = np.unique(groups)
    gi = np.searchsorted(gs, groups)
    P = XtX_inv @ X.T
    tstar = np.empty(draws)
    for d in range(draws):
        w = rng.choice(WEBB, size=len(gs))[gi]
        ys = fit_r + er * w
        bs = P @ ys
        es = ys - X @ bs
        Vs = crv1(X, es, groups, XtX_inv)
        tstar[d] = bs[j] / math.sqrt(max(Vs[j, j], 1e-300))
    p_neg = (1 + np.sum(tstar <= t)) / (draws + 1)
    p_pos = (1 + np.sum(tstar >= t)) / (draws + 1)
    return {"beta": float(b[j]), "se (CRV1)": se, "t": float(t), "p one-sided, beta < 0": float(p_neg),
            "p one-sided, beta > 0": float(p_pos), "draws": draws}


def design(rows: list[dict], ycol: str, sat: str, lag: int, controls: list[str], year_fe: bool,
           extra: list[str] | None = None):
    need = [ycol, f"{sat} lag{lag}", *controls, *(extra or [])]

    def ok(r, c):
        return r.get(c) is not None and not (isinstance(r.get(c), float) and math.isnan(r[c]))
    keep = [r for r in rows if all(ok(r, c) for c in need)]
    if len(keep) < 2 * (len(need) + 1):
        coverage = {c: sum(1 for r in rows if ok(r, c)) for c in need}
        raise SystemExit(f"Too few state-years for the model on {ycol}: {len(keep)} of {len(rows)} have every column. "
                         f"State-years with a value, by column: {coverage}. Nothing estimated.")
    states = sorted({r["state"] for r in keep})
    years = sorted({r["fy"] for r in keep})
    cols = [f"{sat} lag{lag}", *controls, *(extra or [])]
    X = [[r[c] for c in cols] + [1.0 if r["state"] == s else 0.0 for s in states]
         + ([1.0 if r["fy"] == yv else 0.0 for yv in years[1:]] if year_fe else []) for r in keep]
    return np.array(X, float), np.array([r[ycol] for r in keep], float), np.array([r["state"] for r in keep]), keep, cols


def holm(ps: dict[str, float]) -> dict[str, bool]:
    order = sorted(ps, key=ps.get)
    out, m, ok = {}, len(ps), True
    for i, k in enumerate(order):
        ok = ok and ps[k] <= ALPHA / (m - i)
        out[k] = ok
    return out


def power(X, y, groups, j, rng, sims=300):
    """Smallest effect detected 80% of the time (one-sided, alpha/2 = Holm's first step for two routes),
    by simulation on the design: the null model's fit plus wild-resampled residuals, plus delta * saturation."""
    from scipy import stats
    Xr = np.delete(X, j, axis=1)
    br, _ = ols(Xr, y)
    fit_r, er = Xr @ br, y - Xr @ br
    gs = np.unique(groups)
    gi = np.searchsorted(gs, groups)
    b0, XtX_inv = ols(X, y)
    crit = stats.t.ppf(ALPHA / 2, len(gs) - 1)
    sd = float(np.std(y))
    for frac in [x / 100 for x in range(5, 305, 5)]:
        delta = -frac * sd / max(float(np.std(X[:, j])), 1e-12)
        hits = 0
        for _ in range(sims):
            ys = fit_r + er * rng.choice(WEBB, size=len(gs))[gi] + delta * X[:, j]
            b = XtX_inv @ X.T @ ys
            V = crv1(X, ys - X @ b, groups, XtX_inv)
            if b[j] / math.sqrt(max(V[j, j], 1e-300)) <= crit:
                hits += 1
        if hits / sims >= 0.8:
            return {"detectable beta (80% power)": delta, "as a share of the outcome's SD per SD of saturation": frac,
                    "simulations per step": sims}
    return {"detectable beta (80% power)": None, "note": "not reached within three outcome SDs per SD of saturation"}


# ------------------------------------------------------------------ main
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    grid = json.loads(GRID.read_text(encoding="utf-8"))
    cpi = {int(k): v for k, v in grid["deflators"]["CPI-U"].items()}
    real = {fy: cpi[2024] / cpi[fy] for fy in cpi}

    cen = census()
    acc = {fy: {s: items(c) for s, c in v.items()} for fy, v in cen.items()}
    inc = bea()
    unemp = bls()

    s1.table = hook(s1.table)
    hd, hd_used, hd_missing = et.headers()
    log: dict = {}
    fin = et.finance(log)
    ef = et.enrollment(log)
    cols, meta = colleges(hd, fin, ef)
    if meta["public colleges in frame"] < 1000:
        raise SystemExit(f"Only {meta['public colleges in frame']} public colleges placed in a state; the header files were misread. "
                         "Nothing estimated.")

    # ---- state-years
    sy: dict = {}
    for s in STATES:
        for k in range(FIRST_FY, LAST_FY + 1):
            sy[(s, k)] = defaultdict(float, {"state": s, "fy": k, "flags": []})
    for u, c in cols.items():
        s = c["state"]
        for k in range(FIRST_FY, LAST_FY + 1):
            p = c["payers"].get(k)
            if p is None:
                continue
            r = sy[(s, k)]
            cy = college_year(c, k)
            cy_strict = college_year(c, k, strict=True)
            fr = 1 if c["full-record class"] == "chronic" else 0
            r["Out"] += p["state"]
            r["Load"] += p["state"] * cy["chi"]
            r["Load (full-record class)"] += p["state"] * fr
            r["local payments"] += p["local"]
            r["local load"] += p["local"] * cy["chi"]
            r["federal payments"] += p["federal"]
            r["federal load"] += p["federal"] * cy["chi"]
            ex = c["extra"].get(k, {})
            r["state student grants, public colleges"] += ex.get("state student grants", 0.0)
            part_of_state = p["state"] > p["local"]
            if part_of_state:
                r["colleges' debt"] += ex.get("debt", 0.0)
                r["colleges' holdings (approximate)"] += ex.get("holdings (approximate)", 0.0)
                if k in c["series"]:
                    r["IPEDS spending, colleges part of state government"] += c["series"][k]["W"]
                if ex.get("form") == "F2":
                    r["colleges part of state government on the F2 form (balance sheet not removed)"] += 1
            else:
                r["state payments to colleges not part of state government"] += p["state"]
            if p["state"] > 0 and k in c["series"]:
                for lvl in ("all", c["level"]):
                    r[f"anchored ({lvl})"] += 1
                    r[f"NT ({lvl})"] += cy["NT"]
                    r[f"NT strict ({lvl})"] += cy_strict["NT"]
                    r[f"anchored $ ({lvl})"] += p["state"]
                    r[f"NT $ ({lvl})"] += p["state"] * cy["NT"]

    rows = []
    for (s, k), r in sy.items():
        if s not in acc[k]:
            continue          # no Census state-government record (the District of Columbia in some years)
        a = acc[k][s]
        r["scored"] = s != "DC"
        for kk in ("T", "A", "U", "B", "D", "I89", "W01", "W31", "W61", "44T", "49U", "64V"):
            r[kk] = a[kk]
        hc, aid = a["higher-ed charges"], a["higher-ed aid (M18+Q18+S18)"]
        if aid <= 0 and r["state payments to colleges not part of state government"] > 0:
            aid = r["state payments to colleges not part of state government"]
            r["flags"].append("higher-education aid to local governments estimated from IPEDS state payments")
        r["higher-ed aid removed"] = aid
        r["OSR"] = a["T"] + a["A"] + a["U"] - hc
        r["a_in"] = a["B"]
        r["E_oth"] = a["U"] + a["D"]
        r["W"] = a["general expenditure"] - a["higher-ed institutional"] - aid - r["state student grants, public colleges"] + r["Out"]
        r["Gap"] = r["W"] - r["OSR"] - a["D"] - r["a_in"]
        r["Pin"] = a["T"] + a["A"] - hc
        own = r["OSR"] / (r["OSR"] + r["a_in"]) if (r["OSR"] + r["a_in"]) > 0 else float("nan")
        r["Pret"] = (r["W"] - r["Out"] - a["I89"]) * own
        r["Ret"] = r["Pret"] / r["Pin"] if r["Pin"] > 0 else float("nan")
        for f, v in a["by function"].items():
            r[f"Pret: {f}"] = v * own
        r["W_oth"] = r["W"] - r["Out"] - r["Pret"]
        r["Out_nc"] = r["Out"] - r["Load"]
        r["margin (balance sheet)"] = (a["W01"] + a["W31"] + a["W61"] - r["colleges' holdings (approximate)"] + r["a_in"]
                                       - (a["44T"] + a["49U"] + a["64V"] - r["colleges' debt"]))
        r["margin (balance sheet, strict)"] = (a["W61"] - r["colleges' holdings (approximate)"] + r["a_in"]
                                               - (a["49U"] + a["64V"] - r["colleges' debt"]))
        census_he = a["higher-ed institutional"]
        r["spending check: IPEDS / Census higher-ed"] = (r["IPEDS spending, colleges part of state government"] / census_he
                                                        if census_he > 0 else float("nan"))
        r["Sat_A"] = r["NT (all)"] / r["anchored (all)"] if r["anchored (all)"] > 0 else float("nan")
        r["Sat_A strict"] = r["NT strict (all)"] / r["anchored (all)"] if r["anchored (all)"] > 0 else float("nan")
        r["Sat$_A"] = r["NT $ (all)"] / r["anchored $ (all)"] if r["anchored $ (all)"] > 0 else float("nan")
        for lvl in ("four-year", "two-year"):
            r[f"Sat_A ({lvl})"] = r[f"NT ({lvl})"] / r[f"anchored ({lvl})"] if r[f"anchored ({lvl})"] > 0 else float("nan")
        if k < 2009:
            for c in ("Sat_A", "Sat_A strict", "Sat$_A", "Sat_A (four-year)", "Sat_A (two-year)"):
                r[c] = float("nan")        # no full five-year window before fiscal 2009
        # real dollars (fiscal 2024)
        for c in ("Out", "Load", "Load (full-record class)", "Gap", "a_in", "OSR", "Pin", "Pret", "margin (balance sheet)",
                  "margin (balance sheet, strict)"):
            r[f"{c} real"] = r[c] * real[k]
        # unemployment over the state's fiscal months; population and income weighted by calendar months
        if s in unemp:
            vals = [unemp[s].get(ym) for ym in fiscal_months(s, k)]
            r["unemployment"] = sum(vals) / 12 if all(v is not None for v in vals) else float("nan")
        else:
            r["unemployment"] = float("nan")
        w = calendar_weights(s, k)
        for key in ("population", "personal income"):
            vs = [(inc.get(s, {}).get((key, y)), wt) for y, wt in w.items()]
            r[key] = sum(v * wt for v, wt in vs) if all(v is not None for v, _ in vs) else float("nan")
        r["personal income real"] = r["personal income"] * real[k]
        rows.append(r)

    by = {(r["state"], r["fy"]): r for r in rows}
    incomplete = [s for s in STATES if any((s, k) not in by for k in range(FIRST_FY, LAST_FY + 1))]
    if any(s in SCORED for s in incomplete):
        raise SystemExit(f"Census state-government records missing for scored states {incomplete}. Nothing recorded.")
    rows = [r for r in rows if r["state"] not in incomplete]     # the District of Columbia, where Census lacks some years
    by = {(r["state"], r["fy"]): r for r in rows}
    for s in STATES:
        if s in incomplete:
            continue
        base = [by[(s, y)]["OSR real"] for y in BASE_YEARS]
        osrbar = sum(base) / len(base)
        dload = dchr = 0.0
        for k in range(FIRST_FY, LAST_FY + 1):
            r = by[(s, k)]
            r["OSRbar"] = osrbar
            carry = min(r["Load real"], max(r["Gap real"], 0.0))
            dload += r["Load real"]
            dchr += carry
            r["D_load"], r["Carry"], r["D_chr"] = dload, carry, dchr
            for name, m in (("Bear", r["margin (balance sheet) real"]), ("Bear strict reserves", r["margin (balance sheet, strict) real"])):
                r[name] = dload / (dload + m) if m > 0 else (1.0 if dload > 0 else float("nan"))
            m = r["margin (balance sheet) real"]
            r["Bear^chr"] = dchr / (dchr + m) if m > 0 else (1.0 if dchr > 0 else float("nan"))
            prev = by.get((s, k - 1))
            r["load share"] = r["Load real"] / osrbar
            r["out share"] = r["Out real"] / osrbar
            r["load share (full record)"] = r["Load (full-record class) real"] / osrbar
            if prev:
                r["Y_A"] = (-r["Gap real"] + (r["a_in real"] - prev["a_in real"])) / osrbar
                r["Y_A balance sheet"] = (r["margin (balance sheet) real"] - prev["margin (balance sheet) real"]) / osrbar
                r["Y_A strict balance sheet"] = (r["margin (balance sheet, strict) real"] - prev["margin (balance sheet, strict) real"]) / osrbar
                r["Y_B"] = r["Ret"] - prev["Ret"]
                r["load share lag1"] = prev["load share"]
                r["load share (full record) lag1"] = prev["load share (full record)"]
                r["Y_A per resident"] = (-r["Gap real"] + (r["a_in real"] - prev["a_in real"])) / r["population"] if r["population"] > 0 else float("nan")
                r["load per resident"] = r["Load real"] / r["population"] if r["population"] > 0 else float("nan")
                r["load per resident lag1"] = prev["Load real"] / prev["population"] if prev["population"] > 0 else float("nan")
                r["out per resident"] = r["Out real"] / r["population"] if r["population"] > 0 else float("nan")
                r["Y_A prior-year revenue"] = (-r["Gap real"] + (r["a_in real"] - prev["a_in real"])) / prev["OSR real"]
                r["load prior-year revenue"] = r["Load real"] / prev["OSR real"]
                r["load prior-year revenue lag1"] = prev["Load real"] / prev["OSR real"]
                r["out prior-year revenue"] = r["Out real"] / prev["OSR real"]
                pi = prev["personal income real"]
                r["Y_A personal income"] = (-r["Gap real"] + (r["a_in real"] - prev["a_in real"])) / pi if pi > 0 else float("nan")
                r["load personal income"] = r["Load real"] / pi if pi > 0 else float("nan")
                r["load personal income lag1"] = prev["Load real"] / pi if pi > 0 else float("nan")
                r["out personal income"] = r["Out real"] / pi if pi > 0 else float("nan")
                for sat in ("Sat_A", "Sat_A strict", "Sat$_A", "Sat_A (four-year)", "Sat_A (two-year)"):
                    r[f"{sat} lag1"] = prev[sat]
                    pp = by.get((s, k - 2))
                    r[f"{sat} lag2"] = pp[sat] if pp else float("nan")
                r["Y_A lag1"] = prev.get("Y_A", float("nan"))
                r["Y_B lag1"] = prev.get("Y_B", float("nan"))
                r["Sat_A lag0"] = r["Sat_A"]
                # identity (section 5): five places
                ids = {"dLoad": r["Load"] - prev["Load"], "dGap": r["Gap"] - prev["Gap"], "da_in": r["a_in"] - prev["a_in"],
                       "dPin - dPret": (r["Pin"] - prev["Pin"]) - (r["Pret"] - prev["Pret"]),
                       "dE_oth + dP_prod": r["E_oth"] - prev["E_oth"],
                       "-(dW_oth + dOut_nc)": -((r["W_oth"] - prev["W_oth"]) + (r["Out_nc"] - prev["Out_nc"]))}
                ids["residual"] = ids["dLoad"] - (ids["dGap"] + ids["da_in"] + ids["dPin - dPret"] + ids["dE_oth + dP_prod"]
                                                  + ids["-(dW_oth + dOut_nc)"])
                r["identity"] = ids

    # ---- identity check
    bad = [(r["state"], r["fy"], r["identity"]["residual"]) for r in rows if "identity" in r and abs(r["identity"]["residual"]) > 1.0]
    if bad:
        raise SystemExit(f"Accounting identity does not close in {len(bad)} state-years, e.g. {bad[:5]}. Nothing recorded.")
    places = ("dGap", "da_in", "dPin - dPret", "dE_oth + dP_prod", "-(dW_oth + dOut_nc)")
    pos = [r for r in rows if "identity" in r and r["identity"]["dLoad"] > 0]
    tot = sum(r["identity"]["dLoad"] for r in pos)
    identity_shares = {p: sum(r["identity"][p] for r in pos) / tot for p in places} if tot > 0 else {}

    # ---- write the state-year tables (before estimation, so a stop there still leaves them)
    keys = ["state", "fy", "scored", "Sat_A", "Sat_A strict", "Sat$_A", "Sat_A (four-year)", "Sat_A (two-year)", "anchored (all)", "NT (all)",
            "Out", "Load", "Load (full-record class)", "local payments", "local load", "federal payments", "federal load",
            "state student grants, public colleges", "OSR", "OSRbar", "a_in", "E_oth", "W", "Gap", "Pin", "Pret", "Ret", "W_oth", "Out_nc",
            "higher-ed aid removed", "colleges' debt", "colleges' holdings (approximate)", "margin (balance sheet)",
            "margin (balance sheet, strict)", "D_load", "Carry", "D_chr", "Bear", "Bear^chr", "Bear strict reserves",
            "Y_A", "Y_A balance sheet", "Y_B", "Sat_A lag1", "load share", "load share lag1", "out share", "unemployment", "population", "personal income", "spending check: IPEDS / Census higher-ed",
            "T", "A", "U", "B", "D", "I89", "W01", "W31", "W61", "44T", "49U", "64V"]
    keys = list(dict.fromkeys(keys)) + [k for k in rows[0] if k.startswith("Pret: ")] + ["flags"]
    with open(OUT / "state_years.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(keys)
        for r in sorted(rows, key=lambda r: (r["state"], r["fy"])):
            w.writerow([("; ".join(r[k]) if k == "flags" else r.get(k, "")) for k in keys])
    with open(OUT / "identity.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        cols_i = ["dLoad", *places, "residual"]
        w.writerow(["state", "fy", *cols_i])
        for r in sorted(rows, key=lambda r: (r["state"], r["fy"])):
            if "identity" in r:
                w.writerow([r["state"], r["fy"], *[r["identity"][c] for c in cols_i]])
    (OUT / "college_coverage.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False, default=str), encoding="utf-8")

    scored = [r for r in rows if r["scored"] and r["fy"] >= 2010]
    rng = np.random.default_rng(SEED)
    results: dict = {}

    def run(label, ycol, sat="Sat_A", lag=1, controls=("load share", "load share lag1", "out share"), year_fe=True, cyc=True,
            data=None, power_too=False):
        ctrl = list(controls) + (["unemployment"] if cyc else [])
        X, y, g, keep, cnames = design(data or scored, ycol, sat, lag, ctrl, year_fe)
        out = wild_cluster(X, y, g, 0, rng)
        out |= {"state-years": len(keep), "states": len(set(g)), "columns": cnames, "year effects": year_fe}
        if power_too:
            out["power"] = power(X, y, g, 0, rng)
        results[label] = out
        print(label, json.dumps({k: out[k] for k in ("beta", "p one-sided, beta < 0", "state-years")}), flush=True)
        return out

    # primary: both routes, conservative (lambda = 0)
    A = run("Route A: flow margin, conservative", "Y_A", power_too=True)
    B = run("Route B: residents' return, conservative", "Y_B", power_too=True)
    Au = run("Route A: flow margin, unadjusted", "Y_A", year_fe=False, cyc=False)
    Bu = run("Route B: residents' return, unadjusted", "Y_B", year_fe=False, cyc=False)
    recession = {}
    for route, c, u in (("A", A, Au), ("B", B, Bu)):
        recession[route] = {f"lambda {lam}": c["beta"] + lam * (u["beta"] - c["beta"]) for lam in (0, 0.25, 0.5, 0.75, 1)}
    ps = {"A": A["p one-sided, beta < 0"], "B": B["p one-sided, beta < 0"]}
    hb = holm(ps)
    passed = [rt for rt in ("A", "B") if hb[rt] and (A if rt == "A" else B)["beta"] < 0]
    against = [rt for rt, o in (("A", A), ("B", B)) if holm({"A": A["p one-sided, beta > 0"], "B": B["p one-sided, beta > 0"]})[rt] and o["beta"] > 0]
    verdict = {"pass": bool(passed), "routes that pass": passed, "routes with beta > 0 at the corrected level (against)": against,
               "Holm at family level": ALPHA, "read at": "lambda = 0 (conservative)"}

    # secondary readings, none scored
    run("secondary: two-year lag, Route A", "Y_A", lag=2)
    run("secondary: two-year lag, Route B", "Y_B", lag=2)
    run("secondary: balance-sheet margin change, Route A", "Y_A balance sheet")
    run("secondary: strict reserves balance-sheet change, Route A", "Y_A strict balance sheet")
    for sat in ("Sat_A strict", "Sat$_A", "Sat_A (four-year)", "Sat_A (two-year)"):
        run(f"secondary: {sat}, Route A", "Y_A", sat=sat)
        run(f"secondary: {sat}, Route B", "Y_B", sat=sat)
    run("secondary: full-record chronic class, Route A", "Y_A", controls=("load share (full record)", "load share (full record) lag1", "out share"))
    run("secondary: full-record chronic class, Route B", "Y_B", controls=("load share (full record)", "load share (full record) lag1", "out share"))
    run("check: per-resident scaling, Route A", "Y_A per resident", controls=("load per resident", "load per resident lag1", "out per resident"))
    run("check: prior-year revenue scaling, Route A", "Y_A prior-year revenue", controls=("load prior-year revenue", "load prior-year revenue lag1", "out prior-year revenue"))
    run("check: personal-income scaling, Route A", "Y_A personal income", controls=("load personal income", "load personal income lag1", "out personal income"))
    # reverse direction (S1): does a falling margin or return predict later saturation?
    for route, ycol in (("A", "Y_A"), ("B", "Y_B")):
        rev = [dict(r, **{"rev lag1": r.get(f"{ycol} lag1", float("nan"))}) for r in scored]
        X, y, g, keep, cnames = design(rev, "Sat_A lag0", "rev", 1, ["load share", "load share lag1", "out share", "unemployment"], True)
        o = wild_cluster(X, y, g, 0, rng)
        o |= {"state-years": len(keep), "reading": f"saturation in year k on the Route {route} outcome in year k-1"}
        results[f"reverse direction, Route {route}"] = o

    # descriptive
    def corr(a, b):
        pairs = [(x, z) for x, z in zip(a, b) if x is not None and z is not None and not math.isnan(x) and not math.isnan(z)]
        if len(pairs) < 3:
            return None
        xs, zs = np.array(pairs).T
        return float(np.corrcoef(xs, zs)[0, 1])
    desc = {
        "correlation of saturation (lag 1) with the load share, scored sample": corr([r.get("Sat_A lag1") for r in scored], [r.get("load share") for r in scored]),
        "as written, partly mechanical: correlation of Bear with saturation": corr([r.get("Bear") for r in scored], [r.get("Sat_A") for r in scored]),
        "as written, partly mechanical: correlation of Ret with saturation": corr([r.get("Ret") for r in scored], [r.get("Sat_A") for r in scored]),
        "identity: share of each year's rise in load landing in each place, pooled (every unit with a full Census record)": identity_shares,
        "local governments' share of the change in chronic load, pooled": (
            sum(abs(r["local load"] - by[(r["state"], r["fy"] - 1)]["local load"]) for r in rows if r["fy"] > FIRST_FY)
            / max(sum(abs(r["local load"] - by[(r["state"], r["fy"] - 1)]["local load"]) + abs(r["Load"] - by[(r["state"], r["fy"] - 1)]["Load"])
                      for r in rows if r["fy"] > FIRST_FY), 1e-9)),
        "federal strain share (federal payments to colleges chronic as of each year), by year": {
            k: (sum(r["federal load"] for r in rows if r["fy"] == k) / max(sum(r["federal payments"] for r in rows if r["fy"] == k), 1e-9))
            for k in range(FIRST_FY, LAST_FY + 1)},
        "spending check (IPEDS spending of colleges counted as part of state government / Census higher-education spending), median by year": {
            k: float(np.nanmedian([r["spending check: IPEDS / Census higher-ed"] for r in rows if r["fy"] == k])) for k in range(FIRST_FY, LAST_FY + 1)},
        "state-years with higher-education aid estimated from IPEDS": sum(1 for r in rows if r["flags"]),
        "left out of the descriptive accounting (Census state-government record missing in some years)": incomplete,
        "flow and balance-sheet margin changes, correlation": corr([r.get("Y_A") for r in scored], [r.get("Y_A balance sheet") for r in scored]),
    }

    (OUT / "downloads.json").write_text(json.dumps({"files": DOWNLOADS, "IPEDS header files": hd_used,
                                                    "header files not served": hd_missing, "IPEDS tables": log},
                                                   indent=1, ensure_ascii=False), encoding="utf-8")
    res = {
        "note": ("Strain test 1 (protocols/strain_test_1_protocol.md with Amendment 1). Registered before analysis but not blind: "
                 "item 23k's descriptive accounting already covered these years, though not in this form."),
        "written at (UTC)": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "verdict": verdict,
        "primary": {"Route A": A, "Route B": B, "Holm (beta < 0)": hb},
        "recession range (S2)": recession,
        "all models": results,
        "descriptive": desc,
        "settings": {"transition window (years)": TAU_TR, "fewest observed years in the window": MIN_OBS_WINDOW,
                     "m_reset": M_RESET, "chronic run": CHRONIC_RUN, "fewest years to classify": MIN_YEARS,
                     "fixed denominator years": list(BASE_YEARS), "bootstrap": f"restricted wild cluster, Webb weights, {DRAWS} draws",
                     "seed": SEED, "family alpha": ALPHA, "dollars": "fiscal 2024, CPI-U (item 23k deflators)",
                     "fiscal calendars": {s: FY_START[s] for s in ("NY", "TX", "AL", "MI")} | {"others": 7},
                     "pension reading": "not run: its source is fixed by a later amendment"},
        "coverage": meta,
    }
    (OUT / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print(json.dumps(verdict, indent=1))


if __name__ == "__main__":
    err = OUT / "run_error.json"
    try:
        main()
        if err.exists():
            err.unlink()
    except BaseException as exc:          # a stop is recorded in the repository, so it can be read without the run log
        import traceback
        OUT.mkdir(parents=True, exist_ok=True)
        err.write_text(json.dumps({"written at (UTC)": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                   "error": f"{type(exc).__name__}: {exc}",
                                   "traceback": traceback.format_exc()[-4000:],
                                   "downloads so far": DOWNLOADS}, indent=1, ensure_ascii=False, default=str),
                       encoding="utf-8")
        raise
