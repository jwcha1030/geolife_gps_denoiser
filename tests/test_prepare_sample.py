import math
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import prepare_sample  # noqa: E402


def test_parse_plt_skips_header_and_converts_altitude():
    text = "\n".join(
        [
            "Geolife trajectory",
            "WGS 84",
            "Altitude is in Feet",
            "Reserved 3",
            "0,2,255,My Track,0,0,2,8421376",
            "0",
            "39.984702,116.318417,0,492,39744.12,2008-10-23,02:53:04",
            "39.984683,116.318450,0,-777,39744.12,2008-10-23,02:53:10",
        ]
    )
    lats, lons, alts, times = prepare_sample.parse_plt(text)
    assert lats == [39.984702, 39.984683]
    assert lons == [116.318417, 116.318450]
    assert abs(alts[0] - 492 * 0.3048) < 1e-6
    assert math.isnan(alts[1])  # -777 -> missing
    assert times[0] == "2008-10-23T02:53:04"
    assert times[1] == "2008-10-23T02:53:10"


def test_parse_plt_ignores_short_lines():
    text = "\n".join(["h1", "h2", "h3", "h4", "h5", "h6", "bad,line", ""])
    lats, lons, alts, times = prepare_sample.parse_plt(text)
    assert lats == []
