"""Reproduce the English vocabulary profiles from three pinned source files."""

import argparse
import csv
import hashlib
import io
from collections import Counter
from pathlib import Path


def read_source(path, sha256):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError(f"{path}: checksum does not match the v1 source")
    return data.decode("utf-8")


def read_concepts(path, sha256, size, overrides):
    source = read_source(path, sha256)
    rows = list(csv.DictReader(io.StringIO(source), delimiter="\t"))
    for row in rows:
        gloss = row["ENGLISH"]
        row["headword"] = overrides.get(gloss, gloss.lstrip("*").split(" (")[0].lower())
    words = [row["headword"] for row in rows]
    if len(words) != size or len(set(words)) != size:
        raise ValueError(f"{path}: expected {size} unique headwords")
    if any(not (w.isascii() and w.isalpha() and w.islower()) for w in words):
        raise ValueError(f"{path}: headwords must be lowercase ASCII words")
    return rows


def build(swadesh_1950, swadesh_1955, counts_path):
    historical = read_concepts(
        swadesh_1950, "0fc6302df3e83c2e708fad96553474414c7866bb219b4acbdfc90055020c52a1", 215,
        {"left hand": "left", "right hand": "right", "right (correct)": "correct"},
    )
    later = read_concepts(
        swadesh_1955, "1ce003eccf51d0d991b7634a5dec77826fe60ae15a6dab6b0cc86f38e2b77f8f", 100,
        {"thou": "you"},
    )
    entries = list(dict.fromkeys(row["headword"] for row in later + historical))

    raw_counts = read_source(counts_path, "a0df8f6c69603509fda6e4af050ec92f74f9de2d99308ffeda59f988f10291e8")
    counts = Counter()
    for row in raw_counts.splitlines():
        word, count = row.rsplit(maxsplit=1)
        if word.isascii() and word.isalpha():
            counts[word.lower()] += int(count)
    core = set(entries)
    for word in sorted(counts, key=lambda word: (-counts[word], word)):
        if word not in core:
            entries.append(word)
        if len(entries) == 10_000:
            break
    if len(entries) != 10_000:
        raise ValueError("Not enough unique English headwords")
    return historical, entries


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("swadesh_1950", type=Path)
    parser.add_argument("swadesh_1955", type=Path)
    parser.add_argument("counts", type=Path)
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()
    historical, entries = build(args.swadesh_1950, args.swadesh_1955, args.counts)
    args.output_directory.mkdir(parents=True, exist_ok=True)
    inventory = args.output_directory / "vocabulary_en_v1.txt"
    inventory.write_bytes(("\n".join(entries) + "\n").encode("ascii"))
    lookup = args.output_directory / "swadesh_1950_215.tsv"
    with lookup.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, historical[0].keys(), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(historical)
