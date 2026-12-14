# Generation times of the benchmark copies

This page gives the wall-clock time it took this generator to make its copies of the 24 benchmark datasets. The full copies `<dataset>_ours/` were made on the development machine, a laptop with an Intel i5-11300H (4 cores, 8 threads) and 15 GB of RAM, and removed on 17 November 2026; their times are kept as a record, and [`benchmark-copies.md`](benchmark-copies.md) describes how they were made. The section "Rule-level copies" gives the times of the copies in use.

## What each time covers

|  | Ours |
|---|---|
| Script | `cli/generate_datasets.py` at commit `bbb358c` |
| Steps timed | upload of the source to GraphDB, `cli/main.py`, download of the copy |
| Datasets at a time | 1 |
| When | 9 November 2026, 21:07, to 10 November, 00:52 |
| Times read from | `logs/ours_2026-11-09/batch.log` and, for french, `logs/ours_2026-11-09/french.log` |

The batch ran one dataset at a time, so its times are those of a dataset with the machine to itself, apart from GraphDB. french was generated on its own just before the batch. These times come from the run before the self-loop fix (commit `35a1b81`). The copies were made again on 11 November 2026 at commit `c6e5b35`, but that run had four YAGO3-10 datasets going two or three at a time, so its times are less precise; the section "After the self-loop fix" gives them.

## Times per dataset

*Copy* is the number of triples in the copy of 11 November. The copies of 9 November, whose times the table gives, have the same number of triples, except family's, which had 87,110.

| Dataset | Source triples | Copy | Time |
|---|---:|---:|---:|
| family | 28,358 | 86,649 | 36 s |
| Family1_1 | 5,720 | 5,720 | 5 s |
| Family1_N | 3,462 | 3,462 | 4 s |
| FamilyM_N | 5,963 | 5,963 | 4 s |
| FamilyN_1 | 3,397 | 3,397 | 4 s |
| french | 10,332 | 10,285 | 5 s |
| french1_1 | 7,957 | 7,957 | 6 s |
| french1_N | 1,696 | 1,696 | 3 s |
| frenchN_1 | 5,171 | 5,171 | 4 s |
| frenchN_M | 3,375 | 3,375 | 4 s |
| SGKG1 | 72,720 | 72,720 | 34 s |
| SGKG2 | 54,585 | 54,585 | 2 min 33 s |
| SGKG3 | 54,585 | 54,585 | 1 min 6 s |
| SGKG4 | 72,720 | 72,720 | 34 s |
| WN18RR | 93,003 | 93,003 | 5 min 32 s |
| WN18RR1_1 | 71,015 | 71,015 | 7 min 4 s |
| WN18RR1_N | 38,938 | 38,938 | 45 s |
| WN18RRN_1 | 65,379 | 65,379 | 4 min 42 s |
| WN18RRN_M | 93,003 | 93,003 | 5 min 37 s |
| YAGO3-10 | 1,089,040 | 1,089,040 | 48 min |
| YAGO3-10_1_1 | 340,991 | 340,991 | 43 min |
| YAGO3-10_1_N | 915,478 | 915,478 | 23 min |
| YAGO3-10_N_1 | 1,042,791 | 1,042,791 | 43 min |
| YAGO3-10_N_M | 1,002,950 | 1,002,950 | 36 min |

Summed over the datasets:

| Datasets | Time |
|---|---:|
| The 19 without YAGO3-10 | 30 min |
| The 5 YAGO3-10 datasets | 3 h 12 min |
| All 24 | 3 h 42 min |

The sum is also the wall-clock time of the batch, apart from french's 5 seconds.

## After the self-loop fix

The copies in `exp_datasets/<dataset>_ours/` were made on 11 November 2026, from 08:25 to 11:36, at commit `c6e5b35`, which includes the self-loop fix (`35a1b81`). The times are in `logs/ours/batch.log`, `batch_YAGO3-10.log` and `batch_YAGO3-10_N_1.log`. The batch ran one dataset at a time up to YAGO3-10_1_1. Then, to save time, YAGO3-10 was started in a second batch at 10:08 and YAGO3-10_N_1 in a third at 10:18, while the first batch ran YAGO3-10_1_N and YAGO3-10_N_M. Those four datasets ran two or three at a time, sharing GraphDB and the CPU, so their times are not those of a dataset alone, and the tables above keep the times of 9 November.

