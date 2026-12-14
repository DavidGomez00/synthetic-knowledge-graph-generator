# Getting started

A walkthrough of setting up the project and running one experiment end-to-end, using the French Royalty dataset (`configurations/french_royalty.json`).

## 1. Install

```bash
pip install -r requirements.txt
pip install -e .          # installs `skgg` from src/ in editable mode
```

Requires Python >= 3.10. `requirements.txt` is a `pip freeze --exclude-editable` of the environment the experiments run in (Python 3.10.22, PyTorch 2.14.1 for CUDA 13.0). `pyproject.toml` lists no dependencies. Without `pip install -e .`, put `src` on `PYTHONPATH`.

## 2. Start a graph database

`french_royalty.json` points at GraphDB (`database_url: http://localhost:7200/`), so:

```bash
docker compose --profile graphdb up
```

The GraphDB home defaults to `/mnt/Pandora/graphdb-home`. To keep it in another folder, put `GRAPHDB_HOME=/path/to/graphdb-home` in a `.env` file next to `docker-compose.yml` before starting GraphDB. Git ignores that file.

GraphDB doesn't auto-create repositories from a client connection the way Virtuoso auto-creates graphs — before running anything, open the GraphDB Workbench at `http://localhost:7200` and create a repository whose ID matches the config's `sparql_endpoint` (for `french_royalty.json`: `repositories/FrenchRoyalty` → repository ID `FrenchRoyalty`).

The code also supports Virtuoso, but `docker-compose.yml` doesn't start it. To use a Virtuoso of your own, point a config's `data.database_url`/`sparql_endpoint` at it and set `db_config.auth_type` to `"DIGEST"`.

## 3. Prepare the data

`french_royalty.json` reads the benchmark copy of French Royalty, `exp_datasets/french/french.unified.tsv`, with its rules in `exp_datasets/french/french.csv`. Both are in the repository, so you can skip to step 4.

