# stardust-galaxy

A zero-dependency Python 3 spiral galaxy density-wave and general-relativistic gravitational-lensing observatory, with a pure-Python ACES HDR PNG renderer and an offline 60 FPS HTML5 lensing sandbox.

## Features

- **Lin-Shu spiral density-wave galaxy model (`src/stardust_galaxy/galaxy.py`)**: Tilted galactic disk coordinates, warm golden Sérsic-like bulge, exponential stellar disk, logarithmic spiral arms with filamentary turbulence, blue O/B young star ridges, pink H-alpha H-II star-forming knots, dark inner dust lanes, tidal-tail warps, and a deterministic starfield with diffraction spikes.
- **General-relativistic gravitational lensing (`src/stardust_galaxy/lensing.py`)**: Exact thin-lens inverse ray-shooting (`beta = theta - alpha(theta)`) for both **Point-Mass** lenses (producing exact Einstein rings) and **Softened Isothermal Ellipsoid (SIE)** lenses with external shear (producing quadruple-imaged Einstein crosses and tangential arcs), plus luminous foreground cluster halos.
- **4 built-in presets (`src/stardust_galaxy/presets.py`)**: `grand-spiral`, `einstein-ring`, `einstein-cross`, and `colliding-galaxies`.
- **Pure-Python HDR PNG encoder (`src/stardust_galaxy/png.py`)**: ACES filmic tone mapping and sRGB gamma written directly with `zlib` and `struct`.
- **Offline HTML5 lensing sandbox (`src/stardust_galaxy/web.py`)**: Self-contained HTML file (zero external URLs) where you can drag a foreground cluster or black hole across a spiral galaxy at 60 FPS and adjust Einstein radius, ellipticity, shear, and lens angle live.

## Usage

```bash
# List built-in presets
PYTHONPATH=src python3 -m stardust_galaxy list

# Render 800x600 HDR tone-mapped PNGs
PYTHONPATH=src python3 -m stardust_galaxy render grand-spiral -o samples/grand_spiral.png
PYTHONPATH=src python3 -m stardust_galaxy render einstein-ring -o samples/einstein_ring.png
PYTHONPATH=src python3 -m stardust_galaxy render einstein-cross -o samples/einstein_cross.png
PYTHONPATH=src python3 -m stardust_galaxy render colliding-galaxies -o samples/colliding_galaxies.png

# Benchmark pure-Python throughput
PYTHONPATH=src python3 -m stardust_galaxy bench

# Generate the standalone offline HTML5 interactive lensing sandbox
PYTHONPATH=src python3 -m stardust_galaxy web -o stardust-lensing.html
```

## Benchmarks

Measured with Python 3.13.5 (stdlib only):

```text
grand-spiral     400x300: 0.300s (400,007 px/s)
einstein-ring    400x300: 0.326s (368,263 px/s)
einstein-cross   400x300: 0.395s (303,842 px/s)
800x600 PNG end-to-end (render + ACES tone map + zlib): ~1.50s - 1.65s
```

## Sample Renders

- `samples/grand_spiral.png` (800×600)
- `samples/einstein_ring.png` (800×600)

## Testing

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## License

MIT
