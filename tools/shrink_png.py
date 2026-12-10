"""Lossy-ish PNG size reducer used for the generated page backgrounds.

The image generator emits a 2.5 MB 24-bit PNG per background, which is far too
heavy for an asset that loads on every page. This script re-encodes it as an
8-bit indexed PNG (palette + per-row filter selection + zlib level 9), which
typically lands around 300-500 KB for a dark, low-contrast surface like these
backgrounds, with no visible change on screen.

It uses only the standard library on purpose: the project has no image
dependencies and this is a build-time helper, not runtime code.

Usage:  python tools/shrink_png.py input.png output.png [colors]
"""
import struct
import sys
import zlib


def read_png(path):
    """Decode an 8-bit RGB/RGBA/gray PNG into (width, height, rows of bytes)."""
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"{path}: not a PNG")
    pos = 8
    idat = b""
    w = h = depth = ctype = None
    palette = None
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
        elif kind == b"PLTE":
            palette = body
        elif kind == b"IDAT":
            idat += body
        elif kind == b"IEND":
            break
        pos += 12 + length
    if depth != 8 or ctype not in (0, 2, 3, 6):
        raise SystemExit(f"{path}: unsupported PNG (depth={depth} colortype={ctype})")
    channels = {0: 1, 2: 3, 3: 1, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    stride = w * channels
    prev = bytearray(stride)
    rows = []
    offset = 0
    for _ in range(h):
        ft = raw[offset]
        offset += 1
        line = bytearray(raw[offset:offset + stride])
        offset += stride
        for x in range(stride):
            a = line[x - channels] if x >= channels else 0
            b = prev[x]
            c = prev[x - channels] if x >= channels else 0
            if ft == 1:
                line[x] = (line[x] + a) & 255
            elif ft == 2:
                line[x] = (line[x] + b) & 255
            elif ft == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif ft == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        prev = line
        rows.append(bytes(line))
    return w, h, ctype, channels, rows, palette


def to_rgb_triples(w, h, ctype, channels, rows, palette):
    """Yield one (r, g, b) per pixel, flattening alpha and palette types."""
    for y in range(h):
        row = rows[y]
        if ctype == 3:
            for x in range(w):
                idx = row[x]
                yield palette[idx * 3:idx * 3 + 3]
        elif ctype == 0:
            for x in range(w):
                g = row[x]
                yield bytes((g, g, g))
        else:
            for x in range(w):
                o = x * channels
                yield row[o:o + 3]


def downscale(rows, w, h, factor):
    """Box-average downscale by an integer factor.

    Card artwork is displayed at most ~370 CSS px wide, so shipping the full
    1536px generation wastes bytes; a 2x box average keeps retina sharpness
    while cutting the payload roughly fourfold before palette quantisation.
    """
    if factor <= 1:
        return rows, w, h
    nw, nh = w // factor, h // factor
    out = []
    area = factor * factor
    for y in range(nh):
        line = bytearray(nw * 3)
        for x in range(nw):
            rs = gs = bs = 0
            for dy in range(factor):
                row = rows[y * factor + dy]
                for dx in range(factor):
                    o = (x * factor + dx) * 3
                    rs += row[o]
                    gs += row[o + 1]
                    bs += row[o + 2]
            o = x * 3
            line[o] = rs // area
            line[o + 1] = gs // area
            line[o + 2] = bs // area
        out.append(bytes(line))
    return out, nw, nh


def smooth(rows, w, h, radius):
    """Separable box blur over the decoded RGB rows.

    These backgrounds carry a fine film grain. Quantising grain to a small
    palette turns it into visible speckle, while blurring it away both looks
    cleaner (a calm editorial surface) and compresses far better.
    """
    if radius <= 0:
        return rows
    window = radius * 2 + 1
    channels = 3
    # horizontal pass
    temp = []
    for y in range(h):
        row = rows[y]
        out = bytearray(len(row))
        for x in range(w):
            rs = gs = bs = 0
            for k in range(-radius, radius + 1):
                xx = min(w - 1, max(0, x + k))
                o = xx * channels
                rs += row[o]
                gs += row[o + 1]
                bs += row[o + 2]
            o = x * channels
            out[o] = rs // window
            out[o + 1] = gs // window
            out[o + 2] = bs // window
        temp.append(bytes(out))
    # vertical pass
    result = []
    for y in range(h):
        out = bytearray(w * channels)
        for x in range(w):
            rs = gs = bs = 0
            for k in range(-radius, radius + 1):
                yy = min(h - 1, max(0, y + k))
                o = x * channels
                row = temp[yy]
                rs += row[o]
                gs += row[o + 1]
                bs += row[o + 2]
            o = x * channels
            out[o] = rs // window
            out[o + 1] = gs // window
            out[o + 2] = bs // window
        result.append(bytes(out))
    return result


def build_palette(samples, colors):
    """Median-cut palette built from the colours that are actually present.

    A uniform RGB cube was tried first and it is wrong for this material: these
    backgrounds are near-neutral gradients, so a cube spreads its steps over
    hue combinations that never occur and maps smooth dark ramps onto slightly
    tinted entries — visible as green/yellow blotches in the shadows. Median
    cut splits the occupied colour space along its widest axis, which keeps the
    neutral ramp neutral.
    """
    counts = {}
    for px in samples:
        counts[px] = counts.get(px, 0) + 1
    buckets = [(list(counts.keys()), list(counts.values()))]
    while len(buckets) < colors:
        # split the bucket with the largest weighted range on its widest axis
        def spread(bucket):
            keys, weights = bucket
            total = sum(weights) or 1
            means = [sum(k[i] * w for k, w in zip(keys, weights)) / total for i in range(3)]
            variance = sum(
                w * sum((k[i] - means[i]) ** 2 for i in range(3)) for k, w in zip(keys, weights)
            ) / total
            return variance, means
        best_index = max(range(len(buckets)), key=lambda i: spread(buckets[i])[0])
        keys, weights = buckets.pop(best_index)
        if len(keys) < 2:
            buckets.append((keys, weights))
            break
        axis = max(range(3), key=lambda i: max(k[i] for k in keys) - min(k[i] for k in keys))
        order = sorted(range(len(keys)), key=lambda i: keys[i][axis])
        half = sum(weights) / 2
        running = 0
        cut = 0
        for position, i in enumerate(order):
            running += weights[i]
            if running >= half:
                cut = position
                break
        left = [order[i] for i in range(cut + 1)]
        right = [order[i] for i in range(cut + 1, len(order))]
        if not left or not right:
            buckets.append((keys, weights))
            break
        for part in (left, right):
            buckets.append(([keys[i] for i in part], [weights[i] for i in part]))
    palette = []
    for keys, weights in buckets:
        total = sum(weights) or 1
        palette.append(tuple(
            min(255, max(0, round(sum(k[c] * w for k, w in zip(keys, weights)) / total)))
            for c in range(3)
        ))
    # de-duplicate while keeping order
    seen = set()
    unique = []
    for entry in palette:
        if entry not in seen:
            seen.add(entry)
            unique.append(entry)
    return unique


def quantize(samples, palette):
    """Map each pixel to the nearest palette entry (cached by source colour)."""
    cache = {}
    lookup = []
    for px in samples:
        hit = cache.get(px)
        if hit is None:
            best_i = 0
            best_d = None
            for i, (pr, pg, pb) in enumerate(palette):
                # weighted euclidean distance; cheap and good enough here
                dr, dg, db = px[0] - pr, px[1] - pg, px[2] - pb
                d = 2 * dr * dr + 4 * dg * dg + 3 * db * db
                if best_d is None or d < best_d:
                    best_d = d
                    best_i = i
            cache[px] = best_i
            hit = best_i
        lookup.append(hit)
    return lookup


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)


