# Biological Pathway Craft

A reusable Agent Skill for **biological mechanism and pathway diagrams**. It
produces editable, source-traceable SVG with verified scientific semantics and
exports 300-dpi PNG and vector PDF. It is built for the failure mode where an
image looks like a pathway but misstates biology.

## What the Skill enforces

- **Traceable biological entities** — each entity has a source quote/location
  and a controlled `bio_class` (`gene`, `protein`, `receptor`, `complex`,
  `family`, etc.). Gene/protein, family/member and complex/subunit remain
  distinct; authoritative IDs are never invented.
- **Distinct relation semantics** — activation uses an arrow, inhibition uses
  an end bar, binding has no arrow, and phosphorylation/ubiquitination/
  acetylation/methylation, recruitment and transport use explicit types and
  labels. Unknown direction is dashed with `?`; indirect evidence stays dashed.
- **Topology and compartments** — explicit ranks support receptor–cytosol–
  nucleus layout; feedback cycles remain visible. Compartment and membership
  must agree, and a transmembrane entity must cross a membrane band rather
  than being drawn as an intracellular protein.
- **Data ↔ picture ↔ legend consistency** — numeric values use separate
  evidence, declared source domains and node-fill/edge-width scales. The
  verifier recomputes each encoded colour and width; missing values are not
  treated as zero.
- **Read-back verification** — every node and edge is re-read from SVG,
  including the *geometric* direction of each arrow, compartment geometry,
  label fit, overlap and legend coverage.
- **Source-preserving edits** — local SVG patches prove that untouched
  elements were preserved. Structural or semantic edits must update the model
  and be re-rendered; manual recolouring of data-encoded nodes is refused.
- **Real exports** — the PDF exporter checks page geometry and selectable
  vector text; the PNG exporter checks dimensions and white background. All
  backend fallbacks are recorded.

The scripts make these failures hard to ship, but their pass status does not
replace the Agent's biological judgement or prove that the source itself is
correct.

## Layout

```
SKILL.md                      # runtime workflow: read → model → render → verify → export
README.md                     # overview and maintenance
scripts/
  parse_sources.py            # materials → page/locator-indexed inventory
  init_result.py              # contract-shaped result.json floor deliverable
  model_check.py              # pre-render biological/model validation
  schematic_lib.py            # shared model, scale and geometry utilities
  make_schematic.py           # model.json → layered, editable SVG
  verify_svg.py               # SVG read-back: semantics, geometry, compartments, encodings
  edit_svg.py                 # source-preserving local edits with preservation proof
  export_svg.py               # 300-dpi PNG + vector PDF + compliance checks
  check_result.py             # result.json vs case output_contract
  smoke_test.py               # end-to-end self-check on every bundled example
symbols/symbols.json          # machine-readable biological symbol grammar
references/
  model-schema.md             # entity/relation/group/encoding fields and finding codes
  biological-rules.md         # naming, relation wording, topology and data rules
  symbol-conventions.md       # drawing grammar and traceability attributes
  output-schema.md            # model and result.json output contract
  scenario-playbooks.md       # generate/edit/mixed-material exception handling
examples/
  multilevel-rtk/             # synthetic compartment/PTM/data-scale interface fixture
  wnt-canonical/              # real open-paper-derived demonstration (marked example)
  tankyrase-axin/             # real open-paper-derived demonstration (marked example)
GITHUB_URL.txt
```

## Requirements

- Python 3.9+; standard library only for model check/render/verify/edit.
- For export, one of: `cairosvg`, headless Microsoft Edge/Chrome, or
  `matplotlib`. The native matplotlib path emits vector PDF with selectable
  text and handles dashed curves and CJK-capable fonts when installed.
- No network access or installation step is required by the core Skill. Run
  scripts in place; at evaluation time they live under `/skills/weekly-skill`.

## Minimal invocation

From the submission root:

```bash
python scripts/model_check.py examples/multilevel-rtk/model.json
python scripts/make_schematic.py examples/multilevel-rtk/model.json -o figure.svg
python scripts/verify_svg.py examples/multilevel-rtk/model.json figure.svg
python scripts/export_svg.py figure.svg -o exports --pdf
```

Expected example outcome: model validation exits 0 with warnings limited to
an intentionally unknown direction and feedback cycle; SVG verification exits
0 with `fail_count: 0`; export writes `figure_300dpi.png` and `figure.pdf`.
The multilevel fixture demonstrates a ligand binding a transmembrane receptor,
three phosphorylation steps, nuclear import, target transcription, negative
feedback, a non-directional indirect relation, and explicit colour/width scales.
It is **synthetic, clearly labelled, and not scientific evidence**.

Run the complete regression chain on all examples:

```bash
python scripts/smoke_test.py
```

See `examples/README.md` for real-paper attribution, pipeline details and the
meaning of each example. No example is a precomputed answer to an official
case.

## Maintenance and limits

- Extend relation semantics in `symbols/symbols.json`; renderer, verifier,
  editor and legend all read the same definitions.
- Automatic layout is intended for legible pathways, not arbitrary dense
  networks. Split large figures into source-related panels rather than hiding
  crossings or shrinking text beyond readability.
- Statistical testing and numerical inference are out of scope. Values are
  encoded faithfully; they are not silently recomputed or reclassified.
- Biological correctness is bounded by the supplied material. Unknown or
  conflicting mechanisms must remain explicit, not be removed to obtain a
  clean report.
