
"""
RICD Strain Test 2 — Cost displacement under indefinite anchoring.

Run:
    python src/strain_test_2.py

Dependencies:
    numpy pandas scipy requests

Frozen protocol:
    protocols/strain_test_2_protocol.md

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

    for key, col in [
        ("D1", "local load"),
        ("D2", "federal load"),
        ("Dstate", "Load"),
    ]:
        d[key] = diff(d, real(d[col])) / den

    d["D"] = d.D1 + d.D2
    d["Dtotal"] = d.D + d.Dstate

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


def college_reconciliation(root, out, d, ref):
    """
    Reconstruct frozen Test 1 college classifications using its own reader.

    Never interpret a missing payment as zero in the audited cohort.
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

    for u, c in colleges.items():
        for fy in range(2005, 2025):
            cy = ref.college_year(c, fy)
            strict = ref.college_year(c, fy, strict=True)

            key = (str(u), fy)

            present = key in p.index

            row = p.loc[key] if present else None

            records.append({
                "unitid": str(u),
                "state": c["state"],
                "fy": fy,
                "chronic": bool(cy["chi"]),
                "nt": bool(cy["NT"]),
                "nt_strict": bool(strict["NT"]),
                "finance_observed": fy in c["series"],
                "payer_observed": present,
                "state_payment": (
                    row.state_payment if present else np.nan
                ),
                "local_payment": (
                    row.local_payment if present else np.nan
                ),
                "federal_payment": (
                    row.federal_payment if present else np.nan
                ),
            })

    c = pd.DataFrame(records)

    c.to_csv(out / "college_years.csv", index=False)

    names = list(payer_columns)

    c["payer_complete"] = c[names].notna().all(axis=1)

    # Reproduce Test 1 using its frozen eligibility boundary.
    # Do not substitute these reconstructed zero-filled values
    # into audited cohort estimates.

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
            d[old],
            f"college aggregate {old}",
            rtol=1e-8,
            atol=1.0,
        )

    sat_rebuilt = sat.reindex(idx).to_numpy(copy=True)
    sat_rebuilt[d.fy.to_numpy() < 2009] = np.nan

    close(sat_rebuilt, d.Sat_A, "college count saturation")

    # Cohort decomposition. A missing payer record is not an exit.

    c = c.merge(
        d[["state", "fy", "deflator", "OSRbar"]],
        on=["state", "fy"],
        how="inner",
        validate="many_to_one",
    )

    for col in names:
        c[col + "_real"] = c[col] * c.deflator

    rows = []

    for state, group in c.groupby("state"):
        for fy in range(2006, 2025):
            prev = group[group.fy == fy - 1].set_index("unitid")
            curr = group[group.fy == fy].set_index("unitid")

            both = prev.index.intersection(curr.index)

            a = prev.loc[both]
            b = curr.loc[both]

            # Known chronic membership at each endpoint.
            relevant = a.chronic | b.chronic

            missing = relevant & ~(
                a.payer_complete & b.payer_complete
            )

            good = relevant & ~missing

            continuing = good & a.chronic & b.chronic
            entering = good & ~a.chronic & b.chronic
            exiting = good & a.chronic & ~b.chronic

            r = {
                "state": state,
                "fy": fy,
                "continuing_n": int(continuing.sum()),
                "entering_n": int(entering.sum()),
                "exiting_n": int(exiting.sum()),
                "unresolved_n": int(missing.sum()),
            }

            den = float(b.OSRbar.iloc[0])

            for col in names:
                key = col + "_real"

                cont = (
                    b.loc[continuing, key]
                    - a.loc[continuing, key]
                ).sum()

                ent = b.loc[entering, key].sum()
                ext = -a.loc[exiting, key].sum()

                direct = (
                    b.loc[good & b.chronic, key].sum()
                    - a.loc[good & a.chronic, key].sum()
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

            r["Dcontinuing"] = (
                r["local_payment_continuing"]
                + r["federal_payment_continuing"]
            )

            r["Lcontinuing_change"] = r[
                "state_payment_continuing"
            ]

            rows.append(r)

    cohort = pd.DataFrame(rows)

    cohort.to_csv(
        out / "payer_cohort_decomposition.csv", index=False
    )

    coverage = {
        "college_frame": meta,
        "header_files_used": hd_used,
        "header_files_missing": hd_missing,
        "college_years": len(c),
        "chronic_years": int(c.chronic.sum()),
        "chronic_missing_payer_years": int(
            (c.chronic & ~c.payer_complete).sum()
        ),
        "unresolved_cohort_pairs": int(
            cohort.unresolved_n.sum()
        ),
        "count_saturation_reproduced": True,
        "payer_aggregates_reproduced": True,
        "historical_location_control_verified": False,
        "pass_through_verified": False,
        "notes": [
            "Frozen Test 1 latest-header assignment retained.",
            "Missing payer records are not assigned zero "
            "in cohort decomposition.",
            "Payer sums are not consolidated social costs.",
        ],
    }

    d = d.merge(
        cohort,
        on=["state", "fy"],
        how="left",
        validate="one_to_one",
    )

    return d, coverage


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
        "scoring_ready": False,
        "registered_verdict_permitted": False,
    }

    write(out / "validation.json", validation)

    try:
        d, identity = prepare(root, out)

        validation["structural_checks"] = True
        validation["accounting_checks"] = True
        validation["identity"] = identity

        ref = load_reference(root)

        d, coverage = college_reconciliation(
            root, out, d, ref
        )

        write(out / "coverage.json", coverage)

        validation["college_aggregate_reproduction"] = True

        # These gates cannot be certified merely from aggregate closure.

        outstanding = [
            "Independent reproduction of committed Test 1 regressions",
            "Historical institution location/control sensitivity",
            "Frozen mutually exclusive Census functional mapping",
            "Payer pass-through audit",
            "Independent review of missingness and stock coverage",
        ]

        validation["outstanding"] = outstanding

        d.to_csv(out / "state_years.csv", index=False)

        for filename, columns in [
            (
                "stock_decomposition.csv",
                [
                    "holdings_real", "debt_real",
                    "C1", "C2", "C3",
                    "C1strict", "C2strict", "Cstrict",
                ],
            ),
            (
                "payer_decomposition.csv",
                [
                    "D", "D1", "D2", "Dstate",
                    "Dtotal", "bearing", "Dshare_change",
                    "Dcontinuing", "unresolved_n",
                ],
            ),
            (
                "expenditure_decomposition.csv",
                ["other_expenditure_real", "E", "E1"],
            ),
        ]:
            d[["state", "fy"] + columns].to_csv(
                out / filename, index=False
            )

        write(out / "validation.json", validation)

        # Numerical estimates are provisional until all protocol
        # validation gates are satisfied.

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

        for route, result in primary.items():
            result["holm_p"] = adjusted[route]

            result["provisional_directional_pass"] = (
                result.get("status") == "estimated"
                and adjusted[route] <= ALPHA
                and result["beta"] * PRIMARY[route][1] > 0
            )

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

        # F companion, with controls at the start year.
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

        sensitivities = sensitivity_analysis(d)

        pd.DataFrame(sensitivities).to_csv(
            out / "sensitivity_results.csv", index=False
        )

        pd.DataFrame(diagnostics).to_csv(
            out / "diagnostic_results.csv", index=False
        )

        pd.DataFrame(EXCLUSIONS).to_csv(
            out / "exclusions.csv", index=False
        )

        results = {
            "test": "RICD Strain Test 2",
            "status": "provisional estimates",
            "registered_verdict": None,
            "primary": primary,
            "specification_comparisons": comparisons,
            "paired_support_pathway": paired,
            "diagnostics": diagnostics,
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
            ],
        }

        write(out / "results.json", results)

        print(
            "Provisional estimation complete. "
            "Registered verdict remains gated.",
            flush=True,
        )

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
