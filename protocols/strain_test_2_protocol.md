# Strain Test 2: Cost displacement under indefinite anchoring

Protocol draft — December 5, 2026. Historical follow-up to Strain Test 1; not blind confirmation. Freeze before running new outcome regressions.

## 1. Question and hypotheses

Does continued support of nontransitioning public colleges predict resource strain outside the primary state flow and resident-return outcomes examined in Test 1? The hypotheses are [Formalized, untested]. Candidate destinations are financial-stock depletion (C), secondary-payer expenditure (D), displacement of other expenditure (E), and deferred financial deterioration (F). Support-mediated strain (G) is a diagnostic hypothesis. No additional cost, opposite-direction associations, and offsetting benefits remain admissible outcomes.

## 2. Population and inputs

Retain the 50-state FY2005–2024 population, DC descriptive only, frozen Test 1 real-time chronic and five-year nontransition classifications, and count-weighted saturation Sat_A. Use dollar-weighted saturation as sensitivity. Inputs: data/strain_test_1/state_years.csv, identity.csv, results.json; data/grid_strain/college_payers.csv; src/strain_test_1.py and its existing Census/IPEDS inputs. Preserve Test 1 outputs unchanged. Pin source revisions and hashes in the implementation manifest. Verify field mappings and coverage before scoring; unavailable fields are not zeros.

Let S(s,t) = Sat_A, L(s,t) = real chronic load / fixed real OSRbar, O(s,t) = real total support / OSRbar, U(s,t) = unemployment. OSRbar is the Test 1 state-specific fixed FY2005–2008 real own-source revenue denominator. Use a consistent price base and deflate each annual stock or flow before differencing. Require positive denominators and complete annual observations for each required window. Report exclusions by state, year and reason.

## 3. Estimands

Primary broader association for each annual outcome Y:

    Y(s,t) = state_FE + year_FE + theta*S(s,t-1) + delta*U(s,t) + error.

Conditional companion:

    Y(s,t) = state_FE + year_FE + beta*S(s,t-1)
             + gamma1*L(s,t) + gamma2*L(s,t-1) + gamma3*O(s,t)
             + delta*U(s,t) + error.

Compare on identical samples. A further sensitivity uses pre-exposure support, load and unemployment at t-2. Neither specification identifies a causal effect; differences are not causal mediation estimates. Contemporaneous controls can remove pathways or introduce bias.

## 4. Route C — financial stocks

Let A and D be real financial holdings and debt using Test 1 boundaries. Exclude annual federal transfers from financial stocks. Define C1 = change(A)/OSRbar; C2 = change(D)/OSRbar; C3 = C1-C2. Primary outcome C3, predicted theta < 0. C1 negative and C2 positive are component diagnostics. Repeat with strict Test 1 holdings/debt boundaries. Retain explicit warnings about approximate college assets, F2 coverage, conduit debt and nonconventional net financial position.

## 5. Route D — secondary payer expenditure

Let P^S, P^L and P^F be real state, local and federal payments to the real-time chronic public-college population. Primary outcome D = change(P^L + P^F)/OSRbar, predicted theta > 0. Report local and federal components, state payments, total payments and secondary share (P^L+P^F)/(P^S+P^L+P^F), undefined at zero denominator. Share growth alone is not absolute burden growth.

For each payer q and state, decompose payment changes exactly:

    change(P^q) = sum over continuing colleges of change(P_i^q)
                + sum over entrants of current P_i^q
                - sum over exits of previous P_i^q.

Use real dollars in both periods. Distinguish actual entry/exit from missing observations; do not assign missing payments zero. Report continuing-population estimates and composition terms. Increasing secondary payments with falling state payments is consistent with substitution; both increasing is consistent with distributed expansion. Neither proves harm to secondary anchors. Check payer definitions and intergovernmental pass-through before any consolidated total.

## 6. Route E — other expenditure

Let G_NH be real non-higher-education, non-interest general expenditure using frozen Test 1 exclusions. Primary outcome E = change(G_NH)/OSRbar, predicted theta < 0. Report change in resident payments Pin / OSRbar as a revenue-side diagnostic, not a measure of individual tax burden. Exploratory functional decomposition: elementary/secondary education, health/hospitals, transportation, welfare, other non-HE functions. Freeze mutually exclusive Census category mapping before category regressions; no parent/component double counting. Report all categories, regardless of primary result. Expenditure changes do not directly measure service quality or welfare.

## 7. Route F — deferred deterioration

For annual outcome Y_m define Z_m,h(s,t) = sum of Y_m(s,t+j), j=0,...,h-1. Horizons h=1,3,5. Primary outcome five-year cumulative C3, predicted coefficient < 0. Estimate:

    Z_m,h(s,t) = state_FE + start_year_FE + b_h*S(s,t-1)
                 + delta_h*U(s,t-1) + error.

