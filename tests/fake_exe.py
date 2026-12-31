"""Makes a tiny Windows program file that contains nothing but an icon. For the tests of the taskbar icons."""
import io, struct
from PIL import Image

def make(path, colour=(200, 60, 40), size=64, base=0x1000, number=1):
    sizes, blobs = (16, size), []
    for n in sizes:
        b = io.BytesIO(); Image.new("RGBA", (n, n), (*colour, 255)).save(b, "PNG"); blobs.append(b.getvalue())
    blobs.append(struct.pack("<HHH", 0, 1, len(sizes)) + b"".join(struct.pack("<BBBBHHIH", n % 256, n % 256, 0, 0, 1, 32, len(b), i + 1) for i, (n, b) in enumerate(zip(sizes, blobs))))
    items = {3: [(1, 0), (2, 1)], 14: [(number, 2)]}                 # kind -> [(number, blob)]
    table = lambda rows: struct.pack("<IIHHHH", 0, 0, 0, 0, 0, len(rows)) + b"".join(struct.pack("<II", *r) for r in rows)
    out, later = bytearray(16 + 8 * 2), []
    def put(data): at = len(out); out.extend(data); return at
    top = []
    for kind, rows in items.items():
        second = put(bytes(16 + 8 * len(rows))); top.append((kind, second | 0x80000000)); inner = []
        for number, blob in rows:
            third = put(bytes(24)); inner.append((number, third | 0x80000000)); leaf = put(bytes(16)); out[third:third + 24] = table([(1033, leaf)]); later.append((leaf, blob))
        out[second:second + 16 + 8 * len(rows)] = table(inner)
    out[0:32] = table(top)
    for leaf, blob in later: at = put(blobs[blob]); out[leaf:leaf + 16] = struct.pack("<IIII", base + at, len(blobs[blob]), 0, 0)
    head = bytearray(1024); head[0:2] = b"MZ"; struct.pack_into("<I", head, 60, 128); head[128:132] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", head, 132, 0x8664, 1, 0, 0, 0, 240, 0x22); struct.pack_into("<H", head, 152, 0x20b)
    struct.pack_into("<II", head, 152 + 112 + 16, base, len(out))
    struct.pack_into("<8sIIII", head, 152 + 240, b".rsrc", len(out), base, len(out), 1024)
    with open(path, "wb") as f: f.write(bytes(head) + out)
