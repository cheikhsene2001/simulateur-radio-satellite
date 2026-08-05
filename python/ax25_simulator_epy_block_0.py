import base64
import struct
from pathlib import Path

import numpy as np
from gnuradio import gr


def resolve_project_root() -> Path:
    this_file = globals().get("__file__")
    if this_file:
        return Path(this_file).resolve().parent.parent

    cwd = Path.cwd().resolve()
    candidates = [cwd, cwd.parent, cwd.parent.parent]
    for candidate in candidates:
        if (candidate / "coordonnees_afrique.xlsx").exists():
            return candidate
    return cwd


def encode_callsign(callsign: str, last: bool = False, ssid: int = 0) -> bytes:
    # AX.25 prend 6 caractères de callsign max (hors SSID).
    callsign_6 = callsign.upper()[:6].ljust(6)
    encoded = bytearray()
    for char in callsign_6:
        encoded.append(ord(char) << 1)

    ssid_byte = 0x60 | ((ssid & 0x0F) << 1)
    if last:
        ssid_byte |= 0x01
    encoded.append(ssid_byte)
    return bytes(encoded)


def crc_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= (byte << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return crc


def reverse_bits_per_byte(raw: bytes) -> bytes:
    out = bytearray()
    for octet in raw:
        out.append(int(format(octet, "08b")[::-1], 2))
    return bytes(out)


class blk(gr.sync_block):
    """
    Source AX.25 - Génère des trames directement dans le bloc
    """

    def __init__(self):
        gr.sync_block.__init__(
            self,
            name="Source AX.25",
            in_sig=None,
            out_sig=[np.uint8],
        )

        # ============================================
        # PARAMÈTRES — modifiez ici librement
        # ============================================
        dest = "CSUM"
        src = "DIAMNIADIO"
        message = "Bonjour Cheikh"
        payload_mode = "excel"  # "excel" ou "text"
        chunk_size = 64
        frame_repeat = 3
        project_root = resolve_project_root()
        excel_path = project_root / "coordonnees_afrique.xlsx"

        dest_enc = encode_callsign(dest, last=False)
        src_enc = encode_callsign(src, last=True)
        ctrl = bytes([0x03])  # UI frame
        pid = bytes([0xF0])   # no layer 3

        def build_frame(info_text: str) -> bytes:
            info_bytes = info_text.encode("ascii", errors="replace")
            body = dest_enc + src_enc + ctrl + pid + info_bytes
            fcs = struct.pack("<H", crc_ccitt(body))
            frame = b"\x55" * 24 + b"\x7E" + body + fcs + b"\x7E"
            return reverse_bits_per_byte(frame)

        frames = []
        if payload_mode == "excel" and excel_path.exists():
            excel_bytes = excel_path.read_bytes()
            payload_b64 = base64.b64encode(excel_bytes).decode("ascii")
            chunks = [
                payload_b64[i:i + chunk_size]
                for i in range(0, len(payload_b64), chunk_size)
            ]
            total = len(chunks)
            for seq, chunk in enumerate(chunks, start=1):
                info = f"FILE|{excel_path.name}|{seq}|{total}|{chunk}"
                frames.append(build_frame(info))
            mode_info = f"FILE ({excel_path.name})"
        else:
            frames.append(build_frame(f"MSG|{message}"))
            mode_info = "MSG (fallback)"

        buffer = bytearray()
        for _ in range(frame_repeat):
            for frame in frames:
                buffer.extend(frame)
                buffer.extend(b"\xFF" * 30)  # silence entre trames

        self.data = np.frombuffer(buffer, dtype=np.uint8)
        self.idx = 0
        self.taille = len(self.data)

        print(f"[AX25] Destination   : {dest} -> {dest[:6].upper()}")
        print(f"[AX25] Source        : {src} -> {src[:6].upper()}")
        print(f"[AX25] Mode payload  : {mode_info}")
        print(f"[AX25] Chunk size    : {chunk_size}")
        print(f"[AX25] Répétitions   : {frame_repeat}")
        print(f"[AX25] Trames générées : {len(frames)}")
        print(f"[AX25] Taille du flux  : {self.taille} octets")

    def work(self, input_items, output_items):
        """Envoie les données en boucle"""
        n   = len(output_items[0])
        out = output_items[0]
        for i in range(n):
            out[i] = self.data[self.idx % self.taille]
            self.idx += 1
        return n
