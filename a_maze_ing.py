import sys
from typing import Any
from maze import Maze, State
from maze_config import ConfigError, parse_config
from mlx import Mlx


def quit2(args: tuple[Any, Any, Any]) -> None:
    mlx, mlx_instance, window = args
    mlx.mlx_destroy_window(mlx_instance, window)
    mlx.mlx_loop_exit(mlx_instance)


def pixel_put(
    buf: Any,
    x: int, y: int,
    color_bgra: tuple[int, int, int, int],
    bpp: int,
    size_line: int,
    width: int,
    height: int,
) -> None:
    if x < 0 or y < 0 or x >= width or y >= height:
        return
    step = bpp // 8
    offset = y * size_line + x * step
    b, g, r, a = color_bgra
    buf[offset] = b
    buf[offset+1] = g
    buf[offset+2] = r
    if step == 4:
        buf[offset + 3] = a


def fill_rect(
    buf: Any,
    x0: int, y0: int,
    w: int, h: int,
    bg: tuple[int, int, int, int],
    bpp: int,
    size_line: int,
    img_w: int, img_h: int,
) -> None:
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            pixel_put(buf, x, y, bg, bpp, size_line, img_w, img_h)


def draw_maze(
    buf: Any,
    maze: Maze,
    bpp: int,
    size_line: int,
    img_w: int,
    img_h: int,
) -> None:
    bg = (30, 30, 46, 255)
    wall = (205, 214, 244, 255)
    start = (166, 227, 161, 255)
    end = (243, 139, 168, 255)
    path = (137, 180, 250, 255)

    wall_t = 4
    cell = min((img_w - wall_t) // maze.w, (img_h - wall_t) // maze.h)
    total_w = maze.w * cell + wall_t
    total_h = maze.h * cell + wall_t

    fill_rect(buf, 0, 0, img_w, img_h, bg, bpp, size_line, img_w, img_h)

    for y in range(maze.h):
        for x in range(maze.w):
            st = maze.state[y][x]
            color = None
            if st == State.Start:
                color = start
            elif st == State.End:
                color = end
            elif st == State.Waypoint:
                color = path
            if color is not None:
                fill_rect(
                    buf,
                    x * cell + wall_t,
                    y * cell + wall_t,
                    cell - wall_t,
                    cell - wall_t,
                    color,
                    bpp,
                    size_line,
                    img_w,
                    img_h
                )

    for y in range(maze.h + 1):
        for x in range(maze.w):
            if maze.rows[y][x]:
                fill_rect(
                    buf,
                    x * cell,
                    y * cell,
                    cell + wall_t,
                    wall_t,
                    wall,
                    bpp,
                    size_line,
                    img_w,
                    img_h
                )

    for y in range(maze.h):
        for x in range(maze.w + 1):
            if maze.cols[x][y]:
                fill_rect(
                    buf,
                    x * cell,
                    y * cell,
                    wall_t,
                    cell + wall_t,
                    wall,
                    bpp,
                    size_line,
                    img_w,
                    img_h
                )


def main() -> None:
    sys.setrecursionlimit(1000000)

    try:
        cfg = parse_config(["", "config.txt"])
        maze = Maze(cfg)
        maze.pathfind()
        maze.show()

        mlx = Mlx()
        mlx_instance = mlx.mlx_init()
        width, height = 1024, 1024
        window = mlx.mlx_new_window(mlx_instance, width, height, "A Maze Ing")

        img = mlx.mlx_new_image(mlx_instance, width,  height)
        data, bpp, size_line, endian = mlx.mlx_get_data_addr(img)
        buf = memoryview(data).cast("B") if not isinstance(data, (bytearray, memoryview)) else data

        draw_maze(buf, maze, bpp, size_line, width, height)

        mlx.mlx_put_image_to_window(mlx_instance, window, img, 0, 0)
        mlx.mlx_hook(window, 33, 0, quit2, (mlx, mlx_instance, window))
        mlx.mlx_loop(mlx_instance)
    except ConfigError as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
