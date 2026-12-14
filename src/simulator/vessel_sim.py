import asyncio
import random
import httpx


def build_nmea_rmc(lat_deg: float, lon_deg: float, speed_knots: float, course: float) -> str:
    lat_hemi = "N" if lat_deg >= 0 else "S"
    lon_hemi = "E" if lon_deg >= 0 else "W"
    lat_abs = abs(lat_deg)
    lon_abs = abs(lon_deg)

    lat_d = int(lat_abs)
    lat_m = (lat_abs - lat_d) * 60.0
    lon_d = int(lon_abs)
    lon_m = (lon_abs - lon_d) * 60.0

    body = (
        f"GPRMC,120000,A,{lat_d:02d}{lat_m:06.3f},{lat_hemi},"
        f"{lon_d:03d}{lon_m:06.3f},{lon_hemi},{speed_knots:.1f},{course:.1f},141226,003.1,W"
    )
    csum = 0
    for ch in body:
        csum ^= ord(ch)
    return f"${body}*{csum:02X}"


async def run_simulator(gateway_url: str = "http://localhost:8000", interval_sec: float = 1.0) -> None:
    lat, lon = 37.9389, 23.6470
    async with httpx.AsyncClient(base_url=gateway_url, timeout=5.0) as client:
        print(f"Streaming simulated vessel telemetry to {gateway_url} ...")
        while True:
            lat += random.uniform(0.0005, 0.0012)
            lon += random.uniform(0.0005, 0.0012)
            speed = round(random.uniform(13.5, 15.2), 1)
            course = round(random.uniform(140.0, 148.0), 1)

            nmea_frame = build_nmea_rmc(lat, lon, speed, course)
            modbus_regs = [
                random.randint(1120, 1180),
                random.randint(410, 445),
                random.randint(3550, 3820),
                random.randint(1400, 1520),
            ]

            r1 = await client.post("/ingest/nmea", json={"sentence": nmea_frame})
            r2 = await client.post("/ingest/modbus", json={"slave_id": 1, "registers": modbus_regs})
            print(f"[NMEA {r1.status_code}] {nmea_frame} | [MODBUS {r2.status_code}] {modbus_regs}")
            await asyncio.sleep(interval_sec)


if __name__ == "__main__":
    asyncio.run(run_simulator())
