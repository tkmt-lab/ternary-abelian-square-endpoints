# How often must a short abelian square end in a ternary word?

**Tatsuhiko Takimoto**

Version 1.0.0 — 2026-12-11. DOI: —.

Mark a position in a finite ternary word over `{0, 1, 2}` if an abelian square of half-length at most `h` ends there, counting each marked position at most once. The [paper](packet/paper.pdf) ([LaTeX source](packet/paper.tex)) determines both the minimum asymptotic density of marked positions and the exact minimum count `M_h(n)` at every length `n >= 0` for every cap `1 <= h <= 7`.

1. **Caps `h = 1, 2, 3`**: every mark can be avoided (`lambda = 0`, `M_h(n) = 0`).
2. **Caps `h = 4, 5, 6`**: the minimum asymptotic density is `2/13`, the three sequences `M_4(n) = M_5(n) = M_6(n)` coincide at every length, and `13 M_h(n) >= 2n - 14` is sharp (attained precisely at `n = 7 + 13q`).
3. **Cap `h = 7`**: the minimum asymptotic density is `2/9`, `M_7(n + 9) = M_7(n) + 2` for every `n >= 48`, and the sharp uniform inequality `9 M_7(n) >= 2n - 23` is attained precisely at `n = 25 + 9q`.

Integer potentials on suffix graphs certify the lower bounds and periodic ternary words certify the upper bounds. See [packet/claims.json](packet/claims.json) for the machine-readable claim ledger and [packet/Lean-statements.md](packet/Lean-statements.md) / [packet/Statements.lean](packet/Statements.lean) for the conditional Lean statement definitions.

## Scope and limits

- Results cover integer caps `1 <= h <= 7` and all finite lengths `n >= 0` on ternary linear words, counting distinct marked right endpoints.
- Numerical densities above cap 7 or without a cap, minimality of the cap-7 tail onset (`48`) or period (`9`), and Lean proof terms for the seven numerical instances or the sharp additive constant are outside this release.
- This package has not undergone human peer review and does not claim bibliographic priority.

## Reproduce

Run the following commands from the `packet` directory (matching [packet/VERIFY.md](packet/VERIFY.md); see [packet/REPRODUCE.md](packet/REPRODUCE.md) for the Debian 13 reference environment):

```sh
set -eu
python3 -B verify_manifest.py
work=$(mktemp -d)
python3 -B compute.py "$work/tables" --check-tables tables
for f in density.tsv base.tsv layers.tsv density.tex small.tex large.tex
do
    cmp "tables/$f" "$work/tables/$f"
done
cp paper.tex "$work/"
(cd "$work" && pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error paper.tex > typeset.log)
cmp paper.pdf "$work/paper.pdf"
python3 -B verify_manifest.py
```

## Acknowledgements

This work builds on the abelian-square literature of T. Harju, T. Kärki and D. Nowotka, J. Simpson, V. Salo, I. Vukusic and C. Wilson, M. Rao and M. Rosenfeld, and G. Fici and S. Puzynina. OpenAI Codex and Anthropic Claude Code assisted with computation, checking, and preparation; the author is responsible for the release.
