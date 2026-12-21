"""Profil de machine, partageable entre fablabs, et import depuis un config.yaml FluidNC."""

import re
from typing import Annotated, Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.geometry import Axes

SpindleKind = Literal["pwm", "relay", "vfd", "manual"]

_PWM_KEYS = {"PWM", "10V", "BESC"}
_RELAY_KEYS = {"Relay"}
_VFD_KEYS = {
    "Huanyang",
    "H2A",
    "H100",
    "YL620",
    "DanfossVLT2800",
    "NowForever",
    "MitsubishiFR",
    "SiemensV20",
    "ModbusVFD",
}


class SpindleProfile(BaseModel):
    """Broche ou défonceuse de la machine."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: SpindleKind
    min_rpm: float | None = None
    max_rpm: float | None = None


class MachineProfile(BaseModel):
    """Description d'une machine, sans texte localisé."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    name: str
    controller: Literal["fluidnc", "grbl", "grblhal"]
    travel: Axes
    max_rate_mm_per_min: Axes
    acceleration_mm_per_s2: Axes
    spindle: SpindleProfile
    has_probe: bool
    has_homing: bool
    rigidity: Annotated[float, Field(ge=0.2, le=1.0)] = 0.6
    """Coefficient de rigidité (0,2 = très souple, 1 = machine industrielle).

    Il n'est pas dans le config.yaml : l'encadrant le règle.
    """


def _axis(axes: dict[str, Any], name: str) -> dict[str, Any]:
    value = axes.get(name)
    if not isinstance(value, dict):
        raise DinosoftError(ErrorCode.PROFILE_INVALID, field=f"axes.{name}")
    return value


def _number(block: dict[str, Any], key: str, axis: str) -> float:
    value = block.get(key)
    if not isinstance(value, int | float):
        raise DinosoftError(ErrorCode.PROFILE_INVALID, field=f"axes.{axis}.{key}")
    return float(value)


def _has_homing(block: dict[str, Any]) -> bool:
    homing = block.get("homing")
    if not isinstance(homing, dict):
        return False
    cycle = homing.get("cycle", 0)
    return isinstance(cycle, int) and cycle > 0


def _rpm_range(spindle_block: object) -> tuple[float | None, float | None]:
    if not isinstance(spindle_block, dict):
        return None, None
    speed_map = spindle_block.get("speed_map")
    if not isinstance(speed_map, str):
        return None, None
    speeds = [float(m) for m in re.findall(r"(\d+(?:\.\d+)?)=", speed_map)]
    nonzero = [s for s in speeds if s > 0]
    if not nonzero:
        return None, None
    return min(nonzero), max(speeds)


def _spindle(config: dict[str, Any]) -> SpindleProfile:
    for keys, kind in ((_VFD_KEYS, "vfd"), (_PWM_KEYS, "pwm"), (_RELAY_KEYS, "relay")):
        for key in keys:
            if key in config:
                min_rpm, max_rpm = _rpm_range(config[key])
                return SpindleProfile(kind=kind, min_rpm=min_rpm, max_rpm=max_rpm)
    return SpindleProfile(kind="manual")


def _has_probe(config: dict[str, Any]) -> bool:
    probe = config.get("probe")
    if not isinstance(probe, dict):
        return False
    pin = probe.get("pin")
    return isinstance(pin, str) and pin.strip().upper() not in {"", "NO_PIN"}


def profile_from_fluidnc_config(
    text: str, *, profile_id: str, name: str | None = None
) -> MachineProfile:
    """Construit un profil à partir du contenu d'un config.yaml FluidNC.

    Seules les valeurs présentes dans le fichier sont reprises ; la rigidité garde sa
    valeur par défaut et doit être réglée par l'encadrant.
    """
    try:
        config = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise DinosoftError(ErrorCode.PROFILE_INVALID, field="yaml") from exc
    if not isinstance(config, dict):
        raise DinosoftError(ErrorCode.PROFILE_INVALID, field="yaml")
    axes = config.get("axes")
    if not isinstance(axes, dict):
        raise DinosoftError(ErrorCode.PROFILE_INVALID, field="axes")

    blocks = {axis: _axis(axes, axis) for axis in ("x", "y", "z")}

    def per_axis(key: str) -> Axes:
        return Axes(**{axis: _number(block, key, axis) for axis, block in blocks.items()})

    config_name = config.get("name")
    return MachineProfile(
        id=profile_id,
        name=name or (config_name if isinstance(config_name, str) else profile_id),
        controller="fluidnc",
        travel=per_axis("max_travel_mm"),
        max_rate_mm_per_min=per_axis("max_rate_mm_per_min"),
        acceleration_mm_per_s2=per_axis("acceleration_mm_per_sec2"),
        spindle=_spindle(config),
        has_probe=_has_probe(config),
        has_homing=any(_has_homing(block) for block in blocks.values()),
    )
