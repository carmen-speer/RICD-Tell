
"""
RICD Strain Test 2 — Cost displacement under indefinite anchoring.

Run:
    python src/strain_test_2.py

Dependencies:
    the locked package list of Test 1 ("requirements v2 lock.txt"),
    Python 3.11.18; run through .github/workflows/strain_test_2.yml.

Frozen protocol:
    protocols/strain_test_2_protocol.md, with Amendment 1
    (college-level Route D, pass-through and historical sensitivities,
    Census coverage audit and functional categories, reproduction gates).

All outputs are written to data/strain_test_2.
Test 1 files are read-only.

Primary inference:
    Restricted wild state-cluster bootstrap.
    Webb six-point weights.
    9,999 draws.
    Holm adjustment across C, D, E, F.

Historical follow-up, not independent confirmation.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import argparse
import hashlib
import importlib.util
import json
import pathlib
import subprocess
import traceback

import numpy as np
import pandas as pd

from scipy.stats import t as student
from scipy.stats import nct

ROOT = pathlib.Path(__file__).resolve().parent.parent

SEED = 20261205
DRAWS = 9999
ALPHA = 0.05

WEBB = np.array([
    -np.sqrt(1.5),
    -1.0,
    -np.sqrt(0.5),
    np.sqrt(0.5),
    1.0,
    np.sqrt(1.5),
])

PRIMARY = {
    "C": ("C3", -1),
    "D": ("D", 1),
    "E": ("E", -1),
    "F": ("F5", -1),
}

CONDITIONAL = ["L", "L1", "O", "U"]
PRE_EXPOSURE = ["L2", "O2", "U2"]

EXCLUSIONS = []

# Route E's functional categories (Amendment 1), Census function codes from
# the Government Finance and Employment Classification Manual. Categories
# are mutually exclusive; "other non-HE" is the rest of the frozen Test 1
# non-higher-education, non-interest boundary, so the categories sum to
# Route E exactly. Functions 87 and 91-94 are outside that frozen boundary.
FUNCTION_MAP = {
    "elementary and secondary education": {"12"},
    "health and hospitals": {"32", "36", "38"},
    "transportation": {"01", "44", "45", "47", "60"},
    "public welfare": {"67", "68", "74", "75", "77", "79"},
}

# Amendment 1: Route C's verdict is reported as measurement failure if
# more than this share of its scored annual differences touch a stock item
# the Census file does not report (which Test 1 reads as zero).
C_MEASUREMENT_FAILURE_SHARE = 0.10

# Test 1's committed primary estimates, reproduced exactly as a gate.
TEST1_PRIMARY = {
    "Y_A": "Route A: flow margin, conservative",
    "Y_B": "Route B: residents' return, conservative",
}


def clean(obj):
    if isinstance(obj, dict):
        return {str(k): clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, np.ndarray)):
        return [clean(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (float, np.floating)):
        return float(obj) if np.isfinite(obj) else None
    return obj


def write(path, obj):
    path.write_text(
        json.dumps(clean(obj), indent=2, allow_nan=False),
        encoding="utf-8",
    )


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def revision(root):
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            text=True,
        ).strip()
    except Exception:
        return None


def close(a, b, label, rtol=1e-8, atol=1e-8):
    require(
        np.allclose(
            np.asarray(a, dtype=float),
            np.asarray(b, dtype=float),
            rtol=rtol,
            atol=atol,
            equal_nan=True,
        ),
        f"Reproduction failed: {label}",
    )


def lag(d, x, n=1):
    return x.groupby(d["state"]).shift(n)


def diff(d, x):
    return x - lag(d, x)


def window(d, x, offsets):
    return pd.concat(
        [lag(d, x, k) for k in offsets],
        axis=1,
    ).sum(axis=1, min_count=len(offsets))


def manifest(root):
    files = [
        "protocols/strain_test_2_protocol.md",
        "protocols/strain_test_1_protocol.md",
        "src/strain_test_1.py",
        "src/strain_test_2.py",
        "src/ending types.py",
        "src/anchor efficiency.py",
        "data/strain_test_1/state_years.csv",
        "data/strain_test_1/identity.csv",
        "data/strain_test_1/results.json",
        "data/strain_test_1/downloads.json",
        "data/strain_test_1/college_coverage.json",
        "data/strain_test_1/field_check.json",
        "data/strain_test_1/field_check_2.json",
        "data/grid_strain/college_payers.csv",
        "data/grid_strain/results.json",
        "data/anchor efficiency/college classes.csv",
    ]

    return {
        "revision": revision(root),
        "seed": SEED,
        "bootstrap_draws": DRAWS,
        "alpha": ALPHA,
        "price_base": 2024,
        "hashes": {
            p: sha256(root / p)
            for p in files
            if (root / p).is_file()
        },
        "missing_manifest_files": [
            p for p in files if not (root / p).is_file()
        ],
        "numerical_tolerances": {
            "reproduction_rtol": 1e-8,
            "identity_absolute_dollars": 1.0,
            "identity_relative": 1e-10,
        },
        "inference": {
            "standard_error": "CRV1",
            "confidence_interval": "cluster-t, two-sided",
            "bootstrap": "restricted wild cluster-t",
            "bootstrap_weights": "Webb",
            "power": "design-based noncentral-t approximation",
        },
    }


def prepare(root, out):
    base = root / "data/strain_test_1"

    d = pd.read_csv(base / "state_years.csv")
    d = d.sort_values(["state", "fy"]).reset_index(drop=True)

    # Census item columns "D" (intergovernmental revenue from local
    # governments) and "U" (miscellaneous revenue) would otherwise be
    # overwritten by Route D and by unemployment; keep them under
    # unambiguous names.
    d = d.rename(columns={"D": "D_census", "U": "U_census"})

    require(
        not d.duplicated(["state", "fy"]).any(),
        "Duplicate state-year keys",
    )

    dc = d[d.state == "DC"].copy()
    dc.to_csv(out / "dc_descriptive.csv", index=False)

    d = d[d.state != "DC"].copy().reset_index(drop=True)

    require(len(d) == 1000, "Expected 1,000 state-years")
    require(d.state.nunique() == 50, "Expected 50 states")

    for state, g in d.groupby("state"):
        require(
            set(g.fy) == set(range(2005, 2025)),
            f"Incomplete annual panel: {state}",
        )

    grid = read_json(root / "data/grid_strain/results.json")
    cpi = grid["deflators"]["CPI-U"]

    factors = {
        int(k): float(cpi["2024"]) / float(v)
        for k, v in cpi.items()
    }

    d["deflator"] = d.fy.map(factors)

    require(
        d.deflator.notna().all() and (d.deflator > 0).all(),
        "Invalid deflators",
    )

    den = d.OSRbar

    require(
        den.notna().all() and (den > 0).all(),
        "Invalid fixed OSR denominator",
    )

    require(
        d.groupby("state").OSRbar.nunique().eq(1).all(),
        "OSR denominator changes within state",
    )

    def real(x):
        return x * d.deflator

    osr = real(d.OSR)
    baseline = osr[d.fy <= 2008].groupby(
        d.loc[d.fy <= 2008, "state"]
    ).mean()

    close(den, d.state.map(baseline), "OSRbar")

    # C: financial holdings and debt, excluding federal transfers.

    d["holdings_real"] = real(
        d.W01 + d.W31 + d.W61
        - d["colleges' holdings (approximate)"]
    )

    d["debt_real"] = real(
        d["44T"] + d["49U"] + d["64V"]
        - d["colleges' debt"]
    )

    d["strict_holdings_real"] = real(
        d.W61 - d["colleges' holdings (approximate)"]
    )

    d["strict_debt_real"] = real(
        d["49U"] + d["64V"] - d["colleges' debt"]
    )

    A = d.holdings_real
    debt = d.debt_real
    As = d.strict_holdings_real
    Ds = d.strict_debt_real

    close(
        A - debt + real(d.a_in),
        real(d["margin (balance sheet)"]),
        "broad stock boundary",
        rtol=1e-7,
        atol=1.0,
    )

    close(
        As - Ds + real(d.a_in),
        real(d["margin (balance sheet, strict)"]),
        "strict stock boundary",
        rtol=1e-7,
        atol=1.0,
    )

    d["C1"] = diff(d, A) / den
    d["C2"] = diff(d, debt) / den
    d["C3"] = d.C1 - d.C2

    d["C1strict"] = diff(d, As) / den
    d["C2strict"] = diff(d, Ds) / den
    d["Cstrict"] = d.C1strict - d.C2strict

    # D: payer expenditure.

    # Test 1's state totals of payments to chronic colleges. A college
    # with no payer row in a year simply drops out of these totals, so
    # their changes mix real payment changes with missing observations.
    # They are kept as a reported comparison; the registered Route D
    # outcome is built from the college-level decomposition
    # (college_reconciliation), which keeps missing apart from exit.
    for key, col in [
        ("D1agg", "local load"),
        ("D2agg", "federal load"),
        ("Dstateagg", "Load"),
    ]:
        d[key] = diff(d, real(d[col])) / den

    d["Dagg"] = d.D1agg + d.D2agg

    total = d.Load + d["local load"] + d["federal load"]

    d["bearing"] = (
        d["local load"] + d["federal load"]
    ) / total.where(total > 0)

    d["Dshare_change"] = diff(d, d.bearing)

    # E: non-HE, non-interest expenditure.

    d["other_expenditure_real"] = real(d.W - d.Out - d.I89)
    d["E"] = diff(d, d.other_expenditure_real) / den
    d["E1"] = diff(d, real(d.Pin)) / den

    # G and controls.

    d["L"] = real(d.Load) / den
    d["O"] = real(d.Out) / den

    d["L1"] = lag(d, d.L)
    d["L2"] = lag(d, d.L, 2)
    d["O2"] = lag(d, d.O, 2)

    d["S"] = lag(d, d.Sat_A)
    d["Sdollar"] = lag(d, d["Sat$_A"])
    d["Sfuture"] = lag(d, d.Sat_A, -1)
    d["S2"] = lag(d, d.Sat_A, 2)

    d["U"] = d.unemployment
    d["personal income real"] = d["personal income"] * d.deflator
    d["U1"] = lag(d, d.U)
    d["U2"] = lag(d, d.U, 2)

    close(d.L, d["load share"], "load share")
    close(d.O, d["out share"], "support share")
    close(d.S, d["Sat_A lag1"], "lagged saturation")

    close(
        (-real(d.Gap) + diff(d, real(d.a_in))) / den,
        d.Y_A,
        "Route A",
    )

    close(diff(d, d.Ret), d.Y_B, "Route B")

    close(
        diff(d, A - debt + real(d.a_in)) / den,
        d["Y_A balance sheet"],
        "Route A balance sheet",
    )

    # Real-dollar identity reconciliation.

    q = pd.DataFrame({
        "state": d.state,
        "fy": d.fy,
        "dLoad": diff(d, real(d.Load)),
        "gap": diff(d, real(d.Gap)),
        "transfer": diff(d, real(d.a_in)),
        "payment": diff(d, real(d.Pin - d.Pret)),
        "other_in": diff(d, real(d.E_oth)),
        "other_out": -diff(d, real(d.W_oth + d.Out_nc)),
    })

    components = [
        "gap", "transfer", "payment", "other_in", "other_out"
    ]

    q = q[q.fy > 2005].copy()

    require(
        q[["dLoad"] + components].notna().all().all(),
        "Missing real identity components",
    )

    q["residual"] = q.dLoad - q[components].sum(axis=1)

    tolerance = 1 + 1e-10 * q[components].abs().sum(axis=1)

    require(
        (q.residual.abs() <= tolerance).all(),
        "Real accounting identity failed",
    )

    old = pd.read_csv(base / "identity.csv")

    require(
        not old.duplicated(["state", "fy"]).any(),
        "Duplicate nominal identity keys",
    )

    require(
        old.residual.notna().all()
        and old.residual.abs().le(1).all(),
        "Nominal accounting identity failed",
    )

    summary = {}

    for name, sub in [
        ("all", q),
        ("positive", q[q.dLoad > 0]),
        ("negative", q[q.dLoad < 0]),
    ]:
        denom = sub.dLoad.sum()
        activity = sub[components].abs().sum()

        summary[name] = {
            "n": len(sub),
            "signed": (
                (sub[components].sum() / denom).to_dict()
                if denom != 0 else None
            ),
            "absolute": (
                (activity / activity.sum()).to_dict()
                if activity.sum() > 0 else None
            ),
        }

    q.to_csv(out / "identity_real.csv", index=False)

    return d, summary


def load_reference(root):
    path = root / "src/strain_test_1.py"

    spec = importlib.util.spec_from_file_location(
        "strain_test_1_reference", path
    )

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def add_windows(d):
    """Forward windows and onset leads (Route F, horizon analysis),
    built after Route D's registered outcome exists."""

    # F: complete forward windows, never extrapolated.

    for y in ["C3", "Cstrict", "D", "E", "Y_A", "Y_B"]:
        for h in (1, 3, 5):
            d[f"{y}_h{h}"] = window(
                d, d[y], [-j for j in range(h)]
            )

            require(
                d.loc[d.fy > 2025 - h, f"{y}_h{h}"]
                .isna().all(),
                f"Horizon endpoint error: {y}, {h}",
            )

        for j in range(5):
            d[f"{y}_onset{j}"] = lag(d, d[y], -j)

    for h in (1, 3, 5):
        d[f"F{h}"] = d[f"C3_h{h}"]

    for h in (3, 5):
        d[f"exposure{h}"] = window(
            d, d.Sat_A, list(range(1, h + 1))
        )

    return d