To add a dataset, give the pipeline a file with full IRIs and literals: an `.nt` file, or a `.tsv` file with N-Triples terms (see [Terms](concepts.md#terms-iris-and-literals)). If the graph is already in the database, skip step 4, name it in the config's `graph.base_graph`, and write the file to mine rules from with `cli/graph.py download`:

```bash
python -m skgg.cli.graph download -f breca100 -o exp_datasets/breca_datasets/breca100
python mine_rules/run_amie.py exp_datasets/breca_datasets/breca100.tsv
```

The rules then name relations by the same IRIs as the base graph. A config needs both graph names:

```json
"graph": {
  "name": "BRECA100",
  "triple_file": "breca100.tsv",
  "base_graph": "http://breca100.org/base",
  "synthetic_graph": "http://breca100.org/skgg/pca=1"
}
```

The benchmark datasets are cleaned graphs without literals. `cli/clean.py` makes one from an original, on local files only:

```bash
python -m skgg.cli.clean path/to/original.tsv -o path/to/dataset.tsv
```

This writes the same triples without duplicates, without triples whose object is never typed, and without `name` triples (the `--literal-predicates` default). Without `-o`, the output goes next to the input as `<stem>.no-literals.tsv`.

If a dataset only needs the other format, without any cleaning, `cli/convert.py` converts a `.nt` file to `.tsv` or back; see [Convert between .nt and .tsv](../README.md#convert-between-nt-and-tsv) in the README.

## 4. Upload the source graph

The `upload` subcommand of `cli/graph.py` loads a triples file into the database (the upload step itself is importable as `skgg.cli.graph.upload_graph`):

```bash
python -m skgg.cli.graph upload -f french_royalty.json
```

This uploads `exp_datasets/french/french.unified.tsv` (`graph.triple_file` in the config, resolved under `data.input_dir`) into the base graph, `http://FrenchRoyalty.org/base` (the config's `graph.base_graph`), the graph that metrics get extracted from in step 5. The subcommand only uploads; it runs no rule-based completion. `-f`/`--config-file` resolves a bare filename under `configurations/`, with or without the `.json` extension (same as step 5 below), `--triple-file` and `--graph-iri` override the input file and the target graph, and `--log-level` overrides the config's `logging.level` for the run.

`graph.triple_file` accepts an `.nt` file or a `.tsv` file. The `.tsv` of `french_royalty.json` holds bare terms, so that config sets the deprecated `graph.namespace`, and each command logs a warning about it. Without it, a bare term is an error.

## 5. Run the experiment

```bash
python -m skgg.cli.main -f french_royalty.json --copy-relations type
```

or, as a library call:

```python
from pathlib import Path
from skgg.cli.main import run_synthetic_graph_experiment

run_synthetic_graph_experiment(Path("configurations/french_royalty.json"), copy_relations=["type"])
```

This computes `GraphMetrics` from the base graph, generates F0 into `<synthetic_graph>/edb`, then completes it into `graph.synthetic_graph`, the finished synthetic graph ([Graph layout](architecture.md#graph-layout) lists every graph). Progress is logged to the console (level set by each config's `logging.level`) and a copy is written under `logs/` (gitignored).

The CLI also accepts:
- `--skip-edb` — skip initial-fact generation and reuse whatever triples already sit in the initial facts graph below the run's synthetic graph (e.g. from a previous run). The run fails if that graph is empty.
- `--log-level DEBUG` (or `INFO`/`WARNING`/...) — override the config's `logging.level` for this run only, without editing the JSON file.
- `--pca-conf 0.9` — keep only the rules with PCA confidence >= 0.9 for this run, overriding the config's `rules.pca_threshold`. Without either, the rules with PCA confidence 1 are kept. Excluded rules are left out of every pipeline step. A kept rule with PCA confidence below 1 is a [partial rule](concepts.md#complete-and-partial-rules): initial-fact generation builds round(PCA confidence × support) of its groundings with their head, after the rules with PCA confidence 1, and completion doesn't apply it. The threshold doesn't change the synthetic graph's name, so add `--synthetic-iri` to keep an earlier run's graph.
- `--synthetic-iri http://FrenchRoyalty.org/skgg/test` — write the synthetic graph to this IRI instead, F0 to `.../skgg/test/edb` and the filled graph to `.../skgg/test/filled`, so a run doesn't replace the graphs of an earlier one. `--skip-edb` then reuses `.../skgg/test/edb`.
- `--base-iri http://FrenchRoyalty.org/complete` — read the source graph from this IRI instead of `http://FrenchRoyalty.org/base`. The metrics, the fill step and the summary read it.
- `--namespace http://FrenchRoyalty.org/` — deprecated: put the rules' bare terms under this namespace instead of the config's `graph.namespace`. Use files with full IRIs instead.
- `--skip-reflexivity` — generate F0 as before the self-loop fix: no relation gets its source's self-loops placed first, and rule groundings and random triples may make self-loops by chance. By default each relation gets exactly the source's self-loops.

```bash
python -m skgg.cli.main -f french_royalty.json --copy-relations type --skip-edb --log-level DEBUG
```

## Where things live

| What | Where |
|---|---|
| Benchmark datasets: `<dataset>.unified.tsv` and its rules (`<dataset>.csv`) | `exp_datasets/<dataset>/`; `french_royalty.json` reads `exp_datasets/french/` |
| Downloaded synthetic graphs (`<dataset>.skgg.<filter>.tsv`, `.filled.tsv`) | the path given to `cli/graph.py download -o` |
| Experiment configs | `configurations/*.json` |
| Named graphs (base/F0/synthetic/filled) | in the running Virtuoso/GraphDB instance, under the IRIs given in the config's `graph` section (see [Graph layout](architecture.md#graph-layout)). `cli/main.py` writes no graph to disk |
| Run logs | `logs/`, ignored by git |

## Troubleshooting

- Full architecture, terms and limitations: [`architecture.md`](architecture.md), [`concepts.md`](concepts.md), [section 8 of `algorithm.md`](algorithm.md#8-limitations-future-work-and-open-questions).
