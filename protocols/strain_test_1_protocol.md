# Strain test 1 protocol: does indefinite support land differently?

Fixed December 5, 2026, before anything is computed. It applies the strain test design answers S1 to S6 and the design and data decisions of December 5, 2026. The commit time of this file is the registration. Exploratory in one respect, stated in section 7: these years were already looked at descriptively in item 23k.

## 1. Why this test

Anchoring a system through a transition is supposed to end: the system resets or exits, and the support stops. RICD's overanchoring claim is that support that never ends, carrying systems that stay short beyond their anchors year after year, does more than cost money. It drains the anchor behind the anchor and the systems that pay into it, and the drain is misread as their own decline (RICD 18.1 Spine Definitions 10.3a.19 to 10.3a.24; Catalog Hypothesis 10.5b.13e.8).

The size of the bill is already measured: item 23k accounts for who pays every college's gap, year by year ([`data/grid_strain/`](<../data/grid_strain/>)). What is not yet known is whether indefiniteness itself matters. This test asks it directly: holding the dollars a state spends on chronically short colleges fixed, does a state whose colleges are carried past the transition window, still short, lose margin faster, or return less to the residents who fund it, than a state spending the same amount on colleges that do transition? A yes would be the first evidence that overanchoring is a distinct mechanism and not only a large anchoring bill, and it would show where the bill lands, which is what policy can act on. A no would mean the strain is the size of the load and nothing more, and the overanchoring hypotheses would be narrowed.

This is a narrower claim than Hypothesis 10.5b.13e.8 as written, on purpose. As written, the hypothesis is partly guaranteed to pass: Bear accumulates the chronic load, which only grows, and saturated states carry more chronic load by construction. The as-written version is therefore reported as a descriptive check of the accounting identity (section 5), labeled partly mechanical, and only the narrower claim is scored (section 6).

## 2. Scope

Public colleges (four-year and two-year, pooled) and their states, fiscal 2005 to 2024. Layer 0 is the colleges; layer 1 is the states and, separately, local governments (Spine Definition 10.3a.19); the federal government is layer 2. Only states receive a bearing ratio in this test. Local governments enter the accounting identity as their own source; their bearing ratio waits for local finance data, which the Census collects in full only every five years. The federal government's pass-through share is reported descriptively, with no bearing ratio, since the Spine's point-of-no-return form does not fit a currency issuer. Private nonprofit colleges and their state support stay in the state's other work; their anchoring is a later test.

The scored test covers the 50 states. The District of Columbia is left out of it: it has one public university, so its saturation can only be 0 or 1, and it has no separate local layer. It is shown in the descriptive accounting of section 5.

## 3. Data