def college_reconciliation(root, out, d, ref):
    """
    Reconstruct frozen Test 1 college classifications using its own reader,
    verify them against Test 1's committed state totals, and build the
    registered Route D outcome from the college level.

    A missing payer record is never read as zero. A college absent from
    that year's IPEDS header file is closed (or not yet open), and its
    payments that year are truly zero: an actual exit or entry. A college
    present in the header file but without a payer row is unresolved and
    left out of that year's change.
    """

    path = root / "data/grid_strain/college_payers.csv"

    p = pd.read_csv(path, dtype={"unitid": str})

    p = p[p.sector == "public"].copy()

    p["fy"] = pd.to_numeric(
        p["fiscal year"], errors="raise"
    ).astype(int)

    p = p[p.fy.between(2005, 2024)]

    require(
        not p.duplicated(["unitid", "fy"]).any(),
        "Duplicate public institution-year payer keys",
    )

    payer_columns = {
        "state_payment": "paid by state (nominal $)",
        "local_payment": "paid by local (nominal $)",
        "federal_payment": "paid by federal (nominal $)",
        "pell": "of federal: Pell (nominal $)",
    }

    for target, source in payer_columns.items():
        p[target] = pd.to_numeric(p[source], errors="coerce")

    p = p.set_index(["unitid", "fy"])

    ref.s1.table = ref.hook(ref.s1.table)

    hd, hd_used, hd_missing = ref.et.headers()

    log = {}
    fin = ref.et.finance(log)
    ef = ref.et.enrollment(log)

    colleges, meta = ref.colleges(hd, fin, ef)

    require(
        len(colleges) >= 1000,
        "Public-college frame reconstruction failed",
    )

    records = []
    fallbacks = 0

    for u, c in colleges.items():
        for fy in range(2005, 2025):
            cy = ref.college_year(c, fy)
            strict = ref.college_year(c, fy, strict=True)

            key = (str(u), fy)

            present = key in p.index

            row = p.loc[key] if present else None

            header = hd.get(fy)
            hrow = header.get(u) if header is not None else None

            # Historical assignment: that year's header record, else the
            # Test 1 (latest-record) assignment.
            hist_state = None
            hist_public = None
            if hrow is not None:
                hist_state = ref.BY_FIPS.get(
                    ref.s1.fips(hrow.get("FIPS")).zfill(2)
                )
                hist_public = hrow.get("CONTROL") == "1"
            if hist_state is None:
                hist_state = c["state"]
                fallbacks += 1
            if hist_public is None:
                hist_public = True

            ex = c["extra"].get(fy, {})

            records.append({
                "unitid": str(u),
                "state": c["state"],
                "fy": fy,
                "chronic": bool(cy["chi"]),
                "nt": bool(cy["NT"]),
                "nt_strict": bool(strict["NT"]),
                "finance_observed": fy in c["series"],
                "payer_observed": present,
                # 1 in the header file, 0 absent from it, NaN no file
                "in_header": (
                    np.nan if header is None
                    else float(hrow is not None)
                ),
                "hist_state": hist_state,
                "hist_public": bool(hist_public),
                "form": ex.get("form"),
                "state_payment": (
                    row.state_payment if present else np.nan
                ),
                "local_payment": (
                    row.local_payment if present else np.nan
                ),
                "federal_payment": (
                    row.federal_payment if present else np.nan
                ),
                "pell": (
                    row.pell if present else np.nan
                ),
            })

    c = pd.DataFrame(records)

    c.to_csv(out / "college_years.csv", index=False)

    names = ["state_payment", "local_payment", "federal_payment"]

    c["payer_complete"] = c[names].notna().all(axis=1)

    # ---- Reproduce Test 1's state totals and saturation exactly.
    # Test 1 counts a college in a year when it has a payer row, so these
    # checks use that boundary; the reconstructed values are not used as
    # zero-filled observations below.

    observed = c[c.payer_observed].copy()

    for col in names:
        observed[col] = observed[col].fillna(0.0)

    chronic = observed[observed.chronic]

    aggregate = chronic.groupby(["state", "fy"])[names].sum()

    anchored = observed[
        observed.finance_observed
        & (observed.state_payment > 0)
    ].copy()

    sat = anchored.groupby(["state", "fy"]).nt.mean()

    idx = pd.MultiIndex.from_frame(d[["state", "fy"]])

    for new, old in [
        ("state_payment", "Load"),
        ("local_payment", "local load"),
        ("federal_payment", "federal load"),
    ]:
        close(
            aggregate[new].reindex(idx, fill_value=0).to_numpy(),
            d[old].to_numpy(),
            f"college aggregate {old}",
            rtol=1e-8,
            atol=1.0,
        )

    sat_rebuilt = sat.reindex(idx).to_numpy(copy=True)
    sat_rebuilt[d.fy.to_numpy() < 2009] = np.nan

    close(sat_rebuilt, d.Sat_A.to_numpy(), "college count saturation")

    # ---- Pass-through: the share of local payments that is state
    # higher-education aid to local governments (Census M18+Q18+S18, the
    # "higher-ed aid removed" of Test 1), applied to each college's local
    # payment in that state-year; capped at 1.

    ratio = (
        d["higher-ed aid removed"]
        / d["local payments"].where(d["local payments"] > 0)
    ).clip(lower=0.0, upper=1.0).fillna(0.0)

    c = c.merge(
        d[["state", "fy", "deflator", "OSRbar"]].assign(
            passthrough_ratio=ratio.to_numpy()
        ),
        on=["state", "fy"],
        how="inner",
        validate="many_to_one",
    )

    c["federal_nopell"] = c.federal_payment - c.pell
    c["local_net"] = c.local_payment * (1.0 - c.passthrough_ratio)

    value_columns = names + ["federal_nopell", "local_net"]

    for col in value_columns:
        c[col + "_real"] = c[col] * c.deflator

    # ---- Cohort decomposition with exits and entries kept apart from
    # missing observations.

    rows = []

    for state, group in c.groupby("state"):
        group = group.set_index("unitid")
        for fy in range(2006, 2025):
            a = group[group.fy == fy - 1]
            b = group[group.fy == fy]

            both = a.index.intersection(b.index)
            a = a.loc[both]
            b = b.loc[both]

            # open = in that year's header file; closed = absent from it
            a_closed = a.in_header.eq(0.0)
            b_closed = b.in_header.eq(0.0)

            a_ok = a.payer_complete | a_closed
            b_ok = b.payer_complete | b_closed

            a_member = a.chronic & a.payer_complete
            b_member = b.chronic & b.payer_complete

            relevant = a.chronic | b.chronic

            good = relevant & a_ok & b_ok
            unresolved = relevant & ~(a_ok & b_ok)

            continuing = good & a_member & b_member
            entering = good & ~a_member & b_member
            exiting = good & a_member & ~b_member

            r = {
                "state": state,
                "fy": fy,
                "continuing_n": int(continuing.sum()),
                "entering_n": int(entering.sum()),
                "exiting_n": int(exiting.sum()),
                "unresolved_n": int(unresolved.sum()),
            }

            den = float(b.OSRbar.iloc[0])

            for col in value_columns:
                key = col + "_real"

                av = a[key].where(a.payer_complete, 0.0)
                bv = b[key].where(b.payer_complete, 0.0)

                require(
                    av[good & a_member].notna().all()
                    and bv[good & b_member].notna().all(),
                    f"Missing payment in resolved cohort {state} {fy} {col}",
                )

                cont = (bv[continuing] - av[continuing]).sum()
                ent = bv[entering].sum()
                ext = -av[exiting].sum()

                direct = (
                    bv[good & b_member].sum()
                    - av[good & a_member].sum()
                )

                close(
                    cont + ent + ext,
                    direct,
                    f"payer decomposition {state} {fy} {col}",
                    atol=1.0,
                )

                r[col + "_continuing"] = cont / den
                r[col + "_entry"] = ent / den
                r[col + "_exit"] = ext / den
                r[col + "_resolved_change"] = direct / den

            rows.append(r)

    cohort = pd.DataFrame(rows)

    cohort.to_csv(
        out / "payer_cohort_decomposition.csv", index=False
    )

    d = d.merge(
        cohort,
        on=["state", "fy"],
        how="left",
        validate="one_to_one",
    )

    # ---- Route D, registered outcome (protocol section 5): the change in
    # real local plus federal payments to the real-time chronic
    # population, over resolved colleges, scaled by OSRbar.

    d["D1"] = d.local_payment_resolved_change
    d["D2"] = d.federal_payment_resolved_change
    d["Dstate"] = d.state_payment_resolved_change
    d["D"] = d.D1 + d.D2
    d["Dtotal"] = d.D + d.Dstate
    d["Dcontinuing"] = (
        d.local_payment_continuing + d.federal_payment_continuing
    )
    d["Lcontinuing_change"] = d.state_payment_continuing

    # pass-through sensitivities (Amendment 1)
    d["D_netlocal"] = (
        d.local_net_resolved_change + d.federal_payment_resolved_change
    )
    d["D_nopell"] = (
        d.local_payment_resolved_change
        + d.federal_nopell_resolved_change
    )

    # ---- Historical location and control (sensitivity): each college
    # placed by that year's header record, and counted only in years its
    # control is public.

    hist = c[c.payer_observed & c.hist_public].copy()

    for col in names:
        hist[col] = hist[col].fillna(0.0)

    h_anch = hist[hist.finance_observed & (hist.state_payment > 0)]
    s_hist = h_anch.groupby(["hist_state", "fy"]).nt.mean()
    s_hist.index = s_hist.index.set_names(["state", "fy"])

    h_chronic = hist[hist.chronic].copy()
    h_chronic["secondary_real"] = (
        (h_chronic.local_payment + h_chronic.federal_payment)
        * h_chronic.deflator
    )
    sec_hist = h_chronic.groupby(["hist_state", "fy"]).secondary_real.sum()
    sec_hist.index = sec_hist.index.set_names(["state", "fy"])

    d["Sat_A_hist"] = s_hist.reindex(idx).to_numpy(copy=True)
    d.loc[d.fy < 2009, "Sat_A_hist"] = np.nan
    d["S_hist"] = lag(d, d.Sat_A_hist)
    d["secondary_hist_real"] = (
        sec_hist.reindex(idx, fill_value=0.0).to_numpy(copy=True)
    )
    d["D_hist"] = diff(d, d.secondary_hist_real) / d.OSRbar

    coverage = {
        "college_frame": meta,
        "header_files_used": hd_used,
        "header_files_missing": hd_missing,
        "college_years": int(len(c)),
        "chronic_years": int(c.chronic.sum()),
        "chronic_years_without_payer_row": int(
            (c.chronic & ~c.payer_complete).sum()
        ),
        "of_which_absent_from_header_(closed)": int(
            (c.chronic & ~c.payer_complete & c.in_header.eq(0.0)).sum()
        ),
        "unresolved_college_pairs": int(cohort.unresolved_n.sum()),
        "state_years_with_unresolved_pairs": int(
            (cohort.unresolved_n > 0).sum()
        ),
        "entries": int(cohort.entering_n.sum()),
        "exits": int(cohort.exiting_n.sum()),
        "historical_assignment_fallbacks_to_latest_record": int(fallbacks),
        "college_years_moved_state_under_historical_assignment": int(
            (c.hist_state != c.state).sum()
        ),
        "college_years_not_public_under_historical_assignment": int(
            (~c.hist_public).sum()
        ),
        "part_of_state_colleges_on_F2_(holdings_not_removed),_college_years": int(
            (
                (c.state_payment > c.local_payment)
                & c.form.eq("F2")
            ).sum()
        ),
        "count_saturation_reproduced": True,
        "payer_aggregates_reproduced": True,
        "notes": [
            "Primary placement is Test 1's latest-header assignment; "
            "historical assignment is a sensitivity.",
            "Missing payer records are never read as zero; closures "
            "(absent from the header file) are real exits.",
            "Payer sums are not consolidated social costs.",
        ],
    }

    return d, coverage


