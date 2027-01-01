"""Makes a tiny shell32.dll with nothing but the function Shell_NotifyIconGetRect, and a pretend launcher that has it in memory."""
import mmap, struct, sys
STUB = bytes.fromhex("554889e54883ec30f6056156020001750fb8014000804883c4305dc30f1f400048895424284c8d0dd4a203004c8d055dd3040048894c2420488d153156020031c9e82aa40100b8014000804883c4305dc3") + b"\x90" * 40

def dll(code=STUB, name=b"Shell_NotifyIconGetRect"):
    """The place in the file is the place in memory, so it can simply be mapped."""
    b = bytearray(0x3000); b[:2] = b"MZ"; struct.pack_into("<I", b, 0x3c, 0x80); b[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", b, 0x80 + 24, 0x20b); struct.pack_into("<I", b, 0x80 + 24 + 112, 0x1000)
    struct.pack_into("<IIII", b, 0x1000 + 24, 2, 0x1100, 0x1200, 0x1300)           # number of names, functions, names, places
    struct.pack_into("<II", b, 0x1100, 0x2100, 0x2000); struct.pack_into("<II", b, 0x1200, 0x1400, 0x1440); struct.pack_into("<HH", b, 0x1300, 0, 1)
    b[0x1400:0x1400 + 12] = b"ShellAboutA\0"; b[0x1440:0x1440 + len(name) + 1] = name + b"\0"; b[0x2000:0x2000 + len(code)] = code
    return bytes(b)

if __name__ == "__main__":                                     # the pretend launcher: shows the function whenever it is asked
    with open(sys.argv[1], "rb") as f: m = mmap.mmap(f.fileno(), 0, flags=mmap.MAP_PRIVATE, prot=mmap.PROT_READ | mmap.PROT_EXEC)
    print("ready", flush=True)
    for _ in sys.stdin: print(m[0x2000:0x2060].hex(), flush=True)
