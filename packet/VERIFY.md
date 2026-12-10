# Verify and rebuild

Run the following block in a POSIX shell from a fresh copy of the distribution directory. The dependencies and the meaning of the checks are described in [REPRODUCE.md](REPRODUCE.md).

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

The TeX run sees only the manuscript and newly generated tables. Every successful `cmp` exits silently with status zero. The manifest covers every distributed file except itself. Its own SHA-256 is recorded by the distributor.
