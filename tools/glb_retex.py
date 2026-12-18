"""Swap textures and material colours inside a .glb without re-exporting from Blender.

  python3 tools/glb_retex.py IN.glb OUT.glb [--image NAME=FILE.jpg ...] [--color MATERIAL=#rrggbb ...]
  python3 tools/glb_retex.py IN.glb --list

--image replaces the embedded picture called NAME (as listed by --list) with FILE.
--color sets a material's base colour (an sRGB hex colour, stored linear as glTF expects).
Keep the Blender scripts in tools/blender in step with any change made here, so the next full
export from Blender gives the same result.
"""
import json, struct, sys, argparse


def read_glb(path):
    data = open(path, "rb").read()
    magic, version, _ = struct.unpack("<4sII", data[:12])
    assert magic == b"glTF" and version == 2, "not a glTF 2 binary"
    pos, doc, bin_ = 12, None, b""
    while pos < len(data):
        length, kind = struct.unpack("<I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + length]
        if kind == b"JSON":
            doc = json.loads(chunk)
        elif kind == b"BIN\x00":
            bin_ = chunk
        pos += 8 + length
    return doc, bin_


def write_glb(path, doc, views):
    # Lay the buffer views out again, each on a 4-byte boundary.
    out = bytearray()
    for i, view_bytes in enumerate(views):
        while len(out) % 4:
            out.append(0)
        doc["bufferViews"][i]["byteOffset"] = len(out)
        doc["bufferViews"][i]["byteLength"] = len(view_bytes)
        out += view_bytes
    while len(out) % 4:
        out.append(0)
    doc["buffers"][0]["byteLength"] = len(out)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    total = 12 + 8 + len(js) + 8 + len(out)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(out), b"BIN\x00") + bytes(out))


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--image", action="append", default=[])
    ap.add_argument("--color", action="append", default=[])
    a = ap.parse_args()
    doc, bin_ = read_glb(a.src)
    views = [bin_[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in doc["bufferViews"]]
    if a.list:
        for img in doc.get("images", []):
            print("image", img.get("name"), img.get("mimeType"), len(views[img["bufferView"]]), "bytes")
        for m in doc.get("materials", []):
            print("material", m.get("name"), m.get("pbrMetallicRoughness", {}).get("baseColorFactor"))
        return
    if not a.dst:
        sys.exit("give an output file (or --list)")
    images = {img.get("name"): img for img in doc.get("images", [])}
    for spec in a.image:
        name, path = spec.split("=", 1)
        if name not in images:
            sys.exit(f"no image called {name}; have {sorted(images)}")
        views[images[name]["bufferView"]] = open(path, "rb").read()
        images[name]["mimeType"] = "image/png" if path.lower().endswith(".png") else "image/jpeg"
    mats = {m.get("name"): m for m in doc.get("materials", [])}
    for spec in a.color:
        name, hexc = spec.split("=", 1)
        if name not in mats:
            sys.exit(f"no material called {name}; have {sorted(mats)}")
        h = hexc.lstrip("#")
        rgb = [srgb_to_linear(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)]
        pbr = mats[name].setdefault("pbrMetallicRoughness", {})
        alpha = pbr.get("baseColorFactor", [1, 1, 1, 1])[3]
        pbr["baseColorFactor"] = rgb + [alpha]
    write_glb(a.dst, doc, views)
    print("wrote", a.dst)


if __name__ == "__main__":
    main()
