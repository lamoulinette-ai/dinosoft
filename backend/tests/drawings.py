"""Dessins de test : rectangle 100 × 50 mm percé d'un trou Ø20 centré."""

from pathlib import Path

import ezdxf

MM_TO_PX = 96 / 25.4
SVG_NS = "http://www.w3.org/2000/svg"

SVG_MM = f"""<svg xmlns="{SVG_NS}" width="100mm" height="50mm" viewBox="0 0 100 50">
  <rect x="0" y="0" width="100" height="50"/>
  <circle cx="50" cy="25" r="10"/>
  <polyline points="10,5 20,5"/>
  <text x="1" y="1">Dinosoft</text>
</svg>
"""

SVG_PX = f"""<svg xmlns="{SVG_NS}" width="{100 * MM_TO_PX:.3f}" height="{50 * MM_TO_PX:.3f}">
  <rect x="0" y="0" width="{100 * MM_TO_PX:.6f}" height="{50 * MM_TO_PX:.6f}"/>
  <circle cx="{50 * MM_TO_PX:.6f}" cy="{25 * MM_TO_PX:.6f}" r="{10 * MM_TO_PX:.6f}"/>
</svg>
"""

SVG_WITHOUT_SHAPE = f"""<svg xmlns="{SVG_NS}" width="100mm" height="50mm">
  <text x="1" y="1">vide</text>
  <path d="M 10 10"/>
</svg>
"""

SVG_CURVES = f"""<svg xmlns="{SVG_NS}" width="60mm" height="20mm" viewBox="0 0 60 20">
  <g transform="translate(5, 10)">
    <path d="M 0 0 Q 10 10 20 0 C 30 -10 40 10 50 0"/>
  </g>
</svg>
"""

INSUNITS_MM = 4
INSUNITS_INCH = 1


def write_svg(directory: Path, text: str, name: str = "piece.svg") -> Path:
    """Écrit un SVG et renvoie son chemin."""
    path = directory / name
    path.write_text(text, encoding="utf-8")
    return path


def write_dxf(directory: Path, insunits: int | None, scale: float = 1.0) -> Path:
    """Écrit la pièce de référence en DXF ; ``scale`` convertit les mm dans l'unité du fichier."""
    document = ezdxf.new()
    if insunits is None:
        del document.header["$INSUNITS"]
    else:
        document.header["$INSUNITS"] = insunits
    modelspace = document.modelspace()
    corners = [(0, 0), (100, 0), (100, 50), (0, 50)]
    modelspace.add_lwpolyline([(x * scale, y * scale) for x, y in corners], close=True)
    modelspace.add_circle((50 * scale, 25 * scale), 10 * scale)
    path = directory / f"piece-{insunits}.dxf"
    document.saveas(path)
    return path


def write_dxf_pieces(directory: Path) -> Path:
    """DXF en mm : contour de lignes et d'un arc, ellipse, spline, polyligne et maillage."""
    document = ezdxf.new()
    document.header["$INSUNITS"] = INSUNITS_MM
    modelspace = document.modelspace()
    modelspace.add_line((0, 0), (80, 0))
    modelspace.add_line((0, 40), (0, 0))
    modelspace.add_line((80, 40), (80, 0))
    modelspace.add_arc((40, 40), 40, 0, 180)
    modelspace.add_polyline2d([(10, 10), (20, 10), (20, 20)])
    modelspace.add_ellipse((40, 20), major_axis=(10, 0), ratio=0.5)
    modelspace.add_spline([(30, 5), (35, 8), (40, 5), (45, 8)])
    mesh = modelspace.add_polyface()
    mesh.append_face([(0, 0, 0), (500, 0, 0), (500, 500, 0)])
    path = directory / "pieces.dxf"
    document.saveas(path)
    return path


def truncated(path: Path) -> Path:
    """Copie tronquée de moitié du fichier."""
    data = path.read_bytes()
    target = path.with_name(f"truncated-{path.name}")
    target.write_bytes(data[: len(data) // 2])
    return target
