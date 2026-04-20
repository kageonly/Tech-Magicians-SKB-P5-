"""DriftCast Backend API tests.

Covers root, debris, gyres, zones, simulate (POST/GET), export (geojson/csv),
validation, path integrity, ensemble envelope widening, and zone scoring.
"""
import os
import csv
import io
import json
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://dashboard-fix-85.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="session")
def http():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ---------------- Root / metadata ----------------

class TestRoot:
    def test_root_ok(self, http):
        r = http.get(f"{API}/")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body.get("ok") is True
        assert body.get("service") == "DriftCast"


# ---------------- Seed datasets ----------------

class TestSeedData:
    def test_debris_count_and_shape(self, http):
        r = http.get(f"{API}/debris")
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        assert len(data) == 46, f"expected 46 debris points, got {len(data)}"
        sample = data[0]
        for k in ("id", "lat", "lon", "density_km2", "source"):
            assert k in sample, f"missing key {k} in debris point: {sample}"
        # note may be None but key should exist
        assert "note" in sample
        # Basic value sanity
        assert -90 <= sample["lat"] <= 90
        assert -180 <= sample["lon"] <= 180
        assert sample["density_km2"] > 0

    def test_gyres(self, http):
        r = http.get(f"{API}/gyres")
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        assert len(data) == 5, f"expected 5 gyres, got {len(data)}"
        for g in data:
            for k in ("name", "lat", "lon", "radius_km", "severity"):
                assert k in g
        names = {g["name"] for g in data}
        assert any("Pacific" in n for n in names)

    def test_zones(self, http):
        r = http.get(f"{API}/zones")
        assert r.status_code == 200, r.text
        data = r.json()
        assert isinstance(data, list)
        assert len(data) == 13, f"expected 13 sensitive zones, got {len(data)}"
        for z in data:
            for k in ("id", "name", "lat_min", "lat_max", "lon_min", "lon_max", "weight", "category"):
                assert k in z
            assert z["lat_min"] < z["lat_max"]
            # Allow lon_min == lon_max edge but normally strict <
            assert z["lon_min"] <= z["lon_max"]


# ---------------- Simulation ----------------

@pytest.fixture(scope="module")
def sim_7d():
    """Run a 7-day simulation once and reuse."""
    payload = {"lat": 32.0, "lon": -145.0, "days": 7, "n_particles": 10}
    t0 = time.time()
    r = requests.post(f"{API}/simulate", json=payload, timeout=90)
    elapsed = time.time() - t0
    assert r.status_code == 200, f"simulate failed: {r.status_code} {r.text}"
    body = r.json()
    body["_elapsed"] = elapsed
    return body


class TestSimulate:
    def test_simulate_7d_basic(self, sim_7d):
        body = sim_7d
        assert body["_elapsed"] < 60, f"7-day simulation took {body['_elapsed']:.1f}s (>60s)"
        assert "id" in body and isinstance(body["id"], str)
        result = body["result"]
        assert "mean_path" in result
        assert "ensemble" in result
        assert "envelope" in result
        # length == days*24 + 1
        assert len(result["mean_path"]) == 7 * 24 + 1, f"mean_path length {len(result['mean_path'])} != 169"
        assert len(result["ensemble"]) == 10, f"ensemble particle count {len(result['ensemble'])} != 10"
        for track in result["ensemble"]:
            assert len(track) == 7 * 24 + 1
        # envelope keys
        env0 = result["envelope"][0]
        for k in ("lat_lo", "lat_hi", "lon_lo", "lon_hi"):
            assert k in env0
        # hotspot + scoring
        assert "hotspot_points" in body and isinstance(body["hotspot_points"], list) and len(body["hotspot_points"]) > 0
        assert "scoring" in body and isinstance(body["scoring"], list)

    def test_path_drifts(self, sim_7d):
        path = sim_7d["result"]["mean_path"]
        # At GPGP core there should be measurable movement across the 7 days
        start = path[0]
        end = path[-1]
        assert (start["lat"], start["lon"]) != (end["lat"], end["lon"]), "particle did not move at all"
        # Sum of consecutive small movements > 0
        moves = sum(
            abs(path[i + 1]["lat"] - path[i]["lat"]) + abs(path[i + 1]["lon"] - path[i]["lon"])
            for i in range(len(path) - 1)
        )
        assert moves > 0.0

    def test_envelope_widens(self, sim_7d):
        env = sim_7d["result"]["envelope"]
        early = env[12]  # 12h
        late = env[-1]
        early_w = (early["lat_hi"] - early["lat_lo"]) + (early["lon_hi"] - early["lon_lo"])
        late_w = (late["lat_hi"] - late["lat_lo"]) + (late["lon_hi"] - late["lon_lo"])
        assert late_w >= early_w, f"envelope did not widen: early={early_w} late={late_w}"

    def test_simulate_30d_performance(self, http):
        payload = {"lat": 32.0, "lon": -145.0, "days": 30, "n_particles": 10}
        t0 = time.time()
        r = http.post(f"{API}/simulate", json=payload, timeout=90)
        elapsed = time.time() - t0
        assert r.status_code == 200, r.text
        assert elapsed < 60, f"30-day sim took {elapsed:.1f}s"
        body = r.json()
        assert len(body["result"]["mean_path"]) == 30 * 24 + 1 == 721