def census_audit(ref, d, out):
    """
    Re-read the Census state files through Test 1's own reader (SHA-256
    checked), verify them against Test 1, and record (1) which stock items
    each state-year actually reports, since Test 1 reads an absent item as
    zero, (2) Route E's frozen functional categories, and (3) the size of
    the general-expenditure boundary erratum (function 87 is water
    transport and terminals, 90 is liquor stores).
    """

    raw = ref.census()

    stock_codes = ["W01", "W31", "W61", "44T", "49U", "64V"]

    def fn(k):
        return k[1:3] if k[1:3].isdigit() else None

    def fsum(c, codes):
        return sum(
            v for k, v in c.items()
            if k[0] in "EFGJMQS" and fn(k) in codes
        )

    rows = []

    for fy, states in raw.items():
        for s, c in states.items():
            if s == "DC":
                continue
            it = ref.items(c)
            row = {"state": s, "fy": int(fy)}
            missing = [k for k in stock_codes if k not in c]
            row["stock_items_missing"] = ";".join(missing)
            row["stock_complete"] = not missing
            row["interest_reported"] = "I89" in c
            row["general_expenditure"] = it["general expenditure"]
            row["higher_ed_institutional"] = it["higher-ed institutional"]
            for name, codes in FUNCTION_MAP.items():
                row["fn: " + name] = fsum(c, codes)
            row["function 87 (water transport)"] = fsum(c, {"87"})
            row["function 90 (liquor stores)"] = fsum(c, {"90"})
            rows.append(row)

    a = pd.DataFrame(rows)

    d = d.merge(a, on=["state", "fy"], how="left", validate="one_to_one")

    require(
        d.general_expenditure.notna().all(),
        "Census re-read lacks a scored state-year",
    )

    # The re-read must give Test 1's W exactly.
    w = (
        d.general_expenditure
        - d.higher_ed_institutional
        - d["higher-ed aid removed"]
        - d["state student grants, public colleges"]
        + d.Out
    )
    close(w, d.W, "Census re-read against Test 1 W", rtol=1e-8, atol=1.0)

    den = d.OSRbar

    def real(x):
        return x * d.deflator

    gnh = d.W - d.Out - d.I89

    named = 0.0
    for name in FUNCTION_MAP:
        d["E: " + name] = diff(d, real(d["fn: " + name])) / den
        named = named + d["fn: " + name]

    d["fn: other non-HE"] = gnh - named
    d["E: other non-HE"] = diff(d, real(d["fn: other non-HE"])) / den

    close(
        sum(d["E: " + k] for k in list(FUNCTION_MAP) + ["other non-HE"]),
        d.E,
        "functional categories sum to Route E",
        rtol=1e-8,
        atol=1e-9,
    )

    # erratum sensitivity: the general-expenditure boundary as the Census
    # defines it (water transport in, liquor stores out)
    gnh_census = gnh + d["function 87 (water transport)"] - d["function 90 (liquor stores)"]
    d["E_census_boundary"] = diff(d, real(gnh_census)) / den

    d["stock_complete_pair"] = (
        d.stock_complete & lag(d, d.stock_complete.astype(float)).eq(1.0)
    )

    a.to_csv(out / "census_audit.csv", index=False)

    scored = d[d.fy >= 2010]

    audit = {
        "state_years_read": int(len(a)),
        "scored_state_years_with_a_missing_stock_item": int(
            (~scored.stock_complete).sum()
        ),
        "scored_C_differences_touching_a_missing_stock_item": int(
            (~scored.stock_complete_pair).sum()
        ),
        "share_of_scored_C_differences_touching_a_missing_stock_item": float(
            (~scored.stock_complete_pair).mean()
        ),
        "missing_by_item": {
            k: int((~a.stock_complete & a.stock_items_missing.str.contains(k)).sum())
            for k in stock_codes
        },
        "state_years_without_interest_reported": int((~a.interest_reported).sum()),
        "function_87_share_of_general_expenditure": float(
            a["function 87 (water transport)"].sum() / a.general_expenditure.sum()
        ),
        "function_90_share_of_general_expenditure": float(
            a["function 90 (liquor stores)"].sum() / a.general_expenditure.sum()
        ),
        "census_reread_matches_test_1": True,
        "functional_categories_close": True,
    }

    return d, audit


