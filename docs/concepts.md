# Concepts

A glossary of the domain terms used throughout the code and in [`architecture.md`](architecture.md), for anyone navigating this repo without a Knowledge Graph / Datalog background.

## Knowledge Graph (KG)

A set of **triples** `(subject, predicate, object)` — e.g. `(ex:Mario, ex:hasAge, "25")`. The **predicate** is also called a *relation*. This project stores every graph in a graph database (Virtuoso or GraphDB) and manipulates it via SPARQL, never in-memory (see the project summary in [`AGENTS.md`](../AGENTS.md)).

## Synthetic KG generation

The goal of this project: produce a new graph that has the same *statistical shape* as a source graph (same predicate frequencies, same domain/range distributions, same rules holding over it) without needing continued access to the source graph itself, only its extracted metrics and a rule set. Useful when the source graph can't be shared or shipped as-is (privacy, size, licensing) but its structural properties still need to be available for e.g. downstream LLM fine-tuning experiments.

## Predicate profile

A `PredicateProfile` (`engine/metrics.py`) is the per-predicate summary the whole pipeline is built on:

- **frequency** — how many triples use this predicate.
- **domain** — `{subject → count}`, how many triples each subject appears in as the subject of this predicate.
- **range** — `{object → count}`, the same for objects.
- **reflexivity** — how many triples have the same subject and object. Initial-fact generation places exactly this many self-loops for a non-deducible relation before any other triple, and makes no other self-loop (`edb.place_self_loops`).
- **closed** — whether this predicate has reached its target `frequency` (see [Closure](#closure)); `False` until then.

`GraphMetrics` (same module) is just a `{predicate → PredicateProfile}` map, extracted from a graph over SPARQL by `from_iri`.

## Horn Rules

A **Horn Rule** is an implication: `body → head`, where the body is a conjunction of **atoms** and the head is a single atom. An **atom** (`core/rules.py: Atom`) is a triple pattern where subject/object may be variables (`?x`) instead of concrete resources, e.g.:

```
?a ex:parentOf ?b AND ?b ex:parentOf ?c -> ?a ex:grandparentOf ?c
```

Rules are mined with AMIE3 (`mine_rules/run_amie.py`) and loaded from a CSV per dataset (`rules.rules_file` in each config), parsed by `core.rules.parse_rule_set`. Each row has a `rule_id`, which `run_amie.py` numbers 1..N after sorting the rules by std confidence, then PCA confidence, both descending; logs, the run summary and the relation-graph PNG name rules by it, so a rule keeps its ID whatever the PCA threshold.

Rule quality metrics carried alongside each rule (from the CSV, used to filter which rules are trusted enough to drive generation):

- **Support** — count of distinct bindings of the *head atom's* variables for which the head fact holds in the source graph and the body holds for at least one binding of its own extra variables (if any). Those extra body-only variables aren't projected over, so each one only needs a single witness — matching AMIE3's definition. How much evidence the rule has.
- **Head coverage** — support divided by the total number of head-predicate triples in the graph. What fraction of the target relation this rule explains.
- **Std(ard) confidence** — support divided by the number of bindings that satisfy the body (closed-world: body-satisfying bindings that *don't* also satisfy the head count against the rule).
- **PCA confidence** — like standard confidence, but under the *Partial Completeness Assumption*: only counts a body-satisfying binding as contradicting evidence if some other object is already known for the same subject/predicate. More forgiving of open-world incompleteness, so PCA confidence is normally ≥ standard confidence, and is what `rules.pca_threshold` filters on when it is set (`RulesConfig` in `core/config.py`); otherwise the pipeline keeps the rules with standard confidence 1. With a threshold, it also sets the target initial-fact generation builds for a [partial rule](#complete-and-partial-rules).

## Complete and partial rules

`HornRule.is_complete` (`core/rules.py`) splits a run's rule set. A **complete rule** has PCA confidence 1: it holds for every body grounding of the source whose functional variable has some value for the head relation, so completion forward-chains it, and its head predicate is deducible. A **partial rule** has PCA confidence below 1, and only a PCA threshold (`--pca-conf`) keeps one. Completion never applies it. Instead, initial-fact generation builds its groundings, body and head together, until its support reaches `HornRule.grounding_target`: round(PCA confidence × support), so support 300 at PCA confidence 0.5 gives 150. Every complete rule is grounded first, and while the partial rules are grounded, the frequency the complete rules will derive is held back from each deducible relation, so partial rules don't push it past its frequency. Its head predicate stays non-deducible, so the random step fills the rest of that relation, and the body groundings that random triples create without a head bring the rule's confidence below 1, as in the source. Only complete rules go through [cyclic rule](#cyclic-rule) removal and the fill step. The summary tags each rule `[COMPLETE]` or `[PARTIAL <grounding target>]`. Section 8 of `algorithm.md` reports how well partial rules keep their PCA confidence, and the other targets that were tried. See [section 3.2.4 of `algorithm.md`](algorithm.md#324-partial-rules).

Forward-chaining a complete rule gives every body grounding of the synthetic graph its head, so its std confidence there is 1 even where the source's is below 1. Until 2026-11-19 the generator also had a std setting, the default then, where a rule was complete when its std confidence was 1 (84 of the benchmark's 2,057 mined rules, against 105 with PCA confidence 1); commit `2c7dfd5d` has it.

## Initial facts (F0) and deduced facts (F*)

A run stores its initial facts in the named graph `<synthetic_graph>/edb` and its deduced facts in `graph.synthetic_graph` (see [Graph layout](architecture.md#graph-layout)):

- **Non-deducible predicate** — never appears as a complete rule's head, or only as the head of its own [symmetric rule](#symmetric-relation); its triples are generated directly (there's no rule to derive them from). The **initial facts (F0)** are the triples generated before any rule is applied — `engine/edb.py` generates them to satisfy both the predicate profiles and any rule bodies that reference these predicates.
- **Deducible predicate** — appears as some [complete rule](#complete-and-partial-rules)'s head; its triples are *derived* by applying rules over already-known facts. The **deduced facts (F\*)** are F0 plus everything derivable from it by forward-chaining the complete rules — this is the final synthetic graph (`graph.synthetic_graph`), built by `engine/completion.py`'s `complete_graph` starting from F0. The pipeline removes every [cyclic rule](#cyclic-rule) first, so completion can derive every deducible predicate from F0.

The split is inspired by the extensional and intensional databases of Datalog, but the generator is not a deductive database. Older logs, commits and records use the Datalog names: EDB for the initial facts, IDB for the deduced facts, and extensional and intensional for non-deducible and deducible. The module `engine/edb.py`, the graph `<synthetic_graph>/edb` and the flag `--skip-edb` keep those names.

## Closure

A predicate or rule is **closed** once it has reached its target count:

- A predicate is closed when the number of triples using it in the graph reaches its profile's `frequency` — recorded on the `PredicateProfile` itself as `closed: bool` (`engine/metrics.py`), flipped to `True` once and never reset.
- A rule is closed when the number of distinct bindings satisfying both its body and head reaches its `grounding_target` (its `support` for a complete rule, round(PCA confidence × support) for a [partial rule](#complete-and-partial-rules)) — recorded the same way on `HornRule` as `closed: bool` (`core/rules.py`).

Both initial-fact generation and synthetic-graph completion loop until everything relevant is closed (or a step makes no more progress), and both treat these `closed` fields as the single source of truth rather than separately maintained state: `engine/edb.py`'s `generator.update_closed_preds` sets `PredicateProfile.closed`, and the rule-support check in `generate_non_deducible_predicates` sets `HornRule.closed` directly (any `closed_preds` seen locally in that module, or in `check_triples_from_rule`, is a short-lived set derived from `PredicateProfile.closed` for set algebra, not separately maintained state). `engine/completion.py`'s `complete_graph` sets both the same way, via `engine/generator.py`'s `get_closed_rules`/`get_closed_preds` — small SPARQL queries checking a rule's support or a predicate's frequency against the graph — called once after each forward-chaining pass reaches a stale state.

## Rule application order

`engine/completion.py`'s `complete_graph` does not order rules at all: every pass it attempts every rule in the set (`generator.apply_rule`), and repeats until a pass adds nothing. Whichever rules can fire, fire, in whatever order the rule dict happens to iterate in — the loop's repetition substitutes for explicit ordering (e.g. a rule whose body depends on another rule's head simply produces nothing until a later pass, once that head exists). Multiple rules sharing a head predicate, or a recursive rule (head predicate also in its own body), are not gated on each other in any way; whichever fires first in a pass, fires.

`apply_rule` has no profile cap, so this loop is not budget-constrained by a predicate's target `frequency` either — it runs to full saturation (every triple every rule can derive) each time it's invoked, and target `support`/`frequency` are only checked *afterward* (see [Closure](#closure)) to report what's closed, not to cap generation.

Only initial-fact generation still orders work explicitly: `core/rules.get_non_deducible_dependencies` makes a less restrictive rule wait for a more restrictive one that shares a non-deducible predicate, so satisfying the looser rule first can't consume bindings the stricter rule still needs — see [`algorithm.md` §3.2.2](algorithm.md#322-mechanism-2-rule-driven-grounding). That ordering exists only because initial-fact generation is profile-budget-constrained in a way completion isn't, so it has no equivalent here.

**Note**: an earlier version of this pipeline (`engine/idb.py`'s `generate_idb`, since removed) took a different approach — a same-head "more restrictive first" dependency order (`get_intensional_dependencies`) gating which rule could fire, plus an upfront `check_uninferrable_preds` check that every deducible predicate has some derivation path back to non-deducible ones. Neither is wired into the pipeline today: `complete_graph` is a plain brute-force fixpoint instead, so a rule set that can't actually be fully derived currently surfaces late, as a stale/under-target result, rather than failing upfront.

## Terms: IRIs and literals

RDF identifies things with IRIs, and so do the names of named graphs. The three similar words mean:

- An IRI is an identifier that may hold Unicode characters (`http://example.org/Múnich`).
- A URI is an IRI limited to ASCII characters.
- A URL is a URI that also says where to fetch something. The project only uses the word for the database's address.

Two IRIs are the same only if they are the same string: `.../Múnich` and `.../M%C3%BAnich` are two nodes.

The pipeline writes every term in full, as in N-Triples: `<http://example.org/vocab/age>`, `"IIB"`, `"2013-05-07"^^<http://www.w3.org/2001/XMLSchema#date>` or `"hola"@es`. Triples files, rules, profiles and queries all use this form, so terms are compared as strings, and the entity `<.../IIB>` is never mixed up with the string `"IIB"`. A literal keeps its datatype or language. It can only be an object: a rule that would derive a triple with a literal subject skips it and logs how many it skipped. Generated triples take literal objects from the source relation's own range, so the copy reuses the source's dates and numbers. Blank nodes in the source graph are refused, because a later query can't refer to them.

Older files hold bare names (`child`), which say nothing about their IRI. The deprecated `graph.namespace` and `--namespace` put every bare term under one namespace (and `type` under `rdf:`, see `core/utils.build_term_mapping`). The benchmark datasets still need it. Without it, a bare term is an error.

## Grounding sampler

`engine/generator.sample_groundings` builds only the groundings of a rule body that the rule still needs (`rule.support` minus the heads F0 already yields, per `queries.count_producible_heads`), straight from the predicate profiles, instead of materializing every candidate triple and joining them. Variables shared between atoms are drawn once from the intersection of the profile positions they occupy, so the atoms connect the way the rule requires. Support counts distinct projections onto the head variables: head variables must take a new combination in every accepted grounding, while body-only (existential) variables add no support and are reused as witnesses.

## Stale cycle

Initial-fact generation only seeds non-deducible predicates (never a rule head). If every rule producing a predicate depends on that predicate itself (`p -> p`, e.g. `spouse(a,b) => spouse(b,a)`) or on a rule that depends back on it (`A -> B -> A`), completion can never start: the predicates stay empty. A cycle of the relation graph (`core/cycles.get_relation_graph`) none of whose predicates has triples after completion is *stale*.

The pipeline avoids stale cycles by removing the fewest [cyclic rules](#cyclic-rule) that leave no cycle, before initial-fact generation, or by writing a [symmetric relation](#symmetric-relation) directly as undirected edges. An earlier version seeded the body facts of one rule of each stale cycle instead, so forward chaining could start; [section 5.3 of `algorithm.md`](algorithm.md#53-an-earlier-approach-seeding-stale-cycles) explains why it was removed.

## Cyclic rule

A rule with an edge `body predicate -> head predicate` on a cycle of the relation graph (`core/cycles.get_relation_graph`), meaning both predicates are in the same strongly connected component. A recursive rule (`p -> p`) is cyclic, and so is a rule whose body predicate depends back on its head through other rules, even if only one of its body predicates does.

`cli/main.py` removes cyclic complete rules right after the rule set is parsed and before initial-fact generation, so no [stale cycle](#stale-cycle) can occur. [Partial rules](#complete-and-partial-rules) are left out of the relation graph and all kept, since they place their own heads in F0. `core/cycles.remove_minimal_cyclic_rules` removes the fewest rules that leave no cycle ([method](algorithm.md#52-removing-the-fewest-rules), [code](architecture.md#cyclic-rule-removal)); a strongly connected component with more than 20 predicates loses all its cyclic rules. The head predicate of a removed rule becomes non-deducible unless a remaining rule still derives it, and the summary lists the removed rules with their support, original -> synthetic. A [symmetric rule](#symmetric-relation) that qualifies is exempt from the removal.

## Symmetric relation

A relation with a kept rule `p(x,y) => p(y,x)`. The rule qualifies when every entity has the same count in the domain and in the range of `p` (`engine/edb.get_undirected_rule_ids`). `cli/main.py` passes those rules to `core/cycles.remove_minimal_cyclic_rules` as `exempt`, so they stay in the rule set. A symmetric rule whose relation fails the check is removed like any other recursive rule.

Each edge is inserted in both directions, so the rule holds on the output. `core/rules.get_deducible_preds` doesn't count a symmetric rule, so what happens next depends on whether another kept rule derives `p`:

- If none does, `p` is non-deducible. Direct matches skip it, `generator.sample_groundings` inserts both directions of its triples, and once every rule is grounded `edb.generate_undirected_relations` samples the budget left.
- If another rule does, `p` is deducible and initial-fact generation writes nothing for it. Completion derives its pairs, then `edb.sample_derived_undirected_relations` samples the budget left and completion runs again.

The sampling is stub matching with swap repair; see [section 5.4 of `algorithm.md`](algorithm.md#54-symmetric-relations-as-undirected-edges). It places as many self-loops as `PredicateProfile.reflexivity`, and none when that is 0.

## Filling open relations

After completion a predicate can still be short of its target frequency, and a rule short of its support. Phase 4 of `cli/main.py` (`engine/fill.py`'s `fill_open_predicates`) adds the missing triples of every open predicate. It only runs with `--fill`, on a copy of the synthetic graph at `<synthetic_graph>/filled`. The method is described in [section 4.1 of `algorithm.md`](algorithm.md#41-filling-open-relations); this entry covers the terms and the checks.

On `french_royalty.csv` at PCA 0.9, completion leaves `father` at 100/561, `parent` at 508/946, `predecessor` at 354/358 and `spouse` at 108/865, and rules 10 (`father => parent`, 100/431), 19 and 24 (`father & mother => spouse`, 54/215 and 54/200) open.

**Protected and open rules.** Only the kept rules are considered; rules dropped by the confidence filter or by cycle removal are not. A rule closed when phase 4 starts keeps its support exactly. An open rule may gain support up to its target, and is marked closed (`HornRule.closed`) when it reaches it. The graph stays closed under every kept rule: no body grounding is left without its head, so completing it again adds nothing.

**Support.** The support of a rule is the number of distinct head-variable bindings for which some body grounding holds and the head triple is in the graph (`core/queries.get_support`). Completion stops when a pass adds nothing, so every body grounding that `apply_rule` matches already has its head. A new triple with predicate `p` can therefore only change a rule in which `p` occurs: as the head, by completing a grounding with those head values, or in the body, by creating new groundings. Random triples are safe for a predicate in no rule body, with one exception: `build_rule_query` requires all variables to take different values and `get_support` does not, so a grounding with a reflexive triple can still lack its head (see the "Irreflexive relations" item in `BACKLOG.md`).

**Checks.** Every candidate triple `(s, p, o)` is checked against each kept rule in which `p` occurs, before it is inserted (`_FillState.impact`):

- Head check, when `p` is the rule's head predicate (`build_head_impact_query`): does some body grounding have the head values `(s, o)`? If so, the triple adds one to the support.
- Body check, for each body atom with predicate `p` (`build_body_impact_query`, read with `get_new_head_bindings`): the head bindings of the new body groundings that match the candidate to that atom and are not in the support yet, each with whether its head triple is present. Other body atoms with predicate `p` may match the candidate as well.

The triple is rejected if it would add a supported head binding to a closed rule, push an open rule past its target, or create a grounding without its head. The one exception is the head a B2 grounding (below) adds right after its body.

**Cases of an open rule** (`classify_open_rule`):

- A: every body predicate is closed. No new grounding can appear, so the rule can't reach its target; it is logged as a warning.
- B1: a body predicate is open and the head predicate is closed. Fill completes bodies for head triples the rule doesn't explain yet (`get_unsupported_head_bindings`).
- B2: a body predicate and the head predicate are open. Fill adds new groundings with their head triple.

**Passes.** The rule-driven pass takes the open rules of case B1 or B2 in rule ID order, builds groundings with `generator.sample_grounding_groups` on the remaining budgets (source counts minus synthetic counts), joined with the existing facts of the rule's closed body atoms, and inserts each grounding one triple at a time. If a triple is rejected, the grounding's triples already inserted are deleted again and their budget is given back. A rule is given up after `MAX_EMPTY_ROUNDS` sampling rounds in a row without an accepted grounding. The random pass then spends each predicate's budget left, one triple at a time, and gives a predicate up after `MAX_FILL_DRAWS` draws in a row without an accepted triple.

**Why these triples can only appear now.** initial-fact generation only creates non-deducible predicates and completion only adds heads, so a deducible predicate in other rules' bodies only gets the facts its own rules derive. `father` is derived by rule 38 alone (100 triples), which keeps rules 10, 19 and 24 below their support. Fill is the first step that creates facts of a deducible predicate outside the rules that derive it. On the run above it adds 171 `father` triples with their `parent` heads, raising rule 10 from 100 to 271.

**Open issue.** A triple that feeds several open rules is rejected when it leaves a grounding of another open rule without its head: `father(e,b)` needs `parent(e,b)` for rule 10 and, if `e` has a mother, a `spouse` triple for rules 19 and 24. In the run above the random pass rejects 1,915 `father` triples because of rule 10 and the rule-driven pass 970 because of rule 19, so `father` stops at 271/561 and rules 19 and 24 stay at 54. "Finish the fill step" in `BACKLOG.md` lists the next steps.

## Solvability check

While selecting which groundings to commit to F0 (`generator.sample_groundings`), each candidate grounding is checked: it is accepted only if committing it would still leave every affected predicate's remaining domain/range degree sequence realizable as a graph (`generator.is_assignment_solvable`, a Gale-Ryser/Havel-Hakimi style check) before accepting it — so early choices don't paint later predicates into an impossible corner.
