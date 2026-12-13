# Nature-style figure delivery guide

## Scope and boundary

This directory contains a **Nature-inspired graphical redesign** of the manuscript’s seven figures. It aligns technical presentation choices with the publicly available Nature figure and initial-submission guidance, including a clean sans-serif hierarchy, accessible colours, visible axes and ticks, lowercase bold panel labels, RGB delivery, editable vector formats, and high-resolution raster delivery.[1] [2] It **does not** claim that the manuscript has been submitted to, accepted by, or is within the scope of *Nature*.

The redesign does not alter the matched panel, estimators, confidence intervals, samples, reported coefficients, p-values, or scientific conclusions. Figure 1 uses a symmetric-log horizontal axis solely to expose the observed right tail of `DT_raw_count`; its underlying observations and 70-bin display remain unchanged. Figure 2 keeps separate horizontal scales for the log-outcome and conditional-PPML panels because their coefficients and retained samples are estimator-specific.

## Delivery package

The public clone ships three same-content outputs per figure: a **600 dpi RGB PNG**, a **600 dpi RGB LZW-compressed TIFF** and an editable **SVG** retaining `<text>` elements. The controlled-input workflow additionally writes **PDFs** embedding TrueType/Type-42-compatible fonts; those PDFs are not tracked in the public clone. The visual overview is [`nature_style_figure_contact_sheet.png`](../results/nature_style_figures/nature_style_figure_contact_sheet.png); the machine-readable provenance record is [`nature_style_figure_manifest.json`](../results/nature_style_figures/nature_style_figure_manifest.json).

| Manuscript figure | Semantic file stem | Reproducible input boundary | Design purpose |
|---|---|---|---|
| Figure 1 | `figure_01_dt_and_green_invention_distributions` | Private matched complete-case panel | Displays the observed DT right tail and zero-heavy count outcome. |
| Figure 2 | `figure_02_estimator_specific_associations` | Released aggregate R3 coefficient table | Shows estimates and 95% CIs without treating estimator-specific samples as interchangeable. |
| Figure A1 | `figure_A1_count_ols_residual_diagnostic` | Private matched panel; locked deterministic diagnostic | Displays residual-versus-fitted values for the established 3,000-observation subsample. |
| Figure B1 | `figure_B1_matching_selection_standardized_differences` | Locally generated aggregate selection-SMD table | Shows descriptive source-versus-matched covariate differences. |
| Figure B2 | `figure_B2_estimator_sample_retention` | Locally generated aggregate R2 sample-flow table | Shows estimator-specific retention relative to the matched panel; the 100% baseline has grey fill, a black outline, and diagonal hatching for grayscale-safe distinction. |
| Figure C1 | `figure_C1_ppml_residual_and_dispersion_diagnostics` | Private matched panel; locked conditional-PPML diagnostic | Shows residual and descriptive binned-dispersion screens. |
| Figure D1 | `figure_D1_strict_timing_estimator_support` | Locally generated aggregate R2 year-support table | Shows calendar-year support for strict timing estimators. |

## Reproduction and checks

Public validation (no raw data or PDFs required): `python tests/test_nature_style_figures.py`.

For a complete local rebuild, the source is [`src/rebuild_nature_style_figures.py`](../src/rebuild_nature_style_figures.py). It reads only designated aggregate tables for Figures 2/B1/B2/D1 and uses the configured private panel for the three diagnostics requiring row-level data. It writes no private inputs to this public repository. Set `DGI_PRIVATE_DATA_ROOT` to a local private data directory before running it.

```bash
export DGI_PRIVATE_DATA_ROOT="/absolute/path/to/digital-green-invention-data-private/data"
python src/rebuild_nature_style_figures.py
python src/build_figure_contact_sheet.py
python tests/test_nature_style_figures.py --require-pdf
```

The test requires all seven manifest figures, decodable 600 dpi RGB PNG/TIFF files with LZW for TIFF, editable SVGs and a contact sheet. `--require-pdf` additionally requires all seven local PDFs and checks their TrueType/Type-42-compatible fonts with `pdffonts`. This repository releases only code, aggregate inputs, figures, and documentation. The row-level matched panel and the complete manuscript remain private.

## References

[1] [Nature Portfolio. *Figure guide*.](https://www.nature.com/nature/for-authors/final-submission)

[2] [Nature Portfolio. *Initial submission: formatting guide*.](https://www.nature.com/nature/for-authors/initial-submission)
