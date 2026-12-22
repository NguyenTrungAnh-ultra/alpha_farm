# Graduation thesis

- `Thesis.tex` follows the department template in `../proposal/Sample_Thesis_Tex_format_2026/`. `Thesis_noDSR.tex` builds the variant without the DSR subsection (`\ifdsr`); that variant is the one to submit (decided 2026-12-22).
- Build both: `~/.local/bin/tectonic.exe Thesis.tex` and `~/.local/bin/tectonic.exe Thesis_noDSR.tex`. XeTeX-safe fonts only; `\mathbbm` breaks xdvipdfmx.
- Defence slides (≤ 15 minutes): `Slides.tex` (projector) and `Slides_notes.tex` (same slides plus English speaker notes with timings, `\withnotes`). Beamer, Boadilla as in the department's sample; charts are drawn in the file with pgfplots from the numbers in RESULTS, so change both together. The placebo histogram uses the bin counts of `figures/placebo.png`. Build with `tectonic.exe` like the thesis.
- Figures: `.venv/Scripts/python.exe docs/thesis/make_figures.py` (from the repo root) rewrites `figures/*.png` from `results/`.
- Every number in the text comes from `docs/RESULTS.md`; change RESULTS first, then the text. Signature lines stay blank: the student and supervisor sign the printed copy.
- The web serves `Thesis.pdf` / `Thesis_noDSR.pdf` at `/thesis`.
