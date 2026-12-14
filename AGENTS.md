# AGENTS.md

This file provides guidance to AI coding assistants (Claude Code, Codex, Cursor, Gemini CLI, etc.) when working with code in this repository.

It holds what most tasks need and points to the rest. Keep it under 2,000 words: put details, measurements and history in `docs/` or in the script's docstring, and add at most one line and a link here.

## Project summary

This project is a tool for **synthetic Knowledge Graph (KG) generation**. It creates a synthetic KG from the topological metrics of a source graph (number of nodes and relations, frequencies of the elements in the domain and range of each relation, etc.) and a set of Horn rules, without needing the original graph once the metrics are extracted.

Models are trained in another repository. The datasets here have no `train` and `test` files since 2026-12-14: don't add them. The training scripts and the results of earlier runs are still here.

Graphs are never loaded into memory-intensive libraries like RDFlib for bulk work. They are stored in a graph database and manipulated with SPARQL through `SPARQLWrapper`.

The repository also holds a benchmark: synthetic copies of 24 datasets made by this generator, kbgen and PyGraft, and the embedding models trained on them.

## Setup

```bash
pip install -r requirements.txt            # Python 3.10, PyTorch for CUDA 13.0; pyproject.toml lists no dependencies
pip install -e .                           # the package skgg, in src/skgg/
docker compose --profile graphdb up        # GraphDB 10.7 on port 7200
python -m pytest tests                     # offline tests; install pytest separately
ruff check . && mypy src                   # run by hand, there is no CI
```

- GraphDB keeps its home in `GRAPHDB_HOME` (default `/mnt/Pandora/graphdb-home`), which a `.env` file next to `docker-compose.yml` can set. Create the repository that a config names before using it.
- The code also supports Virtuoso, but `docker-compose.yml` no longer starts it. `db_config.auth_type` is `BASIC` for GraphDB and `DIGEST` for Virtuoso.
- `.gitignore` ignores `tests/`: add a new test file with `git add -f`.
- The `Dockerfile` image trains models on machines without a clone ([`docs/docker.md`](docs/docker.md)).

## Running the pipeline

Experiments are driven by the JSON files in `configurations/`:

```bash
python -m skgg.cli.graph upload -f french_royalty.json                      # source file -> base graph
python -m skgg.cli.main -f french_royalty.json --copy-relations type         # base graph -> synthetic graph
python -m skgg.cli.main -f french_royalty.json --copy-relations type --pca-conf 0.9 --synthetic-iri http://FrenchRoyalty.org/skgg/pca=0.9
python -m skgg.cli.graph download -f french_royalty.json --graph-iri http://FrenchRoyalty.org/skgg/pca=0.9 -o path/to/output
```

`cli/main.py` logs five phases:

1. Read the metrics (a profile per relation) from the base graph, keep the rules that pass the confidence filter, and remove the fewest rules that leave no cycle.
2. Generate the initial facts F0: forced assignments, then groundings of the rules, then random triples.
3. Complete the graph: forward-chain the complete rules until nothing is added.
4. Fill the relations still open, only with `--fill`. This step is unfinished.
5. Summarize: compare each relation and rule with the base graph.

[`docs/architecture.md`](docs/architecture.md) describes the steps and modules, [`docs/algorithm.md`](docs/algorithm.md) the method, and [`docs/concepts.md`](docs/concepts.md) defines the terms.

## Rules that are easy to break

