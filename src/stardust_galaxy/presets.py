"""Built-in astronomical presets for Stardust Galaxy."""

from __future__ import annotations

from typing import Dict, List

from .galaxy import SpiralGalaxy
from .lensing import CompactSource, GravitationalLens, Scene

PRESETS: Dict[str, Scene] = {
    "grand-spiral": Scene(
        name="grand-spiral",
        description="Tilted grand-design 2-arm Lin-Shu spiral galaxy with warm bulge, blue O/B arms, pink H-II nebulae, and dust lanes",
        galaxies=(
            SpiralGalaxy(
                cx=0.0,
                cy=0.0,
                radius=0.88,
                inclination=0.58,
                position_angle=0.34,
                num_arms=2,
                pitch_k=4.7,
                arm_phase=0.4,
                bulge_radius=0.145,
                bulge_intensity=2.7,
                disk_intensity=0.72,
                arm_intensity=1.78,
                hii_intensity=1.45,
                dust_strength=0.66,
            ),
        ),
        lens=None,
        star_count=380,
        star_seed=101,
        exposure=1.08,
    ),
    "einstein-ring": Scene(
        name="einstein-ring",
        description="Aligned background spiral galaxy lensed into a blazing blue/gold Einstein ring around a foreground cluster",
        galaxies=(
            SpiralGalaxy(
                cx=0.012,
                cy=-0.008,
                radius=0.32,
                inclination=0.78,
                position_angle=0.55,
                num_arms=2,
                pitch_k=4.2,
                bulge_radius=0.065,
                bulge_intensity=2.1,
                disk_intensity=0.95,
                arm_intensity=2.1,
                hii_intensity=1.8,
                dust_strength=0.42,
                color_tint=(0.88, 1.02, 1.25),
            ),
        ),
        lens=GravitationalLens(
            kind="point",
            lx=0.0,
            ly=0.0,
            theta_e=0.48,
            core_radius=0.006,
            glow_intensity=2.1,
            glow_radius=0.115,
            glow_color=(1.40, 0.96, 0.52),
        ),
        compact_sources=(
            CompactSource(sx=0.012, sy=-0.008, radius=0.036, r=0.65, g=1.15, b=2.45),
        ),
        star_count=340,
        star_seed=202,
        exposure=1.05,
    ),
    "einstein-cross": Scene(
        name="einstein-cross",
        description="Quadruple-imaged lensed quasar and host galaxy with sheared tangential arcs through an elliptical SIE lens",
        galaxies=(
            SpiralGalaxy(
                cx=0.018,
                cy=0.012,
                radius=0.22,
                inclination=0.82,
                position_angle=0.8,
                num_arms=2,
                pitch_k=3.8,
                bulge_radius=0.045,
                bulge_intensity=2.2,
                disk_intensity=0.7,
                arm_intensity=2.1,
                hii_intensity=1.5,
                dust_strength=0.3,
                color_tint=(0.82, 1.05, 1.32),
            ),
        ),
        lens=GravitationalLens(
            kind="sie",
            lx=0.0,
            ly=0.0,
            theta_e=0.50,
            axis_ratio=0.66,
            angle=0.22,
            core_radius=0.012,
            shear1=0.05,
            shear2=-0.02,
            glow_intensity=2.15,
            glow_radius=0.11,
            glow_color=(1.38, 0.95, 0.50),
        ),
        compact_sources=(
            CompactSource(sx=0.015, sy=0.010, radius=0.032, r=1.4, g=2.2, b=3.8),
        ),
        star_count=320,
        star_seed=303,
        exposure=1.02,
    ),
    "colliding-galaxies": Scene(
        name="colliding-galaxies",
        description="Twin interacting spiral galaxies with tidal tails and a star-forming bridge",
        galaxies=(
            SpiralGalaxy(
                cx=-0.34,
                cy=-0.06,
                radius=0.66,
                inclination=0.62,
                position_angle=0.45,
                num_arms=2,
                pitch_k=4.4,
                arm_phase=0.2,
                bulge_radius=0.11,
                bulge_intensity=2.4,
                disk_intensity=0.68,
                arm_intensity=1.75,
                hii_intensity=1.55,
                dust_strength=0.58,
                tidal_warp=0.24,
                tidal_angle=0.25,
                color_tint=(0.95, 1.02, 1.15),
            ),
            SpiralGalaxy(
                cx=0.38,
                cy=0.12,
                radius=0.52,
                inclination=0.52,
                position_angle=-0.65,
                num_arms=2,
                pitch_k=4.8,
                arm_phase=1.4,
                bulge_radius=0.095,
                bulge_intensity=2.3,
                disk_intensity=0.64,
                arm_intensity=1.65,
                hii_intensity=1.75,
                dust_strength=0.52,
                tidal_warp=0.26,
                tidal_angle=3.35,
                color_tint=(1.12, 0.96, 0.92),
            ),
        ),
        lens=None,
        star_count=360,
        star_seed=404,
        exposure=1.06,
    ),
}


def list_preset_names() -> List[str]:
    return list(PRESETS.keys())


def get_preset(name: str) -> Scene:
    if name not in PRESETS:
        valid = ", ".join(PRESETS.keys())
        raise KeyError(f"unknown preset '{name}'; choose from: {valid}")
    return PRESETS[name]
