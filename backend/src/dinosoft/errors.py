"""Codes d'erreur stables, traduits par l'interface (jamais de texte localisé ici)."""

from enum import StrEnum


class ErrorCode(StrEnum):
    """Identifiants d'erreur partagés entre le serveur et l'interface (clés i18n)."""

    MACHINE_DISCONNECTED = "machine.disconnected"
    MACHINE_ALARM = "machine.alarm"
    MACHINE_TIMEOUT = "machine.timeout"
    MACHINE_REJECTED = "machine.rejected"
    PROFILE_INVALID = "profile.invalid"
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
