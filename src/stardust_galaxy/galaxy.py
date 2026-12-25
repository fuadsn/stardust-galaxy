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
    bulge_intensity: float = 2.4
    disk_intensity: float = 0.55
    arm_intensity: float = 1.55
    hii_intensity: float = 1.15
    dust_strength: float = 0.68
    tidal_warp: float = 0.0
    tidal_angle: float = 0.0
    color_tint: Tuple[float, float, float] = (1.0, 1.0, 1.0)

    def sample(self, x: float, y: float) -> Tuple[float, float, float]:
        """Evaluate HDR linear RGB surface brightness at sky/source-plane (x, y)."""
        dx = x - self.cx
        dy = y - self.cy
        r_sky_sq = dx * dx + dy * dy
        max_r = self.radius * 2.6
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
        if r_norm > 2.35:
            return (0.0, 0.0, 0.0)

        # Smooth outer envelope so disk fades seamlessly into deep space
        outer_fade = math.exp(-1.55 * (r_norm * r_norm))
        theta = math.atan2(ry, rx)

        # Warm golden galactic bulge (Sersic-like core + halo)
        rb = r / self.bulge_radius
        bulge = self.bulge_intensity * math.exp(-1.85 * (rb ** 0.78))
        core_glow = 1.25 * self.bulge_intensity * math.exp(-7.5 * rb * rb)

        # Exponential stellar disk
        disk = self.disk_intensity * math.exp(-2.85 * r_norm) * outer_fade

        # Lin-Shu logarithmic spiral density wave phase
        log_r = math.log(r_norm + 0.045)
        psi = self.num_arms * theta - self.pitch_k * log_r + self.arm_phase

        # Multi-frequency filamentary modulation for organic clumpy spiral arms
        turb = (
            0.52 * math.sin(3.0 * theta - 7.5 * log_r + 1.1)
            + 0.30 * math.cos(7.0 * theta - 13.5 * log_r - 0.7)
            + 0.18 * math.sin(14.0 * theta - 23.0 * log_r + 2.3)
        )
        psi_mod = psi + 0.34 * turb

        # Radial envelope: arms emerge outside the bulge and fade gently outward
        arm_env = (1.0 - math.exp(-14.0 * r_norm * r_norm)) * math.exp(-2.2 * r_norm) * outer_fade

        # Primary young O/B blue spiral arm ridge
        c_arm = 0.5 + 0.5 * math.cos(psi_mod)
        arm_ridge = (c_arm ** 3.6) * arm_env * (0.78 + 0.35 * max(0.0, turb))
        # Secondary faint inter-arm spur
        c_spur = 0.5 + 0.5 * math.cos(psi_mod * 2.0 + 0.9)
        spur = 0.22 * (c_spur ** 4.5) * arm_env

        # Fine pink H-alpha H-II star-forming nebulae knots along arm crests
        k1 = 0.5 + 0.5 * math.sin(13.0 * theta + 27.0 * log_r + 0.5 * turb)
        k2 = 0.5 + 0.5 * math.cos(21.0 * theta - 39.0 * log_r + 1.7)
        hii_mask = (c_arm ** 7) * (k1 ** 6) * (k2 ** 4) * arm_env
        hii = self.hii_intensity * 4.8 * hii_mask

        # Dark dust lane hugging the inner concave edge of each spiral arm
        c_dust = 0.5 + 0.5 * math.cos(psi_mod + 0.58)
        dust_band = (c_dust ** 5.5) * arm_env * (0.65 + 0.35 * max(0.0, turb))
        atten = max(0.18, 1.0 - self.dust_strength * dust_band)

        # Combine spectral components in linear HDR RGB
        arm_val = self.arm_intensity * (arm_ridge + spur)
        r_col = (
            (bulge + core_glow) * 1.32
            + disk * 0.86
            + arm_val * 0.38
            + hii * 1.85
        ) * atten
        g_col = (
            (bulge + core_glow) * 0.94
            + disk * 0.84
            + arm_val * 0.74
            + hii * 0.30
        ) * atten
        b_col = (
            (bulge + core_glow) * 0.48
            + disk * 1.05
            + arm_val * 1.62
            + hii * 0.82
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
    count: int = 340,
    seed: int = 42,
    aspect: float = 4.0 / 3.0,
) -> list[Star]:
    """Generate a deterministic background/foreground starfield with realistic stellar colors."""
    rng = random.Random(seed)
    palette = [
        (0.68, 0.84, 1.40),
        (0.92, 0.96, 1.15),
        (1.05, 1.02, 0.96),
        (1.24, 1.00, 0.72),
        (1.32, 0.82, 0.52),
    ]
    stars: list[Star] = []
    for i in range(count):
        x = rng.uniform(-aspect, aspect)
        y = rng.uniform(-1.0, 1.0)
        u = rng.random()
        lum = 0.20 + 2.6 * (u ** 4.8)
        rad = 0.0014 + 0.0038 * (u ** 3.8)
        cr, cg, cb = palette[i % len(palette)]
        stars.append(
            Star(
                x=x,
                y=y,
                radius=rad,
                r=cr * lum,
                g=cg * lum,
                b=cb * lum,
                spike=(u > 0.968),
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
        rad_px = max(0.75, s.radius * half_h)
        span = int(math.ceil(rad_px * 3.2))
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
            spike_len = int(rad_px * 8.0)
            cx_i = int(round(px))
            cy_i = int(round(py))
            for d in range(-spike_len, spike_len + 1):
                fall = 0.26 * math.exp(-abs(d) / (rad_px * 2.6))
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
