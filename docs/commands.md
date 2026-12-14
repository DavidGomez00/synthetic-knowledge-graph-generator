# Command reference

What the `cli/` commands and the data scripts do beyond the README's examples. `--help` lists every option of a command. The training scripts are in [`kge_training.md`](kge_training.md), and those that write tables and figures in [`analysis.md`](analysis.md).

Every `cli/` command that takes `-f`/`--config-file` resolves a bare filename under `configurations/`, with or without `.json`, and uses a path with a `/` as given. `--log-level` overrides the config's `logging.level` for that run. The flags that name a graph end in `-iri`; their names until 2026-12-13, ending in `-uri`, still work.

## `cli/main.py`

`run_synthetic_graph_experiment` runs the pipeline described in [`architecture.md`](architecture.md#data-flow). Its options:

| Option | Effect |
|---|---|
| `--pca-conf X` | Keeps the rules with PCA confidence >= X instead of the config's `rules.pca_threshold`. Without either, only rules with PCA confidence 1 are kept. Kept rules below 1 are [partial](concepts.md#complete-and-partial-rules). Doesn't change any graph's name |
| `--synthetic-iri IRI` | Writes the synthetic graph to `IRI`, F0 to `IRI/edb` and the filled graph to `IRI/filled` |
| `--base-iri IRI` | Reads the source graph from `IRI`: the metrics, the fill step and the summary |
| `--skip-edb` | Reuses the F0 already in the database, and fails if it is empty. `<rules>_used.csv` is not written |
| `--fill` | Fills the relations still open after completion, in a copy of the synthetic graph. The summary then compares the filled graph with the source |
| `--copy-relations REL ...` | Leaves those relations out of generation and copies their triples from the base graph |
| `--cap-completion` | Stops completion at each relation's source frequency ([`completion-cap.md`](completion-cap.md)) |
| `--skip-reflexivity` | Generates F0 as before commit `35a1b81`, with self-loops left to chance |
| `--namespace NS` | Deprecated: the namespace of the rules' bare terms |

The run fails before writing anything if one of its graphs would be the base graph, and fails if a predicate of a kept rule has no profile in the base graph, which happens when the rules were mined from a file with other IRIs.

`--copy-relations` drops the relations' profiles after phase 1 reads the metrics, so F0, completion and the frequency targets never see them. After completion, `core/queries.copy_predicates` copies their triples unchanged into the synthetic graph (`[Copied]` in the log), and the summary lists them apart. The run fails if the base graph lacks one of them or a kept rule uses one. The copies of `french`, `french1_1` and `frenchN_1` use it for `type` ([`type-triples.md`](type-triples.md)), so each entity keeps its class: random pairing would give relation names the type `Person`. A relation is named as in the rules, so with full IRIs it is the full `rdf:type` IRI.

## `cli/graph.py`

`upload` replaces the graph's contents and runs no rule-based completion. `download` deletes the partial `.nt` and fails if it holds a different number of triples than the graph. AMIE finds the same rules in a file with bracketed IRIs as in one with bare names (checked on `french`, 240 rules).

## `cli/clean.py`

Writes a cleaned `.tsv` copy of a `.nt` or `.tsv` file, without a database. The benchmark datasets are cleaned graphs. A new dataset can keep its literals and needs no cleaning.

- Every `/` in a term's own name becomes `_`, so that `Matilda_of_Saxony_1172_1209/10` isn't later cut to `10`. For a bare `.tsv` term that is the whole term, and for an IRI only its last segment, where the `/` is written `%2F`. The script fails if two terms clean to the same name.
- Duplicate triples are dropped, keeping the first.
- Every non-type triple whose object is never the subject of a `type` triple is dropped as a literal, and so is every triple of `--literal-predicates` (default `name`, whose objects can equal an entity's ID).
- `--drop-types` also drops the `type` triples, after checking that every subject is typed to the same single class. Otherwise it fails without writing.
- A subject that is never typed is logged as a warning, and listed at DEBUG.

## `cli/convert.py` and `scripts/format_change.py`

`scripts/format_change.py` is a copy of the conversion that needs only the standard library, for use outside the project. It reads no config file. If the conversion in `core/triples.py` changes, change this copy too: both must write the same output.

```bash
python scripts/format_change.py path/to/graph.tsv --namespace http://example.org/  # bare terms -> path/to/graph.nt
```

## `cli/complete.py`

It applies the rules with **std** confidence 1 by default, while the pipeline's default is PCA confidence 1. With `--pca-conf X` every rule with PCA confidence >= X is forward-chained; there are no partial rules here. The config's `rules.pca_threshold` is not used, no profile limits the result and no cyclic rule is removed.

## `cli/validate.py`

It checks the `sh:sparql` constraints of a shapes file, which rdflib parses (only the shapes, never the data). `core/queries.build_shape_query` runs each `sh:select` as a subquery over one named graph and keeps the rows whose `$this` is a target of the shape (`sh:targetSubjectsOf`, `sh:targetObjectsOf`, `sh:targetClass`, `sh:targetNode`). Other kinds of shape, deactivated ones, shapes without a target and queries that use `$shapesGraph`, `$currentShape` or `$PATH` are skipped with a warning.

A result row names its triples as `?this ?path ?value`, then `?this2 ?path2 ?value2`, and so on. The report has one row per flagged triple and shape (`line`, `subject`, `predicate`, `object`, `shape`, `message`), sorted by the triple's line in the `.tsv` file. The line is empty for a triple that is not in the file and for a graph source.

## `cli/generate_datasets.py`

For each folder of `--root` (default `exp_datasets`) with a `<folder>.unified.tsv` and a `<folder>.csv`, smallest first, it creates the temporary GraphDB repository `skgg_ours_<folder>`, runs `upload`, `main` and `download` as separate processes, saves `<folder>_ours/<folder>_ours.tsv` and deletes the repository. The graphs are under `http://skgg.org/<folder>/`. The store must be GraphDB, since the repositories are managed through its REST API. A failed dataset doesn't stop the others, and the script then exits with status 1.

- `--levels pca1 r25 ...` makes the [rule-level](rule-levels.md) copies instead, `<folder>_ours_<level>/`, with the thresholds of `rule_levels.tsv` (`--rule-levels` for another file). It skips a level with the same rules as another one (`ours_same_as`) and saves the rules used as `<copy>_used.csv`. Each level has its own repository and rules file, so levels of one dataset can run at once. A levels file of the former std setting is refused.
- `--times FILE` appends a row per copy made: rules used, triples, seconds, commit and log.
- `--output-root` writes the copies to another folder and, with `--levels`, reads its `rule_levels.tsv`. Use it, with its own `--log-dir`, for copies made with `--cap-completion`, `--skip-reflexivity` or `--copy-relations`, which otherwise get the same names as the normal ones.

## `cli/rule_levels.py`

Writes `exp_datasets/rule_levels.tsv`, the PCA threshold of each dataset at each rule level and the rules each generator uses there, without a graph database. [`rule-levels.md`](rule-levels.md) explains the choice and the columns.

## Mining rules

`mine_rules/run_amie.py` takes the jar from `--jar`, `$AMIE_JAR` or `mine_rules/amie3.5.1.jar`, in that order. AMIE's defaults are head coverage >= 0.01, std and PCA confidence >= 0.1, and only relations with at least 100 facts as rule heads. `--mins` is ignored while AMIE prunes on head coverage, so a minimum support also needs `--amie-arg=-pm --amie-arg=support`.

`mine_rules/mine_datasets.py` runs the datasets one at a time, since each AMIE process uses every core. The rules are mined from the whole unified file, test triples included, because they only feed the generator. `WN18RRN_M` has the triples of `WN18RR`, so its rules file is a copy of the other's.

AMIE 3.5.1 drops a `.` that ends a line of a `.tsv` file. In YAGO3-10, 193,138 triples have an object ending in `.` (football clubs such as `Manchester_United_F.C.`), so its rules were mined from a graph that splits those entities in two.

The pipeline reads the CSV's lowercase columns `rule_id`, `body`, `head`, `std_confidence`, `pca_confidence`, `head_coverage` and `positive_examples`, and `functional_variable` for the summary's PCA confidence. It fails if a `rule_id` is missing or repeated.

## Splits

The datasets have no splits in this repository since 2026-12-14, because models are trained in another one. These scripts are what made them.

`scripts/split_vanilla.py` makes the `train` and `test` files of every dataset and copy: an 80/20 split with VANILLA's own code, from a clone next to this repository (`--vanilla`). It replaces the splits in `<--root>/<folder>/` and removes an old `valid`. The split depends on the line order of the file and on the PyKEEN version, and two runs give identical files. [`training-protocol.md`](training-protocol.md), section 1, gives the procedure and its checks.

```bash
python scripts/split_vanilla.py exp_datasets/*/*.unified.tsv                                   # the source datasets
python scripts/split_vanilla.py exp_datasets/*_ours_*/*.tsv exp_datasets/*_kbgen_*/*.tsv exp_datasets/*_pygraft/*.tsv   # the copies
python scripts/split_vanilla.py --root exp_datasets_capped exp_datasets_capped/family_ours_r25/family_ours_r25.tsv    # another folder
```

`scripts/merge_splits.py` does the reverse: it rebuilds `<folder>.unified.tsv` from `train`, `valid` and `test`. The unified files are now the source, so it is only needed for a dataset that comes as splits. It skips saved header rows, writes terms under a placeholder namespace bare, replaces integer IDs through an `id_to_name.json`, and leaves the `type` triples of the `french*` folders out unless `--keep-types` is given, which the benchmark's versions need ([`type-triples.md`](type-triples.md)). It exits with status 1 if train and test share a triple. `scripts/split_copies.py` is no longer used.

## Checking copies

| Script | Checks |
|---|---|
| `scripts/check_outputs.py` | Each copy against its source: triples, duplicates, malformed lines, new entities, missing relations, and each relation's frequency, degrees and self-loops. `--suffix _ours_r25` picks the copies. Exits with status 1 if one is missing or malformed |
| `scripts/check_kbgen_levels.py` | kbgen's rule-level copies against kbgen's `summary.csv` (`--summary`): rules given and parsed, facts kept within 0.1%, no relation lost, and with `--splits` their splits |
| `scripts/rule_witnesses.py` | For each rule with std confidence 1, its body groundings and the distinct head pairs they reach, on the source and on the copy ([`family-growth.md`](family-growth.md)) |
| `scripts/family_structure.py` | How much of `family`'s structure a graph keeps. `--chain RULES` first applies the rules with std confidence 1 |
