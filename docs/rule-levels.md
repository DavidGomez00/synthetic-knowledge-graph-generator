# Rule levels

This page describes the rule levels of the benchmark: which mined rules each copy was made from, how the levels were chosen and how to make this generator's copies. `runs/rule-levels/`, ignored by git, has the scripts and records of the runs, and its `REPORT.md` gives every copy's rules, triples and time.

This generator first made `<dataset>_ours` from the rules with std confidence 1 only. 11 of the 24 datasets have no such rule: Family1_1, Family1_N, FamilyM_N, FamilyN_1, french1_N, frenchN_M, WN18RR1_1, WN18RR1_N, WN18RRN_1, YAGO3-10_1_1 and YAGO3-10_N_1. To measure how the amount of rules changes the copies and the models trained on them, each dataset is copied again at six rule levels. The kbgen copies at the same levels, and PyGraft's, which use no rules, in `exp_datasets/` were made outside this repository and are here only for comparison. The levels are:

| Level | Rules given to the generator |
|---|---|
| `r0` | none (in `rule_levels.tsv`, but no copy since 17 November 2026) |
| `std1` | the rules with std confidence 1, those `<dataset>_ours` uses |
| `r25` | about 25% of the dataset's mined rules, those with the highest PCA confidence |
| `r50` | about 50% |
| `r75` | about 75% |
| `r100` | all of them (PCA confidence >= 0) |

`exp_datasets/rule_levels.tsv` holds each dataset's threshold at each level, and `python -m skgg.cli.rule_levels` writes it from the rules files.

## Choosing a threshold

A single PCA threshold for every dataset keeps very different shares of their rules: at PCA >= 0.5, Family1_N keeps 4 of its 70 rules (6%) and family 206 of its 370 (56%), and Family1_N, FamilyN_1 and french1_N have no rule above 0.72. So each level has its own threshold per dataset, chosen to keep the level's share of that dataset's rules. The rules are those of `<dataset>/<dataset>.csv`:

1. Sort the N rules by PCA confidence, descending. For share s, the k-th rule, with k = ceil(s × N), gives the boundary value b.
2. The threshold is b rounded down to the fewest decimals that stay above the next lower PCA confidence in the file. `pca_confidence >= threshold` then keeps exactly the rules with PCA confidence >= b: the first k, plus any rule tied with the k-th.
3. `r100` has threshold 0, and `r0` keeps no rule.

`std1` has no PCA threshold: its column `std_threshold` is 1, and it keeps the rules with std confidence 1, as `cli/main.py` does without `--pca-conf`. PCA confidence is never below std confidence, so every share level keeps these rules too.

Ties can raise the share kept above the target. The four SGKG datasets have only rules of PCA confidence 1, so their `r25`, `r50` and `r75` keep every rule; WN18RR and WN18RRN_M keep 88% at `r75`. The analysis uses `share_kept`, not the level's name.

## Rules this generator uses

This generator does not use every rule a level keeps. It removes the fewest rules that leave the relation graph with no cycle (`core/cycles.remove_minimal_cyclic_rules`, see "Cyclic rule removal" in [`architecture.md`](architecture.md)), and recursive rules always go unless they are symmetric rules of an undirected relation. `skgg.cli.rule_levels` counts the rules left, from `<dataset>.unified.tsv` without a graph database: `rules_ours` counts the rules as `cli/main.py` uses them: the complete rules (std confidence 1) left after its cycle removal, with the symmetric rules of `engine/edb.get_undirected_rule_ids` exempt, plus every partial rule (std confidence below 1), which cycle removal leaves alone (section 3.2.4 of [`algorithm.md`](algorithm.md)). The columns `rules_kbgen` and `kbgen_same_as` are the same for kbgen.

Each cell gives the threshold (none for `std1`), then the rules kept / used by this generator, with the code of 16 November 2026:

