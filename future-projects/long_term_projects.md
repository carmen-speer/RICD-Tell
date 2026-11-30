# Long-term projects

Work planned beyond the near term. The near-term plan is in [what comes next](what_comes_next.md). None of these is built yet, and none has a fixed schedule; each tracker gets its own named repository, as Tell has, once it has working code or a committed first milestone.

## Trackers in new domains

- **Banking.** The anchor sits at the level of the whole system, not each bank, as the 2023 failures showed. Each bank's anchoring is measured by how essential it is to the system, with regional banks the population where closure risk concentrates; function is read as well as survival, since a bank that survives by freezing credit has kept itself by cutting its couplings. Data: FFIEC Call Reports, with the FDIC's failed-bank list as the confirmed-outcome panel.
- **Hospitals,** if not already built in place of the nonprofit tracker. Data: Medicare cost reports (HCRIS), cross-walked with closure records.
- **Public schools.** Data: the NCES Common Core of Data, whose directory files already flag closed schools and districts, and the Census Bureau's survey of school system finances (F-33).
- **Nursing homes and long-term care,** including private-equity ownership, and the broader private-equity and critical-infrastructure candidate (hospitals, utilities, housing), with an ownership-structure model to be settled before use. Data: CMS nursing-home cost reports, staffing (Payroll-Based Journal) and ownership files.
- **The federal justice system,** with a separate recidivism tracker: release read as a phase transition, with the anchors kept in place through it and how far a released prisoner is allowed to become a citizen again, compared across U.S. states and across countries.
- **The medical-industrial complex.**
- **Scientific research integrity** (paper mills, retractions).
- **Electrical grid resilience.**
- **Two forensic trackers:** the 1929 stock market crash and the Titan submersible disaster, tied to the agent tracker below.
- **The divergence between what degrees promise and what they deliver,** at the level of the whole higher-education sector.
- **A composite early-warning system:** many institutional trackers and ecological tipping-point measures combined into one collapse score, weighted by how failure spreads through couplings rather than averaged, and tracking how many dependents share each anchor and how close it is to capacity.

## The agent tracker

- **The Collapse-Causal Agent Tracker (C-CAT).** A collapse-causal tracker (C-CT), like Tell, measures the divergence that causes collapse; the C-CAT would work one layer down, at the agents whose actions produced it. It is aimed mostly at non-human systems, where it is easiest to build and immediately useful; human systems are harder, since their mechanism-layer material (board minutes, depositions, whistleblower testimony) has to be gathered through investigative and field research. It draws mainly on the Catalog's mechanisms while running on the Spine's engine. [Seed note](<Collapse-Causal Agent Tracker (C-CAT) Seed Note.pdf>).

## The framework

- **The mechanism formalization audit.** A two-pass audit of every mechanism in RICD: first an extraction of each definition as written, then an adversarial check of whether its mathematics is executable and identifiable, with a dependency graph for each mechanism and a standing status record (formalized, computable, identifiable). Alongside it, ablation tests on Tell, removing one component at a time to see which carry the signal.
- **Documentation:** a concise introduction to RICD (about 20 pages), an abstract for the theory as a whole, a glossary, a status taxonomy classifying every mathematical statement (axiom, definition, derived consequence, default, fitted parameter, adapter choice or modeling assumption), a cross-cutting notation table, a consolidated statement of known limits, and one complete worked example from raw data to interpretation.
- **Mathematics:** a constrained function class for the multi-valley landscape Φ, giving the minimum properties any valid version must satisfy, and a structural test suite for the engine (normalization, nonnegativity, bounded ranges, known limiting cases).
- **A search engine for mechanisms** across the Spine and the Catalog: type in what you want to study and get suggested mechanisms and approaches.

## Related projects

- **[Plurimo](https://github.com/carmen-speer/RICD-Plurimo):** a teaching platform for tutors and independent educators built around RICD.
- **[The Web–Field Model of Cognitive Trait Distributions](https://github.com/carmen-speer/RICD-Web-Field-Model-Systems-Cognition):** RICD applied to human cognitive traits on a continuous manifold.
