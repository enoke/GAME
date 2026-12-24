"""Offline checks of the GSI elevation reader."""
import io

import numpy as np
import pytest
from PIL import Image

from worldgen.geo import Grid, LocalFrame
from worldgen.sources import elevation_japan as japan


def encode(height):
    value = np.where(np.isnan(height), 2**23, np.round(np.nan_to_num(height) * 100).astype(int) % 2**24)
    pixels = np.dstack([value >> 16, value >> 8 & 255, value & 255]).astype(np.uint8)
    buffer = io.BytesIO()
    Image.fromarray(pixels, "RGB").save(buffer, "PNG")
    return buffer.getvalue()


@pytest.mark.parametrize("name,lat,lon,inside", [
    ("Fuji", 35.36, 138.73, True), ("Wakkanai", 45.4, 141.7, True), ("Naha", 26.2, 127.7, True), ("Tsushima", 34.4, 129.3, True),
    ("Yonaguni", 24.45, 123.0, True), ("Busan", 35.1, 129.05, False), ("Taipei", 25.03, 121.56, False), ("Yushan", 23.47, 120.95, False),
    ("Ulleungdo", 37.5, 130.87, False), ("Vladivostok", 43.1, 131.9, False), ("Korsakov", 46.6, 142.8, False), ("Shanghai", 31.2, 121.5, False)])
def test_covers(name, lat, lon, inside):
    assert japan.covers(lat, lon) is inside


def test_decode_reads_heights_depths_and_gaps():
    height = np.full((256, 256), 3774.48)
    height[0, 0], height[0, 1], height[0, 2] = np.nan, -3.21, 0.0
    result = japan.decode(encode(height))
    assert np.isnan(result[0, 0]) and result[0, 1] == pytest.approx(-3.21, abs=0.005) and result[0, 2] == 0
    assert result[5, 5] == pytest.approx(3774.48, abs=0.005)


def test_fill_leaves_no_step_and_keeps_water_level():
    x = np.arange(200.0) * 2
    coarse = np.tile(x * 0.5, (200, 1)).astype(np.float32)
    fine = coarse + 4
    fine[80:120, 80:120] = np.nan
    result = japan.fill(fine, coarse, 2.0)
    assert np.isfinite(result).all()
    assert np.abs(np.diff(result, axis=0)).max() < 1.0  # without the correction this would be 4
    assert abs(result[100, 100] - coarse[100, 100]) < 0.01
    lake = np.full((200, 200), 830.5, np.float32)
    shore = lake + 0.4
    shore[:, 100:] = np.nan
    assert (japan.fill(shore, lake, 2.0)[:, 105:] == 830.5).all()


def test_read_places_tiles_correctly(monkeypatch):
    """The fake tiles store their own latitude and longitude, so any shift shows up."""
    def fake(layer, zoom, x, y):
        side = 256 * 2**zoom
        column, row = np.meshgrid(x * 256 + np.arange(256) + 0.5, y * 256 + np.arange(256) + 0.5)
        lon = column / side * 360 - 180
        lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * row / side))))
        value = ((lat - 35) * 1000 + (lon - 138) * 1000).astype(np.float32)
        if layer == "dem1a_png":
            value[:, :] = np.where(lon > 138.73, np.nan, value)
        return value if layer in ("dem1a_png", "dem_png") else None
    monkeypatch.setattr(japan, "_tile", fake)
    frame, grid = LocalFrame(35.36, 138.73), Grid(128, 8.0)
    height, metres, name, credit = japan.read(frame, grid)
    lat, lon = frame.to_latlon(*np.meshgrid(grid.x(), grid.y()))
    assert np.abs(height - ((lat - 35) * 1000 + (lon - 138) * 1000)).max() < 0.02
    assert "DEM1A" in name and "DEM10B" in name and metres in (1.0, 10.0)
    assert set(credit) == {"source", "license", "credit", "url"}


def test_read_outside_the_tiles_is_empty(monkeypatch):
    monkeypatch.setattr(japan, "_tile", lambda *_: None)
    assert np.isnan(japan.read(LocalFrame(35.36, 138.73), Grid(16, 8.0))[0]).all()
