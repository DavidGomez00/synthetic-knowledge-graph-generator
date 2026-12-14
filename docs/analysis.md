# Tables and figures

The scripts that turn trained runs and graphs into the tables and figures of `exp_analysis/`. `--help` and each script's docstring give every option. [`kge_training.md`](kge_training.md) covers training, and [`rule-confidence.md`](rule-confidence.md) the results on rule confidence.

| Script | Input | Output in `exp_analysis/` |
|---|---|---|
| `kgc_benchmark/report_results.py` | `exp_results/` | `metrics.csv`, and each dataset's folder with its predictions, tables and plots |
| `scripts/compare_results.py` | `metrics.csv` and the datasets' `ranking_agreement.csv` | `results_tables/<dataset>_<level>/`, `results_tables/<dataset>/`, summaries |
| `scripts/results_table.py` | the same | `results_tables/*.tex`, one set per rule level |
| `scripts/rule_set_table.py` | the sources and their rules | `rule_sets.csv`, `results_tables/rule_sets.tex` |
| `scripts/rule_confidence.py` | the sources, their rules and the copies | `rule_confidence/` |
| `scripts/characterize_datasets.py` | the graphs of `exp_datasets/` | `dataset_characteristics.*`, `relation_characteristics.csv`, `structural_comparison.*`, `structural_tables/` |
| `scripts/cytoscape_tables.py` | a Cytoscape session and the graphs | `cytoscape/` |

In the tables, `NAME` is this generator. PyGraft's copies are made without rules, so each one appears at every rule level.

## What git tracks

Git tracks the data behind the tables, in `exp_analysis/` and `exp_analysis_capped/`: each run's `predictions.csv.gz`, each dataset's CSVs (`metrics`, `ranking_agreement`, `relations`, `relation_comparison`, `training_losses`), `metrics.csv`, `dataset_characteristics.csv`, `relation_characteristics.csv`, `rule_sets.csv`, `rule_confidence/rules.csv` and `summary.csv`, and the CSVs of `cytoscape/`. `.gitignore` leaves out every figure (`.png`) and generated table (`.tex`, `.md`, `results_tables*/`, `structural_tables/`). Run the scripts again to rebuild them.

### State of the tracked tables

- `dataset_characteristics.csv` and `relation_characteristics.csv` describe only the 24 source datasets, and the Cytoscape tables hold only the YAGO3-10 values, since the runs of 27 November 2026. Commit `0634adcd` has every graph, with out-of-date rows for our r25 to r100 copies of `french`, `french1_1`, `family` and `YAGO3-10_N_1`, which were replaced on 19 November.
- `metrics.csv` has no rows for those 16 copies. Their runs were trained on the replaced copies and are in `exp_results_std/`.

To rebuild the first group (the first command takes more than 10 minutes, the second about 2.5):

```bash
python scripts/characterize_datasets.py --set all --size-levels r100
python scripts/cytoscape_tables.py
```

## `report_results.py`

Ranks each finished run's test triples once and keeps the ranks in `<dataset>/<variant>/<model>/predictions.csv.gz`. It reads a folder `<dataset>_<set>_<level>` as the variant `<set>_<level>` of `<dataset>`. `--ranked-only` ranks nothing and writes the tables and plots of the runs already ranked. A run limited with `--families` or `--variants` replaces only its own rows of `metrics.csv`. `--workers N` ranks N runs at once, all on one device unless `--devices all` hands out every MIG instance and GPU.

`ranking_agreement.csv` holds Spearman's rho between the ranking of the models on a copy and on its source, per metric (`kgc_benchmark/spearman_rho.py`). `kgc_benchmark/docs/kgc.md` documents the script and `KGC.py` in full.

```bash
python kgc_benchmark/report_results.py --families french1_N
python kgc_benchmark/report_results.py --ranked-only
```

## `compare_results.py`

Writes the tables of each graph version, a dataset at one rule level, to `results_tables/<dataset>_<level>/`, each as `.tex`, `.md` and `.csv`:

- `metrics`: Hits@1/3/5/10/15 and MRR of every model on the original and on each copy.
- `agreement`: Spearman's rho of the model rankings, copy against original.
- `ranking`: each model's rank by each metric, 1 being the best and ties sharing the best rank, also drawn as `ranking_table.png` and as the bump chart `ranking.png`.

