# Benchmark datasets with their type triples

`scripts/merge_splits.py` left the `type` triples of the french datasets out of their unified files in `exp_datasets/`, so every split, rule set and copy made since has none. This folder holds the datasets with those triples kept. Nothing in `exp_datasets/` was changed.

Only three datasets had `type` triples in their original splits (commit `8c91d046`, unchanged until the unified files were written in `2757cf90`): `french`, `french1_1` and `frenchN_1`, 2,222 each. `french1_N`, `frenchN_M` and the other 19 datasets never had any.

| Dataset | Triples | `type` triples | Train | Test |
|---|---:|---:|---:|---:|
| french | 12,554 | 2,222 | 10,043 | 2,511 |
| french1_1 | 10,179 | 2,222 | 8,143 | 2,036 |
| frenchN_1 | 7,393 | 2,222 | 5,914 | 1,479 |

The `type` triples are 2,212 `<entity> type Person`, one for every subject of the graph, and 10 schema triples `<relation> type http://www.w3.org/1999/02/22_rdf_syntax_ns#Property` (for `child`, `father`, `gender`, `mother`, `name`, `parent`, `predecessor`, `spouse`, `successor` and `type`), kept as they were in the original splits.

## How they were made (2026-11-17)

```bash
for d in french french1_1 frenchN_1; do
  mkdir -p exp_datasets_type/$d
  for s in train valid test; do git show 8c91d046:exp_datasets/$d/$s > exp_datasets_type/$d/$s; done
done
python scripts/merge_splits.py exp_datasets_type --keep-types              # <d>/<d>.unified.tsv
python scripts/split_vanilla.py --root exp_datasets_type exp_datasets_type/*/*.unified.tsv   # 80/20 train and test, removes valid
```

Check: each `<d>.unified.tsv` here without its `type` lines is byte for byte the `<d>.unified.tsv` of `exp_datasets/`.

## Rules and copies (2026-11-19)

No rules were mined on these graphs. `<d>/<d>.csv` is a copy of `exp_datasets/<d>/<d>.csv`, mined without the `type` triples, so no rule uses `type`, and `rule_levels.tsv` has the rows of `exp_datasets/rule_levels.tsv` for these three datasets.

Next to each dataset are its rule-level copies by this generator and by kbgen, `<d>_ours_<level>/` and `<d>_kbgen_<level>/`, at pca1 and r25 to r100 (13 per generator; `french1_1` and `frenchN_1` use no rule at pca1). This generator copies the source's `type` triples (`cli/main.py --copy-relations type`); kbgen gives its own entities classes learned from them, and its copies keep every line of its output, its schema included. `runs/rule-levels-type/` has the script, the logs, the checks and a table of the copies. The copies are split 80/20 like the datasets (`python scripts/split_vanilla.py --root exp_datasets_type exp_datasets_type/*_ours_*/*.tsv exp_datasets_type/*_kbgen_*/*.tsv`, 2026-11-19).

## PyGraft copies (2026-11-20)

`<d>_pygraft/<d>_pygraft.tsv` is PyGraft's copy of each dataset, made with the driver of `exp_datasets/` (`~/GitHub/pygraft/synthesize_exp_datasets.py`, see "PyGraft" in `docs/benchmark-copies.md`), extended for type triples. The schema has one class, `Person`, the class of the source's entities. A relation gets `Person` as its domain (range) only if every subject (object) of it is typed in the source, so `gender`, `hasSpouse` and `name`, whose objects are untyped values, have no range and PyGraft draws their objects from its untyped entities. `prop_untyped_entities` is the source's share of untyped entities (432 of 2,644 in `french`), so PyGraft types exactly as many entities as the source. The copy has PyGraft's facts, a line `E<i> type Person` for each typed entity of its facts (the typing PyGraft writes to `full_graph.rdf`), and the source's 10 schema lines (`child type ...#Property`), copied as they are.

```bash
cd ~/GitHub/pygraft
~/.pyenv/versions/NeSy/bin/python synthesize_exp_datasets.py --root "<repository>/exp_datasets_type" --datasets french french1_1 frenchN_1 --jobs 3   # 12 s
```

| Copy | Lines | Facts | Entities | Typed | TVD of relation shares |
|---|---:|---:|---:|---:|---:|
| french_pygraft | 12,554 | 10,332 | 2,644 | 2,212 | 0.263 |
| french1_1_pygraft | 10,179 | 7,957 | 2,639 | 2,212 | 0.253 |
| frenchN_1_pygraft | 7,393 | 5,171 | 2,259 | 2,212 | 0.457 |

Each copy has its source's counts of lines, facts, entities and typed entities, no fact breaks a declared domain or range, and its schema lines equal the source's. On a graph without type triples the extended driver gives the same output as before: `french` regenerated from `exp_datasets/` gave a copy byte for byte equal to `exp_datasets/french_pygraft/french_pygraft.tsv`. Next to each copy are the run's log (`<copy>.log`), PyGraft's config (`<copy>.config.yml`), the relation schema (`<copy>.relation_info.json`) and the driver's statistics (`<copy>.stats.json`); the rest is in `~/GitHub/pygraft/output/exp_datasets_type/` and `results/exp_datasets_type/`. The copies are not split yet: `python scripts/split_vanilla.py --root exp_datasets_type exp_datasets_type/*_pygraft/*.tsv` on a machine with the VANILLA clone.