- **IPEDS, through the committed pipeline.** Each college's frozen item-15 gap coverage g ([`ending types protocol.md`](<ending types protocol.md>), Amendments 1 to 3; `src/ending types.py` imported unchanged), which gives the years short beyond its anchors (g > 1). Each college's state payments from the item 23k payer file (`data/grid_strain/college_payers.csv`, "paid by state": appropriations, grants and contracts, and the state's student grants moved to the state). Local payments from the same file ("paid by local"). The college's state from the IPEDS directory (HD) files already used by the pipeline.
- **Census Annual Survey of State Government Finances, fiscal 2005 to 2024.** General revenue by source, intergovernmental revenue from the federal government, general expenditure by function (including intergovernmental expenditure to local governments), interest on general debt, long-term debt outstanding split into full faith and credit and nonguaranteed, and cash and security holdings by type.
- **Census population estimates** (per-resident scaling) and **BEA state personal income** (personal-income scaling), annual.
- **BLS Local Area Unemployment Statistics:** each state's annual average unemployment rate, for the cycle control (S2).
- **CPI-U**, fiscal-year averages, as in item 23k: every dollar amount in fiscal 2024 dollars, with nominal figures kept beside them.

Every download is recorded with its URL and download date.

## 4. Measures

### 4.1 The colleges (layer 0)

**Short.** A college-year is short when g > 1 on an observed year (Spine Definition 10.3a.15).

**Chronic load indicator χ_i,k, real time.** A college is chronic as of year k when its longest run of short years through k is at least three, with at least five observed years through k: the committed settings of item 15c (`src/anchor efficiency.py`: `CHRONIC_RUN = 3`, `MIN_YEARS = 5`). Primary: the real-time version, using records through k only. Reported beside it: the full-record class already committed, labeled retrospective.

**Persistent high entropy HE_i(k), the resource read-out (S4).** IPEDS does not measure the channel volatilities, so HE is read as membership in a chronic run covering the transition window, and labeled as that substitution (Spine Definition 10.3a.23, resource-domain read-out). The window is τ_tr = 5 years (S3), with at least 4 of the 5 years observed. A departure from the short state counts as a reset only if it lasts at least m_reset = 2 consecutive observed years, and is dated from its first year; a one-year departure is treated as noise. The strict rule (short in every observed year of the window) is reported as a sensitivity check. The chronic read-out stands in for high entropy; it does not define it: a college can be chronically short for reasons other than an entropic core, and a medium-entropy college can read as high-entropy. The two regime checks named in S4 (the sign of official grandiosity, and reorganization under support where Ψ_loyal ≥ ½) are not yet measured in IPEDS; until they are, this limitation is stated with every result.

**Non-transition NT_i(k).** The college has state support in every year of the window (support duration at least 5), HE_i(k) = 1, and it is short throughout the window under the same departure rule.

### 4.2 Saturation

For each state s and year k, over its public colleges with state support that year: Sat_A,s(k), the share of them in non-transition (primary, by count), and Sat^$_A,s(k), the share of state dollars going to them (reported beside it), per Spine Definition 10.3a.24. The first year with a full window is fiscal 2009. Saturation is also reported separately for four-year and two-year colleges.

### 4.3 The state (layer 1)

**Payments and load.** Out_s,k is the state's payments to its public colleges; Load_s,k = Σ_i a_si,k · χ_i,k, the part going to colleges chronic as of k; Out^nc_s,k = Out_s,k − Load_s,k (Spine Definitions 10.3a.19 and 10.3a.20).

**The state's accounts, with its colleges taken out.** The Census counts state colleges as part of state government, so their tuition and all their spending are in the state totals; measured raw, the state would be measured as its colleges, not as their anchor. So:

- income from its own sources, OSR_s,k: general revenue from own sources minus higher-education current charges;
- its anchor, a^in_s,k: intergovernmental revenue from the federal government;
- its work, W_s,k: general expenditure minus higher-education institutional spending, minus the state's higher-education aid to local governments (community colleges run by local governments, whose state aid IPEDS already counts as state money), plus Out_s,k;
- its gap, Gap_s,k = W_s,k − OSR_s,k − a^in_s,k (Spine Definition 10.3a.21).

Where a state's Census figures do not report higher-education aid to local governments as its own line, the IPEDS state payments to those colleges are used as the estimate of the overlap, and those state-years are marked. The Census and IPEDS higher-education lines do not match exactly; the leftover difference is reported for each state-year, not hidden.

**The state's margin Δ_PNR,s(k) (S5),** read at the end of each fiscal year. Primary, the net-debt reading: all cash and security holdings other than insurance-trust holdings (employee retirement, unemployment and workers' compensation funds), plus federal transfers for the year, minus full-faith-and-credit debt outstanding. Bond funds and offsets to debt are counted because they belong to the debt being subtracted: counting them nets them against it, so borrowing leaves the margin unchanged until the money is spent, and the margin falls in the year the spending enters the state's gap. Reported beside it, the strict reading: bond funds and offsets to debt left out, counting only money the state can turn to an operating gap. Insurance-trust holdings stay out of both: they cannot cover the state's gap, and their liabilities are not in the debt subtracted. Nonguaranteed (revenue-bond) debt is left out because it is repaid from the revenues of the project it built. What this measures is the state's position beyond what its colleges could carry themselves: the anchor of the anchor. This is the adapter's stock reading of Spine Definition 10.3a.8, labeled as such. A second reading subtracts unfunded pension liabilities as well; its source is fixed by amendment to this protocol before that reading is run.

**Accumulated load and bearing (Spine Definition 10.3a.21).** D^load_s(k) = Σ_(k′ ≤ k) Load_s,k′ from fiscal 2005, in fiscal 2024 dollars; Carry_s,k = min(Load_s,k, [Gap_s,k]₊); D^chr_s(k), its accumulation; Bear_s(k) and Bear^chr_s(k) as defined there, with Bear primary.

