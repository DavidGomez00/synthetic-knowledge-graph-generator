# SKGG: Synthetic Knowledge Graph Generation

A tool for generating a **synthetic Knowledge Graph (KG)** from the topological metrics of a source graph (node/relation counts, domain/range frequencies per relation) and a set of Horn Rules.

## Requirements

Graphs live in a graph database and are manipulated via SPARQL through `SPARQLWrapper`. `docker-compose.yml` runs GraphDB. The code also supports Virtuoso, which you have to start yourself.

- Python >= 3.10
- Docker (for the graph database)

## Setup

```bash
pip install -r requirements.txt
pip install -e .          # installs the `skgg` package from src/ in editable mode
```

## Graph database

```bash
docker compose --profile graphdb up    # GraphDB 10.7 on port 7200
```

GraphDB keeps its home in `/mnt/Pandora/graphdb-home` by default. To use another folder on your machine, put `GRAPHDB_HOME=/path/to/graphdb-home` in a `.env` file next to `docker-compose.yml`. Git ignores that file.

## Running an experiment

Experiments are driven by JSON config files in `configurations/` (e.g. `french_royalty.json`).

### Prepare the data

The pipeline supports literals as objects, so a new dataset needs no cleaning. The benchmark datasets are cleaned graphs, without literals, and their originals stay outside the repository. `configurations/french_royalty.json` reads the benchmark copy of French Royalty in `exp_datasets/french/` (`french.unified.tsv` and its rules, `french.csv`). `skgg.cli.clean` writes the cleaned copy as a `.tsv` file, without literals or duplicate triples. For more details, see the preparation step in [`docs/architecture.md`](docs/architecture.md#data-flow).

```bash
python -m skgg.cli.clean path/to/original.tsv -o path/to/dataset.tsv                   # the original stays outside the project
python -m skgg.cli.clean path/to/graph.nt -o path/to/out.tsv --log-level DEBUG          # DEBUG lists every untyped subject
```

Without `-o`, the output goes next to the input as `<stem>.no-literals.tsv`. The IRIs of an `.nt` input are cut to their last segment, and the script fails if two IRIs collide. Use `skgg.cli.convert` if you also need an `.nt` copy.

### Convert between .nt and .tsv

`skgg.cli.convert` converts a triples file from `.nt` to `.tsv` or from `.tsv` to `.nt`, depending on the input's suffix. Without `-o`, the output goes next to the input with the other suffix. It removes only duplicate triples and lines that are not a triple, and logs a warning for each skipped line.

```bash
python -m skgg.cli.convert path/to/graph.nt                                   # -> path/to/graph.tsv
python -m skgg.cli.convert path/to/graph.tsv -o path/to/out.nt
python -m skgg.cli.convert path/to/graph.nt --shorten                         # every IRI cut to its last segment
python -m skgg.cli.convert path/to/graph.tsv --namespace http://example.org/  # deprecated: a .tsv of bare terms
```

A `.tsv` row holds three tab-separated terms, written as in N-Triples, so an entity and a string that read the same stay different:

```
<http://example.org/entity/IIB>	<http://example.org/vocab/label>	"IIB"
<http://example.org/entity/P1>	<http://example.org/vocab/diagnosisDate>	"2013-05-07"^^<http://www.w3.org/2001/XMLSchema#date>
```

The conversion is lossless in both directions. An IRI starting with `http://` or `https://` may also be written without brackets. A bare term (`child`) is an error.

Older files, including the benchmark datasets, hold bare terms. They need a namespace, from the deprecated `--namespace` or from a config passed with `-f`: `type` becomes `rdf:type`, and any other bare term is appended to the namespace, with spaces, `%`, `/`, `#` and the other characters N-Triples forbids in IRIs percent-encoded. With a namespace, an `.nt` input gives bare terms for the IRIs under it, other IRIs without brackets, and literals cut to their text.

### Upload the source graph

`skgg.cli.graph upload` inserts a `.nt`/`.tsv` triple file into the graph database, in the config's `graph.base_graph` (e.g. `http://FrenchRoyalty.org/base`), sending `db_config.chunk_size` triples per request. Terms in a `.tsv` file are read as `skgg.cli.convert` reads them.

```bash
python -m skgg.cli.graph upload -f french_royalty.json   # uploads graph.triple_file, exp_datasets/french/french.unified.tsv
python -m skgg.cli.graph upload -f french_royalty.json --triple-file french.unified.skgg.std=1.tsv --graph-iri http://FrenchRoyalty.org/skgg/std=1   # a file under data.input_dir, e.g. one written by download
```

`graph.triple_file` is the dataset's source graph, and `--triple-file` uploads another file instead. A bare filename resolves under `data.input_dir`, and a path containing `/` is used as given. `--graph-iri` uploads to a different named graph, e.g. to re-insert a downloaded synthetic graph into `http://FrenchRoyalty.org/skgg/pca=0.9`. `--log-level` overrides the config's `logging.level` for the run.

### Download a graph

`skgg.cli.graph download` writes a named graph from the database to `<output>.nt` and `<output>.tsv`, using the connection in the config passed with `-f`. It downloads the base graph unless `--graph-iri` names another graph. `-o` (required) sets the output path without suffix.

```bash
python -m skgg.cli.graph download -f breca100 -o exp_datasets/breca_datasets/breca100   # base graph -> breca100.{nt,tsv}, with full IRIs and literals
python -m skgg.cli.graph download -f french_royalty.json --graph-iri http://FrenchRoyalty.org/skgg/std=1 -o exp_datasets/french/skgg/french.skgg.std=1   # into a skgg/ folder, created if missing
python -m skgg.cli.graph download -f french_royalty.json -o path/to/french_royalty                         # base graph -> path/to/french_royalty.{nt,tsv}
```

On GraphDB the whole graph comes from one request to the repository's `/statements` endpoint, with inferred triples excluded. Virtuoso's Graph Store endpoint returns at most `ResultSetMaxRows` triples, so on Virtuoso the script sends sorted CONSTRUCT queries of `db_config.chunk_size` triples each. Either way, the script fails if it wrote a different number of triples than the graph holds. The `.tsv` is converted from the `.nt` as `skgg.cli.convert` does, with full terms unless the config sets the deprecated `graph.namespace`. Mine the rules from this file, so that they name relations by the same IRIs as the base graph: `python mine_rules/run_amie.py exp_datasets/breca_datasets/breca100.tsv`.

### Complete a graph with its rules

`skgg.cli.complete` applies a rule set to a real graph until a pass adds nothing, and writes the result to `--complete-iri` (default the base graph), replacing that graph's contents. If the source is `--complete-iri` itself, the graph is completed in place and only the derived triples are added. The source is a graph IRI or a `.nt`/`.tsv` file, which is loaded directly into `--complete-iri`. Only the rules with std confidence 1 are applied, unless `--pca-conf X` is given, which applies the rules with PCA confidence >= X instead. The base graph is only completed with std confidence 1 rules, so `--pca-conf` is refused when `--complete-iri` is the config's base graph. A config passed with `-f` supplies the source (the base graph), rules file and database connection, and flags override any of them. Without `-f`, pass `--source`, `--complete-iri`, `--rules-file` and the connection flags (`--database-url`, `--sparql-endpoint`, `--auth-type`, `--user`, `--password`).

```bash
python -m skgg.cli.complete -f french_royalty.json                                                                                          # completes the base graph in place
python -m skgg.cli.complete -f french_royalty.json --complete-iri http://FrenchRoyalty.org/complete                                          # base graph -> complete
python -m skgg.cli.complete -f french_royalty.json --source exp_datasets/french/french.unified.tsv --complete-iri http://FrenchRoyalty.org/complete  # a file instead of the base graph
python -m skgg.cli.complete --source http://FrenchRoyalty.org/base --complete-iri http://FrenchRoyalty.org/complete --rules-file exp_datasets/french/french.csv --pca-conf 0.9 --namespace http://FrenchRoyalty.org/ --database-url http://localhost:7200/ --sparql-endpoint repositories/FrenchRoyalty --auth-type BASIC --user admin --password rootpassword
```

### Validate a graph against SHACL shapes

`skgg.cli.validate` checks a graph against the `sh:sparql` constraints of a SHACL shapes file and writes every triple that violates one to a `.violations.tsv` report, with the triple's line in the `.tsv` file, its terms, the shape and the shape's `sh:message`. It checks the config's base graph unless `--source` names another graph IRI or a `.tsv` file. A `.tsv` file is loaded into a temporary named graph (`--graph-iri`, required), which is cleared after the check unless `--keep-graph` is given. The base graph and the pipeline's graphs are refused as `--graph-iri`. The report goes next to a `.tsv` source, and `-o` is required for a graph. The shapes file defaults to `data.input_dir / <stem of graph.triple_file>.shapes.ttl`, and its prefixes must match the graph's IRIs. `french_royalty.json` reads `exp_datasets/french/`, which has no shapes file, and the repository has none, so the examples below pass a shapes file of your own with `--shapes`. The source graph and file are not modified, and the pipeline does not use the shapes yet.

```bash
python -m skgg.cli.validate -f french_royalty.json --shapes path/to/french.shapes.ttl -o path/to/report.tsv   # base graph
python -m skgg.cli.validate -f french_royalty.json --shapes path/to/french.shapes.ttl --graph-iri http://FrenchRoyalty.org/validation --source exp_datasets/french/french.unified.skgg.std=1.tsv  # -> exp_datasets/french/french.unified.skgg.std=1.violations.tsv
```

### Mine rules

`mine_rules/run_amie.py` mines Horn rules from a triples file with AMIE3 and writes them to a CSV that `rules.rules_file` can point to. The AMIE3 jar is not in git: download `amie3.5.1.jar` from https://github.com/dig-team/amie/releases into `mine_rules/`, or pass its path with `--jar`. Without `-o`, the CSV goes next to the input as `<stem>.csv`.

```bash
python mine_rules/run_amie.py path/to/dataset.tsv   # -> path/to/dataset.csv
```

The CSV lists the rules by std confidence, then PCA confidence, both descending (ties keep AMIE's output order), and its `rule_id` column numbers them 1..N in that order. The pipeline names rules by this ID in its logs, run summary and relation-graph PNG, so a rule keeps its ID whatever confidence threshold a run filters the rules on. `--mins`, `--minis`, `--minhc`, `--minc`, `--minpca` and `--maxad` set AMIE's thresholds, and `--help` lists the other options.

`mine_rules/mine_datasets.py` runs `run_amie.py` on the `<folder>.unified.tsv` of every folder under `exp_datasets/` and writes `<folder>/<folder>.csv`. AMIE runs with its default thresholds, and any option the script does not define is passed to `run_amie.py`. A dataset that already has its CSV is skipped unless `--force` is given. AMIE's output for each dataset goes to `logs/amie/<folder>.log`. The rules of the 24 datasets are already in `exp_datasets/`.

```bash
python mine_rules/mine_datasets.py                                      # every dataset under exp_datasets/
python mine_rules/mine_datasets.py --datasets french family --force
python mine_rules/mine_datasets.py --minhc 0.05 --xmx 24G --timeout 7200
```

### Run the pipeline

```bash
python -m skgg.cli.main -f french_royalty.json --copy-relations type
python -m skgg.cli.main -f french_royalty.json --copy-relations type --skip-edb --log-level DEBUG
```

```python
from pathlib import Path
from skgg.cli.main import run_synthetic_graph_experiment

run_synthetic_graph_experiment(Path("configurations/french_royalty.json"), copy_relations=["type"])
```

This loads the config, computes graph metrics over SPARQL, parses the ontology and Horn rule set, generates F0, then grows the rule-derived facts until a fixed point, producing the synthetic graph.

The config names the graphs: `graph.base_graph` is read and `graph.synthetic_graph` is written, with F0 at `<synthetic_graph>/edb` and, with `--fill`, the filled graph at `<synthetic_graph>/filled`. `--base-iri` and `--synthetic-iri` replace them for one run. The rule filter doesn't change the names, so pass `--synthetic-iri http://FrenchRoyalty.org/skgg/pca=0.9` with `--pca-conf 0.9` to keep the graph of an earlier threshold; a run warns when it replaces a synthetic graph. Only the rules with PCA confidence 1 are kept by default. A rule that a lower threshold keeps with PCA confidence below 1 is partial: initial-fact generation builds round(PCA confidence × support) of its groundings together with their head, after the rules with PCA confidence 1, and completion forward-chains only the rules with PCA confidence 1 (see [complete and partial rules](docs/concepts.md#complete-and-partial-rules)).

`-f`/`--config-file` resolves a bare filename under `configurations/`, with or without the `.json` extension (`-f french_royalty` works too, in every `cli/` script); `--skip-edb` reuses the initial facts graph of the run's synthetic graph instead of regenerating it; `--log-level` overrides the config's `logging.level` for that run; `--synthetic-iri IRI` writes the synthetic graph to `IRI` and F0 to `IRI/edb` instead, leaving earlier runs' graphs alone; `--base-iri IRI` reads the source graph from `IRI` instead of the base graph; `--namespace NS` (deprecated) puts the rules' bare terms under `NS`; `--skip-reflexivity` generates as before the self-loop fix, with self-loops left to chance instead of the source's count. [`docs/commands.md`](docs/commands.md) describes every option. For a full walkthrough, see [`docs/getting-started.md`](docs/getting-started.md).

### Generate every benchmark dataset

`cli/generate_datasets.py` runs the pipeline on every folder under `exp_datasets/` that has a `<folder>.unified.tsv` and a `<folder>.csv`, and saves the synthetic graph to `<folder>_ours/<folder>_ours.tsv`. It needs a running GraphDB, where it creates one temporary repository per dataset and deletes it afterwards. It uses the default rule filter (PCA confidence 1) and no fill step. A dataset that already has its `.tsv` is skipped unless `--force` is given, so an interrupted batch can be resumed. Each dataset's output goes to `logs/ours/<folder>.log`, at INFO level by default; `--log-level WARNING` leaves out the pipeline's phases and run summary.

```bash
python -m skgg.cli.generate_datasets                                    # every dataset under exp_datasets/ that has no copy yet
python -m skgg.cli.generate_datasets --datasets frenchN_M WN18RR --force
python scripts/check_outputs.py                                         # compare each copy with its source
```

`scripts/check_outputs.py` compares each copy with its source: triple counts, new entities, and, per relation, the frequency, the degrees and the number of self-loops. [`docs/generate-benchmarks.md`](docs/generate-benchmarks.md) lists the steps to run the batch on another machine, from the clone to bringing the copies back. Git tracks the rule-level copies of both generators (`<folder>_ours_r25` to `_r100`, a few `_pca1`, and the same for `_kbgen`) and those of PyGraft (`<folder>_pygraft/`); the full `<folder>_ours/` and `<folder>_kbgen/` copies were removed on 17 November 2026 because the two generators used different rules there. [`docs/benchmark-copies.md`](docs/benchmark-copies.md) describes how each set was made, and `runs/rule-levels/` records how the rule-level copies were made.  [`docs/generation-times.md`](docs/generation-times.md) compares how long each method took.

## Project layout

```
src/skgg/          # package source (see docs/architecture.md for the full module map)
configurations/    # per-experiment JSON configs
docs/              # architecture, concepts glossary, getting-started guide
mine_rules/        # rule mining with AMIE3
scripts/           # splits, training, checks, tables and figures
kgc_benchmark/     # ranking and reports of the trained models
exp_datasets/      # benchmark datasets and their synthetic copies
exp_results/       # trained models
exp_analysis/      # metrics and dataset statistics
logs/              # run logs (git tracks only those of synthetic graph generation)
```

## More

- [`docs/getting-started.md`](docs/getting-started.md): full setup + first experiment walkthrough.
- [`docs/commands.md`](docs/commands.md): reference of the commands and data scripts, beyond the examples above.
- [`docs/analysis.md`](docs/analysis.md): the scripts that write the tables and figures, and the state of the tracked ones.
- [`docs/generate-benchmarks.md`](docs/generate-benchmarks.md): generating the benchmark copies on another machine.
- [`docs/benchmark-copies.md`](docs/benchmark-copies.md): how the benchmark copies of this generator, kbgen and PyGraft were made: code, settings, commands and checks.
- [`docs/generation-times.md`](docs/generation-times.md): time to make each benchmark copy with this generator, kbgen and PyGraft.
- [`docs/rule-confidence.md`](docs/rule-confidence.md): how the std and PCA confidence of the mined rules change on the copies of this generator, kbgen and PyGraft.
- [`docs/family-growth.md`](docs/family-growth.md): why this generator's copies of `family` are 3 to 4.9 times its size, and why no other dataset grows.
- [`docs/kge_training.md`](docs/kge_training.md): training the KGE models on the benchmark, in parallel and resumably, with the measured run times.
- [`docs/training-protocol.md`](docs/training-protocol.md): every detail of how the models are trained and evaluated, and how the copies are compared with their originals.
- [`docs/architecture.md`](docs/architecture.md): components and data flow, with diagrams.
- [`docs/concepts.md`](docs/concepts.md): glossary of domain terms (initial and deduced facts, Horn rules, closure, ...).
- [`AGENTS.md`](AGENTS.md): short guide for AI coding agents, with pointers to the rest (`CLAUDE.md` imports it for Claude Code).
- [`BACKLOG.md`](BACKLOG.md): known issues and pending refactors; check before assuming a code path is exercised/working.
