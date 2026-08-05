import struct
from pathlib import Path
import csv
import numpy as np
from gnuradio import gr


def resolve_project_root():
    this_file = globals().get("__file__")
    if this_file:
        return Path(this_file).resolve().parent.parent

    cwd = Path.cwd().resolve()
    candidates = [cwd, cwd.parent, cwd.parent.parent]
    for candidate in candidates:
        if (candidate / "coordonnees_afrique.csv").exists():
            return candidate
    return cwd


def encode_callsign(callsign, last=False, ssid=0):
    callsign_6 = callsign.upper()[:6].ljust(6)
    encoded = bytearray()
    for char in callsign_6:
        encoded.append(ord(char) << 1)

    ssid_byte = 0x60 | ((ssid & 0x0F) << 1)
    if last:
        ssid_byte |= 0x01
    encoded.append(ssid_byte)
    return bytes(encoded)


def crc_ccitt(data):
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


def reverse_bits_per_byte(raw):
    out = bytearray()
    for octet in raw:
        out.append(int(format(octet, "08b")[::-1], 2))
    return bytes(out)


class blk(gr.sync_block):
    def __init__(self):
        gr.sync_block.__init__(
            self,
            name="Source AX.25",
            in_sig=None,
            out_sig=[np.uint8],
        )

        # Parametres
        dest = "CSUM"
        src = "DIAMNIADIO"
        project_root = resolve_project_root()
        csv_path = project_root / "coordonnees_afrique.csv"
        frame_repeat = 20

        dest_enc = encode_callsign(dest, last=False)
        src_enc = encode_callsign(src, last=True)
        ctrl = bytes([0x03])
        pid = bytes([0xF0])

        def build_frame(info_text):
            info_bytes = info_text.encode("ascii", errors="replace")
            body = dest_enc + src_enc + ctrl + pid + info_bytes
            fcs = struct.pack("<H", crc_ccitt(body))
            frame = b"\x55" * 24 + b"\x7E" + body + fcs + b"\x7E"
            return reverse_bits_per_byte(frame)

        # Lecture du fichier CSV
        frames = []

        if csv_path.exists():
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)

            for row in rows:
                pays = row.get('Pays', '')
                capitale = row.get('Capitale', '')
                lat = row.get('Latitude', '0')
                lon = row.get('Longitude', '0')
                
                msg = f"PAYS:{pays}|CAP:{capitale}|LAT:{lat}|LON:{lon}"
                frames.append(build_frame(msg))

            print(f"[AX25] {len(frames)} pays charges depuis coordonnees_afrique.csv")
            mode_info = f"CSV ({len(frames)} pays)"
        else:
            frames.append(build_frame("MSG|Bonjour Cheikh"))
            print("[AX25] CSV non trouve, mode fallback")
            mode_info = "MSG (fallback)"

        # Construction du buffer avec repetitions
        buffer = bytearray()
        for _ in range(frame_repeat):
            for frame in frames:
                buffer.extend(frame)
                buffer.extend(b"\xFF" * 30)

        self.data = np.frombuffer(buffer, dtype=np.uint8)
        self.idx = 0
        self.taille = len(self.data)

        print(f"[AX25] Destination: {dest}")
        print(f"[AX25] Source: {src}")
        print(f"[AX25] Payload: {mode_info}")
        print(f"[AX25] Repetitions: {frame_repeat}")
        print(f"[AX25] Taille du flux: {self.taille} octets")

    def work(self, input_items, output_items):
        n = len(output_items[0])
        out = output_items[0]
        for i in range(n):
            out[i] = self.data[self.idx % self.taille]
            self.idx += 1
        return n
