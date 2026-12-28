import sys
from maze import Maze
from maze_config import ConfigError, parse_config
from mlx import Mlx


def quit2(args: object) -> int:
    mlx, mlx_instance, window = args
    mlx.mlx_destroy_window(mlx_instance, window)
    mlx.mlx_loop_exit(mlx_instance)


def main() -> None:
    try:
        mlx = Mlx()
        mlx_instance = mlx.mlx_init()
        window = mlx.mlx_new_window(mlx_instance, 600, 600, "A maze ing")

        cfg = parse_config(["", "config.txt"])
        maze = Maze(cfg)
        maze.pathfind()
        maze.show()

        mlx.mlx_hook(window, 33, 0, quit2, (mlx, mlx_instance, window))
        mlx.mlx_loop(mlx_instance)
    except ConfigError as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
