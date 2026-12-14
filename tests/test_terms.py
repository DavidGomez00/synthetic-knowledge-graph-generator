"""Offline tests for full IRIs, literals and graph names."""

import importlib.util
from pathlib import Path

import pytest

from skgg.core.config import GraphConfig
from skgg.core.rules import ATOM_PATTERN, Atom, HornRule, RuleSignature, _parse_body
from skgg.core.triples import convert, nt_term_to_tsv, tsv_term_to_nt
from skgg.core.utils import (
    binding_to_term,
    build_term_mapping,
    format_term,
    short_term,
)
from skgg.engine.generator import _without_literal_subjects

XSD = "http://www.w3.org/2001/XMLSchema#"
NS = "http://x.org/"
FULL_TERMS = [
    "<http://x.org/entity/IIB>",
    "<http://x.org/99_partial%20mastectomy>",
    "<http://x.org/Múnich#a>",
    '"IIB"',
    '"two words."',
    f'"2013-05-07"^^<{XSD}date>',
    '"hola"@es',
    r'"a \"quoted\" \\ word\tand\nline"',
]


def _standalone():
    path = Path(__file__).parents[1] / "scripts" / "format_change.py"
    spec = importlib.util.spec_from_file_location("format_change", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("term", FULL_TERMS)
def test_full_terms_round_trip(term: str) -> None:
    assert nt_term_to_tsv(term, {}) == term
    assert tsv_term_to_nt(term, {}) == term
    assert tsv_term_to_nt(term, build_term_mapping({}, NS)) == term
    assert format_term(term) == term


def test_one_spelling_per_literal() -> None:
    assert tsv_term_to_nt(f'"IIB"^^<{XSD}string>', {}) == '"IIB"'
    assert nt_term_to_tsv(r'"Múnich"', {}) == '"Múnich"'


def test_bindings_keep_kind_datatype_and_language() -> None:
    cell = {"type": "literal", "value": "2013-05-07", "datatype": f"{XSD}date"}
    assert binding_to_term(cell) == f'"2013-05-07"^^<{XSD}date>'
    assert binding_to_term({**cell, "type": "typed-literal"}).endswith("date>")
    assert binding_to_term({"type": "literal", "value": 'a "b"'}) == r'"a \"b\""'
    assert (
        binding_to_term({"type": "literal", "value": "a", "xml:lang": "es"}) == '"a"@es'
    )
    assert binding_to_term({"type": "uri", "value": f"{NS}IIB"}) == f"<{NS}IIB>"
    with pytest.raises(ValueError, match="Blank node"):
        binding_to_term({"type": "bnode", "value": "b0"})


@pytest.mark.parametrize("term", ["child", "type", '"Weird_Al"_Yankovic', "<child>"])
def test_bare_term_needs_a_namespace(term: str) -> None:
    with pytest.raises(ValueError, match="not a full IRI"):
        tsv_term_to_nt(term, build_term_mapping({}, None))
    assert tsv_term_to_nt(term, build_term_mapping({}, NS)).startswith("<http://")


def test_namespace_keeps_its_old_behaviour() -> None:
    mapping = build_term_mapping({}, NS)
    assert tsv_term_to_nt("a/b", mapping) == f"<{NS}a%2Fb>"
    assert nt_term_to_tsv(f"<{NS}a%2Fb>", mapping) == "a/b"
    assert nt_term_to_tsv("<http://y.org/a>", mapping) == "http://y.org/a"
    assert nt_term_to_tsv(f'"5"^^<{XSD}int>', mapping) == "5"


def test_short_term_of_a_literal_is_its_text() -> None:
    assert short_term(f'"2013-05-07"^^<{XSD}date>') == "2013-05-07"


def test_convert_is_lossless_and_matches_the_standalone_script(tmp_path: Path) -> None:
    nt = tmp_path / "g.nt"
    nt.write_text("".join(f"<{NS}s> <{NS}p> {term} .\n" for term in FULL_TERMS))
    standalone = _standalone()
    for tool in (convert, standalone.convert):
        tsv, back = tmp_path / "g.tsv", tmp_path / "back.nt"
        assert tool(nt, tsv)[0] == len(FULL_TERMS)
        tool(tsv, back)
        assert back.read_text() == nt.read_text()


def test_shorten_fails_on_a_collision(tmp_path: Path) -> None:
    nt = tmp_path / "g.nt"
    nt.write_text("<http://x.org/a/n> <http://x.org/p> <http://x.org/b/n> .\n")
    with pytest.raises(ValueError, match="both shorten"):
        convert(nt, tmp_path / "g.tsv", shorten=True)


def test_graph_names_are_given() -> None:
    graph = GraphConfig("g", "g.tsv", base_graph="http://x.org/base")
    assert graph.require_base_graph() == "http://x.org/base"
    assert graph.require_base_graph("<http://x.org/other>") == "http://x.org/other"
    with pytest.raises(ValueError, match="synthetic_graph"):
        graph.require_synthetic_graph()
    with pytest.raises(ValueError, match="absolute IRI"):
        graph.require_synthetic_graph("skgg")
    with pytest.raises(ValueError, match="absolute IRI"):
        GraphConfig("g", "g.tsv", base_graph="base")


def test_rules_with_full_iris() -> None:
    body = _parse_body(f"?a <{NS}p> ?f  ?f <{NS}q> ?b", {})
    assert body == {Atom("?a", f"<{NS}p>", "?f"), Atom("?f", f"<{NS}q>", "?b")}
    assert ATOM_PATTERN.search("?a p ?b")
    with pytest.raises(ValueError, match="not a full IRI"):
        _parse_body("?a p ?b", {})
    with pytest.raises(ValueError, match="Constants with spaces"):
        _parse_body(f'?a <{NS}p> "two words"', {})


def test_literals_never_become_subjects() -> None:
    head = Atom("?b", f"<{NS}q>", "?a")
    body = frozenset({Atom("?a", f"<{NS}p>", "?b")})
    rule = HornRule(RuleSignature("1", body, head), 1)
    entity = {"type": "uri", "value": f"{NS}e"}
    good = {"a": entity, "b": entity}
    bad = {"a": entity, "b": {"type": "literal", "value": "40"}}
    assert _without_literal_subjects(rule, [good, bad]) == [good]
