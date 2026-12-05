# Docs

This folder holds the RICD manuscript and the live public dashboard —
the theory and its one public-facing view, not the tracker's code or
process record (see [`reports/`](../../reports/) and [`src/`](../../src/) for those).

## Contents

- [`RICD 18.2 Spine.docx`](<../RICD 18.2 Spine.docx>)
  (also [`RICD 18.2 Spine.tex`](<../RICD 18.2 Spine.tex>)) and
  [`RICD 18.2 Catalog.docx`](<../RICD 18.2 Catalog.docx>)
  (also [`RICD 18.2 Catalog.tex`](<../RICD 18.2 Catalog.tex>)) —
  the full, domain-independent RICD theory, in two documents that share
  section numbers, each opening with How to Read RICD. The Spine holds the
  foundational axioms and the core theory; the Catalog of Mechanisms is a
  manual of edge cases and fixes, for diagnosing a tracker that does not
  work and for building highly specific trackers with few parameters.
  Version 18.2, reviewed adversarially and frozen, adds a system that
  moves compulsively and circles its target only in its official
  account; factions that read only the official account and steer by it
  whichever way they push; the cover-refinement loop, in which refining
  an overstated official account presses the operation toward more
  extraction, and why such a cover cannot be held indefinitely; reach
  counted as freedom, and closure as the real limit; why forcing fixes
  the forcer's error in place while influence lets a system correct it;
  the choosing bonus; and the extraction horizon against an observer
  whose baseline moves. Every quantity in both Type and Units Ledgers
  carries its measurement class (observable, estimated, latent, derived
  or specified), and every symbol collision the build found was renamed.
  Version 18.1 formalized what
  tells apart things that used to look the same: overanchoring, the
  strain that support with no endpoint passes upward to the anchors
  behind the anchors and to the systems that pay into them (Spine
  §10.3a, Catalog §10.5b.13e); source-based calibration, in which a
  system scores an input by who sent it rather than by what it does
  (Catalog §10.5b.17.5); corruption at scale, across the nested levels
  of a grid (Catalog §8.12); entropy as a failure of identity (Catalog
  §10.5b.20); containment as distinct from forcing; and every repair
  from three rounds of adversarial review, with symbol collisions
  renamed in the same build.
  Version 18.0 added the mathematics
  of normalized decline seen from inside (a container observing its own
  slide as a moving observer turned inward) and from outside (the
  credibility decay of a container's distress signals with observers,
  and the prevention paradox, in which a rescue that worked is recorded
  as a false alarm), attribution on the grid (how observers divide a
  container's distress among its own fault, chance and extraction),
  directed forcing as the measure of tipping, and every repair from the
  review, with symbol collisions renamed (the slide rate is now g_sl).
  Version 17.9 stated the theory's core thesis: every container carries a
  self-model that must be accurate and open, and health is a relation to
  conditions. It added the self-model and its degrees (self-model,
  sentience, self-awareness), how identity forms through internal and
  external channels (with trust and receptivity), the regimes read through
  core valence and self-belief accuracy with three high-entropy types,
  overshoot at the level of each host, the history-weighted advantage of
  containers that have integrated past excursions, trait tracking as health
  under changing conditions, the grid cycle by which dominance hierarchies
  reproduce, and the tracker profiles: the C-CT, which uses the Spine alone
  with about five to eight free parameters, and the C-CAT, which would draw
  on the Catalog to investigate agents. Version 17.8 added to §10.3a the
  mathematics of what anchors carry and of the strain on the grid, and to
  §10.5a the mathematics of normalized drift. This repository's code
  implements a real subset of the Spine (Parts 6, 7, 8 and 10) against
  U.S. higher-education data; the manuscript covers considerably more than
  the tracker uses.
- [`index.html`](<../index.html>) — the public dashboard, served via
  GitHub Pages at
  [carmen-speer.github.io/RICD-Tell](https://carmen-speer.github.io/RICD-Tell/).
  It shows tracker v3 on all 2,780 colleges in the current frame, scored
  under [`live tracker protocol.md`](<../../protocols/live tracker protocol.md>):
  each college's anchored flag, its v3 flag and probability, and the
  anchors that clear a flag. A flag marks risk of closure, not a forecast
  that a college will close (see
  ["Distress, not collapse"](<../../explanations/Distress, not collapse.md>)
  for what an elevated score means for a public flagship specifically).
- `data/live v3 scores.json` — the live v3 scores `index.html` reads.
  Not meant to be read on its own; it exists to feed the dashboard.
- [`v1.html`](<../v1.html>) — the v1 prototype, kept on record at
  [carmen-speer.github.io/RICD-Tell/v1.html](https://carmen-speer.github.io/RICD-Tell/v1.html):
  the 54-institution development panel and the 15 colleges the original
  pipeline scored, read from `data/panel.json` and `data/live_scores.json`.
  What each of those scores does and doesn't mean is in
  [Known gaps and record of fixes](<../../history of fixes/Known gaps and record of fixes.md>).

This folder is the one place in the repository built to be viewed
directly by someone who isn't reading the code — everything here should
stay checkable against the root README rather than drifting into its own
separate account of what's true.
