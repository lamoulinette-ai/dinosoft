"""Réponse aux corps de requête refusés par la validation."""

import math

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

_STATUS = 422


def finite_json(value: object) -> object:
    """Copie de ``value`` où chaque nombre non fini devient sa représentation texte."""
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {key: finite_json(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [finite_json(item) for item in value]
    return value


async def validation_error(_: Request, exc: Exception) -> JSONResponse:
    """Réponse 422 ``{"detail": [...]}`` de FastAPI, sérialisable même pour NaN et l'infini."""
    errors = exc.errors() if isinstance(exc, RequestValidationError) else []
    return JSONResponse(
        status_code=_STATUS, content={"detail": finite_json(jsonable_encoder(errors))}
    )
