# LaTeX Report

## Template

- Journal: Computer Communications
- Publisher template: Elsevier CAS bundle (`els-cas-templates.zip`)
- Main class used: `cas-dc.cls` double-column CAS template
- Alternative class included: `cas-sc.cls` single-column CAS template
- Downloaded template archive: `els-cas-templates.zip`

## Generated Files

- Main standalone manuscript source: `main.tex`
- Compiled PDF: `main.pdf`
- BibTeX placeholder: `references.bib`
- Conversion helper: `build_from_markdown.py`
- Converted body fragment: `manuscript_body.tex`
- Added LaTeX packages for standard pseudocode: `algorithm`, `algpseudocode`

## Compilation

- Engine: `pdflatex` via `latexmk`
- Command: `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex`
- Status: passed
- Output: `main.pdf`, 8 pages

## Remaining Author Tasks

- Replace placeholder author, affiliation, and email fields in `main.tex`.
- Add real citations and BibTeX entries before submission.
- Uncomment the bibliography lines after references are available.
- Replace the planned result-analysis text with actual simulation results.
- Add figures only from author-provided or research-generated assets.
- Add Elsevier's generative-AI declaration before the references if applicable.

## Notes

- The Markdown "Notes for Completion Before Submission" section was not included in the PDF body.
- The compilation log contains only non-fatal CAS/front-matter, float-anchor, and line-breaking warnings.
- The Markdown table was converted from `longtable` to a double-column-compatible `table*` float.
- Section 3 was rewritten into four cohesive subsections: network/task state, connectivity-aware service modes, delay/resource/energy accounting, and the reliable scheduling problem.
- Section 4 was rewritten as a standard method section with risk scoring, cache forwarding, deadline-aware dispatching, algorithm pseudocode, and complexity analysis.
- The current model now includes code-ready rate, blockage, cache, local execution, UAV mobility, energy, and baseline definitions.
