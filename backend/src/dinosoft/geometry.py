"""Types géométriques communs (unités : millimètres)."""

from pydantic import BaseModel, ConfigDict


class Axes(BaseModel):
    """Une valeur par axe linéaire X, Y, Z."""

    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)

    x: float
    y: float
    z: float