**Scaling.** Dollar amounts entering the models are divided by each state's fixed denominator, OSR̄_s, its average own-source revenue over fiscal 2005 to 2008 in fiscal 2024 dollars. The denominator comes before the first saturation year, so it cannot be shaped by the period tested, and a state's ratios move only when its dollars move, never because its revenue rose or fell that year. Three checks are reported beside it: per resident, per dollar of the prior year's own-source revenue, and per dollar of state personal income.

### 4.4 The residents (the coupled system)

The state's residents are read as one coupled system per state (Spine Definition 10.3a.22). What they pay in, Pin_s,k: taxes plus current charges other than higher education. What comes back, Pret_s,k: general expenditure other than higher education and other than interest on general debt, multiplied by the share of the state's income that is its own, OSR_s,k / (OSR_s,k + a^in_s,k), so that spending paid for by federal money is not counted as a return on residents' payments (pro rata, the convention of Spine Definition 10.3a.20). The return ratio is Ret_s,k = Pret_s,k / Pin_s,k. Second reading: the return split by function (aid to K–12 schools; public welfare; everything else), to show where "getting less back" falls. Which residents carry the drain (by income, by region, by age) needs further tests, which may follow.

## 5. The accounting identity (descriptive, not scored)

For each state, the District of Columbia included, and each pair of consecutive years, the five-place decomposition of Spine Proposition 10.3a.19: ΔLoad = ΔGap + Δa^in + (ΔPin − ΔPret) + (ΔE^oth + ΔP_prod) − (ΔW^oth + ΔOut^nc). It holds by construction, so the check is that the computed terms close to within rounding; any state-year that does not close is listed and its cause found before section 6 is run. Reported: the share of each year's change in load landing in each place, by state and pooled, and how those shares vary with saturation.

Also reported here, labeled partly mechanical: the as-written Hypothesis 10.5b.13e.8, that Bear rises and Ret falls as Sat_A rises. Saturated states carry more chronic load by construction, so an association here is expected whether or not overanchoring has any effect of its own, and it is not counted as support.

## 6. The scored test

### 6.1 Two routes, two models

Route A, the state's own margin: the outcome is the change in the state's margin, ΔΔ_PNR,s(k) = Δ_PNR,s(k) − Δ_PNR,s(k−1), divided by OSR̄_s. Route B, the residents' return: the outcome is the change in the return ratio, ΔRet_s,k. Each is modeled as

Y_s,k = β · Sat_A,s(k−1) + γ₁ · Load_s,k / OSR̄_s + γ₂ · Load_s,(k−1) / OSR̄_s + γ₃ · Out_s,k / OSR̄_s + δ · U_s,k + α_s + τ_k + ε_s,k,

with α_s a state fixed effect, τ_k a year fixed effect and U_s,k the state's unemployment rate. Holding the chronic load and the total college support fixed is what makes this the narrower claim: β measures what saturation adds once the dollars are accounted for. The prediction is β < 0 on each route: a state that carries more colleges past the window, at the same spending, loses margin faster or returns less.

### 6.2 Time order (S1)

Saturation is lagged one year in the primary model and two years in the secondary. The reverse direction is run with the same controls and reported: does a falling margin or a falling return in year k−1 predict higher saturation in year k (a strained state holding on rather than letting colleges transition)? The two directions are reported separately; the accounting identity of section 5 is kept apart from both.

### 6.3 The recession range (S2)

The conservative estimate β_cons uses the model above (year effects and state unemployment). The upper estimate β_unadj drops both cycle controls. Between them, β(λ) = β_cons + λ · (β_unadj − β_cons) for λ ∈ [0, 1], where λ is the share of the cycle-linked component that is real strain; the full range is reported. The verdict is read at λ = 0, so that strain is not overstated.

### 6.4 Inference and the pass rule

Standard errors are clustered by state, with a wild cluster bootstrap (Webb weights, 9,999 draws, fixed seed recorded in the results), since 50 clusters is too few for ordinary clustered errors. One-sided p-values for β < 0 on each route, with a Holm correction across the two routes at a family level of 0.05, since "at least one route moves" would otherwise inflate false positives.

