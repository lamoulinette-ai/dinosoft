"""Routes des profils de machine."""

from fastapi import APIRouter
from pydantic import BaseModel

from dinosoft.machine.profile import MachineProfile, profile_from_fluidnc_config
from dinosoft.storage import MachineProfileStore, ProfileList


class FluidNCImport(BaseModel):
    """Contenu d'un config.yaml FluidNC à transformer en profil."""

    profile_id: str
    config_yaml: str
    name: str | None = None


class ActiveProfileChoice(BaseModel):
    """Profil à rendre actif."""

    profile_id: str


def machine_router(profiles: MachineProfileStore) -> APIRouter:
    """Routes ``/api/machine/profiles``."""
    router = APIRouter(prefix="/api/machine/profiles")

    @router.get("")
    def list_profiles() -> ProfileList:
        return profiles.list()

    @router.post("/fluidnc")
    def import_fluidnc(body: FluidNCImport) -> MachineProfile:
        profile = profile_from_fluidnc_config(
            body.config_yaml, profile_id=body.profile_id, name=body.name
        )
        return profiles.save(profile)

    @router.put("/active")
    def activate_profile(body: ActiveProfileChoice) -> ProfileList:
        return profiles.activate(body.profile_id)

    return router