def eligible(d, columns, label):
    columns = list(dict.fromkeys(columns))

    z = d[["state", "fy"] + columns].copy()
    z = z.replace([np.inf, -np.inf], np.nan)

    bad = z[columns].isna().any(axis=1)

    for _, r in z.loc[bad].iterrows():
        EXCLUSIONS.append({
            "model": label,
            "state": r.state,
            "fy": int(r.fy),
            "reason": "; ".join(
                c for c in columns if pd.isna(r[c])
            ),
        })

    return d.loc[z.index[~bad]].copy()


def design(z, exposure, controls, year_fe=True, trends=False):
    blocks = [
        z[[exposure] + controls].to_numpy(dtype=float),
        pd.get_dummies(z.state, dtype=float).to_numpy(),
    ]

    if year_fe:
        blocks.append(
            pd.get_dummies(
                z.fy, drop_first=True, dtype=float
            ).to_numpy()
        )

    if trends:
        trends_matrix = (
            pd.get_dummies(
                z.state, drop_first=year_fe, dtype=float
            ).to_numpy()
            * (z.fy.to_numpy()[:, None] - 2005)
        )
        blocks.append(trends_matrix)

    return np.column_stack(blocks)


def cluster_fit(X, y, groups):
    n, k = X.shape

    gs, gi = np.unique(groups, return_inverse=True)
    G = len(gs)

    require(n > k, "Insufficient residual degrees of freedom")
    require(G > 1, "Insufficient clusters")
    require(
        np.linalg.matrix_rank(X) == k,
        "Rank-deficient regression design",
    )

    P = np.linalg.pinv(X)
    b = P @ y
    e = y - X @ b

    correction = G / (G - 1) * (n - 1) / (n - k)

    score = np.bincount(
        gi, weights=P[0] * e, minlength=G
    )

    se = np.sqrt(correction * np.sum(score ** 2))

    require(
        np.isfinite(se) and se > 0,
        "Zero or invalid clustered standard error",
    )

    return b, e, P, gi, correction, se


