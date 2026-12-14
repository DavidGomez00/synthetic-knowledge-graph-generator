"""Configuration classes for the experiment and preprocessing settings."""

import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, TypeVar

from typing_extensions import Self
from yarl import URL

T = TypeVar("T")


@dataclass
class DataConfig:
    """Configuration for input and output directories."""

    input_dir: Path = Path("data/")

    # Base URL of the database instance
    database_url: URL = URL("http://localhost:8890/")

    # Path/suffix for SPARQL endpoint
    sparql_endpoint: str = "sparql"

    def get_full_sparql_url(self) -> str:
        """Returns the full SPARQL endpoint for SPARQLWrapper."""
        return str(self.database_url / self.sparql_endpoint)

    def __post_init__(self) -> None:
        """Validate input and create output directories."""
        self.input_dir = Path(self.input_dir)
        self.database_url = URL(self.database_url)

        self._validate_path(self.input_dir, "input_dir")

    @staticmethod
    def _validate_path(path: Path, field_name: str) -> None:
        """Check whether a path is valid."""
        if not path.exists():
            raise FileNotFoundError(
                f"Configuration Error: The {field_name} does not exist at {path}"
            )
        if not path.is_dir():
            raise NotADirectoryError(
                f"Configuration Error: {field_name} at {path} is not a directory."
            )


@dataclass(frozen=True)
class DatabaseAuthConfig:
    """Database authentication and batching settings."""

    user: str | None = "dba"
    password: str | None = "dba"

    # Supported: "DIGEST" (Virtuoso default), "BASIC" (GraphDB default), or "NONE"
    auth_type: Literal["DIGEST", "BASIC", "NONE"] = "DIGEST"
    chunk_size: int = 5000


# An absolute IRI without brackets: a scheme, then none of the characters that
# N-Triples and SPARQL forbid in an IRI.
_ABSOLUTE_IRI = re.compile(r"[A-Za-z][A-Za-z0-9+.\-]*:[^\x00-\x20<>\"{}|^`\\]+")


def is_absolute_iri(text: str) -> bool:
    """Whether `text` is an absolute IRI, written without brackets."""
    return _ABSOLUTE_IRI.fullmatch(text) is not None


