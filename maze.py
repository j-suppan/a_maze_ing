import random
from maze_config import MazeConfig
from enum import Enum
from collections import deque
from typing import IO

class State(Enum):
    Empty = "   "
    Start = " ⚑ "
    End = " ⚐ "
    Waypoint = " • "


N = 8
E = 4
S = 2
W = 1

INTERSECTION_CHARSET = {
    0: " ",
    N: "╵",
    E: "╶",
    S: "╷",
    W: "╴",
    N | E: "╰",
    N | S: "│",
    N | W: "╯",
    E | S: "╭",
    E | W: "─",
    S | W: "╮",
    N | E | S: "├",
    N | E | W: "┴",
    N | S | W: "┤",
    E | S | W: "┬",
    N | E | S | W: "┼",
}

OFFSET_TO_DIRECTION = {
        (-1, 0): W,
        (+1, 0): E,
        (0, -1): N,
        (0, +1): S,
}

DIRECTION_NAME = {
    N: "N", E: "E", S: "S", W: "W"
}

type Coord = tuple[int, int]


class Maze:
    def __init__(self, cfg: MazeConfig) -> None:
        random.seed(cfg.seed)

        self.w = cfg.width
        self.h = cfg.height
        self.entry = cfg.entry
        self.exit = cfg.exit
        self.perfect = cfg.perfect
        self.rows = [[True] * self.w for _ in range(self.h + 1)]
        self.cols = [[True] * self.h for _ in range(self.w + 1)]
        self.generate(*cfg.entry, cfg.cells_42, set())
        self.state = [[State.Empty] * self.w for _ in range(self.h)]
        self.state[cfg.entry[1]][cfg.entry[0]] = State.Start
        self.state[cfg.exit[1]][cfg.exit[0]] = State.End
        self.pathfind()
        self.show()
        self.output("output.txt")

    def generate(self, x: int, y: int, pattern: set, visited: set) -> None:
        if (x, y) in visited:
            return
        visited.add((x, y))

        neighbours = {
            (x + 1, y),
            (x - 1, y),
            (x, y + 1),
            (x, y - 1),
        }
        candidates = neighbours

        while candidates:
            rejected = set()
            for x2, y2 in candidates:
                r = random.random()
                if x2 < 0 or x2 >= self.w or y2 < 0 or y2 >= self.h:
                    rejected.add((x2, y2))
                if (x2, y2) in pattern:
                    rejected.add((x2, y2))
                if (x2, y2) in visited and self.perfect:
                    rejected.add((x2, y2))
                if (x2, y2) in visited and not self.perfect and r <= 0.8:
                    rejected.add((x2, y2))
            candidates -= rejected
            if not candidates:
                break

            x2, y2 = random.choice(list(candidates))
            self.wall_break(x, y, x2, y2)
            self.generate(x2, y2, pattern, visited)
            candidates.remove((x2, y2))

    def wall_break(self, x1: int, y1: int, x2: int, y2: int) -> None:
        dx, dy = x2 - x1, y2 - y1
        if dx == -1:
            self.cols[x1][y1] = False
        if dx == +1:
            self.cols[x1 + 1][y1] = False
        if dy == -1:
            self.rows[y1][x1] = False
        if dy == +1:
            self.rows[y1 + 1][x1] = False

    def wall_between(self, x1: int, y1: int, x2: int, y2: int) -> bool:
        dx, dy = x2 - x1, y2 - y1
        if x1 < 0 or x1 >= self.w or x2 < 0 or x2 >= self.w:
            return True
        if y1 < 0 or y1 >= self.h or y2 < 0 or y2 >= self.h:
            return True
        if dx == -1 and self.cols[x1][y1]:
            return True
        if dx == +1 and self.cols[x1 + 1][y1]:
            return True
        if dy == -1 and self.rows[y1][x1]:
            return True
        if dy == +1 and self.rows[y1 + 1][x1]:
            return True
        return False

    def show(self) -> None:
        for y in range(self.h + 1):
            for x in range(self.w):
                self.print_intersection(x, y)
                print("───" if self.rows[y][x] else "   ", end="")
            self.print_intersection(self.w, y)
            print()

            if y < self.h:
                for x in range(self.w + 1):
                    print("│" if self.cols[x][y] else " ", end="")
                    if x < self.w:
                        print(self.state[y][x].value, end="")
            print()

    def intersection(self, x: int, y: int) -> int:
        mask = 0
        if x > 0 and y <= self.h and self.rows[y][x - 1]:
            mask |= W
        if x < self.w and y <= self.h and self.rows[y][x]:
            mask |= E
        if y > 0 and x <= self.w and self.cols[x][y - 1]:
            mask |= N
        if y < self.h and x <= self.w and self.cols[x][y]:
            mask |= S
        return mask

    def print_intersection(self, x: int, y: int) -> None:
        print(INTERSECTION_CHARSET[self.intersection(x, y)], end="")

    def output(self, pathname: str) -> None:
        try:
            with open(pathname, "w") as file:
                for y in range(self.h):
                    for x in range(self.w):
                        mask = self.cell_mask(x, y)
                        file.write(hex(mask)[2:].upper())
                    file.write("\n")

                file.write("\n")
                file.write(f"{self.entry[0]},{self.entry[1]}\n")
                file.write(f"{self.exit[0]},{self.exit[1]}\n")

                path = self.pathfind_directions()
                file.write("".join(path))
                file.write("\n")

        except OSError as err:
            print(f"Cannot write to {pathname}: {err}")

    def cell_mask(self, x: int, y: int) -> int:
        mask = 0
        if self.wall_between(x, y, x - 1, y):
            mask |= W
        if self.wall_between(x, y, x + 1, y):
            mask |= E
        if self.wall_between(x, y, x, y + 1):
            mask |= S
        if self.wall_between(x, y, x, y - 1):
            mask |= N
        return mask

    def pathfind(self) -> list[Coord]:
        queue = deque([self.entry])
        parent: dict[Coord, Coord | None] = {self.entry: None}

        while queue:
            x, y = queue.popleft()
            for x2, y2 in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (x2, y2) in parent:
                    continue
                if x2 < 0 or x2 >= self.w or y2 < 0 or y2 >= self.h:
                    continue
                if self.wall_between(x, y, x2, y2):
                    continue

                parent[(x2, y2)] = (x, y)
                queue.append((x2, y2))

                if (x2, y2) == self.exit:
                    path = []
                    goal = (x2, y2)
                    curr: Coord | None = goal
                    while curr is not None:
                        path.append(curr)
                        if curr != self.entry and curr != self.exit:
                            self.state[curr[1]][curr[0]] = State.Waypoint
                        curr = parent[curr]
                    return path[::-1]
        return []

    def pathfind_directions(self) -> list[str]:
        path = self.pathfind()
        directions = []
        while len(path) >= 2:
            (x1, y1), (x2, y2) = path[0], path[1]
            direction = OFFSET_TO_DIRECTION[(x2 - x1, y2 - y1)]
            directions.append(DIRECTION_NAME[direction])
            path = path[1:]
        return directions