**Pass:** at least one route has β < 0 surviving the Holm correction at λ = 0; the result names which route or routes. **Fail:** neither does. A route with β > 0 at the corrected level counts against the hypothesis and is reported as such.

Sample: the 50 states, outcome years fiscal 2010 to 2024 for the one-year lag (the first full saturation window ends in 2009), about 750 state-years. A state-year enters when its Census and IPEDS values are both present. Before any estimate, the correlation between saturation and the load share is reported, so a reader can see how much independent variation in saturation the test has.

### 6.5 Power

Before the test is run, the smallest effect it can reliably detect is computed by simulation on the actual design (the observed spread of saturation and outcomes within states, with the outcomes not linked to saturation) and recorded with the results. With 50 states and much of the variation between states absorbed by the fixed effects, the power is modest; a failure to pass is read against that figure, not as proof of no effect.

## 7. Registered, not blind; the blind confirmation

These years were already looked at descriptively in item 23k, though not in this form and with no test of saturation. The historical test is therefore registered before analysis but not blind, and every report of it says so. The blind confirmation is the same test, with the code and settings frozen at commit, rerun on each new year of data: fiscal 2025 from the Census survey (expected about March 2027, by its recent release pattern) and the matching IPEDS finance year. Each rerun is reported whatever it shows.

## 8. Secondary readings

All reported, none scored: the strict reset rule; the full-record (retrospective) chronic class; Bear^chr beside Bear; Sat^$_A beside Sat_A; the two-year lag; four-year and two-year colleges separately; the by-function return; the strict reserves reading; the three scaling checks; the pension reading, once its source is fixed; and local governments' share of each year's change in load.

## 9. Limitations, stated with every result

- High entropy is read from the resource record (chronic-run membership), a labeled proxy; colleges short for reasons other than an entropic core, and medium-entropy colleges that read as high-entropy, are not yet told apart.
- The residents are one aggregate per state; which residents carry the drain needs further tests.
- Local governments' bearing ratios and the federal layer are outside this test.
- The Census and IPEDS accounts of state higher education do not match exactly, and in some states the aid to local community colleges is estimated; both are reported, not hidden.
- The historical test is registered but not blind (section 7).
- A pass shows that saturation predicts a falling margin or return at equal spending; it does not by itself show why. The mechanisms in Catalog §10.5b.13e (structural expectation, the withdrawal hazard) are tested once the dated event file exists.

## 10. Records

