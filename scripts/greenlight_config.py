"""Repository defaults shared by the three audit commands."""

import argparse
import sys
from pathlib import Path


def add_ignore_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--ignore-rule",
        action="append",
        default=[],
        metavar="RULE",
        help="Ignore a rule ID. Repeat the option or separate IDs with commas.",
    )
    parser.add_argument("--no-config", action="store_true", help="Skip repository ignore rules.")


def _repository_rules(root: Path) -> set[str]:
    path = root / ".greenlight.toml"
    if not path.is_file():
        path = root / "pyproject.toml"
    if not path.is_file():
        return set()
    if path.is_symlink():
        raise ValueError(f"refusing to read symlink {path}")

    if sys.version_info < (3, 11):
        if path.name == "pyproject.toml" and "[tool.greenlight]" not in path.read_text(encoding="utf-8"):
            return set()
        raise ValueError(f"{path}: repository config requires Python 3.11+ or --no-config")

    import tomllib

    try:
        with path.open("rb") as stream:
            config = tomllib.load(stream)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc
    if path.name == "pyproject.toml":
        for key in ("tool", "greenlight"):
            config = config.get(key, {})
            if not isinstance(config, dict):
                raise ValueError(f"{path}: expected a [tool.greenlight] table")
    rules = config.get("ignore_rules", [])
    if not isinstance(rules, list) or not all(isinstance(rule, str) for rule in rules):
        raise ValueError(f"{path}: ignore_rules must be a list of strings")
    return {rule.strip() for rule in rules if rule.strip()}


def ignore_rules(root: Path, args: argparse.Namespace) -> set[str] | None:
    rules = {rule.strip() for group in args.ignore_rule for rule in group.split(",") if rule.strip()}
    if not args.no_config:
        try:
            rules.update(_repository_rules(root if root.is_dir() else root.parent))
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return None
    return rules
