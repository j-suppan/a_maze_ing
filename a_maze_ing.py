import sys
from typing import Any
from maze import Maze, State
from maze_config import ConfigError, parse_config

from mlx import Mlx

WINDOW_WIDTH = 1024
WINDOW_HEIGHT = 1024


type Color = tuple[int, int, int, int]


def on_quit(args: tuple[Any, Any, Any]) -> None:
    mlx, mlx_instance, window = args
    mlx.mlx_destroy_window(mlx_instance, window)
    mlx.mlx_loop_exit(mlx_instance)


class MazeRenderer:
    GAP = 4
    BG_COLOR = (30, 30, 46, 255)
    WALL_COLOR = (205, 214, 244, 255)
    STATE_COLOR = {
            State.Empty: (128, 128, 128, 255),
            State.Start: (166, 227, 161, 255),
            State.End: (243, 139, 168, 255),
            State.Waypoint: (137, 180, 250, 255),
    }

    def __init__(self, mlx: Mlx, mlx_ptr: Any, maze: Maze):
        self.mlx = mlx
        self.mlx_ptr = mlx_ptr
        self.maze = maze
        self.unit = min(
            (WINDOW_WIDTH - MazeRenderer.GAP) // maze.w,
            (WINDOW_HEIGHT - MazeRenderer.GAP) // maze.h,
        )

        # C'est un probleme quand on regenere un labyrinthe !
        self.w = (self.unit * maze.w) + MazeRenderer.GAP
        self.h = (self.unit * maze.h) + MazeRenderer.GAP

        self.window = mlx.mlx_new_window(mlx_ptr, self.w, self.h, "maze")
        self.image = mlx.mlx_new_image(mlx_ptr, self.w, self.h)
        data, self.bpp, self.stride, _ = \
            mlx.mlx_get_data_addr(self.image)
        self.buf = memoryview(data).cast("B") \
            if not isinstance(data, (bytearray, memoryview)) else data

        mlx.mlx_hook(
                self.window,
                33,
                0,
                on_quit,
                (mlx, mlx_ptr, self.window)
        )

    def render(self):
        self.mlx.mlx_put_image_to_window(
                self.mlx_ptr, self.window, self.image, 0, 0)

    def draw(self, x: int, y: int, color: Color):
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        step = self.bpp // 8
        offset = y * self.stride + x * step
        b, g, r, a = color
        self.buf[offset] = b
        self.buf[offset+1] = g
        self.buf[offset+2] = r
        if step == 4:
            self.buf[offset + 3] = a

    def draw_rect(self, x: int, y: int, w: int, h: int, color: Color):
        for i in range(w):
            for j in range(h):
                self.draw(x + i, y + j, color)

    def draw_maze(self):
        for y in range(self.maze.h):
            for x in range(self.maze.w):
                self.draw_cell(x, y)

        for y in range(self.maze.h + 1):
            for x in range(self.maze.w):
                if not self.maze.rows[y][x]:
                    continue
                self.draw_rect(
                    x * self.unit,
                    y * self.unit,
                    MazeRenderer.GAP + self.unit,
                    MazeRenderer.GAP,
                    MazeRenderer.WALL_COLOR
                )

        for y in range(self.maze.h):
            for x in range(self.maze.w + 1):
                if not self.maze.cols[x][y]:
                    continue
                self.draw_rect(
                    x * self.unit,
                    y * self.unit,
                    MazeRenderer.GAP,
                    MazeRenderer.GAP + self.unit,
                    MazeRenderer.WALL_COLOR
                )

    def draw_cell(self, x: int, y: int):
        state = self.maze.state[y][x]
        color = MazeRenderer.STATE_COLOR[state]
        self.draw_rect(
            x * self.unit + MazeRenderer.GAP,
            y * self.unit + MazeRenderer.GAP,
            self.unit,
            self.unit,
            color,
        )


def main() -> None:
    sys.setrecursionlimit(1000000)

    try:
        cfg = parse_config(["", "config.txt"])
        maze = Maze(cfg)
        maze.pathfind()
        maze.show()
        maze.output("output.txt")

        mlx = Mlx()
        mlx_ptr = mlx.mlx_init()
        renderer = MazeRenderer(mlx, mlx_ptr, maze)
        renderer.draw_maze()
        renderer.render()

        # width, height = 1024, 1024
        # window = mlx_new_window(mlx_instance, width, height, "A Maze Ing")

        # img = mlx_new_image(mlx_instance, width,  height)
        # data, bpp, size_line, endian = mlx_get_data_addr(img)
        # buf = memoryview(data).cast("B") \
        #     if not isinstance(data, (bytearray, memoryview)) else data

        # draw_maze(buf, maze, bpp, size_line, width, height)

        # mlx_put_image_to_window(mlx_instance, window, img, 0, 0)
        mlx.mlx_loop(mlx_ptr)
    except ConfigError as e:
        print(e, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
