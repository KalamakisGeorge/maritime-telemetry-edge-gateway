from dataclasses import dataclass
from typing import Optional


class NMEAValidationError(ValueError):
    """Raised when an NMEA 0183 sentence fails syntax or XOR checksum checks."""


@dataclass(frozen=True)
class NavigationFix:
    sentence_type: str
    utc_time: str
    latitude: float
    longitude: float
    speed_knots: Optional[float] = None
    course_deg: Optional[float] = None


def verify_nmea_checksum(sentence: str) -> str:
    clean = sentence.strip()
    if not clean.startswith("$") or "*" not in clean:
        raise NMEAValidationError("Invalid NMEA framing: missing '$' or '*'")

    body, checksum_hex = clean[1:].rsplit("*", 1)
    if len(checksum_hex) != 2:
        raise NMEAValidationError("Invalid NMEA checksum length")

    computed = 0
    for ch in body:
        computed ^= ord(ch)

    try:
        expected = int(checksum_hex, 16)
    except ValueError as exc:
        raise NMEAValidationError("Non-hexadecimal NMEA checksum") from exc

    if computed != expected:
        raise NMEAValidationError(
            f"Checksum mismatch: computed {computed:02X}, expected {expected:02X}"
        )

    return body


def _nmea_coord_to_decimal(raw_coord: str, hemisphere: str) -> float:
    if not raw_coord or not hemisphere:
        raise NMEAValidationError("Empty coordinate or hemisphere field")

    deg_digits = 2 if hemisphere in ("N", "S") else 3
    degrees = float(raw_coord[:deg_digits])
    minutes = float(raw_coord[deg_digits:])
    decimal = degrees + (minutes / 60.0)

    if hemisphere in ("S", "W"):
        decimal = -decimal
    elif hemisphere not in ("N", "E"):
        raise NMEAValidationError(f"Invalid hemisphere indicator: {hemisphere}")

    return round(decimal, 6)


def parse_nmea_sentence(sentence: str) -> NavigationFix:
    body = verify_nmea_checksum(sentence)
    fields = body.split(",")
    talker_type = fields[0]

    if talker_type.endswith("RMC"):
        if len(fields) < 9:
            raise NMEAValidationError("Malformed RMC sentence: insufficient fields")
        status = fields[2]
        if status != "A":
            raise NMEAValidationError(f"RMC fix invalid/void (status={status})")
        lat = _nmea_coord_to_decimal(fields[3], fields[4])
        lon = _nmea_coord_to_decimal(fields[5], fields[6])
        speed = float(fields[7]) if fields[7] else 0.0
        course = float(fields[8]) if fields[8] else 0.0
        return NavigationFix(
            sentence_type="RMC",
            utc_time=fields[1],
            latitude=lat,
            longitude=lon,
            speed_knots=speed,
            course_deg=course,
        )

    if talker_type.endswith("GGA"):
        if len(fields) < 7:
            raise NMEAValidationError("Malformed GGA sentence: insufficient fields")
        fix_quality = int(fields[6]) if fields[6] else 0
        if fix_quality == 0:
            raise NMEAValidationError("GGA fix quality is 0 (no GPS fix)")
        lat = _nmea_coord_to_decimal(fields[2], fields[3])
        lon = _nmea_coord_to_decimal(fields[4], fields[5])
        return NavigationFix(
            sentence_type="GGA",
            utc_time=fields[1],
            latitude=lat,
            longitude=lon,
        )

    raise NMEAValidationError(f"Unsupported NMEA sentence type: {talker_type}")
