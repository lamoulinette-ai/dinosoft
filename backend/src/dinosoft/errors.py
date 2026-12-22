"""Codes d'erreur stables, traduits par l'interface."""

from enum import StrEnum


class ErrorCode(StrEnum):
    """Identifiants d'erreur partagés entre le serveur et l'interface (clés i18n)."""

    MACHINE_DISCONNECTED = "machine.disconnected"
    MACHINE_ALARM = "machine.alarm"
    MACHINE_TIMEOUT = "machine.timeout"
    MACHINE_REJECTED = "machine.rejected"
    PROFILE_INVALID = "profile.invalid"
    PROFILE_NOT_FOUND = "profile.not_found"
    RECIPE_NOT_FOUND = "recipe.not_found"
    RECIPE_UNREADABLE = "recipe.unreadable"
    STOCK_EXCEEDS_TRAVEL = "stock.exceeds_travel"
    STOCK_BELOW_MINIMUM = "stock.below_minimum"
    PART_UNSUPPORTED_FORMAT = "part.unsupported_format"
    PART_UNREADABLE = "part.unreadable"
    PART_EMPTY = "part.empty"
    PART_EXCEEDS_STOCK = "part.exceeds_stock"
    PART_TOO_LARGE = "part.too_large"
    PART_TOO_COMPLEX = "part.too_complex"
    PART_NOT_FOUND = "part.not_found"
    PART_FILE_NAME_TOO_LONG = "part.file_name_too_long"
    MATERIAL_UNKNOWN = "material.unknown"
    STOCK_TOO_SMALL = "cam.stock_too_small"
    DEPTH_INVALID = "cam.depth_invalid"


type ErrorParam = str | int | float


class DinosoftError(Exception):
    """Erreur métier portant un code stable et des paramètres pour la traduction."""

    def __init__(self, code: ErrorCode, **params: ErrorParam) -> None:
        super().__init__(f"{code.value} {params}" if params else code.value)
        self.code = code
        self.params: dict[str, ErrorParam] = params
