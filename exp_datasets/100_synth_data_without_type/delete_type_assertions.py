# Reads a .nt file and writes it line by line in a new file, skipping metadata and type
# triples.

from pathlib import Path

FOLDER = Path(__file__).resolve().parent
INPUT_FILE = FOLDER / "100_synth_data.nt"
OUTPUT_FILE = FOLDER / "100_synth_data_without_type.nt"

# Predicates to skip, written as in the .nt file, and the reason to skip each one.
SKIPPED_PREDICATES = {
    "<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>": "type",
    "<http://www.w3.org/2000/01/rdf-schema#range>": "range",
    "<http://www.w3.org/2000/01/rdf-schema#domain>": "domain",
}


def main() -> None:
    skipped = dict.fromkeys(SKIPPED_PREDICATES, 0)
    written = 0

    with (
        open(INPUT_FILE, encoding="utf-8") as source,
        open(OUTPUT_FILE, "w", encoding="utf-8") as target,
    ):
        for line in source:
            # Subject and predicate have no spaces, so the predicate is the second term.
            # The object may be a literal with spaces: it stays whole in the third part.
            parts = line.split(maxsplit=2)
            if len(parts) == 3 and parts[1] in SKIPPED_PREDICATES:
                skipped[parts[1]] += 1
                continue
            target.write(line)
            written += 1

    print(f"{written} lines written to {OUTPUT_FILE}")
    for predicate, count in skipped.items():
        print(f"{count} lines skipped: {predicate} ({SKIPPED_PREDICATES[predicate]})")


if __name__ == "__main__":
    main()