No extrapolation past 2024. Use common eligible samples for horizon comparisons and report maximum available samples separately. Report b_h/h as well as cumulative b_h. Cluster by state to account for overlapping windows. A cumulative association alone does not establish a delayed onset. For onset diagnostics report individual future-year outcomes using the same baseline exposure and sample.

Persistent-exposure companion: C_h(s,t) = sum of S(s,t-j), j=1,...,h, for h=3,5; use C_3 in place of S(s,t-1) in the horizon regression, with C_5 sensitivity. Units are saturation-years, not a resource stock. Complete exposure and outcome windows required.

## 8. Route G — support pathway diagnostic

Re-estimate original A and B outcomes under both section 3 specifications. Regress L and O separately on lagged S, state/year FE and unemployment. Predicted signature: positive support association and more adverse broader resource association than conditional association. Estimate theta-beta with paired state-cluster bootstrap draws on identical samples. Check support associations among continuing colleges to distinguish shared population construction. This is diagnostic, not a scored mediation test.

## 9. Accounting reconciliation

Retain Test 1 identity:

    dLoad = dGap + da_in + (dPin-dPret)
            + (dE_oth+dP_prod) - (dW_oth+dOut_nc).

Check every eligible residual using scale-aware numerical tolerance. Recompute real component differences from annual levels, not by deflating nominal differences with a single-year deflator. For each component Q_k report signed pooled contribution sum(Q_k)/sum(dLoad), when denominator nonzero, and absolute activity sum(abs(Q_k))/sum_j sum(abs(Q_j)), when denominator positive. Repeat signed contributions for positive and negative load changes separately. Identity closure is algebraic, not causal evidence. Do not add stock changes, transfers and expenditure changes as a total cost without consolidated reconciliation.

## 10. Scoring and inference

Four primary directional hypotheses: C3 negative, D positive, E negative, five-year F negative. Broader specifications primary; conditional companions secondary. State and year fixed effects; restricted wild state-cluster bootstrap, Webb weights, 9,999 draws; Holm correction across four primary tests, familywise alpha 0.05. Report coefficients, two-sided confidence intervals, raw and adjusted directional p-values, sample sizes and cluster counts. Freeze bootstrap seed and implementation details before execution. Unestimable primary tests receive p=1 for family correction and are marked unestimable, not null evidence. Report minimum detectable effects with actual design and dependence; no equivalence claim absent a prospectively justified equivalence margin.

Sensitivity checks: count/dollar weighting, Test 1 scaling variants, unemployment/year-control variants, continuing populations, historical location/control classification, missingness, pandemic exclusion (2020–2022), strict stocks, state trends, leave-one-state-out, reverse-direction and future-exposure diagnostics. Secondary results are exploratory; report all, not only significant results. For horizon pandemic exclusion remove windows containing excluded years.

## 11. Verdicts

A Holm-corrected primary pass supports an association consistent with that route only. D alone supports secondary expenditure growth, not system deterioration. Multiple passes need not represent independent costs. No pass is inconclusive unless a separately registered equivalence criterion is satisfied. Report opposite-direction estimates and intervals; any formal opposite-direction significance claim requires a separately controlled two-sided family. Measurement failure precludes a substantive verdict for affected routes. Do not infer that nontransition means absence of institutional value or that the net social cost is positive.

## 12. Implementation and validation gates

Proposed script: src/strain_test_2.py. Outputs under data/strain_test_2/: state_years.csv, stock_decomposition.csv, payer_decomposition.csv, expenditure_decomposition.csv, horizon_results.csv, specification_comparison.csv, coverage.json, validation.json, results.json. Reuse frozen Test 1 definitions rather than silently modifying them. Validate Test 1 reproduction, source hashes, unique state-year and institution-year keys, real-dollar units, population classifications, missingness, accounting and payer closure, and horizon endpoints. Halt scoring on failed structural/accounting validation. Document numerical tolerances and any amendments before inspecting new regression results.

## 13. Registration status and limitations

This is a historical follow-up informed by Test 1, not independent confirmation. Freeze the protocol and implementation mappings before new regressions. Future unseen fiscal years may support prospective confirmation; a single additional year cannot independently confirm a five-year forward outcome. The five-year transition proxy is not direct entropy measurement. Observational associations do not establish causal displacement, opportunity cost, or net welfare loss. The four-outcome family, broader primary estimand and horizons are proposed design choices. Complete source rows and exact field mappings have not yet been computationally validated; this protocol does not certify implementation readiness or report new results.

## Amendment 1 (December 5, 2026)

Registered before the first complete run. It implements sections 5, 6, 10 and 12 where the provisional implementation did not, adds the sensitivities and audits named below, and records one erratum in Test 1. It changes no hypothesis, primary outcome, sign, specification, family, seed or alpha.

### A1.1 Route D: the registered outcome from the college level

