"""app.previs.assets_build.turntable on a generated box GLB: thumb.jpg + a ~4 s 1280x720 mp4."""
import json
import struct
import subprocess
from pathlib import Path

import pytest

from app import paths
from app.previs import assets_build


def _box_glb(path: Path, size=(1.0, 0.6, 2.0)):
    """A minimal glTF 2.0 binary: one box mesh (positions, normals, uint16 indices)."""
    hx, hy, hz = size[0] / 2, size[1], size[2] / 2
    pos, nrm, idx = [], [], []
    faces = [((1, 0, 0), [(hx, 0, -hz), (hx, hy, -hz), (hx, hy, hz), (hx, 0, hz)]),
             ((-1, 0, 0), [(-hx, 0, hz), (-hx, hy, hz), (-hx, hy, -hz), (-hx, 0, -hz)]),
             ((0, 1, 0), [(-hx, hy, -hz), (-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz)]),
             ((0, -1, 0), [(-hx, 0, hz), (-hx, 0, -hz), (hx, 0, -hz), (hx, 0, hz)]),
             ((0, 0, 1), [(-hx, 0, hz), (hx, 0, hz), (hx, hy, hz), (-hx, hy, hz)]),
             ((0, 0, -1), [(hx, 0, -hz), (-hx, 0, -hz), (-hx, hy, -hz), (hx, hy, -hz)])]
    for n, quad in faces:
        b = len(pos)
        pos += quad
        nrm += [n] * 4
        idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    pb = b"".join(struct.pack("<3f", *p) for p in pos)
    nb = b"".join(struct.pack("<3f", *n) for n in nrm)
    ib = struct.pack(f"<{len(idx)}H", *idx)
    ib += b"\0" * (-len(ib) % 4)
    binary = pb + nb + ib
    gltf = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "body"}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2}]}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(pb), "target": 34962},
                        {"buffer": 0, "byteOffset": len(pb), "byteLength": len(nb), "target": 34962},
                        {"buffer": 0, "byteOffset": len(pb) + len(nb), "byteLength": len(idx) * 2,
                         "target": 34963}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(pos), "type": "VEC3",
             "min": [-hx, 0, -hz], "max": [hx, hy, hz]},
            {"bufferView": 1, "componentType": 5126, "count": len(nrm), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5123, "count": len(idx), "type": "SCALAR"}],
    }
    js = json.dumps(gltf).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(binary), 0x004E4942) + binary
    path.write_bytes(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body)
    return [[-hx, 0, -hz], [hx, hy, hz]]


def _probe(mp4: Path) -> dict:
    r = subprocess.run([paths.FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,pix_fmt,codec_name:format=duration", "-of", "json", str(mp4)],
                       capture_output=True, text=True, check=True)
    j = json.loads(r.stdout)
    return {**j["streams"][0], "duration": float(j["format"]["duration"])}


def test_turntable_box(tmp_path):
    pytest.importorskip("playwright")
    glb = tmp_path / "box.glb"
    bbox = _box_glb(glb)
    meta = tmp_path / "meta.json"
    meta.write_text(json.dumps({"bbox": {"min": bbox[0], "max": bbox[1]}, "rig": None}))
    out = tmp_path / "tt"
    files = assets_build.turntable(glb, meta, out)
    assert set(files) == {"thumb.jpg", "turntable.mp4"}
    assert files["thumb.jpg"].is_file() and files["turntable.mp4"].is_file()
    v = _probe(files["turntable.mp4"])
    assert v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p"
    assert (v["width"], v["height"]) == (1280, 720)
    assert 3.8 <= v["duration"] <= 4.2
    # thumb is not one flat colour: decode to tiny grey pixels and check the spread
    r = subprocess.run([paths.FFMPEG, "-v", "error", "-i", str(files["thumb.jpg"]), "-vf", "scale=64:36",
                        "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True)
    px = r.stdout
    assert len(px) == 64 * 36
    assert max(px) - min(px) > 40


def test_turntable_bad_inputs(tmp_path):
    with pytest.raises(RuntimeError, match="GLB not found"):
        assets_build.turntable(tmp_path / "none.glb", tmp_path / "meta.json", tmp_path / "o")
    glb = tmp_path / "box.glb"
    _box_glb(glb)
    (tmp_path / "meta.json").write_text("{}")
    with pytest.raises(RuntimeError, match="bad meta.json"):
        assets_build.turntable(glb, tmp_path / "meta.json", tmp_path / "o")
