"""Generate EV-LAB's small Radiance RGBE studio light probe from analytic soft boxes."""
from pathlib import Path

import numpy as np


def generate(path: Path) -> None:
    width, height = 512, 256
    y, x = np.mgrid[:height, :width]
    u, v = (x + .5) / width, (y + .5) / height
    light = (.07 + .27 * (1 - v))[:, :, None] * np.array([.74, .87, 1.])
    for az, elevation, span, depth, color in (
        (.22, .26, .15, .035, [6., 7., 8.]),
        (.73, .30, .18, .021, [8., 7.8, 7.4]),
        (.46, .43, .016, .12, [2., 4., 6.]),
        (.88, .46, .044, .09, [3., 3.5, 4.]),
    ):
        distance = ((u - az) / span)**8 + ((v - elevation) / depth)**8
        light += np.exp(-distance)[:, :, None] * color
    exponent = np.frexp(light.max(axis=2))[1]
    rgb = np.ldexp(light, 8 - exponent[:, :, None])
    pixels = np.dstack((rgb, exponent + 128)).astype(np.uint8)
    with path.open("wb") as out:
        out.write(f"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {height} +X {width}\n".encode())
        for row in pixels:
            out.write(bytes([2, 2, width >> 8, width & 255]))
            for channel in row.T:
                for block in np.array_split(channel, 8):
                    out.write(bytes([len(block)]) + block.tobytes())


if __name__ == "__main__":
    generate(Path(__file__).resolve().parents[1] / "src/evlab/gui/qml/studio.hdr")


def compact_probe(source: Path, destination: Path) -> None:
    """Reduce each Qt-baked RGBA16F reflection level fourfold on each axis."""
    import struct
    data = source.read_bytes()
    header = bytearray(data[:92])
    if struct.unpack_from("<7I", header, 36) != (512, 512, 0, 0, 6, 6, 28):
        raise ValueError("Expected a 512 px, six-level Qt IBL cubemap")
    struct.pack_into("<II", header, 36, 128, 128)
    offset = len(header)
    with destination.open("wb") as out:
        out.write(header)
        for level in range(6):
            width = 512 >> level
            size = struct.unpack_from("<I", data, offset)[0]
            offset += 4
            if size != width * width * 8:
                raise ValueError("Expected one half-float RGBA face")
            out.write(struct.pack("<I", size // 16))
            faces = np.frombuffer(data, "<f2", 3 * size, offset)
            pixels = faces.reshape(6, width//4, 4, width//4, 4, 4)
            out.write(pixels.mean(axis=(2, 4), dtype=np.float32).astype("<f2").tobytes())
            offset += size * 6
