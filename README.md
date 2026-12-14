[![Maritime Gateway CI](https://github.com/KalamakisGeorge/maritime-telemetry-edge-gateway/actions/workflows/ci.yml/badge.svg)](https://github.com/KalamakisGeorge/maritime-telemetry-edge-gateway/actions/workflows/ci.yml)

![CI Status](https://github.com/KalamakisGeorge/maritime-telemetry-edge-gateway/actions/workflows/ci.yml/badge.svg)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)

A resilient, asynchronous **vessel-to-shore edge telemetry gateway** written in Python (`FastAPI` + `asyncio`). It ingests raw **NMEA 0183** navigation frames and **Modbus RTU/TCP** engine/machinery holding registers, validates checksums and physical sensor bounds, and exposes structured telemetry and health metrics via REST APIs.

---

## Architecture Overview

```mermaid
flowchart LR
    A[Vessel GPS / AIS<br/>NMEA 0183 Serial/IP] -->|Raw ASCII Frames| C[NMEA XOR Checksum<br/>& Coordinate Parser]
    B[Main Engine / Fuel<br/>Modbus RTU/TCP] -->|16-bit Registers| D[Modbus Register Decoder<br/>& Sanity Bounds Check]
    C --> E[Async Edge Gateway<br/>FastAPI + In-Memory Ring Buffer]
    D --> E
    E -->|REST / JSON| F[Shore Analytics / Cloud<br/>& Prometheus Health Metrics]
```

---

## Key Engineering Features

* **Deterministic NMEA 0183 Parsing (`$GPGGA`, `$GPRMC`):** Performs strict bitwise XOR checksum verification to reject corrupted serial/UDP packets and converts NMEA `DDMM.MMMM` coordinates to signed decimal degrees.
* **Modbus Holding Register Decoding:** Maps raw 16-bit unsigned registers (Engine RPM, Fuel Flow Rate, Exhaust Gas Temperature, Shaft Power) with engineering-unit scaling and physical range validation.
* **Observability & Data Quality Counters:** Tracks `accepted_frames` vs. `rejected_frames` per protocol so shore operators can detect noisy shipboard serial buses early.
* **Containerized & CI-Verified:** Includes `Dockerfile`, `docker-compose.yml`, and automated `PyTest` unit/integration tests running on GitHub Actions.

---

## Quickstart

### 1. Run Locally
```bash
pip install -r requirements.txt
uvicorn src.gateway.main:app --reload --port 8000
```

### 2. Run Vessel Telemetry Simulator (in a second terminal)
```bash
python -m src.simulator.vessel_sim
```

### 3. Run Automated Tests
```bash
pytest -v
```

### 4. Run with Docker Compose
```bash
docker compose up --build
```

---

## Example API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Gateway status, uptime, and accepted/rejected frame counters |
| `POST` | `/ingest/nmea` | Parse, checksum-verify, and store a raw NMEA 0183 sentence |
| `POST` | `/ingest/modbus` | Decode and range-validate a Modbus register payload |
| `GET` | `/telemetry/latest` | Retrieve the latest validated navigation and engine state |