def encode_indexed_png(path, w, h, palette, indices):
    def chunk(kind, payload):
        return (struct.pack(">I", len(payload)) + kind + payload
                + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))

    raw = bytearray()
    for y in range(h):
        row = indices[y * w:(y + 1) * w]
        best = None
        for ft in range(5):
            out = bytearray()
            for x, val in enumerate(row):
                a = row[x - 1] if x else 0
                b = indices[(y - 1) * w + x] if y else 0
                c = indices[(y - 1) * w + x - 1] if (y and x) else 0
                if ft == 0:
                    e = val
                elif ft == 1:
                    e = val - a
                elif ft == 2:
                    e = val - b
                elif ft == 3:
                    e = val - (a + b) // 2
                else:
                    e = val - paeth(a, b, c)
                out.append(e & 255)
            score = sum(min(v, 256 - v) for v in out)  # heuristic: low entropy
            if best is None or score < best[0]:
                best = (score, ft, bytes(out))
        raw.append(best[1])
        raw += best[2]

    flat_palette = b"".join(bytes(p) for p in palette)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(chunk(b"IHDR", ihdr))
        fh.write(chunk(b"PLTE", flat_palette))
        fh.write(chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
        fh.write(chunk(b"IEND", b""))


def encode_truecolor_png(path, w, h, rows):
    """24-bit PNG with per-row filter selection, for photographic material.

    Indexed palettes posterise smooth studio gradients; when the payload is
    small enough after downscaling, truecolor keeps them clean.
    """
    def chunk(kind, payload):
        return (struct.pack(">I", len(payload)) + kind + payload
                + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF))

    raw = bytearray()
    stride = w * 3
    for y in range(h):
        row = rows[y]
        prev = rows[y - 1] if y else bytes(stride)
        best = None
        for ft in range(5):
            out = bytearray(stride)
            for x in range(stride):
                a = row[x - 3] if x >= 3 else 0
                b = prev[x]
                c = prev[x - 3] if x >= 3 else 0
                v = row[x]
                if ft == 0:
                    e = v
                elif ft == 1:
                    e = v - a
                elif ft == 2:
                    e = v - b
                elif ft == 3:
                    e = v - (a + b) // 2
                else:
                    e = v - paeth(a, b, c)
                out[x] = e & 255
            score = sum(min(v, 256 - v) for v in out)
            if best is None or score < best[0]:
                best = (score, ft, bytes(out))
        raw.append(best[1])
        raw += best[2]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(chunk(b"IHDR", ihdr))
        fh.write(chunk(b"IDAT", zlib.compress(bytes(raw), 9)))
        fh.write(chunk(b"IEND", b""))


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    src, dst = argv[0], argv[1]
    colors = int(argv[2]) if len(argv) > 2 else 128
    radius = int(argv[3]) if len(argv) > 3 else 1
    factor = int(argv[4]) if len(argv) > 4 else 1
    w, h, ctype, channels, rows, palette = read_png(src)
    samples = list(to_rgb_triples(w, h, ctype, channels, rows, palette))
    rgb_rows = [b"".join(samples[y * w:(y + 1) * w]) for y in range(h)]
    rgb_rows, w, h = downscale(rgb_rows, w, h, factor)
    rgb_rows = smooth(rgb_rows, w, h, radius)
    if colors <= 0:
        encode_truecolor_png(dst, w, h, rgb_rows)
    else:
        samples = [tuple(rgb_rows[y][x * 3:x * 3 + 3]) for y in range(h) for x in range(w)]
        pal = build_palette(samples, colors)
        indices = quantize(samples, pal)
        encode_indexed_png(dst, w, h, pal, indices)
    before = len(open(src, "rb").read())
    after = len(open(dst, "rb").read())
    mode = "truecolor" if colors <= 0 else f"{colors} colours"
    print(f"{src} -> {dst}: {before:,} -> {after:,} bytes "
          f"({100 * (1 - after / before):.0f}% smaller, {mode}, blur r={radius}, downscale x{factor})")


if __name__ == "__main__":
    main(sys.argv[1:])