Script: `src/strain_test_1.py`, importing `src/ending types.py` and the item 23k outputs unchanged. Outputs in `data/strain_test_1/`: `state_years.csv` (every measure for every state-year), `identity.csv` (the section 5 decomposition), `downloads.json` (every source's URL and download date) and `results.json` (the estimates, the recession range, the bootstrap settings and seed, the power figure, and the pass or fail verdict). This protocol is committed before the script is run.

## Amendment 1 (December 5, 2026): after field checks 1 and 2, before any value is read

Field check 1 ([`data/strain_test_1/field_check.json`](<../data/strain_test_1/field_check.json>)) and field check 2 ([`data/strain_test_1/field_check_2.json`](<../data/strain_test_1/field_check_2.json>)) read only which files exist and which item codes, field titles and table labels they hold; no amount was read. The IPEDS balance-sheet titles were read from the committed ending-types field check ([`data/ending types/field check.json`](<../data/ending types/field check.json>)). This amendment fixes the sources, codes and conventions they showed, and corrects one description. Nothing below was chosen after seeing a value.

**A1.1 Correction: what "paid by state" contains.** Section 3 described the item 23k figure as appropriations, grants and contracts, and the state's student grants. The committed code (`src/grid_strain.py`) counts state appropriations plus the state's student grants; state grants and contracts are not in it, since item 15 counts them as the college's earned income. The same holds for "paid by local". The computation was always the committed one; only the description was wrong.

**A1.2 The Census source.** Every fiscal year, 2005 to 2024, is read from the same Census file: the state-by-level-of-government summary file (`YYstatetypepu.txt`, 35-character records: state code in positions 1-2, level code in position 3, item code in positions 5-7, amount in positions 9-20), level 2 (state government). For 2005 to 2011 it is downloaded from the yearly public-use dataset pages; for 2012 to 2024 it is read from inside the yearly individual unit file zip, which carries it. URLs and SHA-256 are recorded. Item codes, from the Census Government Finance and Employment Classification Manual:

- taxes: every T code; current charges: every A code; miscellaneous general revenue: every U code; higher-education charges: A16 and A18;
- intergovernmental revenue from the federal government: every B code; from local governments: every D code;
- general expenditure: E (current operations), F (construction) and G (other capital outlay) for every function except liquor stores (87) and utilities (91 to 94), plus every J code (assistance and subsidies), I89 (interest on general debt), and every M, Q and S code (intergovernmental expenditure, by recipient type and function); insurance-trust items (X, Y, Z codes) are left out;
- higher-education institutional spending: E16, F16, G16, E18, F18 and G18; higher-education intergovernmental aid: M18, Q18 and S18 where present;
- cash and security holdings other than insurance trusts: W01 (offsets to debt), W31 (bond funds), W61 (other);
- debt outstanding at the end of the year: 44T (public debt for private purposes), 49U (other long-term debt) and 64V (short-term debt).

**A1.3 The state's accounts.** As section 4.3, with the codes above. OSR = T + A + U − (A16 + A18). a^in = B. Other income E^oth = U + D. W = general expenditure − higher-education institutional spending − higher-education aid to local governments − the state's student grants to students at public colleges (from the item 23k file, so that no grant is counted both in Census education spending and in Out) + Out. Where M18, Q18 and S18 are all absent for a state-year in which the state pays public colleges that are not part of state government (A1.6), the IPEDS state payments to those colleges are used as the estimate of the aid, and the state-year is marked.

**A1.4 The residents.** Pin = T + A − (A16 + A18). Pret = (W − Out − I89) · OSR / (OSR + a^in).

**A1.5 No full-faith-and-credit split exists.** Census item codes split long-term debt by purpose (44T, 49U), and no published Census summary table checked (fiscal 2012, 2015, 2016, 2019) splits state debt into full faith and credit and nonguaranteed. S5's exclusion of self-supporting revenue bonds therefore cannot be applied. Debt is 44T + 49U + 64V: conduit debt (44T) is netted against the offsets Census books for it (W01), and the self-supporting revenue bonds of other enterprises (toll roads, utilities) stay in, a stated limitation of the data. Short-term debt is included because it is debt the state owes.

**A1.6 Taking the colleges out of the balance sheet.** Census books the debt and holdings of colleges that are part of state government inside the state's. A public college is counted as part of state government in a year when its state support exceeds its local support in the item 23k file. For those colleges, long-term debt is F1A07 + F1A10 (IPEDS, every year 2005 to 2024), removed exactly; their cash and securities have no IPEDS line, and are approximated by total current assets plus other noncurrent assets (F1A01 + F1A04), which overstates them (receivables, inventories and prepaid items are included), labeled approximate. The rule is checked against the spending mismatch of section 4.3: for each state-year, those colleges' IPEDS spending set against Census higher-education institutional spending, the ratio reported.

**A1.7 The margin: two readings, and which is scored.**

- Balance-sheet reading: Δ_PNR,s(k) = (W01 + W31 + W61 − colleges' approximate holdings) + a^in_s,k − (44T + 49U + 64V − colleges' debt). Strict companion: W61 − colleges' approximate holdings + a^in_s,k − (49U + 64V − colleges' debt). Used for Bear, which is descriptive, labeled approximate.
- Flow reading: ΔΔ^flow_PNR,s(k) = −Gap_s,k + (a^in_s,k − a^in_s,(k−1)), built from the state's own flows with the colleges already taken out exactly; it leaves out market gains and losses on the state's investments, which are not strain.

The scored outcome of Route A (section 6.1) is the flow reading. The balance-sheet change is reported beside it with the same model, and the difference between the two is reported for each state-year. The section 5 identity uses the flow reading.

