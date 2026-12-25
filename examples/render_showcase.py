"""Render all four stardust-galaxy presets to an output directory."""

from pathlib import Path
from stardust_galaxy.lensing import render_scene
from stardust_galaxy.png import write_hdr_png
from stardust_galaxy.presets import PRESETS


def main() -> None:
    out_dir = Path("showcase_out")
    out_dir.mkdir(exist_ok=True)
    for name, scene in PRESETS.items():
        r, g, b = render_scene(scene, width=640, height=480)
        dest = out_dir / f"{name.replace('-', '_')}.png"
        write_hdr_png(dest, r, g, b, 640, 480, exposure=scene.exposure)
        print(f"wrote {dest}")


if __name__ == "__main__":
    main()