Section 5 requires that missing payment observations not be read as zero and that real entry and exit be kept apart from them. Test 1's state totals of payments to chronic colleges do neither: a college without a payer row in a year drops out of that year's total, so its absence reads as an exit and its return as an entry. Route D's primary outcome is therefore built from the college-level decomposition. For each state and fiscal year t, over colleges in the real-time chronic class at t-1 or t: a college absent from that fiscal year's IPEDS header file (the frozen reader's year convention) is closed or not yet open, and its payments that year are zero, a real exit or entry; a college present in the header file without a payer row is unresolved and left out of that year's change; every other college is resolved. D = (change in real local plus federal payments over resolved colleges) / OSRbar, continuing, entering and exiting colleges summed. The decomposition must close exactly in every state-year. Test 1's state totals are reported as a comparison ("Dagg"), together with the numbers of continuing, entering, exiting and unresolved colleges.

### A1.2 Payer pass-through (sensitivities; the primary is unchanged)

(a) Local payments net of state pass-through: each college's local payment in a state-year is multiplied by 1 - r, where r = min(1, state higher-education aid to local governments / local payments to all public colleges in the state), the aid being Census M18 + Q18 + S18 as removed in Test 1 ("higher-ed aid removed"). (b) Federal payments without Pell grants, using the payer file's "of federal: Pell" column, since Pell follows students rather than shifting a burden to the federal government. Both are reported beside the primary D, under the same resolution rule.

### A1.3 Route E functional categories (exploratory)

Census function codes from the Government Finance and Employment Classification Manual, applied to every expenditure item of types E, F, G, J, M, Q and S inside the frozen Test 1 boundary: elementary and secondary education, 12; health and hospitals, 32, 36, 38; transportation, 01, 44, 45, 47, 60; public welfare, 67, 68, 74, 75, 77, 79; other non-higher-education, the remainder of Route E's frozen non-higher-education, non-interest total. The categories are mutually exclusive and sum to Route E exactly, which the script verifies. Each category's change over OSRbar is regressed under the broader specification and reported whatever its result.

### A1.4 Census coverage audit and Route C measurement rule

Test 1 reads a Census item a state does not report as zero. The script re-reads the Census files through Test 1's own reader (SHA-256 checked), verifies the re-read against Test 1's W in every state-year, and records which stock items (W01, W31, W61, 44T, 49U, 64V) each state-year reports. Route C is re-estimated on differences whose two years both report every stock item. If more than 10 percent of the scored annual differences of Route C touch an unreported stock item, the verdicts of Routes C and F (which is built from C) are reported as measurement failure (section 11). The number of college-years whose holdings could not be removed because the college files the F2 form is reported.

### A1.5 Historical location and control (sensitivity)

Each college-year is placed by that fiscal year's header record (state from FIPS) and counted only in years its control is public; where that year's record is absent, Test 1's latest-record placement is kept and counted. Saturation is rebuilt under this placement, Route D's secondary payments are summed under it (Test 1's state-total form, labeled as such), and the four primary routes are refitted with this saturation.

### A1.6 Reproduction and scoring gates

Before any primary estimate: (1) Test 1's two primary conservative estimates are refitted and must match the committed coefficient and CRV1 standard error to a relative tolerance of 1e-8, with the same sample size; (2) the college-level state totals and count saturation must reproduce Test 1's in every state-year; (3) the payer decomposition must close; (4) the Census re-read must reproduce Test 1's W; (5) horizon windows must end by 2024. Any failure stops the run before scoring. When every gate passes, the registered verdict of section 11 is issued: each route pass, no pass, unestimable or measurement failure; no pass is inconclusive absent an equivalence margin.

### A1.7 Erratum in Test 1 (recorded, not rerun)

Test 1's Amendment 1 describes general expenditure as excluding "liquor stores (87) and utilities (91 to 94)". In the Census classification, function 87 is water transport and terminals, and liquor stores are function 90. Test 1's general expenditure therefore left out water transport and included liquor-store spending. Test 1 is not rerun. Strain Test 2 keeps the frozen boundary for Route E, as registered, reports both functions' shares of general expenditure, and reports Route E under the Census boundary (water transport in, liquor stores out) as a sensitivity.

### A1.8 Software and outputs

The workflow uses Python 3.11.18 and the locked package list of Test 1 ("requirements v2 lock.txt"). Outputs are committed to data/strain_test_2/ and also kept as a run artifact. Census item columns D and U are renamed D_census and U_census in the outputs so that Route D and unemployment are unambiguous.

### A1.9 Disclosure

This amendment is not blind. While the provisional implementation was being reviewed, provisional estimates of the four primary routes were computed (including Route D in Test 1's state-total form) to locate runtime errors, and plumbing tests were run on stand-in data. None was used to choose any element of this amendment; each element above follows from the protocol's text or from the reviewed code alone.
