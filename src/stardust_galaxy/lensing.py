"""General-Relativistic thin-lens gravitational deflection (Point-Mass and SIE)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .galaxy import SpiralGalaxy, Star, generate_starfield, splat_stars


@dataclass(frozen=True)
class GravitationalLens:
    """Gravitational lens supporting Point-Mass and Softened Isothermal Ellipsoid (SIE).

    Lens equation: beta = theta - alpha(theta).
    """

    kind: str = "point"  # "point" or "sie"
    lx: float = 0.0
    ly: float = 0.0
    theta_e: float = 0.42
    axis_ratio: float = 1.0  # q in (0.35, 1.0] for SIE
    angle: float = 0.0  # position angle (radians)
    core_radius: float = 0.008
    shear1: float = 0.0
    shear2: float = 0.0
    # Foreground lensing galaxy / cluster glow
    glow_intensity: float = 1.9
    glow_radius: float = 0.11
    glow_color: Tuple[float, float, float] = (1.35, 0.98, 0.56)

    def deflection(self, tx: float, ty: float) -> Tuple[float, float]:
        """Compute deflection angle alpha(theta) = (ax, ay)."""
        dx = tx - self.lx
        dy = ty - self.ly

        if self.kind == "point":
            r2 = dx * dx + dy * dy + self.core_radius * self.core_radius
            scale = (self.theta_e * self.theta_e) / r2
            ax = scale * dx
            ay = scale * dy
        else:
            # Softened Isothermal Ellipsoid (Kormann, Schneider & Bartelmann 1994)
            ca = math.cos(self.angle)
            sa = math.sin(self.angle)
            x = dx * ca + dy * sa
            y = -dx * sa + dy * ca
            q = max(0.35, min(1.0, self.axis_ratio))
            rc = self.core_radius

            if q > 0.995:
                denom = math.sqrt(x * x + y * y + rc * rc)
                ax_l = self.theta_e * x / denom
                ay_l = self.theta_e * y / denom
            else:
                f = math.sqrt(1.0 - q * q)
                psi = math.sqrt(q * q * x * x + y * y + rc * rc)
                pref = self.theta_e * math.sqrt(q) / f
                ax_l = pref * math.atan((f * x) / (psi + rc))
                arg_y = (f * y) / (psi + q * q * rc)
                if arg_y > 0.9999:
                    arg_y = 0.9999
                elif arg_y < -0.9999:
                    arg_y = -0.9999
                ay_l = pref * math.atanh(arg_y)

            ax = ax_l * ca - ay_l * sa
            ay = ax_l * sa + ay_l * ca

        if self.shear1 != 0.0 or self.shear2 != 0.0:
            ax += self.shear1 * dx + self.shear2 * dy
            ay += self.shear2 * dx - self.shear1 * dy

        return (ax, ay)

    def source_pos(self, tx: float, ty: float) -> Tuple[float, float]:
        """Inverse ray-shooting: beta = theta - alpha(theta)."""
        ax, ay = self.deflection(tx, ty)
        return (tx - ax, ty - ay)

    def foreground_glow(self, tx: float, ty: float) -> Tuple[float, float, float]:
        """Luminous foreground elliptical galaxy/cluster halo at lens center."""
        if self.glow_intensity <= 0.0:
            return (0.0, 0.0, 0.0)
        dx = tx - self.lx
        dy = ty - self.ly
        ca = math.cos(self.angle)
        sa = math.sin(self.angle)
        x = dx * ca + dy * sa
        y = (-dx * sa + dy * ca) / max(0.45, self.axis_ratio)
        r = math.sqrt(x * x + y * y) / self.glow_radius
        if r > 9.0:
            return (0.0, 0.0, 0.0)
        val = self.glow_intensity * math.exp(-2.15 * (r ** 0.92)) * math.exp(-0.18 * r * r)
        gr, gg, gb = self.glow_color
        return (val * gr, val * gg, val * gb)


@dataclass(frozen=True)
class CompactSource:
    """Bright compact background quasar or star-forming knot in the source plane."""

    sx: float
    sy: float
    radius: float
    r: float
    g: float
    b: float

    def sample(self, x: float, y: float) -> Tuple[float, float, float]:
        dx = x - self.sx
        dy = y - self.sy
        r2 = (dx * dx + dy * dy) / (self.radius * self.radius)
        if r2 > 18.0:
            return (0.0, 0.0, 0.0)
        val = math.exp(-0.5 * r2) + 0.35 * math.exp(-0.12 * r2)
        return (self.r * val, self.g * val, self.b * val)


@dataclass(frozen=True)
class Scene:
    """A complete astronomical scene with background galaxies, optional lens, and stars."""

    name: str
    description: str
    galaxies: Tuple[SpiralGalaxy, ...]
    lens: Optional[GravitationalLens] = None
    compact_sources: Tuple[CompactSource, ...] = ()
    star_count: int = 340
    star_seed: int = 42
    exposure: float = 1.05
    bg_color: Tuple[float, float, float] = (0.004, 0.006, 0.014)


def render_scene(
    scene: Scene,
    width: int = 800,
    height: int = 600,
) -> Tuple[List[float], List[float], List[float]]:
    """Render a Scene into flat HDR linear RGB float buffers (width * height)."""
    total = width * height
    bg_r, bg_g, bg_b = scene.bg_color
    hdr_r = [bg_r] * total
    hdr_g = [bg_g] * total
    hdr_b = [bg_b] * total

    aspect = width / height
    inv_half_w = (2.0 * aspect) / width
    inv_half_h = 2.0 / height

    lens = scene.lens
    galaxies = scene.galaxies
    compacts = scene.compact_sources

    for py in range(height):
        ty = 1.0 - (py + 0.5) * inv_half_h
        row_off = py * width
        for px in range(width):
            tx = -aspect + (px + 0.5) * inv_half_w

            if lens is not None:
                bx, by = lens.source_pos(tx, ty)
                fr, fg, fb = lens.foreground_glow(tx, ty)
            else:
                bx, by = tx, ty
                fr, fg, fb = 0.0, 0.0, 0.0

            r_acc = bg_r + fr
            g_acc = bg_g + fg
            b_acc = bg_b + fb

            for gal in galaxies:
                gr, gg, gb = gal.sample(bx, by)
                r_acc += gr
                g_acc += gg
                b_acc += gb

            for cs in compacts:
                cr, cg, cb = cs.sample(bx, by)
                r_acc += cr
                g_acc += cg
                b_acc += cb

            idx = row_off + px
            hdr_r[idx] = r_acc
            hdr_g[idx] = g_acc
            hdr_b[idx] = b_acc

    stars: List[Star] = generate_starfield(
        count=scene.star_count,
        seed=scene.star_seed,
        aspect=aspect,
    )
    splat_stars(hdr_r, hdr_g, hdr_b, width, height, stars)
    return (hdr_r, hdr_g, hdr_b)
