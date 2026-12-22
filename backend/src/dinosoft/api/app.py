"""Application FastAPI : contrat entre le serveur et l'interface (schéma OpenAPI)."""

from datetime import timedelta

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from pydantic import BaseModel, ConfigDict
from pydantic_ai import Agent
from starlette.exceptions import HTTPException

from dinosoft import __version__
from dinosoft.api.machine_routes import machine_router
from dinosoft.api.multipart_errors import part_upload_http_error
from dinosoft.api.part_routes import part_router
from dinosoft.api.recipe_routes import recipe_router
from dinosoft.api.upload_limit import UploadLimitMiddleware
from dinosoft.api.validation import validation_error
from dinosoft.cam.defaults import load_machining_defaults
from dinosoft.cam.facing import FacingRequest, facing_program
from dinosoft.cam.feeds import CuttingParams, compute_cutting_params
from dinosoft.errors import DinosoftError, ErrorParam
from dinosoft.machine.profile import MachineProfile
from dinosoft.materials.library import Material, load_builtin_library
from dinosoft.part.cache import GeometryCache
from dinosoft.recipe.models import Stock, Tool
from dinosoft.settings import Settings
from dinosoft.storage import (
    MachineProfileStore,
    PartFileStore,
    RecipeStore,
    load_example_profile,
    load_storage_config,
)
from dinosoft.telemetry import setup_telemetry


class Health(BaseModel):
    """Réponse de /api/health."""

    status: str
    version: str


class ApiError(BaseModel):
    """Erreur renvoyée à l'interface, qui traduit ``code`` (clé i18n ``errors.<code>``)."""

    code: str
    params: dict[str, ErrorParam]


class FacingPlanRequest(BaseModel):
    """Demande de surfaçage depuis l'étape Préparation."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    stock: Stock
    tool: Tool
    profile: MachineProfile
    facing: FacingRequest


class FacingPlan(BaseModel):
    """Paramètres proposés et programme G-code."""

    params: CuttingParams
    gcode: list[str]


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construit l'application (une instance par test, une en production)."""
    settings = settings or Settings.from_env()
    setup_telemetry(settings.service_name, settings.otlp_endpoint)
    Agent.instrument_all()

    app = FastAPI(title="Dinosoft", version=__version__)
    materials = load_builtin_library()
    machining = load_machining_defaults()
    profiles = MachineProfileStore(settings.data_dir, load_example_profile())
    recipes = RecipeStore(settings.data_dir)
    retention = load_storage_config().recipes.empty_draft_retention_days
    recipes.remove_empty_drafts(timedelta(days=retention))
    parts = PartFileStore(settings.data_dir)
    cache = GeometryCache()

    @app.exception_handler(DinosoftError)
    async def _dinosoft_error(_: Request, exc: DinosoftError) -> JSONResponse:
        body = ApiError(code=exc.code.value, params=exc.params)
        return JSONResponse(status_code=422, content=body.model_dump())

    app.add_exception_handler(RequestValidationError, validation_error)
    app.add_exception_handler(HTTPException, part_upload_http_error)

    @app.get("/api/health")
    def health() -> Health:
        return Health(status="ok", version=__version__)

    @app.get("/api/materials")
    def list_materials() -> list[Material]:
        return materials.materials

    @app.post("/api/cam/facing")
    def plan_facing(body: FacingPlanRequest) -> FacingPlan:
        material = materials.get(body.stock.material_id)
        params = compute_cutting_params(material, body.tool, body.profile, machining)
        gcode = facing_program(body.stock, body.tool, body.facing, params, machining)
        return FacingPlan(params=params, gcode=gcode)

    app.include_router(machine_router(profiles))
    app.include_router(recipe_router(recipes, profiles, parts, cache, materials, machining))
    app.include_router(part_router(recipes, parts, cache, machining.part_import))
    app.add_middleware(UploadLimitMiddleware, defaults=machining.part_import)
    FastAPIInstrumentor.instrument_app(app)
    return app


def run() -> None:
    """Point d'entrée « dinosoft » : serveur local de l'atelier."""
    import uvicorn

    uvicorn.run(create_app(), host="0.0.0.0", port=8000)
