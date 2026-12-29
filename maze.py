import random
from maze_config import MazeConfig
from enum import Enum
from collections import deque

LOOP_CHANCE = 12
type Coord = tuple[int, int]


class State(Enum):
    Empty = "   "
    Start = " S "
    End = " G "
    Waypoint = " . "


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
        self.cells_42 = cfg.cells_42

    def generate(self, x: int, y: int, pattern: set, visited: set) -> None:
        if (x, y) in visited:
            return
        visited.add((x, y))

        while True:
            candidates = []
            for x2, y2 in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (x2, y2) in pattern:
                    continue
                if (x2, y2) in visited:
                    if self.perfect:
                        continue
                    if not self.perfect and random.randint(0, 100) > LOOP_CHANCE:
                        continue
                if x2 < 0 or x2 >= self.w or y2 < 0 or y2 >= self.h:
                    continue
                candidates.append((x2, y2))

            if not candidates:
                break

            x2, y2 = random.choice(candidates)
            dx, dy = x2 - x, y2 - y

            # Gauche
            if dx == -1:
                self.cols[x][y] = False
            # Droite
            if dx == +1:
                self.cols[x + 1][y] = False
            # Bas
            if dy == -1:
                self.rows[y][x] = False
            # Haut
            if dy == +1:
                self.rows[y + 1][x] = False
            self.generate(x2, y2, pattern, visited)

    def show_row(self, y: int) -> None:
        s = "#".join("###" if x else "   " for x in self.rows[y])
        print(f"#{s}#")

    def show_column(self, y: int) -> None:
        s1 = ["#" if self.cols[x][y] else " " for x in range(self.w + 1)]
        s2 = self.state[y].copy()

        while s1 or s2:
            if s1:
                print(s1[0], end="")
                s1.pop(0)
            if s2:
                print(s2[0].value, end="")
                s2.pop(0)
        print()

    def show(self) -> None:
        for y in range(self.h + 1):
            self.show_row(y)
            if y < self.h:
                self.show_column(y)

    def pathfind(self) -> list[tuple[int, int]]:
        queue = deque([self.entry])
        parent: dict[Coord, Coord | None] = {self.entry: None}

        while queue:
            x, y = queue.popleft()
            for x2, y2 in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (x2, y2) in parent:
                    continue
                if x2 < 0 or x2 >= self.w or y2 < 0 or y2 >= self.h:
                    continue

                dx, dy = x2 - x, y2 - y
                if dx == -1 and self.cols[x][y]:
                    continue
                if dx == +1 and self.cols[x + 1][y]:
                    continue
                if dy == -1 and self.rows[y][x]:
                    continue
                if dy == +1 and self.rows[y + 1][x]:
                    continue

                parent[(x2, y2)] = (x, y)
                queue.append((x2, y2))

                if (x2, y2) == self.exit:
                    path = []
                    goal = (x2, y2)
                    curr = parent[goal]
                    while curr is not None:
                        path.append(curr)
                        if curr != self.entry:
                            self.state[curr[1]][curr[0]] = State.Waypoint
                        curr = parent[curr]
                    return path[::-1]
        return []
