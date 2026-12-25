"""Lin-Shu spiral density-wave galaxy surface brightness and starfield model."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class SpiralGalaxy:
    """Parameters for a tilted Lin-Shu spiral density-wave galaxy."""

    cx: float = 0.0
    cy: float = 0.0
    radius: float = 0.82
    inclination: float = 0.56  # cos(i): 1.0 = face-on, 0.35 = strongly tilted
    position_angle: float = 0.38  # radians
    num_arms: int = 2
    pitch_k: float = 4.6  # logarithmic spiral winding (1 / tan(pitch_angle))
    arm_phase: float = 0.0
    bulge_radius: float = 0.14
    bulge_intensity: float = 2.6
    disk_intensity: float = 0.72
    arm_intensity: float = 1.65
    hii_intensity: float = 1.25
    dust_strength: float = 0.62
    tidal_warp: float = 0.0
    tidal_angle: float = 0.0
    color_tint: Tuple[float, float, float] = (1.0, 1.0, 1.0)

    def sample(self, x: float, y: float) -> Tuple[float, float, float]:
        """Evaluate HDR linear RGB surface brightness at sky/source-plane (x, y)."""
        dx = x - self.cx
        dy = y - self.cy
        r_sky_sq = dx * dx + dy * dy
        max_r = self.radius * 1.85
        if r_sky_sq > max_r * max_r:
            return (0.0, 0.0, 0.0)

        cos_pa = math.cos(self.position_angle)
        sin_pa = math.sin(self.position_angle)
        rx = dx * cos_pa + dy * sin_pa
        ry = (-dx * sin_pa + dy * cos_pa) / self.inclination

        if self.tidal_warp != 0.0:
            r_pre = math.sqrt(rx * rx + ry * ry)
            if r_pre > self.radius * 0.35:
                w = self.tidal_warp * ((r_pre - self.radius * 0.35) / self.radius) ** 1.7
                rx += w * math.cos(self.tidal_angle)
                ry += w * math.sin(self.tidal_angle)

        r = math.sqrt(rx * rx + ry * ry)
        r_norm = r / self.radius
        if r_norm > 1.75:
            return (0.0, 0.0, 0.0)

        theta = math.atan2(ry, rx)

        # Warm golden galactic bulge (Sersic-like core + halo)
        rb = r / self.bulge_radius
        bulge = self.bulge_intensity * math.exp(-1.55 * (rb ** 0.72))
        core_glow = 1.4 * self.bulge_intensity * math.exp(-6.5 * rb * rb)

        # Exponential stellar disk
        disk = self.disk_intensity * math.exp(-2.35 * r_norm)

        # Lin-Shu logarithmic spiral density wave phase
        log_r = math.log(r_norm + 0.045)
        psi = self.num_arms * theta - self.pitch_k * log_r + self.arm_phase

        # Multi-frequency filamentary modulation for realistic clumpy arms
        turb = (
            0.55 * math.sin(3.0 * theta - 7.5 * log_r + 1.1)
            + 0.30 * math.cos(7.0 * theta - 13.0 * log_r - 0.7)
            + 0.15 * math.sin(13.0 * theta - 21.0 * log_r + 2.3)
        )
        psi_mod = psi + 0.32 * turb

        # Radial envelope: arms emerge outside the bulge and fade at disk edge
        arm_env = (1.0 - math.exp(-14.0 * r_norm * r_norm)) * math.exp(-1.65 * r_norm)

        # Primary young O/B blue spiral arm ridge
        c_arm = 0.5 + 0.5 * math.cos(psi_mod)
        arm_ridge = (c_arm * c_arm * c_arm) * arm_env
        # Secondary faint inter-arm spur
        c_spur = 0.5 + 0.5 * math.cos(psi_mod * 2.0 + 0.9)
        spur = 0.24 * (c_spur * c_spur * c_spur * c_spur) * arm_env

        # Pink H-alpha H-II star-forming nebulae knots along arm crests
        knot_wave = 0.5 + 0.5 * math.sin(9.0 * theta + 18.0 * log_r + 0.4 * turb)
        knot_wave2 = 0.5 + 0.5 * math.cos(15.0 * theta - 26.0 * log_r + 1.7)
        hii_mask = (c_arm ** 5) * (knot_wave ** 4) * (knot_wave2 ** 2) * arm_env
        hii = self.hii_intensity * 3.4 * hii_mask

        # Dark dust lane hugging the inner concave edge of each spiral arm
        c_dust = 0.5 + 0.5 * math.cos(psi_mod + 0.62)
        dust_band = (c_dust ** 5) * arm_env * (0.65 + 0.35 * max(0.0, turb))
        atten = max(0.22, 1.0 - self.dust_strength * dust_band)

        # Combine spectral components in linear HDR RGB
        arm_val = self.arm_intensity * (arm_ridge + spur)
        # Blue-white O/B star clusters + warmer disk + golden bulge + pink H-II
        r_col = (
            (bulge + core_glow) * 1.28
            + disk * 0.92
            + arm_val * 0.48
            + hii * 1.65
        ) * atten
        g_col = (
            (bulge + core_glow) * 0.96
            + disk * 0.88
            + arm_val * 0.78
            + hii * 0.36
        ) * atten
        b_col = (
            (bulge + core_glow) * 0.56
            + disk * 1.02
            + arm_val * 1.48
            + hii * 0.78
        ) * atten

        tr, tg, tb = self.color_tint
        return (r_col * tr, g_col * tg, b_col * tb)


@dataclass(frozen=True)
class Star:
    x: float
    y: float
    radius: float
    r: float
    g: float
    b: float
    spike: bool = False


def generate_starfield(
    count: int = 320,
    seed: int = 42,
    aspect: float = 4.0 / 3.0,
) -> list[Star]:
    """Generate a deterministic background/foreground starfield with realistic stellar colors."""
    rng = random.Random(seed)
    # Approximate blackbody tints from O/B blue to K/M orange-gold
    palette = [
        (0.72, 0.85, 1.35),
        (0.92, 0.96, 1.15),
        (1.05, 1.02, 0.96),
        (1.22, 1.02, 0.78),
        (1.30, 0.86, 0.58),
    ]
    stars: list[Star] = []
    for i in range(count):
        x = rng.uniform(-aspect, aspect)
        y = rng.uniform(-1.0, 1.0)
        # Power-law brightness distribution (mostly faint, few bright)
        u = rng.random()
        lum = 0.25 + 2.8 * (u ** 4.5)
        rad = 0.0028 + 0.0065 * (u ** 3.2)
        cr, cg, cb = palette[i % len(palette)]
        stars.append(
            Star(
                x=x,
                y=y,
                radius=rad,
                r=cr * lum,
                g=cg * lum,
                b=cb * lum,
                spike=(u > 0.965),
            )
        )
    return stars


def splat_stars(
    hdr_r: list[float],
    hdr_g: list[float],
    hdr_b: list[float],
    width: int,
    height: int,
    stars: list[Star],
) -> None:
    """Splat crisp anti-aliased stars (and optional diffraction spikes) onto HDR buffers."""
    aspect = width / height
    half_w = width * 0.5
    half_h = height * 0.5

    for s in stars:
        px = (s.x / aspect + 1.0) * half_w
        py = (1.0 - s.y) * half_h
        rad_px = max(1.1, s.radius * half_h)
        span = int(math.ceil(rad_px * 3.0))
        x0 = max(0, int(px) - span)
        x1 = min(width - 1, int(px) + span)
        y0 = max(0, int(py) - span)
        y1 = min(height - 1, int(py) + span)
        inv_2sig2 = 1.0 / (2.0 * rad_px * rad_px)

        for iy in range(y0, y1 + 1):
            dy = iy - py
            dy2 = dy * dy
            row = iy * width
            for ix in range(x0, x1 + 1):
                dx = ix - px
                w = math.exp(-(dx * dx + dy2) * inv_2sig2)
                if w > 0.002:
                    idx = row + ix
                    hdr_r[idx] += s.r * w
                    hdr_g[idx] += s.g * w
                    hdr_b[idx] += s.b * w

        if s.spike:
            spike_len = int(rad_px * 7.0)
            cx_i = int(round(px))
            cy_i = int(round(py))
            for d in range(-spike_len, spike_len + 1):
                fall = 0.28 * math.exp(-abs(d) / (rad_px * 2.4))
                if 0 <= cx_i + d < width and 0 <= cy_i < height:
                    idx = cy_i * width + (cx_i + d)
                    hdr_r[idx] += s.r * fall
                    hdr_g[idx] += s.g * fall
                    hdr_b[idx] += s.b * fall
                if 0 <= cy_i + d < height and 0 <= cx_i < width:
                    idx = (cy_i + d) * width + cx_i
                    hdr_r[idx] += s.r * fall
                    hdr_g[idx] += s.g * fall
                    hdr_b[idx] += s.b * fall