| Dataset | Rules | std1 | r25 | r50 | r75 | r100 |
|---|---:|---|---|---|---|---|
| family | 370 | 37 / 18 | 0.796: 93 / 74 | 0.5059: 185 / 166 | 0.412: 278 / 259 | 0: 370 / 351 |
| Family1_1 | 126 | 0 / 0 | 0.46: 33 / 33 | 0.273: 63 / 63 | 0.205: 95 / 95 | 0: 126 / 126 |
| Family1_N | 70 | 0 / 0 | 0.293: 18 / 18 | 0.229: 35 / 35 | 0.1897: 53 / 53 | 0: 70 / 70 |
| FamilyM_N | 92 | 0 / 0 | 0.29: 23 / 23 | 0.2371: 46 / 46 | 0.197: 69 / 69 | 0: 92 / 92 |
| FamilyN_1 | 61 | 0 / 0 | 0.27: 16 / 16 | 0.21: 31 / 31 | 0.1506: 46 / 46 | 0: 61 / 61 |
| french | 240 | 12 / 3 | 0.8882: 60 / 51 | 0.553: 120 / 111 | 0.409: 180 / 171 | 0: 240 / 231 |
| french1_1 | 223 | 6 / 0 | 0.8148: 56 / 50 | 0.504: 112 / 106 | 0.34: 168 / 162 | 0: 223 / 217 |
| french1_N | 15 | 0 / 0 | 0.47: 4 / 4 | 0.28: 8 / 8 | 0.26: 12 / 12 | 0: 15 / 15 |
| frenchN_1 | 132 | 2 / 0 | 0.61: 33 / 31 | 0.48: 66 / 64 | 0.33: 102 / 100 | 0: 132 / 130 |
| frenchN_M | 54 | 0 / 0 | 0.5: 14 / 14 | 0.36: 27 / 27 | 0.27: 41 / 41 | 0: 54 / 54 |
| SGKG1 | 4 | 4 / 2 | 1: 4 / 2 | 1: 4 / 2 | 1: 4 / 2 | 0: 4 / 2 |
| SGKG2 | 3 | 3 / 1 | 1: 3 / 1 | 1: 3 / 1 | 1: 3 / 1 | 0: 3 / 1 |
| SGKG3 | 3 | 3 / 1 | 1: 3 / 1 | 1: 3 / 1 | 1: 3 / 1 | 0: 3 / 1 |
| SGKG4 | 6 | 6 / 4 | 1: 6 / 4 | 1: 6 / 4 | 1: 6 / 4 | 0: 6 / 4 |
| WN18RR | 24 | 2 / 2 | 0.8: 6 / 6 | 0.7: 12 / 12 | 0.3: 21 / 21 | 0: 24 / 24 |
| WN18RR1_1 | 17 | 0 / 0 | 0.85: 5 / 5 | 0.7: 9 / 9 | 0.3: 13 / 13 | 0: 17 / 17 |
| WN18RR1_N | 10 | 0 / 0 | 0.6: 3 / 3 | 0.2: 5 / 5 | 0.17: 8 / 8 | 0: 10 / 10 |
| WN18RRN_1 | 15 | 0 / 0 | 0.7: 4 / 4 | 0.2: 8 / 8 | 0.126: 12 / 12 | 0: 15 / 15 |
| WN18RRN_M | 24 | 2 / 2 | 0.8: 6 / 6 | 0.7: 12 / 12 | 0.3: 21 / 21 | 0: 24 / 24 |
| YAGO3-10 | 149 | 3 / 0 | 0.47: 38 / 35 | 0.3102: 75 / 72 | 0.19: 112 / 109 | 0: 149 / 146 |
| YAGO3-10_1_1 | 88 | 0 / 0 | 0.58: 22 / 22 | 0.397: 44 / 44 | 0.25: 66 / 66 | 0: 88 / 88 |
| YAGO3-10_1_N | 79 | 1 / 0 | 0.362: 20 / 19 | 0.28: 40 / 39 | 0.18: 60 / 59 | 0: 79 / 78 |
| YAGO3-10_N_1 | 119 | 0 / 0 | 0.5: 30 / 30 | 0.298: 60 / 60 | 0.172: 90 / 90 | 0: 119 / 119 |
| YAGO3-10_N_M | 133 | 3 / 0 | 0.46: 34 / 31 | 0.308: 67 / 64 | 0.177: 100 / 97 | 0: 133 / 130 |

