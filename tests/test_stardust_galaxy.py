"""Unit and integration tests for stardust-galaxy."""

from __future__ import annotations

import math
import struct
import tempfile
import unittest
from pathlib import Path

from stardust_galaxy.cli import main as cli_main
from stardust_galaxy.galaxy import SpiralGalaxy, generate_starfield
from stardust_galaxy.lensing import GravitationalLens, render_scene
from stardust_galaxy.png import aces_tonemap_u8, encode_png_rgb, hdr_to_rgb_bytes, write_hdr_png
from stardust_galaxy.presets import PRESETS, get_preset, list_preset_names
from stardust_galaxy.web import generate_html


class TestStardustGalaxy(unittest.TestCase):
    def test_aces_tonemap_monotonic_and_bounded(self) -> None:
        self.assertEqual(aces_tonemap_u8(0.0), 0)
        self.assertEqual(aces_tonemap_u8(-1.0), 0)
        v1 = aces_tonemap_u8(0.2)
        v2 = aces_tonemap_u8(1.0)
        v3 = aces_tonemap_u8(10.0)
        self.assertLess(v1, v2)
        self.assertLessEqual(v2, v3)
        self.assertLessEqual(v3, 255)

    def test_png_encoder_signature_and_dimensions(self) -> None:
        raw = hdr_to_rgb_bytes([0.5] * 12, [0.2] * 12, [0.8] * 12, 4, 3)
        blob = encode_png_rgb(raw, 4, 3)
        self.assertTrue(blob.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(blob[12:16], b"IHDR")
        w, h, bit_depth, color_type = struct.unpack(">IIBB", blob[16:26])
        self.assertEqual((w, h, bit_depth, color_type), (4, 3, 8, 2))

    def test_spiral_galaxy_bulge_warmer_and_brighter_than_outer_edge(self) -> None:
        g = SpiralGalaxy()
        cr, cg, cb = g.sample(0.0, 0.0)
        er, eg, eb = g.sample(0.7, 0.0)
        self.assertGreater(cr, er)
        self.assertGreater(cr, cb)  # warm golden bulge
        self.assertEqual(g.sample(5.0, 5.0), (0.0, 0.0, 0.0))

    def test_point_mass_lens_exact_einstein_ring_radius(self) -> None:
        lens = GravitationalLens(kind="point", lx=0.0, ly=0.0, theta_e=0.5, core_radius=0.0)
        # At |theta| == theta_E, deflection magnitude == theta_E so beta == (0, 0)!
        bx, by = lens.source_pos(0.5, 0.0)
        self.assertAlmostEqual(bx, 0.0, places=6)
        self.assertAlmostEqual(by, 0.0, places=6)
        bx2, by2 = lens.source_pos(0.0, -0.5)
        self.assertAlmostEqual(bx2, 0.0, places=6)
        self.assertAlmostEqual(by2, 0.0, places=6)

    def test_sie_elliptical_lens_symmetry_and_deflection(self) -> None:
        lens = GravitationalLens(kind="sie", lx=0.0, ly=0.0, theta_e=0.5, axis_ratio=0.7, angle=0.0)
        ax1, ay1 = lens.deflection(0.4, 0.2)
        ax2, ay2 = lens.deflection(-0.4, -0.2)
        self.assertAlmostEqual(ax1, -ax2, places=6)
        self.assertAlmostEqual(ay1, -ay2, places=6)
        self.assertGreater(math.hypot(ax1, ay1), 0.1)

    def test_all_four_presets_render_non_blank_varied_images(self) -> None:
        self.assertEqual(
            set(list_preset_names()),
            {"grand-spiral", "einstein-ring", "einstein-cross", "colliding-galaxies"},
        )
        for name in PRESETS:
            scene = get_preset(name)
            r, g, b = render_scene(scene, width=48, height=36)
            self.assertEqual(len(r), 48 * 36)
            self.assertGreater(max(r), 0.5, f"{name} red channel too dark")
            self.assertGreater(max(b), 0.5, f"{name} blue channel too dark")
            self.assertGreater(max(r) - min(r), 0.4, f"{name} lacks contrast")

    def test_einstein_ring_preset_has_bright_ring_around_theta_e(self) -> None:
        scene = get_preset("einstein-ring")
        w, h = 80, 60
        r, g, b = render_scene(scene, width=w, height=h)
        # Pixel at theta = (theta_E, 0) should be strongly lensed and blue-bright
        aspect = w / h
        px = int(((scene.lens.theta_e / aspect) + 1.0) * (w * 0.5))
        py = h // 2
        ring_b = b[py * w + px]
        outer_b = b[py * w + (w - 2)]
        self.assertGreater(ring_b, outer_b * 5.0)

    def test_starfield_deterministic(self) -> None:
        s1 = generate_starfield(count=50, seed=7)
        s2 = generate_starfield(count=50, seed=7)
        self.assertEqual(s1, s2)
        self.assertEqual(len(s1), 50)

    def test_cli_render_and_web_subcommands(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            png_path = Path(td) / "out.png"
            html_path = Path(td) / "sandbox.html"
            rc1 = cli_main(["render", "grand-spiral", "-o", str(png_path), "--width", "40", "--height", "30"])
            rc2 = cli_main(["web", "-o", str(html_path)])
            self.assertEqual(rc1, 0)
            self.assertEqual(rc2, 0)
            self.assertTrue(png_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertIn("<canvas", html_path.read_text(encoding="utf-8"))

    def test_html_sandbox_has_zero_external_urls(self) -> None:
        html = generate_html()
        self.assertIn("<!DOCTYPE html>", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        self.assertIn("<canvas", html)


if __name__ == "__main__":
    unittest.main()