- **Terms.** Every term is a full N-Triples term: `<iri>`, `"text"`, `"text"^^<datatype>` or `"text"@lang`, in the `.tsv` files, the rules CSVs, the profiles and the queries. Build one from a SPARQL result with `core/utils.binding_to_term`, never by wrapping its value in brackets. A literal can only be an object. Say IRI, not URI, in code and docs.
- **Bare terms** (`child`) are an error without a namespace. The benchmark's files hold them, so their configs set `graph.namespace`. It is deprecated with `graph.term_namespaces` and `--namespace`: don't use them for new data.
- **Graph names are input**: `graph.base_graph` and `graph.synthetic_graph`, or `--base-iri` and `--synthetic-iri`. F0 goes to `<synthetic_graph>/edb` and the filled graph to `<synthetic_graph>/filled`. Runs with the same synthetic graph replace each other's, whatever their `--pca-conf`.
- **Complete and partial rules.** A rule is complete if its **PCA** confidence is 1, and only those are kept by default. A kept rule below 1 is partial: F0 grounds it with its head and completion never applies it. Only `cli/complete.py` filters on std confidence by default. Text that calls std confidence 1 the default predates 2026-11-19.
- **SPARQL** is built and run only in `core/queries.py`.
- **Type triples.** `french`, `french1_1` and `frenchN_1` keep the `type` triples of their original files. Generate from them with `--copy-relations type`, or people get random types ([`docs/type-triples.md`](docs/type-triples.md)).
- **kbgen and PyGraft.** Their copies were made outside this repository and are here only for comparison. Don't document how they were made: git ignores `docs/baselines/`, `baselines/`, `docs/generate-kbgen-levels.md` and every file but the `.tsv` in their folders.
- **Rules CSVs** come from `mine_rules/run_amie.py`. A rule keeps its `rule_id` whatever the threshold.
- **Logs of synthetic copies.** Every copy of ours keeps the logs of the run that made it, next to it and tracked by git. A new generator or batch script must do the same ([`docs/benchmark-copies.md`](docs/benchmark-copies.md#logs-of-each-copy)).
- **Duplicated code.** `scripts/format_change.py` repeats the conversion of `core/triples.py` without importing it. Change both.
- **Tracked outputs.** In `exp_analysis/` git tracks the data, not the figures and tables made from it. Some tracked tables are incomplete or out of date ([`docs/analysis.md`](docs/analysis.md#state-of-the-tracked-tables)).

Check [`BACKLOG.md`](BACKLOG.md) for known issues before assuming a code path works.

## Code layout

```
src/skgg/
  cli/                   # commands, see the next table
    common.py            # not a command: options and config loading shared by the others
  core/
    config.py            # RunConfig and its parts, loaded from configurations/*.json
    utils.py             # logging, SPARQL client, RDF terms
    rules.py             # Atom, RuleSignature, HornRule; rules CSV parsing
    cycles.py            # relation graph and removal of cyclic rules
    queries.py           # every SPARQL query
    triples.py           # .nt/.tsv files and the conversion between them
    shapes.py            # SHACL-SPARQL shapes files
    visualization.py     # relation graph as a PNG
  engine/
    metrics.py           # GraphMetrics, PredicateProfile
    edb.py               # phase 2, initial facts
    generator.py         # grounding sampler and rule application, shared
    completion.py        # phase 3, complete_graph
    fill.py              # phase 4, fill_open_predicates
```

## Commands and scripts

| Command or script | Purpose | Details |
|---|---|---|
| `cli/main.py` | Run the pipeline | [commands](docs/commands.md#climainpy) |
| `cli/graph.py` | Upload or download a graph | [README](README.md#upload-the-source-graph) |
| `cli/convert.py`, `cli/clean.py` | Convert `.nt` and `.tsv`; drop literals and duplicates | [commands](docs/commands.md#clicleanpy) |
| `cli/complete.py`, `cli/validate.py` | Apply rules to a real graph; check SHACL shapes | [commands](docs/commands.md#clicompletepy) |
| `cli/generate_datasets.py`, `cli/rule_levels.py` | Make the benchmark copies; choose their rule thresholds | [rule levels](docs/rule-levels.md) |
| `mine_rules/run_amie.py`, `mine_datasets.py` | Mine rules with AMIE3 | [commands](docs/commands.md#mining-rules) |
| `scripts/split_vanilla.py`, `merge_splits.py` | Make the 80/20 splits (training is done in another repository); join old splits | [commands](docs/commands.md#splits) |
| `scripts/check_outputs.py`, `rule_witnesses.py`, `family_structure.py` | Check and study the copies | [commands](docs/commands.md#checking-copies) |
| `scripts/train_kge.py`, `kge_eta.py`, `upload_results.py` | Train the seven models, follow the training, push the results | [training](docs/kge_training.md) |
| `kgc_benchmark/report_results.py`, `scripts/validation_eta.py` | Rank the test triples of the finished runs; follow the ranking | [analysis](docs/analysis.md#report_resultspy) |
| `scripts/compare_results.py`, `results_table.py`, `rule_set_table.py`, `rule_confidence.py`, `characterize_datasets.py`, `cytoscape_tables.py` | Write the tables and figures | [analysis](docs/analysis.md) |

## Data

| Folder | Contents |
|---|---|
| `exp_datasets/<dataset>/` | The 24 benchmark datasets: `<dataset>.unified.tsv` (the source), `<dataset>.csv` (its rules) |
| `exp_datasets/<dataset>_<generator>_<level>/` | Copies by `ours` and `kbgen` at a rule level (`pca1`, `r25` to `r100`), made from `rule_levels.tsv`; `<dataset>_pygraft/` has no level |
| `exp_datasets/{DB100K*,breca_datasets,YAGO3-10_w_metadata_kbgen}/` | Other graphs, not part of the 24 datasets. `breca_datasets` has full IRIs and literals, and its patients are synthetic. The YAGO graph (196 MB) is over GitHub's file limit, so git ignores it |
| `exp_datasets_capped/`, `exp_results_capped/`, `exp_analysis_capped/` | Copies made with `--cap-completion` ([`docs/completion-cap.md`](docs/completion-cap.md)) |
| `exp_results/` | Trained runs, pushed by every training machine |
| `exp_results_std/` | Runs on 17 copies of ours that were replaced or removed on 2026-11-19. The copies that replaced them are not trained yet |
| `exp_analysis/` | Results: metrics, predictions, dataset statistics |
| `runs/` | Scripts and records of the rule-level batches, ignored by git since 2026-12-14. Commit `e3551167` is the last with them |
| `logs/` | Run logs, ignored by git. Each copy's own logs are next to it |

## Writing documentation

These rules apply to every Markdown file in the repo (`AGENTS.md`, `BACKLOG*.md`, `README.md`, `docs/`) and to any other prose you write for it, such as commit messages and docstrings where they fit.

### Line breaks

Markdown has no line-length limit, so don't hard-wrap text. Write each paragraph and each list item on a single line, however long. Only break a line where the rendered output needs it: between paragraphs and blocks, between list items, table rows, and inside code blocks. Hard-wrapped text makes every edit reflow the lines around it and turns small changes into noisy diffs.

### Plain, readable prose

Avoid the patterns listed in Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing). The point is readability, not hiding that an AI helped write the text. The ones that show up most in technical docs:

- Inflated significance or promotional tone: "pivotal", "crucial", "robust", "seamless", "marks a shift", "plays a key role".
- Filler words and transitions: "Additionally", "Furthermore", "Moreover", "It's worth noting that", "delve", "leverage", "utilize".
- "Serves as", "stands as" or "represents" where "is" works.
- Negative parallelisms ("not just X, but Y", "not X, but Y", "Y rather than X") and lists of three added only for rhythm.
- Trailing "-ing" clauses that add vague analysis, e.g. "…, highlighting the importance of X" or "…, ensuring consistency".
- Vague attributions ("it is widely considered", "experts argue") instead of a concrete source, file or measurement.
- Closing paragraphs that restate what was just said, or "Challenges and future work" sections with no specifics.
- Heavy formatting: bold scattered through sentences, em dashes as the default punctuation, bullet lists with bold inline headers where a sentence would do, emoji, headings that only contain other headings, skipped heading levels.
- Chat-style lines aimed at a reader in a conversation ("Let me know if…", "I hope this helps") and leftover placeholder text.

Instead, say what the code does using concrete names, numbers and file paths. Prefer short sentences and plain verbs, and cut any sentence that adds no information.