**A1.8 Other sources.** Population and personal income: BEA's state table SAINC1 (line 2, population, Census estimates as republished by BEA; line 1, personal income), from the bulk file SAINC.zip. Unemployment: BLS Local Area Unemployment Statistics, series LAUST{state FIPS}0000000000003 (unemployment rate, not seasonally adjusted), through the public API (version 1), monthly.

**A1.9 Fiscal calendars.** Each state's own fiscal year is used: July to June, except New York (April to March), Texas (September to August), and Alabama and Michigan (October to September). Monthly unemployment is averaged over the fiscal year's months; annual population and personal income are weighted by the months of each calendar year that fall inside the fiscal year.

## Amendment 2 (December 5, 2026): reading rules found in the first runs, before any value was used

Three runs of the test script stopped while reading the Census files, each before any value entered a measure; the reasons are in [`data/strain_test_1/run_error.json`](<../data/strain_test_1/run_error.json>) and the run logs. Each is a property of the files, not a choice about the test:

- **A2.1 No-amount marks.** In the 2005 file some records carry a blank amount, and in the 2006 file a lone "." (a missing-value mark). Both are read as nothing reported, and the count of each, by year, is recorded in `downloads.json`. Any other amount that is not a number stops the run, after every year has been read, with all such marks listed.
- **A2.2 The District of Columbia.** From fiscal 2007 the Census files carry no state-government record for the District of Columbia. It was already outside the scored test (section 2); it now also drops out of the descriptive accounting of section 5, which needs every year, and the reason is recorded in `results.json`. A missing record for any of the 50 states still stops the run.

## Amendment 3 (December 5, 2026): state codes, and a correction to A2.2, before any value was used

A fourth run stopped at fiscal 2017, again before any value entered a measure, with five states apparently missing (Arizona, Connecticut, Georgia, Illinois, Tennessee). Those are exactly the states whose Census codes (03, 07, 11, 14, 43) are unused or belong to the District of Columbia in the FIPS coding, which shows that the fiscal 2017 file codes states by FIPS, not by the Census Bureau's alphabetical codes.

- **A3.1 State-code schemes.** Each file's scheme is read from its own codes: a code above 51 can only be FIPS, and the Census codes 03 and 43 can only be Census. Each file is read with its own scheme, and the scheme is recorded by year in `downloads.json`. A file that shows neither signature, or a state missing under its scheme, stops the run, and every such problem across all twenty years is listed in one stop rather than one year at a time.
- **A3.2 Correction to A2.2.** The District of Columbia's state-government record is not absent from fiscal 2007 onward, as A2.2 said: the field check shows it in fiscal 2005, 2006 and 2008 and not in 2007 or 2009 to 2015, and its presence in each later year is recorded by the run. The consequence stated in A2.2 is unchanged: lacking a full record, the District drops out of the descriptive accounting, as it was already outside the scored test.

## Erratum (December 5, 2026): found after the run by Strain Test 2, recorded, not rerun

**E1. Function 87.** Amendment 1 describes general expenditure as excluding "liquor stores (87)". In the Census classification, function 87 is water transport and terminals, and liquor stores are function 90. General expenditure therefore left out water transport and included liquor-store spending. Across the state-years tested, water transport is 0.10% of general expenditure and liquor stores 0.33% ([`data/strain_test_2/census_audit.csv`](<../data/strain_test_2/census_audit.csv>)). Strain Test 2 reports its Route E under the corrected boundary as a sensitivity; the correction changes no result.

**E2. Stock items the Census files do not report.** This test's reader reads a Census item a state does not report as zero. The Census state files for fiscal 2022 to 2024 report no cash and security holdings (W01, W31, W61) and no long-term debt for private purposes (44T) for any state, and in earlier years some states do not report W31 or 64V (the state-years are listed in the same file). The balance-sheet readings are therefore wrong for those state-years: the balance-sheet margin and its strict companion (A1.7), the balance-sheet change reported beside Route A, the strict reserves reading (section 8), and Bear, which A1.7 builds from the balance-sheet reading. The scored routes are not affected: Route A's scored outcome is the flow reading (A1.7), built from the state's flows, and Route B is the residents' return, also built from flows. The test is not rerun; every report of these balance-sheet readings states this erratum beside them, and the blind confirmation (section 7) reads stocks from a source that reports them for every year, or reports the balance-sheet readings as unavailable where none does.

