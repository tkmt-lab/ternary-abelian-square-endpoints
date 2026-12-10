# From certificates to the printed tables

Start with the shell block in [VERIFY.md](VERIFY.md). The reference build used Linux x86-64, CPython 3.12, NumPy 2.3.5 and pdfTeX 1.40.26 (TeX Live 2025/dev/Debian) with the article class, Computer Modern fonts, amsmath, amssymb, geometry and booktabs. Byte-identical typesetting depends on the engine, format, packages and font files. The manuscript suppresses engine timestamps, path data and the trailer ID. The numerical checks use integer arrays and one computational thread.

## Inputs

- `certificates/periods.tsv` gives the cap, reduced slope, repeating ternary block and pair of lengths for each tail comparison. An unused pair is written as two zeros.
- `certificates/potentials.txt` contains seven ASCII lines, ordered by cap. Each pair of hexadecimal digits gives the unsigned potential at one vertex, ordered by fixed-width ternary rank starting at zero. Leading zero letters affect the width.
- Decompress `certificates/boundary.txt.gz` to obtain one signed decimal label per line in the same vertex order for cap seven. The initial cost includes every mark inside the first thirteen letters.

## Calculation

`compute.py` encodes a half-word by the counts of its first two letter types. At fixed half-length the third count follows. The encoding uses radix eight, which separates all counts through seven. For each length the program takes the union of the new matches and the matches already possible with a shorter half-length. It checks the potential on every labeled edge, independently counts the phases of each repeated witness and checks both endpoints of the finite-length bound.

The minimum score in each fixed suffix gives a vector. A min-plus update over all three incoming edges produces the next vector. Comparing complete vectors at the two specified lengths supplies the finite hypothesis of the induction in the paper. The initial layers include all shorter words and the empty word. The checker evaluates the closed forms on the base intervals and checks the equality-length residues before emitting the three TSV files and their typeset tables. The complete vectors occur in memory only. The PDF uses the generated TeX tables directly.

The statement-level Lean companion is [Statements.lean](Statements.lean). Its definitions keep the newest letter first. [The statement notes](Lean-statements.md) describe the two hypotheses. A fixed-environment Lean build and proof terms for individual rows are outside the recorded L1 check.
