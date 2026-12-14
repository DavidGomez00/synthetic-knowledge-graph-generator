"""Completes a graph with a rule set: copies a base graph (a graph IRI, or a
.nt/.tsv file loaded directly) into the complete graph (default: the config's
base graph, `graph.base_graph`), then applies every rule to it until a pass
adds nothing (`engine.completion.complete_graph`). If the base graph is the
complete graph, it is completed in place without being copied.

Only rules with std confidence 1 are applied, unless `--pca-conf` is given: then
the rules with at least that PCA confidence are applied instead. The config's
base graph is only completed with std confidence 1 rules, so `--pca-conf` is
refused when the complete graph is the config's base graph.

Settings come from flags, from a config file (`-f`), or from both, in which case
the flags win. Without a config file the source, rules file and complete graph are
required, and the database connection falls back to the
`DataConfig`/`DatabaseAuthConfig` defaults."""

import argparse
import logging
from pathlib import Path

from SPARQLWrapper import SPARQLWrapper
from yarl import URL

from skgg.cli.common import (
    add_config_args,
    add_iri_arg,
    add_namespace_arg,
    load_config,
)
from skgg.core.config import DatabaseAuthConfig, DataConfig
from skgg.core.queries import get_triple_count
from skgg.core.rules import DEFAULT_STD_THRESHOLD, HornRule, parse_rule_set
from skgg.core.utils import build_sparql_client, load_term_mapping, setup_logging
from skgg.engine.completion import complete_graph

logger = logging.getLogger(__name__)

TRIPLE_FILE_SUFFIXES = (".nt", ".tsv")


def complete(
    client: SPARQLWrapper,
    rules: dict[str, HornRule],
    term_mapping: dict[str, str],
    source: str,
    complete_iri: str,
    chunk_size: int,
) -> int:
    """Overwrites `complete_iri` with `source` (a graph IRI or a .nt/.tsv file)
    completed with `rules`, applying them until a pass adds nothing. If `source`
    is `complete_iri`, the graph is not copied and only the derived triples are
    added to it.

    Returns:
        The number of triples the rules added.
    """
    added = complete_graph(
        client=client,
        rules=rules,
        term_mapping=term_mapping,
        source=source,
        target_iri=complete_iri,
        chunk_size=chunk_size,
        label="complete",
    )
    total = get_triple_count(client, complete_iri)
    if source == complete_iri:
        logger.info(
            "Completed <%s> in place: %d existing triples + %d derived = %d triples.",
            complete_iri,
            total - added,
            added,
            total,
        )
    else:
        logger.info(
            "Completed %s into <%s>: %d source triples + %d derived = %d triples.",
            source,
            complete_iri,
            total - added,
            added,
            total,
        )
    return added


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Complete a graph (a graph IRI or a .nt/.tsv file) with a rule "
        "set into --complete-iri, applying every rule until a pass adds nothing. "
        "If the source is --complete-iri, it is completed in place. "
        "Flags override the config file's values."
    )
    add_config_args(parser, required=False, config_help="Supplies every setting below.")
    parser.add_argument(
        "--source",
        default=None,
        help="Base graph: a graph IRI or a .nt/.tsv file, loaded directly into "
        "--complete-iri (defaults to the config's base graph, e.g. "
        "http://FrenchRoyalty.org/base).",
    )
    add_iri_arg(
        parser,
        "complete",
        "Graph IRI the completed graph is written to (defaults to the config's "
        "graph.base_graph). If it is the source graph, the source is completed in "
        "place; otherwise its contents are replaced by the source.",
    )
    parser.add_argument(
        "--rules-file",
        type=Path,
        default=None,
        help="Rules CSV, used as given (defaults to the config's data.input_dir / "
        "rules.rules_file).",
    )
    parser.add_argument(
        "--pca-conf",
        type=float,
        default=None,
        help="Apply the rules with at least this PCA confidence instead of the "
        "default, the rules with std confidence 1. The config's "
        "rules.pca_threshold is not used. Refused when --complete-iri is the "
        "config's base graph, which is only completed with std confidence 1 rules.",
    )
    add_namespace_arg(parser)
    parser.add_argument(
        "--database-url",
        default=None,
        help=f"Database base URL (config: data.database_url; default "
        f"{DataConfig.database_url}).",
    )
    parser.add_argument(
        "--sparql-endpoint",
        default=None,
        help="SPARQL endpoint path under --database-url, e.g. "
        "repositories/FrenchRoyalty "
        f"(config: data.sparql_endpoint; default {DataConfig.sparql_endpoint}).",
    )
    parser.add_argument(
        "--auth-type",
        choices=["DIGEST", "BASIC", "NONE"],
        default=None,
        help="DIGEST for Virtuoso, BASIC for GraphDB (config: db_config.auth_type; "
        f"default {DatabaseAuthConfig.auth_type}).",
    )
    parser.add_argument(
        "--user", default=None, help="Database user (config: db_config.user)."
    )
    parser.add_argument(
        "--password",
        default=None,
        help="Database password (config: db_config.password).",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    config = load_config(args) if args.config_file is not None else None
    if config is None:
        setup_logging(level=args.log_level or logging.INFO)

    base_iri = config.graph.base_graph if config else None
    source: str | None = args.source or base_iri
    complete_iri: str | None = args.complete_iri or base_iri
    rules_file: Path | None = args.rules_file or (
        config.data.input_dir / config.rules.rules_file if config else None
    )
    term_mapping = load_term_mapping(args.config_file, args.namespace)

    no_graph = "is required without a config file that sets graph.base_graph"
    if source is None:
        parser.error(f"--source {no_graph}.")
    if complete_iri is None:
        parser.error(f"--complete-iri {no_graph}.")
    if rules_file is None:
        parser.error("--rules-file is required without -f/--config-file.")

    if source.lower().endswith(TRIPLE_FILE_SUFFIXES) and not Path(source).is_file():
        parser.error(f"source file {source} does not exist.")
    complete_iri = complete_iri.strip("<>")
    if args.pca_conf is not None and complete_iri == base_iri:
        parser.error(
            f"the base graph <{complete_iri}> is only completed with std confidence "
            "1 rules; drop --pca-conf, or pass --complete-iri to write a PCA "
            "completion to another graph."
        )
    if source.strip("<>") == complete_iri:
        # Same graph: complete_graph then skips the copy and only adds triples.
        source = complete_iri
    if not rules_file.is_file():
        parser.error(f"rules file {rules_file} does not exist.")

    data = config.data if config else None
    auth = config.db_config if config else DatabaseAuthConfig()
    database_url = args.database_url or (
        data.database_url if data else DataConfig.database_url
    )
    sparql_endpoint = args.sparql_endpoint or (
        data.sparql_endpoint if data else DataConfig.sparql_endpoint
    )
    client = build_sparql_client(
        str(URL(str(database_url)) / sparql_endpoint),
        args.auth_type or auth.auth_type,
        args.user if args.user is not None else auth.user,
        args.password if args.password is not None else auth.password,
    )

    if args.pca_conf is not None:
        rules = parse_rule_set(rules_file, term_mapping, pca_threshold=args.pca_conf)
    else:
        rules = parse_rule_set(
            rules_file, term_mapping, std_threshold=DEFAULT_STD_THRESHOLD
        )
    complete(
        client,
        rules,
        term_mapping,
        source,
        complete_iri,
        auth.chunk_size,
    )


if __name__ == "__main__":
    main()
