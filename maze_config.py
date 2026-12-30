import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
import random

CONFIG_KEYS = [
    "WIDTH", "HEIGHT",
    "ENTRY", "EXIT",
    "OUTPUT_FILE", "PERFECT",
    "SEED"
]

REQUIRED_CONFIG_KEYS = [
    "WIDTH", "HEIGHT",
    "ENTRY", "EXIT",
    "OUTPUT_FILE", "PERFECT"
]

PATTERN_42: tuple[str, ...] = (
    "#...###",
    "#.....#",
    "###.###",
    "..#.#..",
    "..#.###",
)


class ConfigError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)


@dataclass
class MazeConfig:
    """Configuration validée et typée du labyrinthe."""

    width: int
    height: int
    entry: tuple[int, int]
    exit: tuple[int, int]
    output_file: str
    perfect: bool
    seed: int
    cells_42: set[tuple[int, int]]


def _validate_cli_args(argv: list[str]) -> str:
    if len(argv) < 2:
        raise ConfigError("A .txt configuration file is required")

    if len(argv) > 2:
        raise ConfigError("Too many arguments")

    if not argv[1].endswith(".txt"):
        raise ConfigError("The config file must be a .txt file")

    return argv[1]


def _read_config_lines(filepath: str) -> list[str]:
    lines: list[str] = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                lines.append(line.rstrip("\n"))
    except (OSError, UnicodeDecodeError) as e:
        raise ConfigError(
            "Error while attempting to read the configuration file"
        ) from e
    return lines


def _parse_key_value_line(line: str, line_no: int) -> tuple[str, str] | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return None
    if "=" not in stripped:
        raise ConfigError(f"Missing \"=\" at line {line_no}")
    raw_key, raw_value = stripped.split("=", 1)
    key = raw_key.strip()
    value = raw_value.strip()
    if not key:
        raise ConfigError(f"Empty key at line {line_no}")
    return key, value


def _collect_raw_config(lines: list[str]) -> dict[str, str]:
    raw_config: dict[str, str] = {}
    for line_no, line in enumerate(lines, start=1):
        parsed = _parse_key_value_line(line, line_no)
        if parsed is None:
            continue
        key, value = parsed
        if key in CONFIG_KEYS:
            raw_config[key] = value
    return raw_config


def _check_required_keys(
        raw_config: dict[str, str],
        required_keys: Iterable[str]
) -> None:
    missing_keys = [key for key in required_keys if key not in raw_config]
    if missing_keys:
        raise ConfigError(f"Missing required keys: {', '.join(missing_keys)}")


def _parse_dimension(
        raw_value: str,
        key_name: str,
        min_value: int = 2,
        max_value: int | None = None
) -> int:
    cleaned = raw_value.strip()
    if not cleaned:
        raise ConfigError(f"{key_name} cannot be empty")
    try:
        value = int(cleaned)
    except ValueError as e:
        raise ConfigError(
            f"{key_name} must be an integer, got '{raw_value}'"
        ) from e

    if value < min_value:
        raise ConfigError(
            f"{key_name} must be at least {min_value}, got {value}"
        )
    if max_value is not None and value > max_value:
        raise ConfigError(
            f"{key_name} must be at most {max_value}, got {value}"
        )
    return value


def _parse_coords(
        raw_value: str,
        key_name: str,
        width: int,
        height: int
) -> tuple[int, int]:
    parts = raw_value.split(",")
    if len(parts) != 2:
        raise ConfigError(
            f"{key_name} must be formatted as 'x,y', got '{raw_value}'"
        )

    raw_x = parts[0].strip()
    raw_y = parts[1].strip()
    if not raw_x or not raw_y:
        raise ConfigError(
            f"{key_name} coordinates cannot be empty, got '{raw_value}'"
        )

    try:
        x = int(raw_x)
        y = int(raw_y)
    except ValueError as e:
        raise ConfigError(
            f"{key_name} coordinates must be integers, got '{raw_value}'"
        ) from e

    if not (0 <= x < width and 0 <= y < height):
        raise ConfigError(
            f"{key_name} ({x},{y}) is out of bounds for size {width}x{height}"
        )

    return (x, y)


def _parse_bool(raw_value: str, key_name: str) -> bool:
    cleaned = raw_value.strip()
    if not cleaned:
        raise ConfigError(f"{key_name} cannot be empty")
    if cleaned == "True":
        return True
    if cleaned == "False":
        return False
    raise ConfigError(
        f"{key_name} must be 'True' or 'False', got '{raw_value}'"
    )


def _parse_output_file(raw_value: str, config_path: str) -> str:
    cleaned = raw_value.strip()
    if not cleaned:
        raise ConfigError("OUTPUT_FILE cannot be empty")

    output_path = Path(cleaned)
    resolved_output = output_path.resolve()
    resolved_config = Path(config_path).resolve()

    if resolved_output == resolved_config:
        raise ConfigError(
            "OUTPUT_FILE cannot be the same as the configuration file"
        )
    if resolved_output.exists() and resolved_output.is_dir():
        raise ConfigError(
            f"OUTPUT_FILE cannot be a directory, got '{raw_value}'"
        )

    return cleaned


def random_seed() -> int:
    return random.randint(0, 2**31 - 1)


def _parse_seed(raw_value: str | None) -> int:
    if raw_value is None:
        return random_seed()

    cleaned = raw_value.strip()
    if not cleaned:
        raise ConfigError("SEED cannot be empty when provided")

    try:
        return int(cleaned)
    except ValueError as e:
        raise ConfigError(
            f"SEED must be an integer, got '{raw_value}'"
        ) from e


def get_42_cells(width: int, height: int) -> set[tuple[int, int]]:
    pattern_height = len(PATTERN_42)
    pattern_width = len(PATTERN_42[0])
    if width < pattern_width or height < pattern_height:
        return set()

    offset_x = (width - pattern_width) // 2
    offset_y = (height - pattern_height) // 2

    cells: set[tuple[int, int]] = set()
    for row, line in enumerate(PATTERN_42):
        for col, char in enumerate(line):
            if char == "#":
                cells.add((offset_x + col, offset_y + row))
    return cells


def parse_config(argv: list[str]) -> MazeConfig:
    config_path = _validate_cli_args(argv)
    lines = _read_config_lines(config_path)
    raw_config = _collect_raw_config(lines)
    _check_required_keys(raw_config, REQUIRED_CONFIG_KEYS)

    width = _parse_dimension(raw_config["WIDTH"], "WIDTH", 2)
    height = _parse_dimension(raw_config["HEIGHT"], "HEIGHT", 2)
    entry = _parse_coords(raw_config["ENTRY"], "ENTRY", width, height)
    exit_coords = _parse_coords(raw_config["EXIT"], "EXIT", width, height)
    if entry == exit_coords:
        raise ConfigError("ENTRY and EXIT cannot be equal")
    cells_42 = get_42_cells(width, height)
    if not cells_42:
        print("The maze is too small for the 42 logo.", file=sys.stderr)
    if entry in cells_42 or exit_coords in cells_42:
        raise ConfigError("The entry and exit cannot be on the 42 logo.")
    perfect = _parse_bool(raw_config["PERFECT"], "PERFECT")
    output_file = _parse_output_file(raw_config["OUTPUT_FILE"], config_path)
    seed = _parse_seed(raw_config.get("SEED"))

    return MazeConfig(
        width, height,
        entry, exit_coords,
        output_file, perfect,
        seed,
        cells_42
    )