def mde(se, G, sign):
    """
    Approximate 80% power at the conservative first Holm threshold.
    Uses actual design-based clustered standard error.
    """

    crit = student.ppf(1 - ALPHA / 4, G - 1)

    lo, hi = 0.0, 20.0

    for _ in range(60):
        mid = (lo + hi) / 2

        power = nct.sf(crit, G - 1, mid)

        if power >= 0.8:
            hi = mid
        else:
            lo = mid

    return float(sign * hi * se)


def fit(
    d,
    y,
    controls,
    sign,
    label,
    exposure="S",
    year_fe=True,
    trends=False,
    draws=DRAWS,
):
    try:
        z = eligible(d, [y, exposure] + controls, label)

        X = design(z, exposure, controls, year_fe, trends)
        v = z[y].to_numpy(dtype=float)

        b, e, P, gi, correction, se = cluster_fit(
            X, v, z.state.to_numpy()
        )

        G = len(np.unique(gi))
        observed = b[0] / se

        # Restricted model under H0: exposure coefficient = 0.

        Xr = X[:, 1:]

        fitted = Xr @ (np.linalg.pinv(Xr) @ v)
        er = v - fitted

        # Precompute cluster-specific contributions.
        # Equivalent to refitting each bootstrap sample.

        membership = np.eye(G)[gi]

        shocks = er[:, None] * membership

        beta_shocks = P @ shocks

        residual_shocks = shocks - X @ beta_shocks

        cluster_scores = membership.T @ (
            P[0, :, None] * residual_shocks
        )

        rng = np.random.default_rng(SEED)

        hits = 0
        two_hits = 0
        opposite_hits = 0

        for start in range(0, draws, 256):
            batch = min(256, draws - start)

            weights = rng.choice(WEBB, size=(G, batch))

            bs = beta_shocks[0] @ weights

            scores = cluster_scores @ weights

            ss = np.sqrt(
                correction * np.sum(scores ** 2, axis=0)
            )

            require(
                np.all(np.isfinite(ss) & (ss > 0)),
                f"Degenerate bootstrap draw: {label}",
            )

            ts = bs / ss

            hits += int(
                np.sum(sign * ts >= sign * observed)
            )

            opposite_hits += int(
                np.sum(-sign * ts >= -sign * observed)
            )

            two_hits += int(
                np.sum(np.abs(ts) >= abs(observed))
            )

        crit = student.ppf(0.975, G - 1)

        return {
            "model": label,
            "outcome": y,
            "exposure": exposure,
            "controls": controls,
            "status": "estimated",
            "beta": float(b[0]),
            "se": float(se),
            "t": float(observed),
            "ci_low": float(b[0] - crit * se),
            "ci_high": float(b[0] + crit * se),
            "p": (hits + 1) / (draws + 1),
            "p_opposite": (
                (opposite_hits + 1) / (draws + 1)
            ),
            "p_two_sided": (
                (two_hits + 1) / (draws + 1)
            ),
            "n": len(z),
            "clusters": G,
            "first_year": int(z.fy.min()),
            "last_year": int(z.fy.max()),
            "direction": sign,
            "draws": draws,
            "mde_80_approx": mde(se, G, sign),
        }

    except (ValueError, np.linalg.LinAlgError) as exc:
        return {
            "model": label,
            "outcome": y,
            "exposure": exposure,
            "status": "unestimable",
            "reason": str(exc),
            "p": 1.0,
        }


