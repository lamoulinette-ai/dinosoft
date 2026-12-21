import pytest

from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.machine.profile import MachineProfile, profile_from_fluidnc_config


def test_profile_reads_fluidnc_axes(profile: MachineProfile) -> None:
    assert profile.name == "Machine de test Dinosoft"
    assert profile.controller == "fluidnc"
    assert (profile.travel.x, profile.travel.y, profile.travel.z) == (600, 400, 100)
    assert profile.max_rate_mm_per_min.z == 1000
    assert profile.acceleration_mm_per_s2.x == 100


def test_profile_detects_spindle_probe_and_homing(profile: MachineProfile) -> None:
    assert profile.spindle.kind == "pwm"
    assert profile.spindle.min_rpm == 6000
    assert profile.spindle.max_rpm == 24000
    assert profile.has_probe
    assert profile.has_homing


def test_profile_without_spindle_or_probe_is_manual() -> None:
    text = """
axes:
  x: {max_rate_mm_per_min: 2000, acceleration_mm_per_sec2: 50, max_travel_mm: 300}
  y: {max_rate_mm_per_min: 2000, acceleration_mm_per_sec2: 50, max_travel_mm: 300}
  z: {max_rate_mm_per_min: 500, acceleration_mm_per_sec2: 20, max_travel_mm: 80}
probe:
  pin: NO_PIN
"""
    profile = profile_from_fluidnc_config(text, profile_id="bare", name="Nue")
    assert profile.name == "Nue"
    assert profile.spindle.kind == "manual"
    assert not profile.has_probe
    assert not profile.has_homing


@pytest.mark.parametrize(
    ("text", "field"),
    [
        ("not: [valid", "yaml"),
        ("- a list", "yaml"),
        ("name: x", "axes"),
        ("axes:\n  x: {}\n  y: {}\n  z: {}", "axes.x.max_travel_mm"),
    ],
)
def test_invalid_config_raises_profile_invalid(text: str, field: str) -> None:
    with pytest.raises(DinosoftError) as info:
        profile_from_fluidnc_config(text, profile_id="bad")
    assert info.value.code is ErrorCode.PROFILE_INVALID
    assert info.value.params["field"] == field
