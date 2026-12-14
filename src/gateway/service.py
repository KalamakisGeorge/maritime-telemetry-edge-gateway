from collections import deque
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any, Deque, Dict, Optional

from src.parsers.modbus_decoder import ModbusValidationError, decode_engine_registers
from src.parsers.nmea_parser import NMEAValidationError, parse_nmea_sentence


class TelemetryGatewayState:
    def __init__(self, max_history: int = 100) -> None:
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.latest_nav: Optional[Dict[str, Any]] = None
        self.latest_engine: Optional[Dict[str, Any]] = None
        self.history: Deque[Dict[str, Any]] = deque(maxlen=max_history)
        self.metrics = {
            "nmea_accepted": 0,
            "nmea_rejected": 0,
            "modbus_accepted": 0,
            "modbus_rejected": 0,
        }

    def ingest_nmea(self, raw_sentence: str) -> Dict[str, Any]:
        try:
            fix = parse_nmea_sentence(raw_sentence)
        except NMEAValidationError as exc:
            self.metrics["nmea_rejected"] += 1
            raise exc

        record = {
            "source": "nmea0183",
            "ingested_at": datetime.now(timezone.utc).isoformat(),
            "data": asdict(fix),
        }
        self.latest_nav = record
        self.history.append(record)
        self.metrics["nmea_accepted"] += 1
        return record

    def ingest_modbus(self, slave_id: int, registers: list[int]) -> Dict[str, Any]:
        try:
            telemetry = decode_engine_registers(slave_id, registers)
        except ModbusValidationError as exc:
            self.metrics["modbus_rejected"] += 1
            raise exc

        record = {
            "source": "modbus_tcp",
            "ingested_at": datetime.now(timezone.utc).isoformat(),
            "data": asdict(telemetry),
        }
        self.latest_engine = record
        self.history.append(record)
        self.metrics["modbus_accepted"] += 1
        return record