def holm(pvalues):
    order = sorted(pvalues, key=pvalues.get)
    m = len(order)

    adjusted = {}
    running = 0.0

    for i, name in enumerate(order):
        running = max(
            running,
            min(1.0, (m - i) * pvalues[name]),
        )
        adjusted[name] = running

    return adjusted


def paired_difference(d, y, controls_a, controls_b, exposure="S"):
    """
    Paired unrestricted wild cluster bootstrap for theta - beta.
    Identical observations and state weights in both specifications.
    Diagnostic only; not causal mediation.
    """

    try:
        z = eligible(
            d,
            [y, exposure] + controls_a + controls_b,
            f"paired_difference_{y}",
        )

        v = z[y].to_numpy(dtype=float)

        Xa = design(z, exposure, controls_a)
        Xb = design(z, exposure, controls_b)

        a, ea, Pa, gi, _, _ = cluster_fit(
            Xa, v, z.state.to_numpy()
        )

        b, eb, Pb, _, _, _ = cluster_fit(
            Xb, v, z.state.to_numpy()
        )

        G = len(np.unique(gi))
        membership = np.eye(G)[gi]

        shocks_a = Pa[0] @ (ea[:, None] * membership)
        shocks_b = Pb[0] @ (eb[:, None] * membership)

        estimate = a[0] - b[0]

        rng = np.random.default_rng(SEED)
        weights = rng.choice(WEBB, size=(G, DRAWS))

        errors = (shocks_a - shocks_b) @ weights

        low, high = np.quantile(errors, [0.025, 0.975])

        return {
            "outcome": y,
            "theta_minus_beta": float(estimate),
            "ci_low": float(estimate - high),
            "ci_high": float(estimate - low),
            "n": len(z),
            "clusters": G,
            "draws": DRAWS,
        }

    except (ValueError, np.linalg.LinAlgError) as exc:
        return {
            "outcome": y,
            "status": "unestimable",
            "reason": str(exc),
        }


def compare_specifications(d, y, sign):
    common = eligible(
        d,
        [y, "S"] + CONDITIONAL,
        f"common_{y}",
    )

    return [
        fit(
            common, y, ["U"], sign,
            f"{y}: broader common sample"
        ),
        fit(
            common, y, CONDITIONAL, sign,
            f"{y}: conditional common sample"
        ),
        fit(
            d, y, PRE_EXPOSURE, sign,
            f"{y}: pre-exposure controls"
        ),
    ]


def horizon_analysis(d):
    results = []

    for outcome, sign in [
        ("C3", -1),
        ("Cstrict", -1),
        ("D", 1),
        ("E", -1),
        ("Y_A", -1),
        ("Y_B", -1),
    ]:
        common = eligible(
            d,
            ["S", "U1", f"{outcome}_h5"],
            f"{outcome}: common horizon sample",
        )

        for h in (1, 3, 5):
            y = f"{outcome}_h{h}"

            for name, sample in [
                ("common", common),
                ("maximum", d),
            ]:
                r = fit(
                    sample, y, ["U1"], sign,
                    f"{outcome}: horizon {h}, {name}"
                )

                r["horizon"] = h
                r["sample_type"] = name
                r["annualized_beta"] = (
                    r["beta"] / h if "beta" in r else None
                )

                results.append(r)

            # Exclude any forward window touching 2020–2022.

            pandemic = d[
                ~d.fy.map(
                    lambda t: any(
                        t + j in (2020, 2021, 2022)
                        for j in range(h)
                    )
                )
            ]

            results.append(
                fit(
                    pandemic, y, ["U1"], sign,
                    f"{outcome}: horizon {h}, pandemic excluded"
                )
            )

            for exposure in ("exposure3", "exposure5"):
                results.append(
                    fit(
                        d, y, ["U1"], sign,
                        f"{outcome}: horizon {h}, {exposure}",
                        exposure=exposure,
                    )
                )

        for j in range(5):
            results.append(
                fit(
                    common,
                    f"{outcome}_onset{j}",
                    ["U1"],
                    sign,
                    f"{outcome}: onset year {j}",
                )
            )

    return results