@dataclass(frozen=True)
class GraphConfig:
    """Knowledge Graph settings: file locations, and the names of the named graphs
    (see "Graph layout" in docs/architecture.md).

    Graph names are given, never derived from other settings. A command whose flags
    name a graph uses that one instead of the config's. The pipeline keeps two working
    graphs below the synthetic graph:

        <synthetic_graph>/edb     the generated initial facts (`initial_facts_iri`)
        <synthetic_graph>/filled  a copy of the synthetic graph plus the triples that
                                  the optional fill step adds (`--fill` in
                                  `cli/main.py`, `filled_iri`)

    Attributes:
        name: Human-readable name for the graph/experiment.
        triple_file: Filename (relative to `data.input_dir`) of the base graph, an
            .nt or .tsv file, consumed by `cli/graph.py upload`.
        base_graph: IRI of the named graph holding the source graph.
        synthetic_graph: IRI of the named graph the pipeline writes the synthetic
            graph to. Runs with the same one replace each other's graph.
        namespace: Deprecated: write full IRIs in the triples and rules files.
            Namespace that bare terms are put under. Without it, a bare term is an
            error.
        term_namespaces: Deprecated with `namespace`. Bare-term -> namespace
            overrides (see `utils.build_term_mapping`).

    Raises:
        ValueError: If `base_graph` or `synthetic_graph` isn't an absolute IRI.
    """

    name: str
    triple_file: str
    base_graph: str | None = None
    synthetic_graph: str | None = None
    namespace: str | None = None
    term_namespaces: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Checks the graph names."""
        for key in ("base_graph", "synthetic_graph"):
            value = getattr(self, key)
            if value is not None and not is_absolute_iri(value):
                raise ValueError(
                    f"Configuration Error: graph.{key} must be an absolute IRI "
                    f"without brackets, got '{value}'."
                )

    def require_base_graph(self, override: str | None = None) -> str:
        """The base graph's IRI: `override` (a command's flag), or `base_graph`."""
        return self._require("base_graph", override)

    def require_synthetic_graph(self, override: str | None = None) -> str:
        """The synthetic graph's IRI: `override` (a command's flag), or
        `synthetic_graph`."""
        return self._require("synthetic_graph", override)

    def _require(self, key: str, override: str | None) -> str:
        iri: str | None = override.strip("<>") if override else getattr(self, key)
        if iri is None:
            raise ValueError(
                f"No graph given: set graph.{key} in the config file, or pass the "
                "graph's IRI on the command line."
            )
        if not is_absolute_iri(iri):
            raise ValueError(f"The graph name must be an absolute IRI, got '{iri}'.")
        return iri

    @staticmethod
    def initial_facts_iri(synthetic_iri: str) -> str:
        """Named-graph IRI of F0 of a run whose synthetic graph is
        `synthetic_iri`."""
        return f"{synthetic_iri}/edb"

    @staticmethod
    def filled_iri(synthetic_iri: str) -> str:
        """Named-graph IRI of the filled copy of the synthetic graph
        `synthetic_iri`."""
        return f"{synthetic_iri}/filled"


@dataclass(frozen=True)
class RulesConfig:
    """Settings for loading and filtering the Horn rule set.

    Attributes:
        rules_file: Filename (relative to `data.input_dir`) of the rules CSV,
            parsed by `core.rules.parse_rule_set`.
        pca_threshold: Minimum PCA confidence a rule must have to be kept, or
            None (the default) to keep the complete rules, PCA confidence >=
            `core.rules.COMPLETE_CONFIDENCE` (1), instead.
            `core.rules.parse_rule_set` drops every rule below the threshold
            or missing the confidence it filters on, so only the remaining
            rules flow into initial-fact generation and completion. A kept rule with
            PCA confidence below 1 is partial (`HornRule.is_complete`): initial-fact
            generation builds round(PCA confidence x support) of its groundings with
            their head, after the complete rules, and completion doesn't apply it.
            Overridable per run with `--pca-conf` on the CLI.
    """

    rules_file: str
    pca_threshold: float | None = None


@dataclass(frozen=True)
class LoggingConfig:
    """Logging settings for an experiment run.

    Attributes:
        level: Root logger level, as an int (e.g. `logging.DEBUG`) or a level
            name string (e.g. `"DEBUG"`). Passed to `utils.setup_logging`.
    """

    level: int | str = logging.INFO


@dataclass
class RunConfig:
    """Master configuration object for the experiment run."""

    graph: GraphConfig
    rules: RulesConfig
    db_config: DatabaseAuthConfig = field(default_factory=DatabaseAuthConfig)
    data: DataConfig = field(default_factory=DataConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    @classmethod
    def from_json(cls, json_path: Path | str) -> Self:
        """Loads a RunConfig from a JSON file."""

        def load_section(section_cls: type[T], key: str, required: bool = False) -> T:
            """Builds a config dataclass from a JSON section.

            Args:
                section_cls: The dataclass to construct from the section.
                key: The JSON key to fetch the section from.
                required: If True, raises a KeyError if the section is missing.

            Raises:
                KeyError: If a required section is missing from the JSON.
                ValueError: If the section exists but is not a JSON object
                    (mapping), or its fields don't match `section_cls`'s
                    constructor (missing or unexpected fields).
            """
            if key not in data:
                if required:
                    raise KeyError(
                        f"Configuration Error: Missing mandatory section {key}"
                    )
                section = {}
            else:
                section = data[key]
                if not isinstance(section, dict):
                    raise ValueError(
                        f"Configuration Error: Expected '{key}' to be a mapping, "
                        f"got {type(section).__name__}"
                    )

            try:
                return section_cls(**section)
            except TypeError as e:
                raise ValueError(
                    f"Configuration Error: Invalid '{key}' section: {e}"
                ) from e

        # Read JSON contents
        json_path = Path(json_path)

        with open(json_path, encoding="utf-8") as f:
            data: dict[str, Any] = json.load(f)

        db_config = load_section(DatabaseAuthConfig, "db_config", required=True)
        graph_config = load_section(GraphConfig, "graph", required=True)
        rules_config = load_section(RulesConfig, "rules", required=True)
        data_config = load_section(DataConfig, "data", required=True)
        logging_config = load_section(LoggingConfig, "logging")

        return cls(
            data=data_config,
            graph=graph_config,
            rules=rules_config,
            logging=logging_config,
            db_config=db_config,
        )
