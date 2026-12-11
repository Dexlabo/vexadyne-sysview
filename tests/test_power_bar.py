"""Vexadyne SysView power bar — thin CPU · GPU · iGPU wattage strip.

Pins: the colour cutoffs (green < 60% < yellow < 85% < red of rated watts),
the 0-100% fill clamp, "no reading = 0 W" (the no-iGPU case), the iGPU alias
the aggregator adds, the hwmon ``power1_input`` fallback, and that the bar is
actually painted along the bottom of the composed frame.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from trcc.adapters.render.qt import QtRenderer
from trcc.adapters.sensors.hwmon import HwmonDevice
from trcc.core.models import (
    POWER_BAR_COLORS,
    POWER_BAR_HOT,
    POWER_BAR_PARTS,
    POWER_BAR_WARN,
    Kind,
    ProductInfo,
    Wire,
)
from trcc.core.protocol import FBL_PROFILES
from trcc.services.display import (
    DisplayService,
    power_bar_level,
    power_bar_segments,
)
from trcc.services.settings import Settings

from .conftest import FakeGpu
from .test_display_rotation import _StubOverlay, _theme
from .test_sensors import _sensors_with

_RATED = {p.label: p.rated_w for p in POWER_BAR_PARTS}


# ── colour cutoffs ────────────────────────────────────────────────────


@pytest.mark.parametrize("fraction,level", [
    (0.0, "good"),
    (POWER_BAR_WARN - 0.001, "good"),
    (POWER_BAR_WARN, "warn"),
    (POWER_BAR_HOT - 0.001, "warn"),
    (POWER_BAR_HOT, "hot"),
    (1.0, "hot"),
])
def test_level_cutoffs(fraction: float, level: str) -> None:
    assert power_bar_level(fraction) == level


# ── segment resolution ────────────────────────────────────────────────


def test_segments_number_the_watts_and_fill_by_rated_max() -> None:
    cpu_w = _RATED["CPU"] * 0.5
    segs = power_bar_segments({"cpu:power": cpu_w, "gpu:primary:power": 0.0})

    assert [s.label for s in segs] == [p.label for p in POWER_BAR_PARTS]
    cpu = segs[0]
    assert cpu.watts == cpu_w
    assert cpu.fraction == 0.5
    assert cpu.level == "good"
    assert cpu.text == f"CPU {cpu_w:.0f}W"


def test_missing_reading_is_zero_watts() -> None:
    """No iGPU (and a locked RAPL counter) reads 0 W, not an error."""
    segs = power_bar_segments({})

    assert all(s.watts == 0.0 and s.fraction == 0.0 for s in segs)
    assert segs[2].text == "iGPU 0W"


def test_fill_is_clamped_to_full() -> None:
    segs = power_bar_segments({"gpu:primary:power": _RATED["GPU"] * 1.3})

    assert segs[1].fraction == 1.0
    assert segs[1].level == "hot"


# ── aggregator iGPU alias ─────────────────────────────────────────────


def test_igpu_alias_points_at_the_integrated_gpu() -> None:
    igpu = FakeGpu(0, discrete=False, vendor="amd")
    igpu.values["power"] = 9.0
    dgpu = FakeGpu(0, discrete=True, vendor="nvidia")

    r = _sensors_with(gpus=[igpu, dgpu]).read_all()

    assert r["gpu:igpu:power"] == 9.0
    assert r["gpu:primary:power"] == dgpu.values["power"]


def test_no_integrated_gpu_means_no_igpu_key() -> None:
    r = _sensors_with(gpus=[FakeGpu(0, discrete=True, vendor="nvidia")]).read_all()

    assert "gpu:igpu:power" not in r


# ── hwmon power1_input fallback ───────────────────────────────────────


def test_read_power_prefers_average(tmp_path: Path) -> None:
    (tmp_path / "name").write_text("amdgpu\n")
    (tmp_path / "power1_average").write_text("12000000\n")
    (tmp_path / "power1_input").write_text("99000000\n")

    assert HwmonDevice(tmp_path).read_power(1) == 12.0


def test_read_power_falls_back_to_input(tmp_path: Path) -> None:
    (tmp_path / "name").write_text("amdgpu\n")
    (tmp_path / "power1_input").write_text("7500000\n")

    assert HwmonDevice(tmp_path).read_power(1) == 7.5


# ── painted on the frame ──────────────────────────────────────────────


def _display(tmp_home: Path) -> tuple[DisplayService, QtRenderer]:
    from trcc.adapters.theme.filesystem import FileContentStore
    from trcc.services.media import MediaService

    from .conftest import FakePaths
    paths = FakePaths(tmp_home)
    r = QtRenderer()
    return DisplayService(
        renderer=r, themes=FileContentStore(),
        overlay=_StubOverlay(r), settings=Settings(paths),
        media=MediaService(), paths=paths,
    ), r


def _info(native: tuple[int, int]) -> ProductInfo:
    return ProductInfo(
        vid=0x87AD, pid=0x70DB, vendor="Thermalright",
        product=f"LCD {native[0]}x{native[1]}", wire=Wire.BULK,
        kind=Kind.LCD, device_type=2, fbl=0, native_resolution=native,
        orientations=(0, 90, 180, 270),
    )


def _profile_for(size: tuple[int, int]):
    return next(p for p in FBL_PROFILES.values()
                if p.resolution == size and not p.rotate)


def _rgb(surface, x: int, y: int) -> tuple[int, int, int]:
    c = surface.pixelColor(x, y)
    return (c.red(), c.green(), c.blue())


def test_bar_is_painted_along_the_bottom(tmp_home: Path) -> None:
    display, _ = _display(tmp_home)
    profile = _profile_for((320, 320))
    info = _info(profile.resolution)
    w, h = profile.resolution
    sensors = {"cpu:power": _RATED["CPU"] * 0.95,          # red
               "gpu:primary:power": _RATED["GPU"] * 0.7}   # yellow

    surface = display.build_preview_surface(
        info=info, theme=_theme(), sensors=sensors, profile=profile,
    )

    seg_w = w // len(POWER_BAR_PARTS)
    y = h - 4
    assert _rgb(surface, 4, y) == POWER_BAR_COLORS["hot"]
    assert _rgb(surface, seg_w + 4, y) == POWER_BAR_COLORS["warn"]


def test_bar_can_be_turned_off(tmp_home: Path) -> None:
    display, _ = _display(tmp_home)
    profile = _profile_for((320, 320))
    info = _info(profile.resolution)
    display._settings.set_power_bar(info.key, False)

    surface = display.build_preview_surface(
        info=info, theme=_theme(),
        sensors={"cpu:power": _RATED["CPU"]}, profile=profile,
    )

    assert _rgb(surface, 4, profile.resolution[1] - 4) != POWER_BAR_COLORS["hot"]
