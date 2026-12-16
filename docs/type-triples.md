# Type triples of the French datasets

Three French datasets, `french`, `french1_1` and `frenchN_1`, have `type` triples in their original files, and the benchmark in `exp_datasets/` keeps them in the datasets and in their kbgen and PyGraft copies. This generator's copies of the three, made with `--copy-relations type`, were moved on 2026-12-16 to `exp_datasets_typefix/`, which git ignores. Commit `0aa8bed0` is the last with them, in `exp_datasets/`. `exp_datasets/french_ours_r100/` is a different copy, made on 2026-11-20 without that option: its `type` triples are generated, and 20 of the 2,222 differ from the source's (the 10 relation names are typed `Person` and 10 people `Property`).

Until 2026-12-14 `exp_datasets/` held versions without those triples, because `scripts/merge_splits.py` leaves them out by default, and the versions with them were in a separate folder, `exp_datasets_type/`. That day they replaced the ones in `exp_datasets/` and the separate folder was dropped. The old versions are in git (`git show 512c4834:exp_datasets/french/french.unified.tsv`). Logs and other run records (`runs/rule-levels-type/` and the copies' `.log`) keep the old path.

## What to watch for

- Generate with `--copy-relations type` (`cli/main.py` and `cli/generate_datasets.py`). Without it the generator pairs `type` subjects and objects at random and can type a person as `Property`. A run fails if its source has no `type` triples, so in a batch run these three datasets apart from the others.
- Run `scripts/merge_splits.py` with `--keep-types`. Its default still drops them.
- The runs in `exp_results/` of these three datasets and their copies, and the results made from them in `exp_analysis/`, are from the versions without `type`.
- `docs/generation-times.md`, `docs/rule-levels.md`, `docs/completion-cap.md` and `runs/rule-levels/` measured the versions without `type`. The capped copies of `french` in `exp_datasets_capped/` were also made without it, but the links there to `french` and to its other copies now give the versions with it.

## The datasets

Only three datasets had `type` triples in their original splits (commit `8c91d046`, unchanged until the unified files were written in `2757cf90`): `french`, `french1_1` and `frenchN_1`, 2,222 each. `french1_N`, `frenchN_M` and the other 19 datasets never had any.

The train and test counts are those of the 80/20 splits, which were removed from this repository on 2026-12-14.

| Dataset | Triples | `type` triples | Train | Test |
|---|---:|---:|---:|---:|
| french | 12,554 | 2,222 | 10,043 | 2,511 |
| french1_1 | 10,179 | 2,222 | 8,143 | 2,036 |
| frenchN_1 | 7,393 | 2,222 | 5,914 | 1,479 |

The `type` triples are 2,212 `<entity> type Person`, one for every subject of the graph, and 10 schema triples `<relation> type http://www.w3.org/1999/02/22_rdf_syntax_ns#Property` (for `child`, `father`, `gender`, `mother`, `name`, `parent`, `predecessor`, `spouse`, `successor` and `type`), kept as they were in the original splits.

## How they were made (2026-11-17)

These commands ran in the old folder:

```bash
for d in french french1_1 frenchN_1; do
  mkdir -p exp_datasets_type/$d
  for s in train valid test; do git show 8c91d046:exp_datasets/$d/$s > exp_datasets_type/$d/$s; done
done
python scripts/merge_splits.py exp_datasets_type --keep-types              # <d>/<d>.unified.tsv
python scripts/split_vanilla.py --root exp_datasets_type exp_datasets_type/*/*.unified.tsv   # 80/20 train and test, removes valid
```

Check: each `<d>.unified.tsv` without its `type` lines was byte for byte the `<d>.unified.tsv` that `exp_datasets/` had.

## Rules and copies (2026-11-19)

No rules were mined on these graphs. `<d>/<d>.csv` was mined without the `type` triples, so no rule uses `type`, and the rows of `exp_datasets/rule_levels.tsv` apply unchanged.

The rule-level copies by this generator are in `exp_datasets_typefix/<d>_ours_<level>/`, at pca1 and r25 to r100 (13 copies; `french1_1` and `frenchN_1` use no rule at pca1). They have the source's `type` triples, copied with `cli/main.py --copy-relations type`. The kbgen and PyGraft copies of these datasets also have `type` triples, about their own entities. `runs/rule-levels-type/` has the script, the logs, the checks and a table of the copies.
