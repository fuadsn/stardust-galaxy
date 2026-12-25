"""Command-line interface for stardust-galaxy."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import List, Optional

from .lensing import render_scene
from .png import write_hdr_png
from .presets import PRESETS, get_preset
from .web import write_web_sandbox


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="stardust-galaxy",
        description="Lin-Shu spiral density-wave galaxy & GR gravitational lensing observatory",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List built-in astronomical presets")

    r = sub.add_parser("render", help="Render a preset to a tone-mapped HDR PNG")
    r.add_argument("preset", choices=list(PRESETS.keys()), help="Preset name")
    r.add_argument("-o", "--output", required=True, help="Output PNG path")
    r.add_argument("--width", type=int, default=800, help="Image width (default: 800)")
    r.add_argument("--height", type=int, default=600, help="Image height (default: 600)")

    b = sub.add_parser("bench", help="Benchmark pure-Python rendering throughput")
    b.add_argument("--width", type=int, default=400, help="Benchmark width (default: 400)")
    b.add_argument("--height", type=int, default=300, help="Benchmark height (default: 300)")

    w = sub.add_parser("web", help="Write standalone offline HTML5 interactive lensing sandbox")
    w.add_argument("-o", "--output", default="stardust-lensing.html", help="Output HTML path")

    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)

    if args.cmd == "list":
        for name, scene in PRESETS.items():
            lens_tag = f" [lens={scene.lens.kind}, theta_E={scene.lens.theta_e}]" if scene.lens else ""
            print(f"{name:20s} {scene.description}{lens_tag}")
        return 0

    if args.cmd == "render":
        scene = get_preset(args.preset)
        t0 = time.perf_counter()
        hdr_r, hdr_g, hdr_b = render_scene(scene, width=args.width, height=args.height)
        out = write_hdr_png(args.output, hdr_r, hdr_g, hdr_b, args.width, args.height, exposure=scene.exposure)
        dt = time.perf_counter() - t0
        px_per_s = (args.width * args.height) / dt
        print(f"Rendered '{args.preset}' ({args.width}x{args.height}) to {out} in {dt:.2f}s ({px_per_s:,.0f} px/s)")
        return 0

    if args.cmd == "bench":
        for name in ("grand-spiral", "einstein-ring", "einstein-cross"):
            scene = get_preset(name)
            t0 = time.perf_counter()
            render_scene(scene, width=args.width, height=args.height)
            dt = time.perf_counter() - t0
            px_per_s = (args.width * args.height) / dt
            print(f"{name:16s} {args.width}x{args.height}: {dt:.3f}s ({px_per_s:,.0f} px/s)")
        return 0

    if args.cmd == "web":
        out = write_web_sandbox(Path(args.output))
        print(f"Wrote offline HTML5 lensing sandbox to {out}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
