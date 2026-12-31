import sys
from typing import Any
from maze import Maze, Direction
from maze_config import ConfigError, parse_config, random_seed

from mlx import Mlx

type ColorBGRA = tuple[int, int, int, int]
type Palette = dict[str, ColorBGRA]
type Rect = tuple[int, int, int, int]
type Tiles = dict[Any, Rect]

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

TILES: Tiles = {
    # Intersections
    frozenset({Direction.N}): (0, 128, 64, 64),
    frozenset({Direction.E}): (128, 0, 64, 64),
    frozenset({Direction.N, Direction.E}): (64, 128, 64, 64),
    frozenset({Direction.S}): (0, 64, 64, 64),
    frozenset({Direction.N, Direction.S}): (0, 0, 64, 64),
    frozenset({Direction.E, Direction.S}): (64, 64, 64, 64),
    frozenset({Direction.N, Direction.E, Direction.S}): (192, 64, 64, 64),
    frozenset({Direction.W}): (192, 0, 64, 64),
    frozenset({Direction.N, Direction.W}): (128, 128, 64, 64),
    frozenset({Direction.E, Direction.W}): (64, 0, 64, 64),
    frozenset({Direction.N, Direction.E, Direction.W}): (0, 192, 64, 64),
    frozenset({Direction.S, Direction.W}): (128, 64, 64, 64),
    frozenset({Direction.N, Direction.S, Direction.W}): (192, 128, 64, 64),
    frozenset({Direction.E, Direction.S, Direction.W}): (64, 192, 64, 64),
    frozenset({Direction.N, Direction.E, Direction.S, Direction.W}): (128, 192, 64, 64),

    # Walls
    "row": (64, 0, 64, 64),
    "column": (0, 0, 64, 64),

    "start": (320, 0, 64, 64),
    "path": (512, 64, 64, 64),
    "finish": (512, 0, 64, 64),

    # Cell states
#     State.Start: (320, 0, 64, 64),
#     State.Waypoint: (512, 64, 64, 64),
#     State.End: (512, 0, 64, 64),
#     State.Empty: (192, 192, 64, 64),
}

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
        self.atlas = Sprite(
            "resources/atlas.xpm", self.mlx, self.mlx_instance, TILES)

        self.mlx.mlx_hook(self.window, 33, 0, self.close, None)

    def close(self, _args: Any) -> None:
        self.atlas.close(self.mlx, self.mlx_instance)
        self.mlx.mlx_destroy_window(self.mlx_instance, self.window)
        self.mlx.mlx_loop_exit(self.mlx_instance)

        if self.img is not None:
            self.mlx.mlx_destroy_image(self.mlx_instance, self.img)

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
        b, g, r, a = color
        if x < 0 or y < 0 or x >= self.width or y >= self.height or a == 0:
            return

        offset = y * self.size_line + x * self.step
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
        atlas = self.atlas
        num_w = (maze.w * 2) + 1
        num_h = (maze.h * 2) + 1

        def coords(x: int, y: int) -> tuple[int, int]:
            ux = self.width / num_w
            uy = self.height / num_h

            x0, y0 = 0, 0
            unit = min(ux, uy)
            # Offset in the smallest axis by empty space / 2 to center the maze
            if ux > uy:
                x0 = ((num_h * unit) - (num_w * unit)) / 2
            if ux < uy:
                y0 = ((num_w * unit) - (num_h * unit)) / 2

            return int(x0 + x * unit), int(y0 + y * unit)

        def rect(x: int, y: int) -> Rect:
            x0, y0 = coords(x, y)
            x1, y1 = coords(x + 1, y + 1)
            return x0, y0, x1 - x0, y1 - y0

        self.fill_rect(0, 0, self.width, self.height, PALETTES[0]["bg"])

        # Draw intersections
        for j in range(maze.h + 1):
            for i in range(maze.w + 1):
                intersection = maze.get_intersection(i, j)
                if intersection:
                    atlas.draw_tile(self, intersection, rect(i * 2, j * 2))

        # Draw rows
        for j in range(maze.h + 1):
            for i in range(maze.w):
                if not maze.rows[j][i]:
                    continue
                atlas.draw_tile(self, "row", rect(i * 2 + 1, j * 2))

        # Draw columns
        for j in range(maze.h):
            for i in range(maze.w + 1):
                if not maze.cols[i][j]:
                    continue
                atlas.draw_tile(self, "column", rect(i * 2, j * 2 + 1))


        atlas.draw_tile(
            self, "start", rect(maze.start[0] * 2 + 1, maze.start[1] * 2 + 1))
        atlas.draw_tile(
            self, "finish", rect(maze.finish[0] * 2 + 1, maze.finish[1] * 2 + 1))

        path = maze.solution()
        for (x, y) in path:
            atlas.draw_tile(self, "path", rect(x * 2 + 1, y * 2 + 1))
            

        
        # # Draw cell state
        # for j in range(maze.h):
        #     for i in range(maze.w):
        #         atlas.draw_tile(self, maze.state[j][i], rect(i * 2 + 1, j * 2 + 1))

        self.mlx.mlx_put_image_to_window(
            self.mlx_instance,
            self.window,
            self.img,
            0,
            0
        )

    def run(self) -> None:
        self.mlx.mlx_loop(self.mlx_instance)


