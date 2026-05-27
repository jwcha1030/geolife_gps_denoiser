import numpy as np

from kalman_geolife import geo


def test_origin_maps_to_zero():
    x, y = geo.latlon_to_xy(39.9847, 116.3184, 39.9847, 116.3184)
    assert abs(float(x)) < 1e-9
    assert abs(float(y)) < 1e-9


def test_roundtrip_recovers_latlon():
    lat0, lon0 = 39.9847, 116.3184
    rng = np.random.default_rng(0)
    lats = lat0 + rng.normal(0, 0.01, 50)
    lons = lon0 + rng.normal(0, 0.01, 50)
    x, y = geo.latlon_to_xy(lats, lons, lat0, lon0)
    lat2, lon2 = geo.xy_to_latlon(x, y, lat0, lon0)
    assert np.allclose(lats, lat2, atol=1e-9)
    assert np.allclose(lons, lon2, atol=1e-9)


def test_haversine_one_degree_latitude():
    # 1 degree of latitude ~ R * pi/180 for R = 6_371_000
    d = float(geo.haversine_distance(0.0, 0.0, 1.0, 0.0))
    assert abs(d - 111194.9) < 5.0


def test_haversine_zero_distance():
    assert float(geo.haversine_distance(10.0, 20.0, 10.0, 20.0)) == 0.0


def test_haversine_symmetric():
    a = float(geo.haversine_distance(39.0, 116.0, 39.01, 116.02))
    b = float(geo.haversine_distance(39.01, 116.02, 39.0, 116.0))
    assert abs(a - b) < 1e-6


def test_path_length_three_unit_sides():
    x = [0.0, 1.0, 1.0, 0.0]
    y = [0.0, 0.0, 1.0, 1.0]
    assert abs(geo.path_length(x, y) - 3.0) < 1e-9


def test_path_length_single_point_is_zero():
    assert geo.path_length([0.0], [0.0]) == 0.0


def test_local_xy_matches_haversine_for_short_distance():
    lat0, lon0 = 39.9847, 116.3184
    lat1, lon1 = 39.9850, 116.3190
    x, y = geo.latlon_to_xy([lat1], [lon1], lat0, lon0)
    d_xy = float(np.hypot(x[0], y[0]))
    d_hav = float(geo.haversine_distance(lat0, lon0, lat1, lon1))
    assert abs(d_xy - d_hav) / d_hav < 0.01
