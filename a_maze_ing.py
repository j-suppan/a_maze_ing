import sys
from maze import Maze
from maze_config import ConfigError, parse_config


def main() -> None:
    try:
        cfg = parse_config(["", "config.txt"])
        maze = Maze(cfg)
        maze.pathfind()
        maze.show()
    except ConfigError as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
