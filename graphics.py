from mlx import Mlx
from typing import Any
from dataclasses import dataclass
import os

@dataclass(frozen=true)
class Rect:
    x: int
    y: int
    w: int
    h: int


type ColorBGRA = tuple[int, int, int, int]
type SpriteSheet = dict[Any, Rect]

class ImageError(Exception):
    pass

def clamp(x: int, low: int, high: int) -> int:
    return min(max(x, low), high)

class Image:
    def __init__(self, mlx: Mlx, img: Any, w: int, h: int) -> None:
        self._img = img
        self._data, self._bpp, self._stride, _ = mlx.mlx_get_data_addr(img)
        self._num_comp = self._bpp // 8

    @classmethod
    def create(cls, mlx: Mlx, mlx_instance: Any, w: int, h: int) -> Image:
        img = mlx.mlx_new_image(mlx_instance, w, h)
        if img is None:
            raise ImageError("Cannot create image")
        return cls(mlx, img, w, h)

    def close(self, mlx: Mlx, mlx_instance: Any):
        if self._img is not None:
            mlx.mlx_destroy_image(mlx_instance, self._img)

    def render(self, mlx: Mlx, mlx_instance: Any, window: Any, x: int, y: int) -> None:
        mlx.mlx_put_image_to_window(mlx_instance, window, self._img, x, y)

    def draw(self, x: int, y: int, color: ColorBGRA) -> None:
        b, g, r, a = color
        if x < 0 or y < 0 or x >= self.w or y >= self.h or a != 255:
            return

        offset = y * self._stride + x * self._num_comp
        self._data[offset:][:self._num_comp] = color[:self._num_comp]

    def draw_rect(self, rect: Rect, color: ColorBGRA) -> None:
        x0 = clamp(rect.x, 0, self.w)
        x1 = clamp(rect.x + rect.w, 0, self.w)
        y0 = clamp(rect.y, 0, self.h)
        y1 = clamp(rect.y + rect.h, 0, self.h)

        # Drawing rect line by line
        width = x1 - x0
        start = x0 * self._num_comp
        row = bytes(*color) * width
        for y in range(y0, y1):
            offset = y * self._stride + start
            self._data[offset:][:width] = row


    def copy(self, output: Image, src: Rect, dst: Rect) -> None:
        for y in range(dst.h):
            for x in range(dst.w):
                sx = src.x + (x * src.w // dst.w)
                sy = src.y + (y * src.h // dst.h)
                if sx < 0 or sy < 0 or sx >= self.w or sy >= self.h:
                    continue

                offset = sy * self._stride + xs * self._num_comp
                b, g, r, a = self._data[offset:][:self._num_comp]
                if a == 255:
                    output.draw(dst.x + x, dst.y + y, (b, g, r, a))


def Sprite(Image):
    def __init__(self, mlx: Mlx, img: Any, w: int, h: int, sheet: SpriteSheet) -> None:
        super().__init__(mlx, img, w, h)
        self._sheet = sheet

    @classmethod
    def open(cls, pathname: str, mlx: Mlx, mlx_instance: Any, sheet: SpriteSheet) -> Image:
        _, extension = os.path.splitext(pathname)
        img: Optional[int] = None
        w, h = 0, 0
        if extension == ".xpm":
            img, w, h = mlx.mlx_xpm_file_to_image(mlx_instance, pathname)
        elif extension == ".png":
            img, w, h = mlx.mlx_png_file_to_image(mlx_instance, pathname)
        else:
            raise ImageError(f"Cannot open image: {pathname}, unknown {extension} type")

        if img is None:
            raise ImageError(f"Cannot open image from: {pathname}")
        return cls(mlx, img, w, h, sheet)

    def copy_sprite(self, output: Image, key: Any, dst: Rect) -> None:
        self.copy(output, self._sheet[key], dst)


SPRITESHEET: SpriteSheet = {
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

    # Cells
    "start": (320, 0, 64, 64),
    "path": (512, 64, 64, 64),
    "finish": (512, 0, 64, 64),
}