The copies of 9 November were in `exp_datasets/ours-no-reflexivity-09-11/<dataset>_ours/` until 17 November 2026; commit `2b9edf9` still has them. Their logs, in `logs/ours_2026-11-09/`, and their `<dataset>_used.csv` files, in `exp_datasets/ours-no-reflexivity-09-11/used_rules/`, are only on the development machine: git ignores logs, and it ignored `_used.csv` files until 13 November 2026.

| Dataset | 9 November, before `35a1b81` | 11 November, at `c6e5b35` | Ratio |
|---|---:|---:|---:|
| family | 36 s | 40 s | 1.11 |
| Family1_1 | 5 s | 5 s | 1.00 |
| Family1_N | 4 s | 4 s | 1.00 |
| FamilyM_N | 4 s | 10 s | 2.50 |
| FamilyN_1 | 4 s | 7 s | 1.75 |
| french | 5 s | 16 s | 3.20 |
| french1_1 | 6 s | 5 s | 0.83 |
| french1_N | 3 s | 3 s | 1.00 |
| frenchN_1 | 4 s | 9 s | 2.25 |
| frenchN_M | 4 s | 4 s | 1.00 |
| SGKG1 | 34 s | 53 s | 1.56 |
| SGKG2 | 2 min 33 s | 2 min 54 s | 1.14 |
| SGKG3 | 1 min 6 s | 1 min 27 s | 1.32 |
| SGKG4 | 34 s | 53 s | 1.56 |
| WN18RR | 5 min 32 s | 6 min 24 s | 1.16 |
| WN18RR1_1 | 7 min 4 s | 8 min 1 s | 1.13 |
| WN18RR1_N | 45 s | 54 s | 1.20 |
| WN18RRN_1 | 4 min 42 s | 5 min 10 s | 1.10 |
| WN18RRN_M | 5 min 37 s | 6 min 27 s | 1.15 |
| YAGO3-10 | 48 min | 1 h 23 min | 1.72 |
| YAGO3-10_1_1 | 43 min | 50 min | 1.17 |
| YAGO3-10_1_N | 23 min | 36 min | 1.57 |
| YAGO3-10_N_1 | 43 min | 1 h 15 min | 1.75 |
| YAGO3-10_N_M | 36 min | 1 h 2 min | 1.74 |

On the datasets that took more than 30 seconds and ran alone in both batches, the new code took 1.10 to 1.56 times as long. The datasets under 20 seconds take a few seconds either way, part of which goes to starting three processes and creating the GraphDB repository, so their ratios say little about the generator. The ratios of 1.57 to 1.75 for YAGO3-10, YAGO3-10_1_N, YAGO3-10_N_1 and YAGO3-10_N_M also include running two or three datasets at a time. The run of 11 November took 3 h 11 min of wall-clock time; the sum of its times is 5 h 40 min.

Two more things affect the times of 11 November:

- The first attempt at YAGO3-10_N_1 failed after 115 s: no object for `Puntland` in `dealsWith` passed the solvability check of `engine/edb.py` in 1,000 draws (`logs/ours/YAGO3-10_N_1.failed-1.log`). The pipeline is not seeded, and the second attempt succeeded. The table gives the time of the second attempt.
- The laptop suspended itself from 08:52 to about 08:59, during WN18RR. The batch measures times with `time.monotonic`, which stops during a suspension, so WN18RR's 6 min 24 s leaves it out.

`scripts/check_outputs.py` finds that 22 of the 24 new copies match their source on every relation, including the number of self-loops. french and family differ as `docs/generate-benchmarks.md` describes: french's `parent` is 47 triples short, and family has more triples than its source and 104 self-loops that its source doesn't have.

## Rule-level copies

