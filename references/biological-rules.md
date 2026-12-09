# Biological extraction and drawing rules

These rules resolve ambiguous wording before it becomes a wrong scientific
claim. They guide the Agent; the corresponding structural constraints are
enforced by `model_check.py`, `make_schematic.py`, and `verify_svg.py`.

## 1. Entity identity and naming

- Preserve the source's printed `label` and version. Use `synonyms` to record
  explicitly equivalent names and `uncertainty` to explain merges.
- Keep a gene and its protein as distinct `bio_class` entities when the task
  concerns that distinction. Do not merge solely because labels match.
- Keep family/family member and complex/subunit distinct. A complex gets a
  double-outlined node or a `kind: "complex"` group with named subunits; a
  family mention alone does not license selecting one member.
- Separate molecular locations with separate ids (for example, ERK_C and
  ERK_N) when localization matters. A transport edge connects those states;
  it does not imply that two different molecules are synthesized.
- Gene labels are italic SVG text. The renderer does not invent capitalization,
  species prefixes, Greek names, or database IDs. Enter `authoritative_id` only
  when it is stated by supplied material or an explicitly supplied curated
  source.

## 2. Wording → relation semantics

| Source wording | Relation | Required visual/scientific restraint |
|-|-|-|
| activates, promotes, stimulates, increases activity/expression | `activates` | triangle at the affected target; do not turn correlation into activation |
| inhibits, represses, blocks, suppresses | `inhibits` | bar at the inhibited target |
| binds, associates, physically interacts | `binds` | no arrow; do not infer activation |
| phosphorylates | `phosphorylates` | directional arrow + `P` |
| ubiquitinates | `ubiquitinates` | directional arrow + `Ub`; degradation needs separate support |
| acetylates / methylates | `acetylates` / `methylates` | arrow + `Ac` / `Me` |
| covalently modifies, unspecified modification | `modifies` | directional arrow + explicit source-supported label |
| recruits to, localises a partner to | `recruits` | arrow + location if stated; not synonymous with binding or activation |
| translocates, imports, exports, transports | `transports` | arrow from source location state to destination state |
| leads to / affects through an unstated route | `indirect` | dashed; split into explicit quoted hops when possible |
| is associated with / correlates with | `indirect`, `direct:false` or omit from causal pathway | dashed and uncertainty; never upgrade to causation |
| may act in either direction / direction not established | `direction:"unknown"` | dashed, `?`, no directional marker |
| before / then / subsequently | `precedes` | process order only, not molecular activation |

For `"A is required for B"`, do not automatically use direct activation: mark
`direct:false` unless the supplied evidence demonstrates a direct molecular
mechanism. For double negation (`X inhibits an inhibitor of Y`), preserve both
inhibitory edges rather than replacing them with a guessed direct activation.

## 3. Topology and compartments

- Use explicit `rank` to represent source-supported tiers: ligand outside,
  receptor in the membrane, kinases in the cytosol, transcriptional targets in
  the nucleus. Do not reorder `from/to` to obtain a nicer layout.
- `compartment` and group `members` are deliberately redundant: the model
  rejects disagreement. This catches a receptor labelled membrane-bound while
  enclosed in the cytosol group.
- A `kind:"membrane"` group is a thin band. `membrane_spanning:true` is required
  for a source-stated transmembrane entity but prohibited without a membrane
  compartment. A peripheral membrane-associated protein need not be spanning.
- Positive and negative feedback are real cycles. Rendering keeps every edge
  and merely excludes one cycle edge from rank computation; geometry is still
  checked against semantic source and target.
- Parallel/co-listed items use `parallels` or no edge. Physical proximity in
  the layout is not a claim of interaction.

## 4. Values and legends

- Values come from a supplied source table/text, not from colours in a raster
  paper figure. Use `data_evidence` for the exact cell, row, supplement, page,
  or data field; entity/relation evidence alone is insufficient.
- Preserve source units and domain. Do not silently convert a p-value into a
  fold change or confidence score. The legend label should name the original
  variable and unit.
- If no source-stated domain exists, choose and report a display domain based
  on the supplied values without changing them; clamped out-of-domain values
  are warnings, not silent deletion.
- Two-color scales interpolate low→high; three-color scales are diverging with
  the domain midpoint at the central stop. This is a display encoding, not a
  statistical transformation.
- A missing value is `null`, rendered with the explicit missing style. Zero is
  a measured value and renders according to the scale.
- Do not reuse node colour for both a data scale and an unrelated class legend.
  Entity class is carried by `bio_class`, shape/outline and subtitle; the
  requested data channel must have one unambiguous meaning.

## 5. Manual review that remains necessary

A pass proves internal consistency and export validity, not biological truth.
The Agent must still judge whether the source supports the entity type, direct
vs indirect effect, relation direction, localization and variable meaning.
Unresolved alternatives and source conflicts belong in `uncertainty` with both
locators. An agent must not “fix” a scientific ambiguity merely to eliminate a
warning.
