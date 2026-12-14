from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.gateway.service import TelemetryGatewayState
from src.parsers.modbus_decoder import ModbusValidationError
from src.parsers.nmea_parser import NMEAValidationError

app = FastAPI(
    title="Maritime Telemetry Edge Gateway",
    description="Vessel-to-shore ingestion service for NMEA 0183 & Modbus RTU/TCP telemetry.",
    version="1.0.0",
)

state = TelemetryGatewayState()


class NMEAIngestRequest(BaseModel):
    sentence: str = Field(..., example="$GPRMC,123519,A,3756.340,N,02338.820,E,14.2,084.4,230326,003.1,W*6A")


class ModbusIngestRequest(BaseModel):
    slave_id: int = Field(1, ge=1, le=247)
    registers: list[int] = Field(..., example=[1150, 425, 3680, 1450])


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "started_at": state.started_at,
        "metrics": state.metrics,
    }


@app.post("/ingest/nmea")
async def ingest_nmea(payload: NMEAIngestRequest):
    try:
        return state.ingest_nmea(payload.sentence)
    except NMEAValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/ingest/modbus")
async def ingest_modbus(payload: ModbusIngestRequest):
    try:
        return state.ingest_modbus(payload.slave_id, payload.registers)
    except ModbusValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/telemetry/latest")
async def get_latest_telemetry():
    return {
        "navigation": state.latest_nav,
        "propulsion": state.latest_engine,
        "metrics": state.metrics,
    }
