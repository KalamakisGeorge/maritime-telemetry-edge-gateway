import pytest
from fastapi.testclient import TestClient

from src.gateway.main import app, state
from src.parsers.nmea_parser import NMEAValidationError, parse_nmea_sentence
from src.simulator.vessel_sim import build_nmea_rmc

client = TestClient(app)


def test_valid_nmea_rmc_parsing():
    sentence = build_nmea_rmc(37.9389, 23.6470, 14.5, 142.0)
    fix = parse_nmea_sentence(sentence)
    assert fix.sentence_type == "RMC"
    assert pytest.approx(fix.latitude, abs=1e-3) == 37.9389
    assert pytest.approx(fix.longitude, abs=1e-3) == 23.6470
    assert fix.speed_knots == 14.5


def test_corrupted_nmea_checksum_rejected():
    valid = build_nmea_rmc(37.9389, 23.6470, 14.5, 142.0)
    corrupted = valid[:-2] + "FF"
    with pytest.raises(NMEAValidationError, match="Checksum mismatch"):
        parse_nmea_sentence(corrupted)


def test_api_ingest_nmea_and_modbus_flow():
    valid_nmea = build_nmea_rmc(37.9500, 23.6600, 15.0, 90.0)
    res_nmea = client.post("/ingest/nmea", json={"sentence": valid_nmea})
    assert res_nmea.status_code == 200
    assert res_nmea.json()["data"]["speed_knots"] == 15.0

    res_modbus = client.post("/ingest/modbus", json={"slave_id": 1, "registers": [1150, 420, 3650, 1480]})
    assert res_modbus.status_code == 200
    body = res_modbus.json()["data"]
    assert body["engine_rpm"] == 115.0
    assert body["fuel_flow_lph"] == 42.0
    assert body["exhaust_temp_c"] == 365.0

    latest = client.get("/telemetry/latest")
    assert latest.status_code == 200
    assert latest.json()["navigation"] is not None
    assert latest.json()["propulsion"] is not None


def test_api_rejects_out_of_bounds_modbus():
    res = client.post("/ingest/modbus", json={"slave_id": 1, "registers": [50000, 420, 3650, 1480]})
    assert res.status_code == 422
    assert state.metrics["modbus_rejected"] >= 1
