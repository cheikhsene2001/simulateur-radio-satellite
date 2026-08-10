"""Construction et decodage de trames AX.25 (UI frame, sans bit-stuffing,
coherent avec l'implementation utilisee dans les flowgraphs GNU Radio du
projet). Fonctionne directement sur des bytes MSB-first."""
from __future__ import annotations

import struct
from dataclasses import dataclass

FLAG = 0x7E
CTRL_UI = 0x03
PID_NONE = 0xF0


def encode_callsign(callsign: str, last: bool = False, ssid: int = 0) -> bytes:
    callsign_6 = callsign.upper()[:6].ljust(6)
    encoded = bytearray(ord(c) << 1 for c in callsign_6)
    ssid_byte = 0x60 | ((ssid & 0x0F) << 1)
    if last:
        ssid_byte |= 0x01
    encoded.append(ssid_byte)
    return bytes(encoded)


def decode_callsign(field: bytes) -> tuple[str, int]:
    callsign = "".join(chr((b >> 1) & 0x7F) for b in field[:6]).strip()
    ssid = (field[6] >> 1) & 0x0F
    return callsign, ssid


def crc_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def build_frame(dest: str, src: str, message: str, dest_ssid: int = 0, src_ssid: int = 0) -> bytes:
    """Construit une trame AX.25 UI complete (flags inclus), sans preambule."""
    dest_enc = encode_callsign(dest, last=False, ssid=dest_ssid)
    src_enc = encode_callsign(src, last=True, ssid=src_ssid)
    info = message.encode("ascii", errors="replace")
    body = dest_enc + src_enc + bytes([CTRL_UI, PID_NONE]) + info
    fcs = struct.pack("<H", crc_ccitt(body))
    return bytes([FLAG]) + body + fcs + bytes([FLAG])


def with_preamble(frame: bytes, preamble_bytes: int = 24) -> bytes:
    return bytes([0x55]) * preamble_bytes + frame


@dataclass
class DecodedFrame:
    destination: str
    dest_ssid: int
    source: str
    src_ssid: int
    control: int
    pid: int
    info: str
    fcs_received: int
    fcs_calculated: int
    crc_ok: bool
    byte_offset: int


def find_and_decode_frames(data: bytes) -> list[DecodedFrame]:
    """Recherche tous les flags 0x7E dans un flux d'octets et tente de
    decoder chaque trame delimitee. Retourne uniquement les candidats dont
    la structure minimale est plausible (CRC verifie mais reporte que le
    resultat soit bon ou mauvais, laisse a l'appelant de filtrer)."""
    frames: list[DecodedFrame] = []
    flag_positions = [i for i, b in enumerate(data) if b == FLAG]

    for idx in range(len(flag_positions) - 1):
        start = flag_positions[idx]
        end = flag_positions[idx + 1]
        body = data[start + 1:end]
        if len(body) < 17:  # 7+7 addr + ctrl + pid + fcs(2) minimum
            continue
        try:
            dest_field = body[0:7]
            src_field = body[7:14]
            ctrl = body[14]
            pid = body[15]
            info_bytes = body[16:-2]
            fcs_bytes = body[-2:]
        except IndexError:
            continue

        dest, dest_ssid = decode_callsign(dest_field)
        src, src_ssid = decode_callsign(src_field)
        fcs_received = struct.unpack("<H", fcs_bytes)[0]
        fcs_calculated = crc_ccitt(body[:-2])
        crc_ok = fcs_received == fcs_calculated

        try:
            info = info_bytes.decode("ascii", errors="replace")
        except Exception:
            info = repr(info_bytes)

        frames.append(DecodedFrame(
            destination=dest, dest_ssid=dest_ssid,
            source=src, src_ssid=src_ssid,
            control=ctrl, pid=pid, info=info,
            fcs_received=fcs_received, fcs_calculated=fcs_calculated,
            crc_ok=crc_ok, byte_offset=start,
        ))
    return frames
