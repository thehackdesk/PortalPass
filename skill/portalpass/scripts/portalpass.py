#!/usr/bin/env python3
"""PortalPass — make a photo or signature pass an upload form, offline.

Exact pixels + exact kilobyte ceiling, verified before you upload.
No upload, no account, no watermark. Your ID photo never leaves your machine.
"""
from __future__ import annotations
import argparse, io, json, sys
from dataclasses import dataclass, asdict
from pathlib import Path

try:
    from PIL import Image, ImageOps, ImageEnhance
except ImportError:
    sys.exit("PortalPass needs Pillow:  pip install Pillow")

__version__ = "1.0.0"
KB = 1024

PRESETS = {
    "passport-photo": dict(width=600, height=600, max_kb=240, min_kb=None, fmt="JPEG", mode="crop",
        note="Square ID photo, 600x600, under 240 KB"),
    "square-profile": dict(width=400, height=400, max_kb=100, min_kb=None, fmt="JPEG", mode="crop",
        note="Square profile photo, 400x400, under 100 KB"),
    "signature": dict(width=300, height=80, max_kb=60, min_kb=None, fmt="JPEG", mode="contain",
        note="Signature strip, 300x80, under 60 KB, paper whitened"),
    "signature-wide": dict(width=600, height=200, max_kb=100, min_kb=None, fmt="JPEG", mode="contain",
        note="Wide signature, 600x200, under 100 KB, paper whitened"),
    "document-scan": dict(width=1200, height=1600, max_kb=500, min_kb=None, fmt="JPEG", mode="contain",
        note="Document page, fits 1200x1600, under 500 KB"),
    "thumbnail": dict(width=1280, height=720, max_kb=200, min_kb=None, fmt="JPEG", mode="crop",
        note="Video thumbnail, 1280x720, under 200 KB"),
    "avatar": dict(width=256, height=256, max_kb=50, min_kb=None, fmt="PNG", mode="crop",
        note="Small avatar, 256x256 PNG, under 50 KB"),
    "strict-20kb": dict(width=300, height=300, max_kb=20, min_kb=None, fmt="JPEG", mode="crop",
        note="Strict portal photo, 300x300, under 20 KB"),
}

@dataclass
class Result:
    source: str
    output: str | None
    preset: str
    width: int
    height: int
    size_kb: float
    max_kb: float | None
    passed: bool
    detail: str

def load_image(path: Path) -> Image.Image:
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)  # honour camera rotation, then drop EXIF
    if img.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", img.size, (255, 255, 255))
        rgba = img.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[-1])
        return bg
    return img.convert("RGB")

def whiten_paper(img: Image.Image) -> Image.Image:
    """Signature cleanup: push paper to white, ink to black, gently."""
    gray = ImageOps.grayscale(img)
    # autocontrast with a small cutoff, then a soft threshold curve
    gray = ImageOps.autocontrast(gray, cutoff=1)
    lut = [255 if i > 200 else (0 if i < 90 else int((i - 90) * 255 / 110)) for i in range(256)]
    return gray.point(lut).convert("RGB")

