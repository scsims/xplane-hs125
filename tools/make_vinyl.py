"""Black vinyl tile for the glareshield's padded cover (design guide 2c): a fine pebbled
leather-like grain with a few broader creases, seamless.  Writes src/textures/vinyl_col.png and
vinyl_nrm.png (the same normal convention as cockpit.normal_map: R = -dh/dx, G = dh/dy, B 255).

    python3 tools/make_vinyl.py
"""
import os
import random

from PIL import Image, ImageChops, ImageFilter, ImageOps

SIZE = 448                     # px; cockpit.TILE_SIZE["vinyl"]
OUT = os.path.join(os.path.dirname(__file__), "..", "src", "textures")


def tnoise(rng, n):
    """Seamless value noise: an n x n random grid wrapped and scaled to SIZE."""
    g = Image.frombytes("L", (n, n), rng.randbytes(n * n))
    big = Image.new("L", (3 * n, 3 * n))
    for i in range(3):
        for j in range(3):
            big.paste(g, (i * n, j * n))
    big = big.resize((3 * SIZE, 3 * SIZE), Image.BICUBIC)
    return ImageOps.autocontrast(big.crop((SIZE, SIZE, 2 * SIZE, 2 * SIZE)))


def ridge(img, gain):
    """Low along the noise's mid contour (a crease), high between: |v - 128| scaled."""
    return img.point(lambda v: min(255, abs(v - 128) * gain))


def wrap_filter(img, f):
    big = Image.new(img.mode, (3 * SIZE, 3 * SIZE))
    for i in range(3):
        for j in range(3):
            big.paste(img, (i * SIZE, j * SIZE))
    return big.filter(f).crop((SIZE, SIZE, 2 * SIZE, 2 * SIZE))


def main():
    rng = random.Random(1966)
    pebble = ImageChops.multiply(ridge(tnoise(rng, 90), 4), ridge(tnoise(rng, 64), 3))   # ~5 px cells
    crease = ridge(tnoise(rng, 14), 3)                                                 # broad creases
    fine = tnoise(rng, 200)
    h = ImageChops.add(ImageChops.multiply(pebble, Image.new("L", (SIZE, SIZE), 150)),
                       ImageChops.multiply(crease, Image.new("L", (SIZE, SIZE), 70)), 1.0, 0)
    h = ImageChops.add(h, fine.point(lambda v: v // 8), 1.0, 0)
    h = wrap_filter(h, ImageFilter.GaussianBlur(0.7))
    k = 2.0
    gx = wrap_filter(h, ImageFilter.Kernel((3, 3), [1, 0, -1, 2, 0, -2, 1, 0, -1], 8.0 / k, 128))
    gy = wrap_filter(h, ImageFilter.Kernel((3, 3), [-1, -2, -1, 0, 0, 0, 1, 2, 1], 8.0 / k, 128))
    Image.merge("RGB", (gx, gy, Image.new("L", (SIZE, SIZE), 255))).save(os.path.join(OUT, "vinyl_nrm.png"))
    # near-black, the pebbles' tops a shade lighter where worn
    shade = h.point(lambda v: 17 + v * 9 // 255)
    Image.merge("RGB", (shade, shade, shade.point(lambda v: v + 2))).save(os.path.join(OUT, "vinyl_col.png"))
    print("vinyl tile written", SIZE)


if __name__ == "__main__":
    main()
