"""Verify integer certificates and regenerate the tables of endpoint minima."""
import argparse
import csv
import gzip
import itertools
import math
import os
import re
import sys
from pathlib import Path

for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np


HERE = Path(__file__).resolve().parent
CAPS = range(1, 8)
INPUTS = {"periods.tsv", "potentials.txt", "boundary.txt.gz"}
OUTPUTS = {"density.tsv", "base.tsv", "layers.tsv", "density.tex", "small.tex", "large.tex"}
BASE_END = {4: 30, 5: 32, 6: 36, 7: 57}
HEADERS = {
    "density.tsv": ("h", "vertices", "edges", "a", "b", "q", "p"),
    "layers.tsv": ("h", "r", "s", "increment", "states"),
    "base.tsv": ("h", "n", "M"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inventory(folder, expected):
    require(folder.is_dir() and not folder.is_symlink(), "expected a directory")
    entries = list(folder.iterdir())
    require({p.name for p in entries} == expected, "incomplete or unregistered file set")
    require(all(p.is_file() and not p.is_symlink() for p in entries), "expected regular files")


def rows(path, header):
    with path.open(encoding="ascii", newline="") as file:
        reader = csv.reader(file, delimiter="\t", strict=True)
        require(tuple(next(reader, ())) == header, f"{path.name}: wrong header")
        data = list(reader)
    require(data and all(len(row) == len(header) for row in data), f"{path.name}: empty or ragged table")
    return data


def natural(text):
    require(re.fullmatch(r"0|[1-9][0-9]{0,7}", text), "invalid nonnegative integer")
    return int(text)


def inputs():
    folder = HERE / "certificates"
    inventory(folder, INPUTS)
    seeds = {}
    for row in rows(folder / "periods.tsv", ("h", "a", "b", "block", "r", "s")):
        h, a, b, r, s = map(natural, (row[0], row[1], row[2], row[4], row[5]))
        require(h in CAPS and h not in seeds, "unregistered or duplicate cap")
        require(0 <= a <= b and b > 0 and math.gcd(a, b) == 1, "invalid reduced slope")
        require(re.fullmatch("[012]{1,100}", row[3]), "invalid ternary period block")
        require(b <= len(row[3]), "slope denominator exceeds the period")
        if h < 4:
            require(r == s == 0, "unregistered layers")
        else:
            require(s == BASE_END[h] and r == s-b and 2*h-1 < r < s, "invalid layer indices")
        seeds[h] = (a, b, row[3], r, s)
    require(seeds.keys() == set(CAPS), "missing cap")

    lines = (folder / "potentials.txt").read_bytes().splitlines()
    require(len(lines) == len(CAPS), "wrong number of potential vectors")
    potentials = {}
    for h, line in zip(CAPS, lines):
        require(len(line) == 2 * 3**(2*h-1) and re.fullmatch(b"[a-f0-9]+", line),
                "invalid hexadecimal potential vector")
        raw = bytes.fromhex(line.decode("ascii"))
        potentials[h] = np.frombuffer(raw, dtype=np.uint8).astype(np.int16)

    labels = gzip.decompress((folder / "boundary.txt.gz").read_bytes())
    require(labels.endswith(b"\n") and labels.count(b"\n") == 3**13, "wrong boundary label count")
    require(not re.search(rb"(?m)^(?!-?(?:0|[1-9][0-9]{0,2})$)", labels[:-1]),
            "invalid integer boundary label")
    boundary = np.fromstring(labels.decode("ascii"), dtype=np.int16, sep="\n")
    require(len(boundary) == 3**13 and int(boundary.min()) >= -23 and int(boundary.max()) <= 91,
            "boundary label outside allowed range")
    return seeds, potentials, boundary


def suffix_costs():
    """cost[k][i] tests whether any allowed half ends at rank i in width 2k."""
    cost = [np.zeros(1, dtype=np.uint8)]
    signature = np.zeros(1, dtype=np.int16)
    # Counts of letters 0 and 1 are at most seven; equal length fixes count 2.
    for h in CAPS:
        signature = (signature[:, None] + [1, 8, 0]).astype(np.int16).ravel()
        exact = np.equal.outer(signature, signature).ravel()
        cost.append(np.maximum(exact, np.tile(cost[-1], 9)))
    return cost


def endpoints(word, cap):
    return [i for i in range(1, len(word)+1)
            if any(sorted(word[i-2*k:i-k]) == sorted(word[i-k:i])
                   for k in range(1, min(i//2, cap)+1))]


def phases(block, cap):
    left = 2*cap - 1
    context = (block * (1 + left//len(block)))[-left:]
    return sum(i > left for i in endpoints(context + block, cap))


def initial_layer(h, costs):
    """Enumerate finite words, without counting leading zeros as word positions."""
    values = np.zeros(1, dtype=np.int16)
    minima = [0]
    for n in range(1, 2*h):
        suffix = costs[n//2]
        values = np.repeat(values, 3) + np.tile(suffix, 3**n // len(suffix))
        minima.append(int(values.min()))
    return values, minima


def edge_checks(cost, potential, labels, initial, a, b):
    states = len(potential)
    # For each incoming edge the target is the last fixed-width ternary block.
    for first in range(3):
        start = first*states
        predecessor = (np.arange(states, dtype=np.int32) + start)//3
        weight = b * cost[start:start+states].astype(np.int16) - a
        require(np.all(weight + potential - potential[predecessor] >= 0),
                "edge potential inequality failed")
        if labels is not None:
            require(np.all(labels <= labels[predecessor] + weight),
                    "boundary edge inequality failed")
    if labels is not None:
        require(np.all(labels <= b*initial - a*13), "boundary initial inequality failed")


def length_layers(h, r, s, cost, layer, minima):
    width = 2*h-1
    states = len(layer)
    predecessors = np.arange(3*states, dtype=np.int32).reshape(3, states)//3
    edge = cost.reshape(3, states)
    previous = {}
    for n in range(width+1, s+1):
        layer = (layer[predecessors] + edge).min(axis=0)
        minima.append(int(layer.min()))
        if n in (r-1, r, s-1):
            previous[n] = layer
    shift = int(layer[0] - previous[r][0])
    require(shift == 2 and np.all(layer == previous[r]+shift), "layer translation failed")
    if h < 7:
        require(np.any(previous[s-1] - previous[r-1] == 3), "missing previous-layer counterexample")
    return minima[:s], (h, r, s, shift, states)


def check_formula(h, base, a, b, r):
    bound, first = (23, 25) if h == 7 else (14, 7)
    for n, score in enumerate(base):
        if h < 7:
            expected = 0 if n == 0 else (n+5)//13 + (n-1)//13
            require(expected == score, "positive-length formula or empty case failed")
        deficit = a*n - b*score
        require(deficit <= bound, "uniform bound failed in base interval")
        require((deficit == bound) == (n >= first and (n-first) % b == 0),
                "equality length differs")
    # One full set of tail representatives is present; the deficit repeats.
    require(len(base)-r == b, "incomplete tail representatives")


def check_literature(seeds):
    short = "abacaba"
    longer = "abcbabccacccbabcba"
    part = longer.replace("ccc", "c")[:13]
    rotate = str.maketrans("abc", "bca")
    joined = part + part.translate(rotate) + part.translate(rotate).translate(rotate)
    for h in CAPS:
        block = short[:4] if h <= 3 else joined if h <= 6 else longer[:9]
        a, b = seeds[h][:2]
        require(b * phases(block, h) == a * len(block), "adapted period differs")
    avoiding = ["".join(word) for word in itertools.product("012", repeat=7)
                if not endpoints(word, 4)]
    require(len(avoiding) == 18, "wrong number of length-seven avoiders")
    require(all(endpoints(word + letter, 4) for word in avoiding for letter in "012"),
            "length-eight avoider found")
    require(all(len(endpoints(left + right, 4)) >= 2
                for left in avoiding for right in avoiding), "length-fourteen join failed")


def compute():
    seeds, potentials, boundary = inputs()
    check_literature(seeds)
    costs = suffix_costs()
    density, bases, layers = [], {}, []
    require(endpoints("0000", 2) == [2, 3, 4], "overlapping endpoints")
    require(endpoints("2021011202120010212201020", 7) == [7, 14, 20], "boundary witness")
    require(not endpoints("0102010", 6), "short equality witness")
    for h in CAPS:
        a, b, block, r, s = seeds[h]
        initial, minima = initial_layer(h, costs)
        edge_checks(costs[h], potentials[h], boundary if h == 7 else None, initial, a, b)
        q = phases(block, h)
        p = len(block)
        require(b*q == a*p, "periodic phase density and lower slope differ")
        states = len(initial)
        density.append((h, states, 3*states, a, b, q, p))
        if h >= 4:
            if h == 7:
                require(all(9*m-2*n >= -23 for n, m in enumerate(minima[:-1])),
                        "short-word boundary inequality failed")
            bases[h], pair = length_layers(h, r, s, costs[h], initial, minima)
            layers.append(pair)
            check_formula(h, bases[h], a, b, r)
    return density, bases, layers


def tabular(header, data):
    def line(items):
        return " & ".join(map(str, items)) + r" \\"
    return "\n".join([r"\begin{tabular}{"+"r"*len(header)+"}", r"\hline", line(header),
                      r"\hline", *map(line, data), r"\hline", r"\end{tabular}", ""])


def table_file(header, data):
    return "".join("\t".join(map(str, items)) + "\n" for items in (header, *data))


def format_tables(density, bases, layers):
    base_rows = [(h, n, m) for h, base in bases.items() for n, m in enumerate(base)]
    tables = {name: table_file(HEADERS[name], data) for name, data in
              (("density.tsv", density), ("layers.tsv", layers), ("base.tsv", base_rows))}
    density_rows = [(h, f"{v:,}", f"{e:,}", f"{a}/{b}" if a else "0", f"{q}/{p}")
                    for h, v, e, a, b, q, p in density]
    tables["density.tex"] = tabular(("$h$", "Vertices", "Edges", "$a/b$", "$q/p$"), density_rows)
    intervals = {}
    for h, base in bases.items():
        intervals[h] = {}
        for value, group in itertools.groupby(enumerate(base), key=lambda item: item[1]):
            positions = [n for n, _ in group]
            intervals[h][value] = f"{positions[0]}--{positions[-1]}"
    max_small = max(max(bases[h]) for h in (4, 5, 6))
    tables["small.tex"] = tabular(("$h$", *(f"$M={i}$" for i in range(max_small+1))),
                                  [(h, *(intervals[h].get(i, "---") for i in range(max_small+1)))
                                   for h in (4, 5, 6)])
    tables["large.tex"] = tabular(("$n$", "$M_7(n)$"),
                                  [(interval, value) for value, interval in intervals[7].items()])
    return tables


def validate_printed(folder):
    inventory(folder, OUTPUTS)
    for name in OUTPUTS:
        require((folder/name).stat().st_size > 0, f"{name}: empty table file")
    for name, header in HEADERS.items():
        seen = set()
        for fields in rows(folder/name, header):
            h, *v = map(natural, fields)
            require(h in CAPS, "unregistered cap")
            if name == "base.tsv":
                n, score = v
                require(h in BASE_END and n < BASE_END[h] and score <= n, "base value outside domain")
                key = (h, n)
            elif name == "density.tsv":
                states, edges, a, b, q, p = v
                require(states == 3**(2*h-1) and edges == 3*states and
                        0 <= a <= b <= p <= 100 and b > 0 and 0 <= q <= p, "invalid density fields")
                key = h
            else:
                r, s, shift, states = v
                require(h in BASE_END and 2*h-1 <= r < s == BASE_END[h] and
                        0 < shift <= s-r and states == 3**(2*h-1), "invalid layer fields")
                key = h
            require(key not in seen, "duplicate printed key")
            seen.add(key)
        expected = set(CAPS) if name == "density.tsv" else set(BASE_END)
        if name == "base.tsv":
            expected = {(h, n) for h, end in BASE_END.items() for n in range(end)}
        require(seen == expected, "missing printed key")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="empty destination for regenerated tables")
    parser.add_argument("--check-tables", type=Path, help="validate and compare a printed set")
    args = parser.parse_args()
    if args.check_tables:
        validate_printed(args.check_tables)
    require(not args.output.exists() or (args.output.is_dir() and not any(args.output.iterdir())),
            "output directory must be empty")
    tables = format_tables(*compute())
    if args.check_tables:
        for name, content in tables.items():
            require((args.check_tables / name).read_bytes() == content.encode("ascii"),
                    f"regenerated bytes differ: {name}")
    args.output.mkdir(parents=True, exist_ok=True)
    for name, content in tables.items():
        (args.output / name).write_bytes(content.encode("ascii"))
    print("Checked seven density rows, all boundary inequalities, four translated layer pairs and 155 base values.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, EOFError, csv.Error) as exc:
        print(f"verification failed: {exc}", file=sys.stderr)
        sys.exit(1)