class Sprite:
    def __init__(self, pathname: str, mlx: Mlx, mlx_instance: Any, tiles: Tiles = dict()) -> None:
        self.img, self.w, self.h = \
            mlx.mlx_xpm_file_to_image(mlx_instance, pathname)
        if self.img is None:
            raise Exception(f"Cannot read image: {pathname}")

        self.data, self.bpp, self.size_line, _ = \
            mlx.mlx_get_data_addr(self.img)
        self.buf = (
            memoryview(self.data).cast("B")
            if not isinstance(self.data, (bytearray, memoryview))
            else self.data
        )

        self.tiles = tiles

    def close(self, mlx: Mlx, mlx_instance: Any) -> None:
        if self.img is not None:
            mlx.mlx_destroy_image(mlx_instance, self.img)

    def draw(self, renderer: Renderer, src: Rect, dst: Rect) -> None:
        x0, y0, w0, h0 = dst
        x1, y1, w1, h1 = src

        for y in range(h0):
            for x in range(w0):
                cx = x1 + x * w1 // w0
                cy = y1 + y * h1 // h0
                if cx < 0 or cy < 0 or cx >= self.w or cy >= self.h:
                    continue

                offset = cy * self.size_line + cx * (self.bpp // 8)
                b, g, r, a = self.buf[offset:][:4]
                if a != 0:
                    renderer.pixel_put(x0 + x, y0 + y, (b, g, r, a))

    def draw_tile(self, renderer: Renderer, key: Any, dst: Rect) -> None:
        self.draw(renderer, self.tiles[key], dst)

def on_key(keycode: int, state: tuple[Renderer, Maze, MazeConfig]) -> None:
    print(keycode)
    renderer, maze, cfg = state
    if keycode in {51, 65459, 34}:
        renderer.set_palette(renderer.palette_index + 1)
        renderer.render(maze)
    # if keycode in {114}:
    #     cfg.seed = random_seed()
    #     maze = Maze(cfg)
        # renderer.render(maze)
    if keycode in {65307}:
        renderer.close(None)

def main() -> None:
    sys.setrecursionlimit(1000000)

    try:
        cfg = parse_config(["", "config.txt"])
        maze = Maze(cfg)
        maze.generate()

        renderer = Renderer(1200, 1200, "A Maze Ing")
        renderer.mlx.mlx_hook(
            renderer.window,
            2,
            1,
            on_key,
            (renderer, maze, cfg),
        )
        renderer.render(maze)
        renderer.run()
    except ConfigError as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
