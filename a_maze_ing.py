import sys
from typing import Any
from maze import Maze, State
from maze_config import ConfigError, parse_config

from mlx import Mlx

ColorBGRA = tuple[int, int, int, int]
Palette = dict[str, ColorBGRA]

PALETTES: list[Palette] = [
    # Red
    {
        "bg": (34, 24, 26, 255),
        "wall": (95, 95, 210, 255),
        "logo_42": (95, 95, 210, 255),
        "start": (166, 227, 161, 255),
        "end": (243, 139, 168, 255),
        "path": (137, 180, 250, 255),
    },
    # Green
    {
        "bg": (24, 34, 28, 255),
        "wall": (135, 205, 120, 255),
        "logo_42": (135, 205, 120, 255),
        "start": (166, 227, 161, 255),
        "end": (243, 139, 168, 255),
        "path": (220, 190, 110, 255),
    },
    # Blue
    {
        "bg": (26, 28, 42, 255),
        "wall": (225, 150, 95, 255),
        "logo_42": (240, 205, 145, 255),
        "start": (166, 227, 161, 255),
        "end": (140, 140, 235, 255),
        "path": (120, 220, 220, 255),
    },
    # White/Black
    {
        "bg": (24, 24, 26, 255),
        "wall": (222, 224, 228, 255),
        "logo_42": (150, 156, 168, 255),
        "start": (140, 210, 155, 255),
        "end": (140, 140, 230, 255),
        "path": (210, 185, 120, 255),
    },
    # Yellow
    {
        "bg": (34, 32, 22, 255),
        "wall": (90, 205, 230, 255),
        "logo_42": (155, 230, 240, 255),
        "start": (160, 215, 145, 255),
        "end": (165, 125, 225, 255),
        "path": (225, 155, 115, 255),
    },
]


class Renderer:
    def __init__(
            self,
            width: int, height: int,
            title: str,
            wall_t: int = 4,
            palettes: list[Palette] | None = None,
    ) -> None:
        self.width = width
        self.height = height
        self.wall_t = wall_t
        self.palettes: list[Palette] = palettes if palettes else PALETTES
        self.palette_index: int = 0
        self.palette: Palette = dict(self.palettes[1])

        self.mlx = Mlx()
        self.mlx_instance = self.mlx.mlx_init()
        self.window = self.mlx.mlx_new_window(
            self.mlx_instance,
            width,
            height,
            title
        )
        self.img = self.mlx.mlx_new_image(
            self.mlx_instance,
            width,
            height
        )

        data, bpp, size_line, _endian = self.mlx.mlx_get_data_addr(self.img)
        self.buf = (
            memoryview(data).cast("B")
            if not isinstance(data, (bytearray, memoryview))
            else data
        )
        self.bpp = bpp
        self.size_line = size_line
        self.step = bpp // 8

        self.mlx.mlx_hook(self.window, 33, 0, self.close, None)

    def close(self, _args: Any) -> None:
        self.mlx.mlx_destroy_window(self.mlx_instance, self.window)
        self.mlx.mlx_loop_exit(self.mlx_instance)

    def set_colors(self, **updates: ColorBGRA) -> None:
        for key, color in updates.items():
            if key not in self.palette:
                raise KeyError(f"Couleur inconnue dans la palette : {key}")
            self.palette[key] = color

    def set_wall_and_logo_colors(
        self,
        wall: ColorBGRA | None = None,
        logo_42: ColorBGRA | None = None,
    ) -> None:
        updates: dict[str, ColorBGRA] = {}
        if wall is not None:
            updates["wall"] = wall
        if logo_42 is not None:
            updates["logo_42"] = logo_42
        if updates:
            self.set_colors(**updates)

    def set_palette(self, index: int) -> None:
        self.palette_index = index % len(self.palettes)
        self.palette = dict(self.palettes[self.palette_index])

    def pixel_put(self, x: int, y: int, color: ColorBGRA) -> None:
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return
        offset = y * self.size_line + x * self.step
        b, g, r, a = color
        self.buf[offset] = b
        self.buf[offset + 1] = g
        self.buf[offset + 2] = r
        if self.step == 4:
            self.buf[offset + 3] = a

    def fill_rect(
            self,
            x0: int, y0: int,
            w: int, h: int,
            color: ColorBGRA
    ) -> None:
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                self.pixel_put(x, y, color)

    def render(
        self,
        maze: Maze,
    ) -> None:
        p = self.palette
        cell = min(
            (self.width - self.wall_t) // maze.w,
            (self.height - self.wall_t) // maze.h,
        )
        total_w = maze.w * cell + self.wall_t
        total_h = maze.h * cell + self.wall_t

        offset_x = (self.width - total_w) // 2
        offset_y = (self.height - total_h) // 2

        self.fill_rect(0, 0, self.width, self.height, p["bg"])

        pattern = (maze.cells_42 if maze.cells_42 is not None
                   else getattr(maze, "cells_42", set()))
        for x, y in pattern:
            if 0 <= x < maze.w and 0 <= y < maze.h:
                self.fill_rect(
                    offset_x + x * cell + self.wall_t,
                    offset_y + y * cell + self.wall_t,
                    cell - self.wall_t,
                    cell - self.wall_t,
                    p["logo_42"],
                )

        state_colors = {
            State.Start: p["start"],
            State.End: p["end"],
            State.Waypoint: p["path"],
        }
        for y in range(maze.h):
            for x in range(maze.w):
                color = state_colors.get(maze.state[y][x])
                if color is not None:
                    self.fill_rect(
                        offset_x + x * cell + self.wall_t,
                        offset_y + y * cell + self.wall_t,
                        cell - self.wall_t,
                        cell - self.wall_t,
                        color,
                    )

        for y in range(maze.h + 1):
            for x in range(maze.w):
                if maze.rows[y][x]:
                    self.fill_rect(
                        offset_x + x * cell,
                        offset_y + y * cell,
                        cell + self.wall_t,
                        self.wall_t,
                        p["wall"],
                    )

        for y in range(maze.h):
            for x in range(maze.w + 1):
                if maze.cols[x][y]:
                    self.fill_rect(
                        offset_x + x * cell,
                        offset_y + y * cell,
                        self.wall_t,
                        cell + self.wall_t,
                        p["wall"],
                    )

        self.mlx.mlx_put_image_to_window(
            self.mlx_instance,
            self.window,
            self.img,
            0,
            0
        )

    def run(self) -> None:
        self.mlx.mlx_loop(self.mlx_instance)


def on_key(keycode: int, state: tuple[Renderer, Maze]) -> None:
    print(keycode)
    renderer, maze = state
    if keycode in {51, 65459, 34}:
        renderer.set_palette(renderer.palette_index + 1)
        renderer.render(maze)


def main() -> None:
    sys.setrecursionlimit(1000000)

    try:
        cfg = parse_config(["", "config.txt"])
        maze = Maze(cfg)
        maze.pathfind()
        maze.show()
        maze.output("output.txt")

        renderer = Renderer(1000, 1000, "A Maze Ing")
        renderer.mlx.mlx_hook(
            renderer.window,
            2,
            1,
            on_key,
            (renderer, maze),
        )
        renderer.render(maze)
        renderer.run()
    except ConfigError as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
