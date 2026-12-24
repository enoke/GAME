import io
import zipfile

import numpy as np
import pytest

from worldgen import cache
from worldgen.geo import Grid, LocalFrame
from worldgen.sources import elevation_taiwan as taiwan

SUMMIT = (23.4699871, 120.9572739)


@pytest.fixture
def server(tmp_path, monkeypatch):
    """A county zip with the six sheets around the summit, holding a tilted plane."""
    monkeypatch.setattr(cache, "CACHE_DIR", tmp_path)
    frame = LocalFrame(*SUMMIT)
    from pyproj import Transformer

    to_metres = Transformer.from_crs("EPSG:4326", taiwan.CRS, always_xy=True)
    east, north = to_metres.transform(SUMMIT[1], SUMMIT[0])
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in taiwan.sheets(frame.bounds(600)):
            archive.writestr(f"{name}dem.hdr", "header")
            e, n = np.meshgrid(np.arange(-800, 801, 20) + east // 20 * 20, np.arange(-800, 801, 20) + north // 20 * 20)
            height = 3000 + (e - east) * 0.5 + (n - north) * 0.25
            archive.writestr(f"{name}dem.grd", "\n".join(f"{a:.0f} {b:.0f} {h:.2f}" for a, b, h in zip(e.ravel(), n.ravel(), height.ravel())))
    data = buffer.getvalue()
    listing = "圖資名稱,連結網址\n不分幅_全台20MDEM(2026),https://x/all.zip\n分幅_南投縣20MDEM(2026),https://x/a.zip\n".encode("utf-8-sig")
    monkeypatch.setattr(taiwan, "_get", lambda url, first=None, last=None, attempts=3: listing if url == taiwan.LISTING else data[first:last + 1])

    class Remote(io.BytesIO):
        def __init__(self, url):
            assert url == "https://x/a.zip"
            super().__init__(data)

    monkeypatch.setattr(taiwan, "_Remote", Remote)
    return frame


def test_sheet_numbers_match_the_published_ones():
    # South-west corners stated in the published header files.
    assert taiwan.sheet_name(23.4876, 120.8126) == "95191003"
    assert taiwan.sheet_name(*SUMMIT) == "95191019"
    assert taiwan.sheet_name(22.99, 120.26) == "94181001"


def test_covers_only_the_main_projection_zone(server):
    assert taiwan.covers(*SUMMIT)
    assert not taiwan.covers(35.3606, 138.7274)
    assert not taiwan.covers(24.44, 118.32)  # Kinmen uses another zone


def test_plane_is_reproduced_on_the_local_grid(server):
    grid = Grid(256, 2.0)
    height, resolution, name, credit = taiwan.read(server, grid)
    assert height.shape == (256, 256) and height.dtype == np.float32 and np.isfinite(height).all()
    assert resolution == 20 and credit["license"] and name
    x, y = np.meshgrid(grid.x(), grid.y())
    # The two projections differ by a slight rotation and scale, hence the tolerance.
    assert np.abs(height - (3000 + x * 0.5 + y * 0.25)).max() < 0.6


def test_damaged_sheet_is_refused(server):
    place = list(taiwan._index().values())[0]
    with pytest.raises(OSError, match="damaged"):
        taiwan._sheet([*place[:3], place[3] ^ 1])