Cycle removal only removes complete rules, so this generator drops few rules at the share levels: 9 of 240 on french at every level from `r25`, and none on the datasets without a complete rule. At `std1` it drops most of them: every one on french1_1, frenchN_1 and the YAGO3-10 datasets, and 9 of 12 on french. If a change to the generator changes which rules survive cycle removal, run `python -m skgg.cli.rule_levels` again before generating, so that `rules_ours` and `ours_same_as` follow it.

## Same rules in the kbgen copies

To make the two generators comparable, the kbgen copy of a level was given the rules this generator used there, listed in `<dataset>_ours_<level>/<dataset>_ours_<level>_used.csv` (written by `cli/main.py`, tracked by git). Two datasets differ at `r25` to `r100`, because the [PCA setting](#pca-setting) changed our copies later:

- family: the kbgen copies also used rules 43, 45 and 50, with support 612 to 1,346, and there is no `family_kbgen_pca1`.
- YAGO3-10_N_1: the kbgen copies also used rule 43.

The kbgen copies of french and french1_1 had the same problem until 2026-12-14, when the copies with [`type` triples](type-triples.md), made from exactly our rules, replaced them. Results computed before then are from the older copies.

## Levels that are not generated

A level whose rules equal those of another level would give a copy from the same input, so it is not generated. `ours_same_as` names the level whose copy stands in for it: `r0` for an empty rule set, otherwise the highest level with the same rules. With the code of 16 November 2026, this generator:

- `std1` stands in as `r0` on the 16 datasets where no complete rule survives cycle removal: the 11 without a std=1 rule, plus french1_1, frenchN_1, YAGO3-10, YAGO3-10_1_N and YAGO3-10_N_M.
- SGKG1 to SGKG4: `std1`, `r25`, `r50` and `r75` stand in as `r100`, since every rule has std confidence 1.

That leaves 88 level copies (no `r0`, which was dropped on 17 November 2026), 68 of them on the 19 datasets other than YAGO3-10.

## Layout

The copies of a level sit in `exp_datasets/` next to their dataset, as `<dataset>_<generator>_<level>/<dataset>_<generator>_<level>.tsv`, so a folder listing reads `french`, `french_kbgen_r100`, `french_kbgen_r25`, ..., `french_ours_r100`, .... The full copies `<dataset>_ours` (rules with std confidence 1, 0 to 18 per dataset) were removed on 17 November 2026; the `std1` and `r100` level copies take their place. The level is part of the name because `scripts/upload_results.py` keys the runs of the `kge-results` branch by dataset name and skips a run the branch already has, so a level copy named `french_ours` would never be uploaded.

The scripts that tell copies from datasets by their folder name put a level copy in the set of its generator. `train_kge.py --set ours` and `--set kbgen` train the level copies (the only copies of these generators left), and so do `--set ours-levels` and `--set kbgen-levels`; `kge_eta.py --set` takes the same names. `report_results.py` and `validation_eta.py` put a level copy in the family of its dataset, with the level in the variant: `french_kbgen_r25` is `french/kbgen_r25`. `cli/rule_levels.py`, `cli/generate_datasets.py` and `mine_rules/mine_datasets.py` don't take a level copy for a dataset: the first skips its name, and the others need a `<folder>.unified.tsv` that it doesn't have.

## Making the copies

`cli/generate_datasets.py --levels` passes each dataset's `pca_threshold` from `rule_levels.tsv` to `cli/main.py --pca-conf` (0 for `r100`), runs `cli/main.py` without `--pca-conf` for `std1`, and for `r0` gives the pipeline a rules file with no rule. It writes each copy to `exp_datasets/<dataset>_ours_<level>/`, copies the rules the run used next to it as `<dataset>_ours_<level>_used.csv`, which git tracks, and skips a row with `ours_same_as`. The rules a level keeps are used as section 3.2.4 of `algorithm.md` describes: the rules with std confidence 1 are complete and forward-chained, after cycle removal; every other kept rule is partial, grounded round(PCA confidence × support) times after the complete rules and never forward-chained. The french dataset, as made on 16 November 2026:

```bash
python -m skgg.cli.generate_datasets --levels std1 r25 r50 r75 r100 --force --log-dir logs/ours-levels --datasets french
python scripts/check_outputs.py --suffix _ours_r25 --datasets french
```

french's copies were made again on 16 November 2026 on Hefesto, at all six levels, each with the rules it used (`runs/rule-levels/` has the commands, logs and times). The copies of french1_1, french1_N, frenchN_1 and frenchN_M were made earlier that day on the development laptop, at the five levels other than `std1` and without their used rules, in 1 to 22 s each (logs in `logs/ours-levels/`, ignored by git), and split with `split_copies.py --suffix _ours_<level>`. `check_outputs.py` finds them well formed, with the source's entities, relations and self-loops. Every relation keeps its source frequency and degrees except `parent`, which the complete rules derive in completion. french's copies of Hefesto match the source exactly at `r0`; `parent` ends 47 triples short at `std1`, as in `french_ours`, 1 short at `r25` and `r75`, 3 short at `r100`, and has the right count but other degrees at `r50`. On the laptop's copies, frenchN_1 ends one `predecessor` triple short at r25. The `r0` copies, their training results in `exp_results/`, their rows in `exp_analysis/*/training_losses.csv` and `runs/rule-levels/ours/times.tsv`, and their generation logs were removed on 19 November 2026.

How far each copy moves the confidence of its rules is in [`rule-confidence.md`](rule-confidence.md).

## PCA setting

Since 19 November 2026 the PCA setting is the generator's only setting: a rule is complete when its PCA confidence is 1 (see "Complete and partial rules" in [`concepts.md`](concepts.md)). The std setting, where std confidence 1 made a rule complete and the first level was `std1`, was removed; commit `2c7dfd5d` has it. `cli/rule_levels.py` writes the levels `r0`, `pca1` (the rules with PCA confidence 1, `pca_threshold` 1), `r25`, `r50`, `r75` and `r100`, with a column `completeness` that is always `pca`, and `cli/generate_datasets.py` refuses a levels file without it.

The two settings gave this generator different rules at 17 levels: family at every level (18 complete rules at `std1`, 26 at `pca1`), and french (4 rules), french1_1 (5) and YAGO3-10_N_1 (1) at `r25` to `r100`, where the rules that become complete close a cycle and cycle removal drops them. These copies were made in the PCA setting on 17 November 2026 into `exp_datasets_pca/` (`runs/rule-levels-pca/`) and moved into `exp_datasets/` on 19 November 2026, replacing the std copies, whose splits, runs and ranked predictions were removed (commit `2c7dfd5d` has them). Every other copy in `exp_datasets/` already had the same rules in both settings.

| Dataset | Rules in the PCA copy, against the std copy | Effect |
|---|---|---|
| family | 26 complete rules, against 18; `pca1` is a new level | copies 4.3 to 4.9 times the source's size, against 3.2 to 3.6 (see [`family-growth.md`](family-growth.md)); mean absolute PCA confidence error 0.53 at r25 and 0.45 at r100, against 0.63 and 0.47; 106 to 182 self-loops derived by completion, against 74 to 84 |
| french | 4 fewer (19, 181, 184, 201) | same size; mean absolute PCA confidence error within 0.015 |
| french1_1 | 5 fewer (7, 145, 149, 161, 162) | same size; error 0.01 to 0.03 higher |
| YAGO3-10_N_1 | 1 fewer (43) | same size and error |

### std1 copies renamed pca1

On 18 November 2026 the std1 copies of french, WN18RR and WN18RRN_M (`<dataset>_ours_std1`, `<dataset>_kbgen_std1` in `exp_datasets/`, `exp_results/` and `exp_analysis/`) were renamed `pca1`, with the dataset and variant names in their `status/*.json`, `metrics.csv` and the other CSVs of `exp_analysis/`. This generator used the same rules at both levels in these three datasets (french 2, 3, 4; WN18RR and WN18RRN_M 1, 2), so the copies are the ones the pca1 level would give. The level std1 will be removed later, and the analysis scripts (`compare_results.py`, `results_table.py`, `rule_confidence.py`, `characterize_datasets.py`) already use pca1 and ignore std1. `exp_datasets/rule_levels.tsv`, `runs/rule-levels/` (`status.tsv`, `ours/times.tsv` levels, `REPORT.md`) and the text of the logs keep `std1`, the level these copies were made at.

Where pca1 and std1 differ, to handle when std1 is removed (every other dataset keeps and uses the same rules at both):

| Dataset | Rules kept std1 / pca1 | Rules used std1 / pca1 | Consequence |
|---|---|---|---|
| family | 37 / 48 | 18 / 26 | a different copy: `family_ours_std1` and `family_kbgen_std1`, with their results and analysis rows, were removed on 19 November 2026 (commit `2c7dfd5d` has them), so family has no copy at this level until it is made and trained at pca1 (`exp_datasets_pca/family_ours_pca1/` exists, untrained) |
| french | 12 / 16 | 3 / 3 | same copy, the 4 rules that become complete are dropped by cycle removal; renamed |
| french1_1 | 6 / 11 | 0 / 0 | no copy at either level |
| YAGO3-10_N_1 | 0 / 1 | 0 / 0 | no copy at either level |

The analysis scripts don't read `exp_datasets_pca/` yet.

## Splits and training

The machine that trains splits each copy with VANILLA's 80/20 split, as for every other dataset (`scripts/split_vanilla.py`, see [Splits](commands.md#splits)), so the levels of a dataset differ only in their graph:

```bash
python scripts/split_vanilla.py exp_datasets/*_ours_*/*.tsv exp_datasets/*_kbgen_*/*.tsv
```

Training runs on the training machine, with the usual settings:

```bash
python scripts/train_kge.py --set ours-levels --skip-models CompGCN --workers 4 --upload
python scripts/train_kge.py --set kbgen-levels --skip-models CompGCN --workers 4 --upload
```

`train_kge.py` trains only the folders that have splits, so the YAGO3-10 levels are left out until their copies are made. With 4 workers on an RTX 3090 a set of the 19 datasets other than YAGO3-10 takes about 11 hours ([`kge_training.md`](kge_training.md)), so the nine new sets take about 4 days, less with the levels that are not generated. Each set of the five YAGO3-10 datasets adds about 3.2 days.

## Reading the results

For each dataset and generator, the metrics of its copies (MRR, Hits@1, Hits@10) are compared across `share_kept`, from `std1` to `r100`, with the source dataset's own results as reference, and a second view against `rules_ours` and `rules_kbgen`. A level that is not generated takes the results of the level it names in `ours_same_as` or `kbgen_same_as`. The thresholds keep the rules of highest PCA confidence first, so the amount of rules and their confidence change together: a lower level has fewer rules and more confident ones.

## Rule confidence on the copies

[`rule-confidence.md`](rule-confidence.md) compares the PCA and std confidence of the mined rules on each original graph and on this generator's, kbgen's and PyGraft's copies at every level, measured by `scripts/rule_confidence.py`.
