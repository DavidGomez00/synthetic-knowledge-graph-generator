"""Cross-cutting helpers: logging setup, SPARQL client construction, and RDF terms.

Every term is handled as an N-Triples term: `<iri>`, `"text"`, `"text"^^<datatype>`
or `"text"@lang`. Bare names are only accepted with a (deprecated) namespace.
"""

import json
import logging
import re
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path

from SPARQLWrapper import BASIC, DIGEST, SPARQLWrapper

from skgg.core.config import GraphConfig, RunConfig, is_absolute_iri

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# CLI helpers
# ---------------------------------------------------------------------------
def resolve_config_path(name: str) -> Path:
    """Resolves a bare config filename against `configurations/`; a value that
    already contains a path separator (e.g. "configurations/french_royalty.json"
    or an absolute path) is used as given. The `.json` extension is optional:
    "french_royalty" and "french_royalty.json" name the same file. Shared by
    every `cli/` script's `-f`/`--config-file` argument."""
    if not name.endswith(".json"):
        name += ".json"
    path = Path(name)
    return path if "/" in name else Path("configurations") / path


def is_http_iri(term: str) -> bool:
    """Whether a bare term is a full HTTP(S) IRI. A term that only starts with
    the letters "http", such as `http%3A//twitter.com/`, is a name, not an IRI."""
    return term.startswith(("http://", "https://"))


# A literal as written in N-Triples, with an optional language tag or datatype.
LITERAL = re.compile(
    r'"((?:[^"\\]|\\.)*)"(?:@([A-Za-z0-9-]+)|\^\^<([^<>\s]+)>)?', re.DOTALL
)
XSD_STRING = "http://www.w3.org/2001/XMLSchema#string"

_ESCAPES = str.maketrans(
    {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}
)
_ESCAPED = re.compile(r"\\(?:u([0-9A-Fa-f]{4})|U([0-9A-Fa-f]{8})|(.))", re.DOTALL)
_UNESCAPED = {"t": "\t", "n": "\n", "r": "\r", "b": "\b", "f": "\f"}


def unescape(text: str) -> str:
    """Undoes the N-Triples escape sequences of a literal's text or of an IRI."""

    def replace(match: re.Match[str]) -> str:
        if code := match[1] or match[2]:
            return chr(int(code, 16))
        return _UNESCAPED.get(match[3], match[3])

    return _ESCAPED.sub(replace, text)


def literal_term(
    text: str, datatype: str | None = None, language: str | None = None
) -> str:
    """Writes a literal as an N-Triples term. `xsd:string` is left out, so each
    literal has one spelling and terms can be compared as strings."""
    quoted = f'"{text.translate(_ESCAPES)}"'
    if language:
        return f"{quoted}@{language}"
    if datatype and datatype != XSD_STRING:
        return f"{quoted}^^<{datatype}>"
    return quoted


def is_literal(term: str) -> bool:
    """Whether a term is a whole N-Triples literal, e.g. `"IIB"`. A name that only
    contains quotes isn't one."""
    return term.startswith('"') and LITERAL.fullmatch(term) is not None


def is_iri_term(term: str) -> bool:
    """Whether a term is an absolute IRI in brackets."""
    return term.startswith("<") and term.endswith(">") and is_absolute_iri(term[1:-1])


def normalize_term(term: str) -> str:
    """Gives an N-Triples term the one spelling used in the pipeline: escape
    sequences undone where they aren't needed, and no `^^xsd:string`."""
    if term.startswith("<"):
        return unescape(term) if "\\" in term else term
    if match := LITERAL.fullmatch(term):
        return literal_term(unescape(match[1]), match[3], match[2])
    return term


def binding_to_term(cell: Mapping[str, str]) -> str:
    """A cell of a SPARQL JSON result as an N-Triples term, with its datatype or
    language if it is a literal.

    Raises:
        ValueError: If the cell is a blank node, which a later query can't name.
    """
    kind, value = cell["type"], cell["value"]
    if kind == "uri":
        return f"<{value}>"
    if kind in ("literal", "typed-literal"):  # Virtuoso uses the second one.
        return literal_term(value, cell.get("datatype"), cell.get("xml:lang"))
    raise ValueError(
        f"Blank node _:{value} in the graph: blank nodes are not supported, since a "
        "later query can't refer to them. Give the node an IRI."
    )


def short_term(term: str) -> str:
    """Shortens an IRI term (bare or in brackets) to its last path/fragment segment,
    e.g. `<http://FrenchRoyalty.org/child>` -> `child`, and a literal to its text.
    Variables and other terms are returned unchanged. For logs only: two terms can
    share a short form."""
    if term.startswith('"') and (match := LITERAL.fullmatch(term)):
        return unescape(match[1])
    bare = term[1:-1] if term.startswith("<") and term.endswith(">") else term
    if not is_http_iri(bare):
        return term
    return bare.rstrip("/#").rsplit("/", 1)[-1].rsplit("#", 1)[-1]


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
def setup_logging(level: int | str = logging.INFO) -> None:
    """Configures the root logger to output to the console.

    Args:
        level: The logging level to set. Accepts standard logging integers
               (e.g., logging.DEBUG) or strings (e.g., "INFO", "DEBUG").
    """
    if isinstance(level, str):
        level = level.upper()

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(name)-8s | %(levelname)-6s | %(message)s",
        datefmt="%H:%M:%S",
        force=True,
    )

    # Force urllib3 and its connectionpool child to be quiet
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("urllib3.connectionpool").setLevel(logging.WARNING)

    # same to matplotlib
    logging.getLogger("matplotlib.font_manager").setLevel(logging.WARNING)
    logging.getLogger("matplotlib.pyplot").setLevel(logging.WARNING)