Each dataset also gets `results_tables/<dataset>/mse` and `agreement`, with one row per level: the mean squared error of each metric and Spearman's rho, for kbgen's and our copy against the original. Every run writes `spearman_r100` and `mse_r100` for all the datasets, and `--summary NAME` writes the same comparison over the chosen datasets and levels to `results_tables/<NAME>_summary/`.

In LaTeX the best value is bold, `$^*$` marks p < 0.005 and `$^\dagger$` an error over fewer than 7 models. `--no-pca1` and `--no-pygraft` leave those copies out. `--skip-models` leaves models out of rho and the error, not of the metrics and ranking tables. These options write to the same folders, so add `--output-dir` to keep both versions.

```bash
python scripts/compare_results.py                                    # every graph version
python scripts/compare_results.py --family french1_N --thresholds r25
python scripts/compare_results.py --family french french1_1 french1_N frenchN_1 frenchN_M --summary french
```

## `results_table.py`

Writes LaTeX tables for each rule level, with the level in the file name (`family_french_r25.tex`): one per dataset family and one per cardinality with the best of the 7 models in each graph, `ranking_agreement_<level>.tex` and `metric_mse_<level>.tex`. `--no-pca1` and `--no-pygraft` work as above. The plot colors and sizes of `compare_results.py` and `report_results.py` are in `kgc_benchmark/plot_style.py`.

## `rule_set_table.py` and `rule_confidence.py`

Both need `skgg`. `rule_set_table.py` gives, per graph, the rules mined, those removed as cyclic and those the generator used, with their patterns, total support and the share of triples they predict. It checks each rule's predicted triples against AMIE's `positive_examples`, reading the triples as AMIE does (see [Mining rules](commands.md#mining-rules)).

`rule_confidence.py` counts every mined rule's std and PCA confidence on the source and on each copy, to `rule_confidence/rules.csv` and `summary.csv`. It fails if a count on the source differs from the rules CSV. `--check-logs` also compares our copies with the summaries in their logs.

```bash
python scripts/rule_set_table.py
python scripts/rule_confidence.py --workers 6 --check-logs      # every graph, about 2.5 minutes
```

## `characterize_datasets.py`

Computes the size, density, degree distribution, relation frequencies, cardinality classes and relational patterns of each graph, and the patterns of the mined rules. `dataset_characteristics.md` defines every descriptor. `structural_comparison` compares each source with its copies, and `structural_tables/` has one table per descriptor and rule level, the relative squared error of the numbers of entities and triples per level (`size_mse`), and with `--size-levels r100` the same per dataset.

- `--set` picks the graphs: `base` (default, the sources), `ours`, `kbgen`, `pygraft` or `all`.
- `--pattern-threshold` (default 1.0, 0.9 until 2026-12-14) is the share of a relation's pairs that a symmetry, an inverse or a containment needs.
- The cardinality classes (1-1, 1-N, N-1, N-M) compare the mean number of tails per head and heads per tail with 1.5. The threshold doesn't apply to them, so a side counted as 1 can have exceptions and the relation isn't necessarily functional. The classes don't follow the names of the sub-graphs: `FamilyM_N` and `frenchN_M` have no N-M relation.
- The two CSV files are also a cache. A graph's rows are reused if its file's SHA-256, the pattern threshold and `DESCRIPTOR_VERSION` match. Increase that constant when the descriptors change. `--recount` ignores the cache.
- A run that would drop graphs described in the output folder stops before writing, unless `--drop-others` is given.

## `cytoscape_tables.py`

Writes one table of network statistics per dataset (original, PyGraft, and kbgen's and our copy at `--level`, default `r100`), and `all.csv` with one row per graph. The statistics are NetworkAnalyzer's, read from a saved Cytoscape session (`--session`, default `~/Cytoscape/Sessions/exp_datasets.cys`, outside the repository). A network is matched to its graph by its title.

- The script computes the YAGO3-10 statistics itself, without radius, diameter and path length, which need the shortest paths between all pairs of nodes.
- Each network of the session is checked against its graph's file. If they differ, because the copy was replaced after the analysis, the script computes every statistic itself and marks the graph `python` in `all.csv`. It stops if that graph has more than 4,000 nodes, or with `--check-python`. The default session has three such networks: `french_ours_r100`, `french1_1_ours_r100` and `family_ours_r100`.
- If the session lacks graphs, the script stops before writing. With `--allow-missing` it writes `-` for them, so use another `--output-dir`.
