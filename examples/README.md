# Examples

All examples demonstrate the full chain `model.json` → editable `figure.svg` →
SVG read-back → PNG/PDF export. **They are marked demonstration materials, not
results of any official evaluation case.** The multilevel fixture is synthetic;
the two Wnt examples quote one real open-access paper under CC BY 4.0.

## Example 1 — `multilevel-rtk/` (synthetic interface fixture)

`source.md` deliberately says it is NOT a real paper or scientific evidence.
Its explicit sentences test the interface rather than biological accuracy:
ligand binding, a transmembrane receptor, three phosphorylation steps, nuclear
import, target transcription, negative feedback, and an indirect relation with
unknown direction. Node colours use a three-stop synthetic activity scale;
edge widths use a synthetic evidence-strength scale. Ligand L has no value and
therefore uses the missing-value colour rather than zero.

Expected validation: model_check exits 0 with `direction_uncertain` and
`cycle_in_rank_graph` warnings; verify exits 0 with `fail_count: 0`. These are
intentional honest states, not errors to remove by guessing.

## Examples 2–3 — `wnt-canonical/`, `tankyrase-axin/`

Both are derived from one real open-access paper, quoted verbatim with
attribution. Each evidence object records the quote, locator and citation, and
the same information is embedded into SVG `data-evidence-*` attributes.

**Source of the quoted paper material**

> Zhuo Wang, Tingting Zhao, Shihui Zhang, Junkai Wang, Yunyun Chen,
> Hongzhou Zhao, Yaxin Yang, Songlin Shi, Qiang Chen, Kuancan Liu.
> "The Wnt signaling pathway in tumorigenesis, pharmacological targets,
> and drug development for cancer therapy." *Biomarker Research* 2021 9:68.
> doi:[10.1186/s40364-021-00323-7](https://doi.org/10.1186/s40364-021-00323-7)
> PMC8422786. Published open access under CC BY 4.0.

The Background section and Tables 1/3 were read from the article HTML as served
by PMC (fetched 2026-11-20). `wnt-canonical` shows receptor-level binding and
inhibition, a β-catenin destruction-complex group, P/Ub edges, nuclear
translocation and indirect signalling. `tankyrase-axin` shows XAV939,
PARylation with explicit labels, and direct versus indirect effects.

## Reproduce (minimal invocation example)

From the submission root:

```bash
# 1. validate biology, evidence, topology and visual scales
python scripts/model_check.py examples/multilevel-rtk/model.json

# 2. render the editable layered SVG
python scripts/make_schematic.py examples/multilevel-rtk/model.json -o figure.svg

# 3. read back arrows, inhibition bars, membrane position, colours, widths and legend
python scripts/verify_svg.py examples/multilevel-rtk/model.json figure.svg

# 4. export 300-dpi PNG + vector PDF with compliance checks
python scripts/export_svg.py figure.svg -o exports --pdf

# 5. run the same chain for all three examples
python scripts/smoke_test.py
```

Expected outputs are examples from the development environment, not benchmark
scores: step 1 `status: ok`; step 2 layered SVG with `node-*`, `edge-*`,
`group-*` and evidence attributes; step 3 `status: pass`, `fail_count: 0`;
step 4 a high-resolution PNG and a PDF page with selectable vector text.
Backend availability can change the recorded exporter backend, which is itself
part of the compliance report.

## File inventory (sha256)

| file | sha256 |
|-|-|
| `multilevel-rtk/model.json` | `15f4ad81230c5ad244da5c98c3a098b5f700785396600bdee67b59405522eb37` |
| `multilevel-rtk/figure.svg` | `d44954e699ffce4da139ae1792c8b31456856615a9f8a318087e50b2c2a3c581` |
| `wnt-canonical/model.json` | `fa2de611ab93d27ac4c8a0548aa5ff71980f5c44f5c576efa09ace0f00240cf3` |
| `wnt-canonical/figure.svg` | `ab7838f61f83490a6c508faaff1c7d26f70efdf9eea961523cdd14cf9432676c` |
| `tankyrase-axin/model.json` | `c23caf9a8decf3e721807e4dfa89ab4528424c4dfca1660ad02796439ac941e4` |
| `tankyrase-axin/figure.svg` | `3ac84efa7a6af3e298c5b8643105441cc30209f069752773edd8215a9924439d` |

Each `figure.svg` was regenerated with the shipped renderer after the final
model/symbol changes. Re-running an edit later naturally changes its checksum;
that is expected and should be recorded in `change_records`.