class TestSimulateValidation:
    def test_bad_lat(self, http):
        r = http.post(f"{API}/simulate", json={"lat": 95.0, "lon": -145.0, "days": 7, "n_particles": 5})
        assert r.status_code == 422, r.text

    def test_bad_lon(self, http):
        r = http.post(f"{API}/simulate", json={"lat": 32.0, "lon": 200.0, "days": 7, "n_particles": 5})
        assert r.status_code == 422, r.text

    def test_bad_days_high(self, http):
        r = http.post(f"{API}/simulate", json={"lat": 32.0, "lon": -145.0, "days": 60, "n_particles": 5})
        assert r.status_code == 422, r.text

    def test_bad_days_low(self, http):
        r = http.post(f"{API}/simulate", json={"lat": 32.0, "lon": -145.0, "days": 0, "n_particles": 5})
        assert r.status_code == 422, r.text


class TestSimulateRetrieval:
    def test_get_simulation(self, http, sim_7d):
        sim_id = sim_7d["id"]
        r = http.get(f"{API}/simulate/{sim_id}")
        assert r.status_code == 200, r.text
        doc = r.json()
        assert doc["id"] == sim_id
        assert "_id" not in doc, "MongoDB _id leaked into response"
        assert "result" in doc

    def test_get_simulation_not_found(self, http):
        r = http.get(f"{API}/simulate/does-not-exist-xyz")
        assert r.status_code == 404


class TestExport:
    def test_export_geojson(self, http, sim_7d):
        sim_id = sim_7d["id"]
        r = http.get(f"{API}/simulate/{sim_id}/export", params={"format": "geojson"})
        assert r.status_code == 200, r.text
        gj = json.loads(r.content)
        assert gj["type"] == "FeatureCollection"
        kinds = {f["properties"].get("kind") for f in gj["features"]}
        assert "mean_path" in kinds
        assert "confidence_envelope" in kinds
        assert "ensemble" in kinds
        # geometry types
        types = {f["geometry"]["type"] for f in gj["features"]}
        assert "LineString" in types
        assert "Polygon" in types

    def test_export_csv(self, http, sim_7d):
        sim_id = sim_7d["id"]
        r = http.get(f"{API}/simulate/{sim_id}/export", params={"format": "csv"})
        assert r.status_code == 200, r.text
        text = r.content.decode("utf-8")
        rows = list(csv.reader(io.StringIO(text)))
        assert rows[0] == ["kind", "particle_id", "hour", "lat", "lon"]
        assert len(rows) > 1
        # mean rows + ensemble rows
        kinds = {r[0] for r in rows[1:]}
        assert "mean" in kinds
        assert "ensemble" in kinds

    def test_export_not_found(self, http):
        r = http.get(f"{API}/simulate/no-such-id/export", params={"format": "geojson"})
        assert r.status_code == 404


# ---------------- Zone scoring ----------------

class TestZoneScoring:
    def test_gbr_intersection(self, http):
        # Start INSIDE the Great Barrier Reef bbox per zone def
        payload = {"lat": -18.0, "lon": 147.0, "days": 7, "n_particles": 10}
        r = http.post(f"{API}/simulate", json=payload, timeout=90)
        assert r.status_code == 200, r.text
        body = r.json()
        scoring = body["scoring"]
        gbr = next((z for z in scoring if z["zone_id"] == "gbr"), None)
        assert gbr is not None, "gbr missing from scoring output"
        assert gbr["score"] > 0, f"GBR should score >0 when origin is inside its bbox: {gbr}"
        assert gbr["priority"] != "low", f"GBR priority unexpectedly low: {gbr}"
        assert gbr["mean_path_hours"] > 0