The rule-level copies ([`rule-levels.md`](rule-levels.md)) were made by `runs/rule-levels/reproduce.sh`, on Hefesto (Intel i9-7900X, 10 cores, 20 threads, 62 GB of RAM), from 16 November 2026: each of the 24 datasets at `std1`, `r25`, `r50`, `r75` and `r100`. `runs/rule-levels/REPORT.md` gives every copy's rules, triples, time, date and commit.

A time covers one copy: the upload of the source to a GraphDB repository, `cli/main.py` and the download of the copy, read from `runs/rule-levels/ours/times.tsv`. Up to four batches ran at once, two of them on the YAGO3-10 datasets, next to other work on the same machine. A copy took longer than it would alone, and the sum is CPU time, not wall-clock time.

The times are those of 2026-11-17 11:35. *No rule*: the generator uses no rule at that level, so there is no copy. *As r100*: the level has the rules of `r100`, whose copy stands for it.

| Dataset | std1 | r25 | r50 | r75 | r100 | Sum |
|---|---:|---:|---:|---:|---:|---:|
| french | 17 s | 18 s | 24 s | 30 s | 36 s | 2 min 6 s |
| french1_1 | no rule | 17 s | 21 s | 26 s | 30 s | 1 min 34 s |
| french1_N | no rule | 7 s | 7 s | 7 s | 8 s | 28 s |
| frenchN_1 | no rule | 11 s | 14 s | 17 s | 19 s | 1 min 0 s |
| frenchN_M | no rule | 9 s | 10 s | 11 s | 12 s | 43 s |
| family | 54 s | 1 min 52 s | 2 min 16 s | 2 min 49 s | 6 min 21 s | 14 min 11 s |
| Family1_1 | no rule | 8 s | 17 s | 1 min 14 s | 4 min 8 s | 5 min 47 s |
| Family1_N | no rule | 6 s | 7 s | 8 s | 10 s | 30 s |
| FamilyM_N | no rule | 11 s | 13 s | 14 s | 17 s | 54 s |
| FamilyN_1 | no rule | 9 s | 13 s | 1 min 37 s | 8 s | 2 min 8 s |
| WN18RR | 11 min 53 s | 9 min 1 s | 8 min 56 s | 9 min 5 s | 9 min 16 s | 48 min 12 s |
| WN18RR1_1 | no rule | 11 min 55 s | 10 min 28 s | 8 min 4 s | 9 min 4 s | 39 min 30 s |
| WN18RR1_N | no rule | 1 min 10 s | 1 min 4 s | 51 s | 40 s | 3 min 45 s |
| WN18RRN_1 | no rule | 6 min 39 s | 5 min 50 s | 6 min 10 s | 6 min 18 s | 24 min 57 s |
| WN18RRN_M | 13 min 7 s | 12 min 40 s | 9 min 46 s | 9 min 31 s | 8 min 31 s | 53 min 36 s |
| YAGO3-10 | no rule | 2 h 15 min | 2 h 14 min | 2 h 15 min | 2 h 14 min | 9 h 0 min |
| YAGO3-10_1_1 | no rule | 3 h 23 min | 56 min 42 s | 1 h 2 min | 56 min 50 s | 6 h 19 min |
| YAGO3-10_1_N | no rule | 1 h 29 min | 3 h 22 min | 1 h 34 min | 1 h 33 min | 8 h 0 min |
| YAGO3-10_N_1 | no rule | 4 h 22 min | 2 h 0 min | 2 h 0 min | 2 h 1 min | 10 h 25 min |
| YAGO3-10_N_M | no rule | 4 h 12 min | 1 h 22 min | 1 h 12 min | 1 h 53 min | 8 h 41 min |
| SGKG1 | as r100 | as r100 | as r100 | as r100 | 46 s | 46 s |
| SGKG2 | as r100 | as r100 | as r100 | as r100 | 3 min 8 s | 3 min 8 s |
| SGKG3 | as r100 | as r100 | as r100 | as r100 | 1 min 22 s | 1 min 22 s |
| SGKG4 | as r100 | as r100 | as r100 | as r100 | 46 s | 46 s |
| All |  |  |  |  |  | 45 h 52 min |
