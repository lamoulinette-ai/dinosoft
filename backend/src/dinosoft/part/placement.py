"""Placement de la pièce sur le brut et contrôle des marges."""

from typing import Literal

from dinosoft.cam.defaults import PartImportDefaults
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.part.geometry import rotate_geometry
from dinosoft.recipe.models import PartGeometry, PartPlacement, Stock

_DECIMALS = 3


def centered_placement(geometry: PartGeometry, stock: Stock) -> PartPlacement:
    """Placement qui centre la pièce, sans rotation, sur le brut."""
    box = geometry.bounding_box
    return PartPlacement(
        offset_x_mm=(stock.x - (box.max_x - box.min_x)) / 2,
        offset_y_mm=(stock.y - (box.max_y - box.min_y)) / 2,
    )


def effective_placement(
    geometry: PartGeometry, placement: PartPlacement | None, stock: Stock | None
) -> PartPlacement | None:
    """Placement appliqué : celui choisi, sinon le centrage ; ``None`` sans brut."""
    if stock is None:
        return None
    return placement if placement is not None else centered_placement(geometry, stock)


def _axis_excess(offset: float, size: float, stock_size: float, margin: float) -> float:
    return max(margin - offset, offset + size + margin - stock_size)


def check_part_fits(
    geometry: PartGeometry,
    placement: PartPlacement | None,
    stock: Stock,
    defaults: PartImportDefaults,
) -> None:
    """Vérifie que la pièce placée, marge comprise, reste dans le brut, en X puis en Y.

    La marge est celle du placement, sinon ``part_import.min_margin_mm``. Lève
    ``part.exceeds_stock`` avec l'axe et le plus grand dépassement de cet axe.
    """
    applied = placement if placement is not None else centered_placement(geometry, stock)
    margin = defaults.min_margin_mm if applied.margin_mm is None else applied.margin_mm
    box = rotate_geometry(geometry, applied.rotation_deg).bounding_box
    axes: tuple[tuple[Literal["x", "y"], float, float, float], ...] = (
        ("x", applied.offset_x_mm, box.max_x, stock.x),
        ("y", applied.offset_y_mm, box.max_y, stock.y),
    )
    for axis, offset, size, stock_size in axes:
        excess = round(_axis_excess(offset, size, stock_size, margin), _DECIMALS)
        if excess > 0:
            raise DinosoftError(ErrorCode.PART_EXCEEDS_STOCK, axis=axis, excess_mm=excess)