def sensitivity_analysis(d):
    results = []

    for route, (y, sign) in PRIMARY.items():
        controls = ["U1"] if route == "F" else ["U"]

        results.append(
            fit(
                d, y, controls, sign,
                f"{route}: dollar saturation",
                exposure="Sdollar",
            )
        )

        results.append(
            fit(
                d, y, [], sign,
                f"{route}: no unemployment control"
            )
        )

        results.append(
            fit(
                d, y, controls, sign,
                f"{route}: no year FE",
                year_fe=False,
            )
        )

        results.append(
            fit(
                d, y, controls, sign,
                f"{route}: state trends",
                trends=True,
            )
        )

        results.append(
            fit(
                d, y, controls, sign,
                f"{route}: future exposure diagnostic",
                exposure="Sfuture",
            )
        )

        reverse = d.copy()
        reverse["reverse_exposure"] = lag(reverse, reverse[y])

        results.append(
            fit(
                reverse, "Sat_A", ["U"], sign,
                f"{route}: reverse direction",
                exposure="reverse_exposure",
            )
        )

        if route == "F":
            pandemic = d[
                ~d.fy.map(
                    lambda t: any(
                        t + j in (2020, 2021, 2022)
                        for j in range(5)
                    )
                )
            ]
        else:
            pandemic = d[~d.fy.isin([2020, 2021, 2022])]

        results.append(
            fit(
                pandemic, y, controls, sign,
                f"{route}: pandemic excluded"
            )
        )

        for state in sorted(d.state.unique()):
            results.append(
                fit(
                    d[d.state != state],
                    y, controls, sign,
                    f"{route}: omit {state}",
                )
            )

        for name, denom in [
            ("per resident", d.population),
            ("prior-year revenue", lag(d, d.OSR * d.deflator)),
            ("personal income", d["personal income real"]),
        ]:
            scaled = d.copy()

            # For horizons, scale each annual outcome before summing.
            if route == "F":
                annual = (
                    scaled.C3 * scaled.OSRbar
                    / denom.where(denom > 0)
                )
                scaled["scaled_y"] = window(
                    scaled, annual, [0, -1, -2, -3, -4]
                )
            else:
                scaled["scaled_y"] = (
                    scaled[y] * scaled.OSRbar
                    / denom.where(denom > 0)
                )

            results.append(
                fit(
                    scaled, "scaled_y", controls, sign,
                    f"{route}: {name}"
                )
            )

    return results


def amendment_sensitivities(d):
    """Sensitivities registered by Amendment 1."""

    results = []

    results.append(fit(
        d[d.stock_complete_pair], "C3", ["U"], -1,
        "C: complete stock records only",
    ))

    for y, label in [
        ("D_netlocal", "D: local payments net of state pass-through"),
        ("D_nopell", "D: federal payments without Pell"),
        ("Dagg", "D: Test 1 state totals (missing rows not separated)"),
    ]:
        results.append(fit(d, y, ["U"], 1, label))

    for route, (y, sign) in PRIMARY.items():
        controls = ["U1"] if route == "F" else ["U"]
        outcome = "D_hist" if route == "D" else y
        results.append(fit(
            d, outcome, controls, sign,
            f"{route}: historical location and control",
            exposure="S_hist",
        ))

    results.append(fit(
        d, "E_census_boundary", ["U"], -1,
        "E: Census general-expenditure boundary (erratum check)",
    ))

    return results


