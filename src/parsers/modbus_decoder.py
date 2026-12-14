from dataclasses import dataclass
from typing import Sequence


class ModbusValidationError(ValueError):
    """Raised when Modbus register payloads are malformed or physically out-of-bounds."""


@dataclass(frozen=True)
class EngineTelemetry:
    slave_id: int
    engine_rpm: float
    fuel_flow_lph: float
    exhaust_temp_c: float
    shaft_power_kw: float


def decode_engine_registers(slave_id: int, registers: Sequence[int]) -> EngineTelemetry:
    if len(registers) < 4:
        raise ModbusValidationError("Expected at least 4 holding registers")

    for idx, val in enumerate(registers[:4]):
        if not (0 <= val <= 0xFFFF):
            raise ModbusValidationError(f"Register[{idx}] out of uint16 range: {val}")

    rpm = round(registers[0] * 0.1, 1)
    fuel_lph = round(registers[1] * 0.1, 1)
    exhaust_c = round(registers[2] * 0.1, 1)
    power_kw = float(registers[3])

    if not (0.0 <= rpm <= 2500.0):
        raise ModbusValidationError(f"Engine RPM out of physical bounds: {rpm}")
    if not (0.0 <= fuel_lph <= 5000.0):
        raise ModbusValidationError(f"Fuel flow out of physical bounds: {fuel_lph}")
    if not (0.0 <= exhaust_c <= 850.0):
        raise ModbusValidationError(f"Exhaust temp out of physical bounds: {exhaust_c}")

    return EngineTelemetry(
        slave_id=slave_id,
        engine_rpm=rpm,
        fuel_flow_lph=fuel_lph,
        exhaust_temp_c=exhaust_c,
        shaft_power_kw=power_kw,
    )
