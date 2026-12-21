"""Contrôles du brut avant enregistrement."""

from typing import Literal

from dinosoft.cam.defaults import StockLimits
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.geometry import Axes
from dinosoft.recipe.models import Stock

_AXES: tuple[Literal["x", "y", "z"], ...] = ("x", "y", "z")
_DECIMALS = 3


def check_stock(stock: Stock, travel: Axes, limits: StockLimits) -> None:
    """Vérifie le brut, axe par axe dans l'ordre X, Y, Z.

    Lève ``stock.below_minimum`` si une dimension est sous le minimum de la configuration,
    puis ``stock.exceeds_travel`` si elle dépasse la course de la machine, avec l'excès
    en millimètres.
    """
    for axis in _AXES:
        size = getattr(stock, axis)
        if size < limits.min_dimension_mm:
            raise DinosoftError(
                ErrorCode.STOCK_BELOW_MINIMUM, axis=axis, min_mm=limits.min_dimension_mm
            )
        excess = size - getattr(travel, axis)
        if excess > 0:
            raise DinosoftError(
                ErrorCode.STOCK_EXCEEDS_TRAVEL, axis=axis, excess_mm=round(excess, _DECIMALS)
            )