def reproduce_test1(root, d):
    """Gate: Test 1's two primary estimates, refit here, must match the
    committed results exactly (coefficient and CRV1 standard error)."""

    committed = read_json(root / "data/strain_test_1/results.json")["all models"]

    report = {}

    for y, label in TEST1_PRIMARY.items():
        r = fit(d, y, ["L", "L1", "O", "U"], -1, f"test1_{y}", draws=0)
        require(r.get("status") == "estimated", f"Test 1 refit failed: {y}")
        old = committed[label]
        close(r["beta"], old["beta"], f"Test 1 beta {y}", rtol=1e-8, atol=1e-12)
        close(r["se"], old["se (CRV1)"], f"Test 1 SE {y}", rtol=1e-8, atol=1e-12)
        require(r["n"] == old["state-years"], f"Test 1 sample size {y}")
        report[y] = {"beta": r["beta"], "committed_beta": old["beta"],
                     "se": r["se"], "committed_se": old["se (CRV1)"], "n": r["n"]}

    return report


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--root", type=pathlib.Path, default=ROOT
    )

    args = parser.parse_args()

    root = args.root.resolve()
    out = root / "data/strain_test_2"
    out.mkdir(parents=True, exist_ok=True)

    error_path = out / "run_error.json"

    if error_path.exists():
        error_path.unlink()

    source_manifest = manifest(root)

    write(out / "implementation_manifest.json", source_manifest)

    validation = {
        "structural_checks": False,
        "accounting_checks": False,
        "test1_reproduced": False,
        "college_aggregates_reproduced": False,
        "payer_decomposition_closed": False,
        "census_reread_verified": False,
        "horizon_endpoints_verified": False,
        "scoring_ready": False,
    }

    write(out / "validation.json", validation)

    try:
        d, identity = prepare(root, out)

        validation["structural_checks"] = True
        validation["accounting_checks"] = True
        validation["identity"] = identity

        validation["test1_reproduction"] = reproduce_test1(root, d)
        validation["test1_reproduced"] = True

        ref = load_reference(root)

        d, coverage = college_reconciliation(root, out, d, ref)

        validation["college_aggregates_reproduced"] = True
        validation["payer_decomposition_closed"] = True

        d, census = census_audit(ref, d, out)

        coverage["census"] = census
        validation["census_reread_verified"] = True

        write(out / "coverage.json", coverage)

        d = add_windows(d)

        validation["horizon_endpoints_verified"] = True
        validation["scoring_ready"] = True

        write(out / "validation.json", validation)

        d.to_csv(out / "state_years.csv", index=False)

        for filename, columns in [
            (
                "stock_decomposition.csv",
                [
                    "holdings_real", "debt_real",
                    "C1", "C2", "C3",
                    "C1strict", "C2strict", "Cstrict",
                    "stock_complete", "stock_items_missing",
                ],
            ),
            (
                "payer_decomposition.csv",
                [
                    "D", "D1", "D2", "Dstate", "Dtotal",
                    "Dcontinuing", "D_netlocal", "D_nopell",
                    "Dagg", "D_hist", "bearing", "Dshare_change",
                    "continuing_n", "entering_n", "exiting_n",
                    "unresolved_n",
                ],
            ),
            (
                "expenditure_decomposition.csv",
                ["other_expenditure_real", "E", "E1", "E_census_boundary"]
                + ["E: " + k for k in list(FUNCTION_MAP) + ["other non-HE"]],
            ),
        ]:
            d[["state", "fy"] + columns].to_csv(
                out / filename, index=False
            )

        # ---- Primary family (protocol section 10)

        primary = {}

        for route, (y, sign) in PRIMARY.items():
            print(f"Estimating primary route {route}", flush=True)

            controls = ["U1"] if route == "F" else ["U"]

            primary[route] = fit(
                d, y, controls, sign, f"primary_{route}"
            )

        adjusted = holm({
            k: v.get("p", 1.0)
            for k, v in primary.items()
        })

        c_share = census["share_of_scored_C_differences_touching_a_missing_stock_item"]

        verdict = {}

        for route, result in primary.items():
            result["holm_p"] = adjusted[route]

            if result.get("status") != "estimated":
                verdict[route] = "unestimable (p = 1 in the family)"
            elif route in ("C", "F") and c_share > C_MEASUREMENT_FAILURE_SHARE:
                verdict[route] = (
                    "measurement failure: missing Census stock items "
                    f"touch {c_share:.1%} of scored differences "
                    f"(threshold {C_MEASUREMENT_FAILURE_SHARE:.0%})"
                )
            elif adjusted[route] <= ALPHA and result["beta"] * PRIMARY[route][1] > 0:
                verdict[route] = "pass: association in the predicted direction"
            else:
                verdict[route] = "no pass"

            result["verdict"] = verdict[route]

        passes = [r for r, v in verdict.items() if v.startswith("pass")]

        registered_verdict = {
            "routes": verdict,
            "routes that pass": passes,
            "overall": (
                "at least one route passes" if passes
                else "no route passes: inconclusive (no registered equivalence margin)"
            ),
            "reading (protocol section 11)": [
                "A pass supports an association consistent with that route only.",
                "D alone supports secondary expenditure growth, not system deterioration.",
                "Multiple passes need not represent independent costs.",
                "Opposite-direction estimates are reported, not claimed as significant.",
            ],
        }

        comparisons = []

        for y, sign in [
            ("C3", -1),
            ("D", 1),
            ("E", -1),
            ("Y_A", -1),
            ("Y_B", -1),
        ]:
            comparisons.extend(
                compare_specifications(d, y, sign)
            )

        comparisons.append(
            fit(
                d, "F5",
                ["L", "L1", "O", "U1"],
                -1, "F5: conditional companion",
            )
        )

        pd.DataFrame(comparisons).to_csv(
            out / "specification_comparison.csv", index=False
        )

        diagnostics = []

        for y, sign in [
            ("C1", -1),
            ("C2", 1),
            ("Cstrict", -1),
            ("C1strict", -1),
            ("C2strict", 1),
            ("D1", 1),
            ("D2", 1),
            ("Dstate", 1),
            ("Dtotal", 1),
            ("bearing", 1),
            ("Dshare_change", 1),
            ("Dcontinuing", 1),
            ("Lcontinuing_change", 1),
            ("E1", 1),
            ("L", 1),
            ("O", 1),
        ]:
            diagnostics.append(
                fit(d, y, ["U"], sign, f"diagnostic_{y}")
            )

        functional = [
            fit(d, "E: " + k, ["U"], -1, f"functional_{k}")
            for k in list(FUNCTION_MAP) + ["other non-HE"]
        ]

        pd.DataFrame(functional).to_csv(
            out / "functional_results.csv", index=False
        )

        paired = [
            paired_difference(
                d, y, ["U"], CONDITIONAL
            )
            for y in ["Y_A", "Y_B", "C3", "D", "E"]
        ]

        print("Estimating horizon models", flush=True)

        horizons = horizon_analysis(d)

        pd.DataFrame(horizons).to_csv(
            out / "horizon_results.csv", index=False
        )

        print("Estimating sensitivity models", flush=True)

        sensitivities = sensitivity_analysis(d) + amendment_sensitivities(d)

        pd.DataFrame(sensitivities).to_csv(
            out / "sensitivity_results.csv", index=False
        )

        pd.DataFrame(diagnostics).to_csv(
            out / "diagnostic_results.csv", index=False
        )

        pd.DataFrame(EXCLUSIONS).drop_duplicates().to_csv(
            out / "exclusions.csv", index=False
        )

        results = {
            "test": "RICD Strain Test 2",
            "status": "registered (protocol with Amendment 1)",
            "registered_verdict": registered_verdict,
            "primary": primary,
            "specification_comparisons": comparisons,
            "paired_support_pathway": paired,
            "diagnostics": diagnostics,
            "functional_categories (exploratory)": functional,
            "identity": identity,
            "validation": validation,
            "limitations": [
                "Historical follow-up, not blind confirmation.",
                "No causal displacement claim.",
                "No equivalence claim from nonsignificance.",
                "Secondary expenditure is not itself harm.",
                "Financial position is nonconventional.",
                "College holdings are approximate.",
                "F2 balance-sheet coverage is incomplete.",
                "Conduit debt can affect stock measures.",
                "No consolidated sum across cost routes.",
                "The real-time chronic class only grows, so Route D's change "
                "partly reflects colleges joining it; read with the "
                "continuing-college decomposition.",
                "Estimates were seen during review of the provisional "
                "implementation before Amendment 1 was registered "
                "(recorded in the amendment).",
            ],
        }

        write(out / "results.json", results)

        print(json.dumps(clean(registered_verdict), indent=1), flush=True)

    except (Exception, SystemExit) as exc:
        write(
            error_path,
            {
                "error": str(exc),
                "traceback": traceback.format_exc(),
                "validation": validation,
            },
        )

        raise


if __name__ == "__main__":
    main()
