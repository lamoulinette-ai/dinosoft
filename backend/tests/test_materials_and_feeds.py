import pytest

from dinosoft.cam.defaults import MachiningDefaults
from dinosoft.cam.feeds import compute_cutting_params
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.machine.profile import MachineProfile, SpindleProfile
from dinosoft.materials.library import MaterialLibrary
from dinosoft.recipe.models import Tool


def test_builtin_library_has_wood_first(library: MaterialLibrary) -> None:
    ids = {m.id for m in library.materials}
    assert {"wood.pine", "wood.oak", "panel.mdf"} <= ids


def test_unknown_material(library: MaterialLibrary) -> None:
    with pytest.raises(DinosoftError) as info:
        library.get("metal.unobtainium")
    assert info.value.code is ErrorCode.MATERIAL_UNKNOWN


def test_chip_load_is_interpolated(library: MaterialLibrary) -> None:
    pine = library.get("wood.pine")
    assert pine.chip_load_for(4.5) == pytest.approx(0.075)
    assert pine.chip_load_for(1.0) == 0.05
    assert pine.chip_load_for(12.0) == 0.13


def test_params_respect_machine_limits(
    library: MaterialLibrary,
    profile: MachineProfile,
    flat_6mm: Tool,
    machining: MachiningDefaults,
) -> None:
    params = compute_cutting_params(library.get("wood.pine"), flat_6mm, profile, machining)
    assert 6000 <= params.spindle_rpm <= 24000
    assert params.feed_mm_per_min <= 3000
    assert params.plunge_mm_per_min <= 1000
    assert 0 < params.depth_per_pass_mm <= flat_6mm.flute_length
    assert not params.manual_spindle


def test_softer_machine_cuts_slower(
    library: MaterialLibrary,
    profile: MachineProfile,
    flat_6mm: Tool,
    machining: MachiningDefaults,
) -> None:
    stiff = profile.model_copy(update={"rigidity": 1.0})
    soft = profile.model_copy(update={"rigidity": 0.3})
    oak = library.get("wood.oak")
    fast = compute_cutting_params(oak, flat_6mm, stiff, machining)
    slow = compute_cutting_params(oak, flat_6mm, soft, machining)
    assert slow.depth_per_pass_mm < fast.depth_per_pass_mm


def test_router_needs_manual_speed(
    library: MaterialLibrary,
    profile: MachineProfile,
    flat_6mm: Tool,
    machining: MachiningDefaults,
) -> None:
    router = profile.model_copy(update={"spindle": SpindleProfile(kind="manual")})
    params = compute_cutting_params(library.get("panel.mdf"), flat_6mm, router, machining)
    assert params.manual_spindle


def test_defaults_fill_missing_spindle_range(
    library: MaterialLibrary,
    profile: MachineProfile,
    flat_6mm: Tool,
    machining: MachiningDefaults,
) -> None:
    bare = profile.model_copy(update={"spindle": SpindleProfile(kind="manual")})
    params = compute_cutting_params(library.get("wood.pine"), flat_6mm, bare, machining)
    assert machining.spindle.min_rpm <= params.spindle_rpm <= machining.spindle.max_rpm
    assert params.plunge_mm_per_min == round(params.feed_mm_per_min * machining.feeds.plunge_ratio)
