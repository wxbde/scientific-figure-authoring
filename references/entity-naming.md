# Scientific entity naming conventions

Use this when writing axis labels, legends, node labels, or captions. The rule
is: **match the source exactly**, then apply these conventions only where the
source/field demands them.

## Genes and proteins

- **Human genes**: uppercase symbol, *italic* when referring to the gene (e.g.
  *TP53*); the protein is roman, often same symbol (TP53) or `p53`.
- **Mouse/rat genes**: only the first letter capitalized, *italic* (*Tp53*);
  protein roman (TP53 / Tp53).
- **Do not auto-correct case.** `PTEN`, `BRCA1`, `Akt`, `mTOR` each have a
  fixed convention; changing case changes meaning.
- **Do not split or hyphenate symbols** your spell-checker dislikes (e.g. keep
  `H2AX`, `NF-κB`, `Il6` as-is).
- Greek letters stay Greek or use the standard spelling (`α`/`alpha`, `β`/`beta`,
  `γ`/`gamma`); do not mix `α` and `a`.

## Species and strains

- Binomial names are *italic*: *Homo sapiens*, *Mus musculus*, *Escherichia coli*.
- After first use a genus may abbreviate: *E. coli*. Strain/accession (e.g.
  C57BL/6, HEK293) is roman.
- MicroRNA: `miR-21` (mature), `mir-21` (gene/locus) — keep the hyphen and case.

## Compounds, drugs, reagents

- Use the name the source uses and stay consistent (IUPAC name vs common name).
- Keep case and hyphens: `5-FU`, `NaCl`, `DMSO`, `TNF-α`.
- Include concentration units when a label states them: `DMSO (0.1%)`, `NaCl (150 mM)`.

## Units and magnitude

- SI units with correct prefix; avoid switching magnitude mid-figure.
- `µ`/`μ` (micro), `×10^3` for thousands when the source uses it.
- °C not `C`; `%` after the number (`87.4 %`, not `87.4%` in text labels if the
  journal style separates them — match the template).

## What to check before finalizing

- [ ] Every entity string is byte-for-byte the source string (no auto-capitalize, no apostrophe/space changes).
- [ ] Gene/species italic where required.
- [ ] The same entity is written the same way everywhere (legend, axis, caption).
- [ ] Units and prefixes are consistent across panels.
