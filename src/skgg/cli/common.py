"""Command-line helpers shared by the `cli/` scripts that read a run config: the
`-f`/`--config-file` and `--log-level` options, the options that name a graph, and
loading the config they name. Not a script itself."""

import argparse

from skgg.core.config import RunConfig
from skgg.core.utils import resolve_config_path, setup_logging


def add_config_args(
    parser: argparse.ArgumentParser, required: bool = True, config_help: str = ""
) -> None:
    """Adds `-f`/`--config-file` and `--log-level` to `parser`. `config_help` is
    appended to the help text of `-f`."""
    config_file_help = (
        "Config file under configurations/ (e.g. french_royalty), or a path to "
        "one. The .json extension is optional."
    )
    parser.add_argument(
        "-f",
        "--config-file",
        required=required,
        default=None,
        help=f"{config_file_help} {config_help}".rstrip(),
    )
    parser.add_argument(
        "--log-level",
        default=None,
        help="Logging level (e.g. DEBUG, INFO, WARNING), overriding the config "
        "file's logging.level.",
    )


def add_iri_arg(parser: argparse.ArgumentParser, name: str, help_text: str) -> None:
    """Adds `--<name>-iri`, stored as `<name>_iri`. The flag's name until
    2026-12-13, `--<name>-uri`, still works but isn't listed in the help."""
    dest = f"{name}_iri"
    parser.add_argument(f"--{name}-iri", dest=dest, default=None, help=help_text)
    parser.add_argument(
        f"--{name}-uri", dest=dest, default=argparse.SUPPRESS, help=argparse.SUPPRESS
    )


def add_namespace_arg(parser: argparse.ArgumentParser) -> None:
    """Adds the deprecated `--namespace`."""
    parser.add_argument(
        "--namespace",
        default=None,
        help="Deprecated: use files with full IRIs. Namespace that bare terms are put "
        "under (overrides the config's graph.namespace). Without either, a bare term "
        "is an error.",
    )


def load_config(args: argparse.Namespace) -> RunConfig:
    """Loads the config named by `args.config_file` and sets up logging at
    `args.log_level`, or else at the config's `logging.level`."""
    config = RunConfig.from_json(resolve_config_path(args.config_file))
    setup_logging(
        level=args.log_level if args.log_level is not None else config.logging.level
    )
    return config
