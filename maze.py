import random
from maze_config import MazeConfig
from enum import Enum
from collections import deque
from typing import IO, Any
from collections import deque
from graphics import Image, Sprite, Rect
from functools import reduce

type Coord = tuple[int, int]
type Neighbours = dict[Direction, tuple[bool, int, int]]

class Direction(Enum):
    N = 8
    E = 4
    S = 2
    W = 1

    def __str__(self):
        DIRECTION_NAME = {
            Direction.N: "N",
            Direction.E: "E",
            Direction.S: "S",
            Direction.W: "W"
        }
        return DIRECTION_NAME[self]

    @staticmethod
    def from_offset(offset: Coord) -> Direction:
        OFFSET_TO_DIRECTION = {
                (-1, 0): Direction.W,
                (+1, 0): Direction.E,
                (0, -1): Direction.N,
                (0, +1): Direction.S,
        }
        return OFFSET_TO_DIRECTION[offset]

    def into_offset(self) -> Coord:
        DIRECTION_TO_OFFSET = {
                Direction.W: (-1, 0),
                Direction.E: (+1, 0),
                Direction.N: (0, -1),
                Direction.S: (0, +1),
        }
        return DIRECTION_TO_OFFSET[self]


class Maze:
    def __init__(self, config: MazeConfig) -> None:
        self.w = config.width
        self.h = config.height
        self.start = config.entry
        self.finish = config.exit
        self.pattern = config.cells_42
        self.perfect = config.perfect
        self.rows = [[True] * self.w for _ in range(self.h + 1)]
        self.cols = [[True] * self.h for _ in range(self.w + 1)]

    def generate(self) -> None:
        stack = deque([self.start])
        visited = set()

        while stack:
            x, y = stack[-1]
            visited.add((x, y))
            neighbours = self.get_neighbours(x, y)

            # Choose a random neighbour from not yet visited and not connected
            candidates = {
                direction: (nx, ny) for direction, (wall, nx, ny) in neighbours.items()
                if wall and (nx, ny) not in visited
            }
            if candidates:
                nd = random.choice(list(candidates.keys()))
                nx, ny = candidates[nd]
                self.connect(x, y, nd)
                stack.append((nx, ny))
            else:
                _ = stack.pop()

        if not self.perfect:
            self._remove_dead_ends()

    def _remove_dead_ends(self) -> None:
        queue = deque([self.start])
        visited = set()

        while queue:
            x, y = queue.popleft()
            visited.add((x, y))

            neighbours = self.get_neighbours(x, y)
            connected = self.get_connected(x, y)

            # Less than two connected is a dead-end
            if len(connected) < 2:
                candidates = {
                    direction: (nx, ny) for direction, (wall, nx, ny) in neighbours.items()
                    if wall
                }
                if candidates:
                    nd = random.choice(list(candidates.keys()))
                    self.connect(x, y, nd)

            for _, nx, ny in connected.values():
                if (nx, ny) not in visited:
                    queue.append((nx, ny))

    def solution(self) -> list[Coord]:
        queue = deque([self.start])
        graph: dict[Coord, Coord | None] = {self.start: None}

        def get_path() -> list[Coord]:
            path: list[Coord] = []
            curr: Coord | None = self.finish
            while curr:
                path.append(curr)
                curr = graph[curr]
            return path[::-1]

        while queue:
            x, y = queue.popleft()
            connected = self.get_connected(x, y)

            for _, nx, ny in connected.values():
                if (nx, ny) in graph:
                    continue
                graph[(nx, ny)] = (x, y)
                queue.append((nx, ny))

                if (nx, ny) == self.finish:
                    return get_path()

        # There is no path
        return []


    def get_neighbours(self, x: int, y: int) -> Neighbours:
        n: Neighbours = {}

        if x > 0:
            n[Direction.W] = self.cols[x][y], x - 1, y
        if x < self.w - 1:
            n[Direction.E] = self.cols[x + 1][y], x + 1, y
        if y > 0:
            n[Direction.N] = self.rows[y][x], x, y - 1
        if y < self.h - 1:
            n[Direction.S] = self.rows[y + 1][x], x, y + 1
        # Do not include cells contained in the pattern
        return {
            direction: (wall, nx, ny) for direction, (wall, nx, ny) in n.items()
            if (nx, ny) not in self.pattern
        }

    def get_connected(self, x: int, y: int) -> Neighbours:
        n = self.get_neighbours(x, y)
        return {
            direction: (False, nx, ny) for direction, (wall, nx, ny) in n.items()
            if not wall
        }

    def get_intersection(self, x: int, y: int) -> frozenset[Direction]:
        directions = set()

        if x > 0 and y <= self.h and self.rows[y][x - 1]:
            directions.add(Direction.W)
        if x < self.w and y <= self.h and self.rows[y][x]:
            directions.add(Direction.E)
        if y > 0 and x <= self.w and self.cols[x][y - 1]:
            directions.add(Direction.N)
        if y < self.h and x <= self.w and self.cols[x][y]:
            directions.add(Direction.S)
        return frozenset(directions)

    def connect(self, x: int, y: int, direction: Direction) -> None:
        if direction == Direction.W and x > 0:
            self.cols[x][y] = False
        if direction == Direction.E and x < self.w - 1:
            self.cols[x + 1][y] = False
        if direction == Direction.N and y > 0:
            self.rows[y][x] = False
        if direction == Direction.S and y < self.h - 1:
            self.rows[y + 1][x] = False

    def write(self, pathname: str) -> None:
        with open(pathname, "w") as file:
            self.write_connections(file)
            file.write("\n")
            for x, y in (self.start, self.finish):
                self.write_coords(file, x, y)
            self.write_path(file, self.solution())
            file.write("\n")

    def write_connections(self, file: IO[str]) -> None:
        for y in range(self.h):
            for x in range(self.w):
                connected = self.get_connected(x, y)
                mask = reduce(
                    lambda m, d: m | d, (x.value for x in connected.keys()))
                # 0xf -> F: cut prefix and uppercase
                file.write(hex(mask)[2:].upper())
            file.write("\n")

    def write_coords(self, file: IO[str], x: int, y: int) -> None:
        file.write(f"{x},{y}\n")

    def write_path(self, file: IO[str], path: list[Coord]) -> None:
        queue = deque(path)
        while len(queue) >= 2:
            (x1, y1), (x2, y2) = path[0], path[1]
            offset = (x2 - x1, y2 - y1)
            direction = Direction.from_offset(offset)
            file.write(str(direction))
            queue.popleft()

    def draw(self, image: Image, textures: Sprite) -> None:
        num_tile_w = (self.w * 2) + 1
        num_tile_h = (self.h * 2) + 1
        tile_unit_x = image.w / num_tile_w
        tile_unit_y = image.h / num_tile_h

        start_x, start_y = 0.0, 0.0
        tile_unit = min(tile_unit_x, tile_unit_y)
        if tile_unit_x > tile_unit_y:
            start_x = (image.w - num_tile_w * tile_unit) / 2
        if tile_unit_x < tile_unit_y:
            start_y = (image.h - num_tile_h * tile_unit) / 2


        def image_coords(x: int, y: int, unit: float) -> tuple[int, int]:
            return int(start_x + x * unit), int(start_y + y * unit)

        def image_rect(x: int, y: int, unit: float) -> Rect:
            x0, y0 = image_coords(x, y, unit)
            x1, y1 = image_coords(x + 1, y + 1, unit)
            return Rect(x0, y0, x1 - x0, y1 - y0)

        def tile(key: Any, x: int, y: int) -> None:
            textures.copy_sprite(image, key, image_rect(x, y, tile_unit))

        def sprite(key: Any, x: int, y: int) -> None:
            textures.copy_sprite(image, key, image_rect(x, y, tile_unit * 2))

        # Draw intersections
        for y in range(self.h + 1):
            for x in range(self.w + 1):
                intersection = self.get_intersection(x, y)
                if intersection:
                    tile(intersection, x * 2, y * 2)

        # Draw rows
        for y in range(self.h + 1):
            for x in range(self.w):
                if self.rows[y][x]:
                    tile("row", x * 2 + 1, y * 2)

        # Draw columns
        for y in range(self.h):
            for x in range(self.w + 1):
                if self.cols[x][y]:
                    tile("column", x * 2, y * 2 + 1)

        # temp! Trouver le moyen de centrer a l'interieur de la cellule
        start_x += 14
        start_y += 14
        # Draw start / finish
        sprite("start", *self.start)
        sprite("finish", *self.finish)

        # Draw shortest path
        path = self.solution()
        for x, y in path[1:-1]:
            sprite("path", x, y)