# ---------------------------------------------------------------------------
# Database connection
# ---------------------------------------------------------------------------
def create_sparql_client(config: RunConfig) -> SPARQLWrapper:
    """Instantiates a SPARQLWrapper client from a run configuration."""
    return build_sparql_client(
        config.data.get_full_sparql_url(),
        config.db_config.auth_type,
        config.db_config.user,
        config.db_config.password,
    )


def build_sparql_client(
    endpoint_url: str, auth_type: str, user: str | None, password: str | None
) -> SPARQLWrapper:
    """Instantiates a SPARQLWrapper client for `endpoint_url`, with DIGEST or
    BASIC authentication when `auth_type` names one and credentials are given."""
    client = SPARQLWrapper(endpoint_url)
    auth_type = auth_type.upper()

    if auth_type == "DIGEST" and user and password:
        client.setHTTPAuth(DIGEST)
        client.setCredentials(user, password)
    elif auth_type == "BASIC" and user and password:
        client.setHTTPAuth(BASIC)
        client.setCredentials(user, password)

    return client


# ---------------------------------------------------------------------------
# Term mappings (deprecated: they only serve files with bare terms).
# ---------------------------------------------------------------------------
DEFAULT_PREFIXES: dict[str, str] = {
    "type": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
}


def bare_term_error(term: str) -> ValueError:
    """The error for a bare term without a namespace to put it under."""
    return ValueError(
        f"'{term}' is not a full IRI or a literal. Write the term in full in the "
        "file or option it comes from, e.g. <http://example.org/name>. For an older "
        "file of bare terms, set the deprecated graph.namespace or --namespace."
    )


def format_term(
    term: str,
    term_mapping: dict[str, str] | None = None,
) -> str:
    """Returns a term as it is written in a query: an IRI in one set of brackets, a
    literal or a variable unchanged, and a bare term as an IRI under its namespace.

    Raises:
        ValueError: If the term is bare and `term_mapping` has no namespace for it.
    """
    if (
        (term.startswith("<") and term.endswith(">"))
        or term.startswith("?")
        or is_literal(term)
    ):
        return term

    if is_http_iri(term):
        return f"<{term}>"

    if term_mapping is not None:
        namespace = term_mapping.get(term, term_mapping.get("default"))
        if namespace is not None:
            return f"<{namespace}{term}>"

    raise bare_term_error(term)


def format_triple(
    subject: str,
    predicate: str,
    obj: str,
    term_mapping: dict[str, str],
) -> str:
    """Returns triple is in SPARQL format with full terms and a final '.'."""
    subject_str = format_term(subject, term_mapping)
    predicate_str = format_term(predicate, term_mapping)
    object_str = format_term(obj, term_mapping)

    return f"{subject_str} {predicate_str} {object_str} ."


@lru_cache(maxsize=1)
def _warn_namespace_deprecated() -> None:
    """Logs the deprecation of namespaces, once per process."""
    logger.warning(
        "graph.namespace, graph.term_namespaces and --namespace are deprecated: they "
        "guess the IRI of each bare term. Use files with full IRIs instead."
    )


def build_term_mapping(
    term_namespaces: dict[str, str], default_namespace: str | None
) -> dict[str, str]:
    """Builds the bare-term -> namespace mapping used by `format_term`/
    `format_triple`.

    With a (deprecated) `default_namespace`, it holds `DEFAULT_PREFIXES`, overridden
    by `term_namespaces`, plus a "default" fallback namespace. Without one, it only
    holds `term_namespaces`, so any other bare term is an error.
    """
    if default_namespace is None and not term_namespaces:
        return {}
    _warn_namespace_deprecated()
    if default_namespace is None:
        return dict(term_namespaces)
    return {**DEFAULT_PREFIXES, **term_namespaces, "default": default_namespace}


def config_term_mapping(config: RunConfig) -> dict[str, str]:
    """Builds the term mapping of a run config's `graph` section
    (`build_term_mapping` of `graph.term_namespaces` under `graph.namespace`)."""
    return build_term_mapping(config.graph.term_namespaces, config.graph.namespace)


def load_term_mapping(config_file: str | None, namespace: str | None) -> dict[str, str]:
    """Builds the term mapping for the `-f`/`--config-file` and `--namespace`
    options of `cli/convert.py` and `cli/complete.py`:
    the config file's `graph.term_namespaces`, under `namespace` or else the
    config's `graph.namespace`. Only the config's graph section is read, so its
    other sections (e.g. `data.input_dir`, which must exist) aren't checked.
    Empty when neither gives a namespace."""
    term_namespaces: dict[str, str] = {}
    if config_file is not None:
        with resolve_config_path(config_file).open(encoding="utf-8") as f:
            graph = GraphConfig(**json.load(f)["graph"])
        term_namespaces = graph.term_namespaces
        namespace = namespace or graph.namespace
    return build_term_mapping(term_namespaces, namespace)
