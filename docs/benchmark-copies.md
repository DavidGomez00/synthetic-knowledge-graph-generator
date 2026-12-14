# How this generator's benchmark copies were made

This page records the code, settings and commands behind this generator's copies of the 24 benchmark datasets, and the checks run on them. The first full set, `<dataset>_ours/`, was made between 9 and 11 November 2026 on the development laptop (Intel i5-11300H with 4 cores and 8 threads, 15 GB of RAM), with the `NeSy` pyenv environment (Python 3.10.12). [`generation-times.md`](generation-times.md) gives the time of each copy, and [`generate-benchmarks.md`](generate-benchmarks.md) the steps to make the copies again on another machine. The kbgen and PyGraft copies in `exp_datasets/` were made outside this repository and are here only for comparison.

The 24 full copies described here were removed from `exp_datasets/` on 17 November 2026, and commit `194779bc` still has them. They used only the 0 to 18 rules with std confidence 1 left after cycle removal. The rule-level copies replace them: [`rule-levels.md`](rule-levels.md) describes the levels and the commands, and `runs/rule-levels/` records each run.

## At a glance

|  | Ours |
|---|---|
| Code | `cli/generate_datasets.py` at commit `c6e5b35` |
| Driver | `python -m skgg.cli.generate_datasets` |
| Input | `<dataset>.unified.tsv` and its rules, `<dataset>.csv` |
| Kept from the source | each entity's degree in each relation, self-loop counts, the rules of std confidence 1 left after cycle removal |
| Entity names | the source's |
| Seed | none |
| Made | 11 November, 08:25 to 11:36 |
| Datasets at a time | 1, then up to 3 for the YAGO3-10 datasets |
| Copies | 24 |

## This generator (`_ours`)

The copies come from `cli/generate_datasets.py` at commit `c6e5b35` on the branch `edb-self-loops`, which includes the self-loop fix `35a1b81`; `logs/ours/commit.txt` records the commit. For each dataset the script creates a GraphDB repository `skgg_ours_<dataset>`, runs `cli/graph.py upload`, `cli/main.py` and `cli/graph.py download` as separate processes, moves the downloaded graph to `<dataset>_ours/<dataset>_ours.tsv` and deletes the repository. The graphs are under `http://skgg.org/<dataset>/`. `cli/main.py` runs with the default rule filter, std confidence 1, and without the fill step.

```bash
git rev-parse HEAD > logs/ours/commit.txt
python -m skgg.cli.generate_datasets > logs/ours/batch.log 2>&1                                              # 08:25
python -m skgg.cli.generate_datasets --datasets YAGO3-10 > logs/ours/batch_YAGO3-10.log 2>&1                 # 10:08
python -m skgg.cli.generate_datasets --datasets YAGO3-10_N_1 --force > logs/ours/batch_YAGO3-10_N_1.log 2>&1  # 10:18
```

The main batch ran one dataset at a time, smallest first, up to `YAGO3-10_1_1`. To save time, `YAGO3-10` and `YAGO3-10_N_1` were then started in batches of their own while the main batch ran `YAGO3-10_1_N` and `YAGO3-10_N_M`, and empty placeholder copies made the main batch skip those two. Up to three datasets shared GraphDB and the CPU, so the times of those four are not those of a dataset alone (last section of [`generation-times.md`](generation-times.md)). The first attempt at `YAGO3-10_N_1` failed after 115 s: no object for `Puntland` in `dealsWith` passed the solvability check in 1,000 draws. The second attempt succeeded. The pipeline is not seeded, so two runs give different copies.

Of the 2,057 mined rules, 84 have std confidence 1 and 33 are left after cycle removal (the `Kept` and `Removed rule` lines of `logs/ours/<dataset>.log`). 16 of the 24 copies used no rule, so their relations come from the profiles alone. The other eight used family 18 rules, SGKG4 4, french 3, SGKG1, WN18RR and WN18RRN_M 2 each, and SGKG2 and SGKG3 1 each. french's three rules have one body atom, the WN18RR rules are symmetric rules generated as undirected edges, and each SGKG copy used one rule with a two-atom body.

`scripts/check_outputs.py` finds 22 of the 24 copies equal to their source in every relation: the triple count, each entity's in- and out-degree and the number of self-loops. `french` is 47 `parent` triples short (1,192 of 1,239), because only the fill step adds the `parent` triples that its rules don't derive. `family` has 86,649 triples against 28,358, with `nephew` at 43,100 against 3,633, and 104 self-loops that its source doesn't have, because completion has no cap.

A first batch ran on 9 November at commit `bbb358c`, before the self-loop fix, one dataset at a time. Its copies were kept in `exp_datasets/ours-no-reflexivity-09-11/` until 17 November 2026 (commit `2b9edf9` still has them), and the main tables of [`generation-times.md`](generation-times.md) use its times because every dataset ran alone. Checking it on 10 November showed that self-loops were not preserved, for example 122 in french's `name` became 0, and 0 in YAGO3-10 became 65. That led to the fix.

## Splits for training

A copy is one triples file. `scripts/split_copies.py` writes its `train`, `valid` and `test` with seed 1235, giving `valid` and `test` the shares they have in the source's splits ([`kge_training.md`](kge_training.md), "Training the copies"). The splits were removed from `exp_datasets/` on 2026-12-14, and git history keeps them.

## Times

The 24 datasets took 3 h 42 min in the batch of 9 November, in which every dataset ran alone: 30 min for the 19 without YAGO3-10 and 3 h 12 min for the five YAGO3-10 ones. [`generation-times.md`](generation-times.md) gives each time. The copies of 11 November took 1.10 to 1.56 times as long on the datasets over 30 seconds that ran alone.

## Logs of each copy

Every copy of this generator keeps the logs of the run that made it next to its `.tsv`, and git tracks them, so the source of its numbers can be recovered. A new batch script must keep its logs the same way.

They are `<copy>.log`, which `cli/generate_datasets.py` copies from `--log-dir`, and `<copy>_used.csv`, the rules used.

## Where the records are

`logs/` and `runs/` are ignored by git and stay on the development machine. Commit `e3551167` is the last one that has `runs/` (`git show e3551167:runs/rule-levels/REPORT.md`).
