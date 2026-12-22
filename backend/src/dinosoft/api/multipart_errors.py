"""Réponse aux envois de dessin de pièce dont le formulaire multipart est illisible."""

from fastapi import Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException

from dinosoft.api.upload_limit import PART_UPLOAD_PATH
from dinosoft.errors import ErrorCode

_BAD_REQUEST = 400
_STATUS = 422


async def part_upload_http_error(request: Request, exc: Exception) -> Response:
    """Répond ``part.unreadable`` à un ``POST`` de pièce refusé en 400 par l'analyse du
    formulaire ; toute autre erreur HTTP garde la réponse standard de FastAPI.
    """
    if not isinstance(exc, HTTPException):
        raise exc
    if (
        exc.status_code == _BAD_REQUEST
        and request.method == "POST"
        and PART_UPLOAD_PATH.fullmatch(request.scope["path"])
    ):
        return JSONResponse(
            status_code=_STATUS, content={"code": ErrorCode.PART_UNREADABLE.value, "params": {}}
        )
    return await http_exception_handler(request, exc)