def resize_exact(img: Image.Image, w: int, h: int, mode: str) -> Image.Image:
    if mode == "crop":
        return ImageOps.fit(img, (w, h), Image.LANCZOS)
    fitted = ImageOps.contain(img, (w, h), Image.LANCZOS)
    canvas = Image.new("RGB", (w, h), (255, 255, 255))
    canvas.paste(fitted, ((w - fitted.width) // 2, (h - fitted.height) // 2))
    return canvas

def encode(img: Image.Image, fmt: str, quality: int) -> bytes:
    buf = io.BytesIO()
    if fmt == "JPEG":
        img.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
    elif fmt == "PNG":
        img.convert("RGBA").save(buf, "PNG", optimize=True)
    else:
        img.save(buf, "WEBP", quality=quality, method=6)
    return buf.getvalue()

def fit_bytes(img: Image.Image, fmt: str, max_kb: float | None, min_kb: float | None) -> tuple[bytes, int, str]:
    """Highest quality that fits the ceiling. Never pads junk bytes to hit a floor."""
    if fmt == "PNG":
        data = encode(img, fmt, 95)
        if max_kb and len(data) > max_kb * KB:
            # PNG has no quality dial: shrink colours stepwise
            for colors in (256, 128, 64, 32):
                data = encode(img.quantize(colors=colors).convert("RGB"), fmt, 95)
                if len(data) <= max_kb * KB:
                    break
        return data, 95, "png"
    lo, hi, best, best_q = 5, 97, None, 5
    while lo <= hi:
        q = (lo + hi) // 2
        data = encode(img, fmt, q)
        if max_kb is None or len(data) <= max_kb * KB:
            best, best_q = data, q
            lo = q + 1
        else:
            hi = q - 1
    if best is None:  # even q=5 too big: smallest we can honestly make
        best, best_q = encode(img, fmt, 5), 5
        return best, best_q, "ceiling unreachable at these dimensions — lower the pixel size"
    note = f"quality {best_q}"
    if min_kb and len(best) < min_kb * KB:
        note += f"; below {min_kb:g} KB floor (no junk padding added — raise dimensions instead)"
    return best, best_q, note

def process(src: Path, out: Path, preset_name: str, spec: dict) -> Result:
    img = load_image(src)
    if "signature" in preset_name:
        img = whiten_paper(img)
    img = resize_exact(img, spec["width"], spec["height"], spec.get("mode", "crop"))
    data, _q, note = fit_bytes(img, spec["fmt"], spec.get("max_kb"), spec.get("min_kb"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    size_kb = len(data) / KB
    passed = (spec.get("max_kb") is None or size_kb <= spec["max_kb"]) and \
             (spec.get("min_kb") is None or size_kb >= spec["min_kb"])
    return Result(str(src), str(out), preset_name, spec["width"], spec["height"],
                  round(size_kb, 1), spec.get("max_kb"), passed, note)

def check(src: Path, preset_name: str, spec: dict) -> Result:
    with Image.open(src) as img:
        return _check_open(src, img, preset_name, spec)

def _check_open(src, img, preset_name, spec):
    size_kb = src.stat().st_size / KB
    problems = []
    if (img.width, img.height) != (spec["width"], spec["height"]):
        problems.append(f"pixels {img.width}x{img.height} != {spec['width']}x{spec['height']}")
    if spec.get("max_kb") and size_kb > spec["max_kb"]:
        problems.append(f"{size_kb:.1f} KB over {spec['max_kb']:g} KB ceiling")
    if spec.get("min_kb") and size_kb < spec["min_kb"]:
        problems.append(f"{size_kb:.1f} KB under {spec['min_kb']:g} KB floor")
    fmt_ok = (img.format or "").upper() == spec["fmt"]
    if not fmt_ok:
        problems.append(f"format {img.format} != {spec['fmt']}")
    return Result(str(src), None, preset_name, img.width, img.height, round(size_kb, 1),
                  spec.get("max_kb"), not problems, "; ".join(problems) or "ready to upload")

def spec_from_args(args) -> tuple[str, dict]:
    if args.preset:
        if args.preset not in PRESETS:
            sys.exit(f"unknown preset '{args.preset}' — run: portalpass presets")
        spec = dict(PRESETS[args.preset])
        name = args.preset
    else:
        if not (args.width and args.height):
            sys.exit("give --preset NAME, or both --width and --height")
        spec = dict(width=args.width, height=args.height, max_kb=None, min_kb=None,
                    fmt="JPEG", mode="crop", note="custom")
        name = "custom"
    if args.width: spec["width"] = args.width
    if args.height: spec["height"] = args.height
    if args.max_kb: spec["max_kb"] = args.max_kb
    if args.min_kb: spec["min_kb"] = args.min_kb
    if args.format: spec["fmt"] = args.format.upper()
    if args.mode: spec["mode"] = args.mode
    return name, spec

EXT = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}

def print_results(results: list[Result]) -> None:
    for r in results:
        mark = "PASS" if r.passed else "FAIL"
        ceil = f" / {r.max_kb:g} KB max" if r.max_kb else ""
        print(f"[{mark}] {Path(r.source).name} -> {r.width}x{r.height}, {r.size_kb:g} KB{ceil}  ({r.detail})")
        if r.output:
            print(f"       saved: {r.output}")
    ok = sum(r.passed for r in results)
    print(f"\n{ok}/{len(results)} ready to upload")

def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="portalpass",
        description="Make a photo or signature pass an upload form — exact pixels, exact KB, offline.")
    p.add_argument("--version", action="version", version=f"portalpass {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("presets", help="list built-in presets")
    for name, helptext in [("fit", "resize + compress to spec, verified"),
                           ("check", "verify a file against a spec, change nothing"),
                           ("batch", "fit every image in a folder")]:
        sp = sub.add_parser(name, help=helptext)
        sp.add_argument("input", help="image file" if name != "batch" else "folder of images")
        sp.add_argument("--preset", help="preset name (see: portalpass presets)")
        sp.add_argument("--width", type=int); sp.add_argument("--height", type=int)
        sp.add_argument("--max-kb", type=float); sp.add_argument("--min-kb", type=float)
        sp.add_argument("--format", choices=["jpeg", "png", "webp"])
        sp.add_argument("--mode", choices=["crop", "contain"])
        sp.add_argument("--out", help="output file (fit) or folder (batch)")
        sp.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    if args.cmd == "presets":
        for name, s in PRESETS.items():
            print(f"{name:16} {s['width']}x{s['height']}  <={s['max_kb']} KB  {s['fmt']}  — {s['note']}")
        return 0

    name, spec = spec_from_args(args)
    src = Path(args.input)
    if not src.exists():
        print(f"not found: {src}", file=sys.stderr); return 2
    results = []
    if args.cmd == "check":
        results = [check(src, name, spec)]
    elif args.cmd == "fit":
        out = Path(args.out) if args.out else src.with_name(src.stem + "-ready" + EXT[spec["fmt"]])
        results = [process(src, out, name, spec)]
    else:  # batch
        outdir = Path(args.out) if args.out else src / "ready"
        files = sorted(f for f in src.iterdir() if f.suffix.lower() in IMG_EXTS)
        if not files:
            print(f"no images in {src}", file=sys.stderr); return 2
        for f in files:
            results.append(process(f, outdir / (f.stem + "-ready" + EXT[spec["fmt"]]), name, spec))
    if args.json:
        print(json.dumps([asdict(r) for r in results], indent=2))
    else:
        print_results(results)
    return 0 if all(r.passed for r in results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
