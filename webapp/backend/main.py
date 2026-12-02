from __future__ import annotations

import io
import re
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from dsp import ax25, engine
from dsp.countries import load_countries
from schemas import (
    BuildFrameRequest, BuildFrameResponse,
    CompareSweepRequest, CompareSweepResponse,
    CountryOut,
    DecodeFrameRequest, DecodeFrameResponse,
    FrameOut, SimulateRequest, SimulateResponse,
    SweepPoint, SweepRequest, SweepResponse,
)

app = FastAPI(title="SEN-ENVISAT — Simulateur AX.25", version="1.0.0")

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


def _spectrum(iq: np.ndarray, sample_rate: float, n_points: int = 512) -> tuple[list[float], list[float]]:
    n = min(len(iq), 8192)
    seg = iq[:n] * np.hanning(n)
    spec = np.fft.fftshift(np.fft.fft(seg, n=4096))
    mag_db = 20 * np.log10(np.abs(spec) / n + 1e-12)
    freqs = np.fft.fftshift(np.fft.fftfreq(4096, d=1 / sample_rate))
    idx = np.linspace(0, len(freqs) - 1, n_points).astype(int)
    return freqs[idx].tolist(), mag_db[idx].tolist()


def _constellation(iq: np.ndarray, sps: int, max_points: int = 1500) -> list[list[float]]:
    offset = sps // 2
    symbols = iq[offset::sps]
    if len(symbols) > max_points:
        idx = np.linspace(0, len(symbols) - 1, max_points).astype(int)
        symbols = symbols[idx]
    return [[float(s.real), float(s.imag)] for s in symbols]


def _waveform(iq: np.ndarray, max_samples: int = 1200) -> tuple[list[float], list[float]]:
    seg = iq[:max_samples]
    return seg.real.tolist(), seg.imag.tolist()


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/countries", response_model=list[CountryOut])
def countries() -> list[CountryOut]:
    return [
        CountryOut(pays=c.pays, capitale=c.capitale, lat=c.lat, lon=c.lon, message=c.message)
        for c in load_countries()
    ]


@app.post("/api/simulate", response_model=SimulateResponse)
def simulate(req: SimulateRequest) -> SimulateResponse:
    result = engine.run_simulation(
        dest=req.destination, src=req.source, message=req.message,
        modulation_kind=req.modulation, snr_db=req.snr_db,
        doppler_hz=req.doppler_hz, fading_gain=req.fading_gain,
        symbol_rate=req.symbol_rate, sps=req.sps,
    )
    freqs, mags = _spectrum(result.rx_iq, result.sample_rate)
    const = _constellation(result.rx_iq, result.sps)
    wi, wq = _waveform(result.rx_iq)

    return SimulateResponse(
        tx_frame_hex=result.tx_frame.hex(),
        frames=_frame_out_list(result.frames), crc_ok=result.crc_ok, ber=result.ber,
        errors=result.errors, bits_compared=result.bits_compared,
        tx_bit_count=len(result.tx_bits), rx_bit_count=len(result.rx_bits),
        constellation=const, spectrum_freq=freqs, spectrum_db=mags,
        waveform_i=wi, waveform_q=wq, sample_rate=result.sample_rate,
    )


def _frame_out_list(decoded: list) -> list[FrameOut]:
    return [
        FrameOut(
            destination=f.destination, source=f.source, control=f.control,
            pid=f.pid, info=f.info, fcs_received=f.fcs_received,
            fcs_calculated=f.fcs_calculated, crc_ok=f.crc_ok,
        )
        for f in decoded
    ]


@app.post("/api/frame/build", response_model=BuildFrameResponse)
def build_frame(req: BuildFrameRequest) -> BuildFrameResponse:
    frame = ax25.build_frame(
        req.destination, req.source, req.message,
        dest_ssid=req.dest_ssid, src_ssid=req.src_ssid,
    )
    return BuildFrameResponse(hex=frame.hex(), length_bytes=len(frame))


@app.post("/api/frame/build/download")
def build_frame_download(req: BuildFrameRequest) -> StreamingResponse:
    frame = ax25.build_frame(
        req.destination, req.source, req.message,
        dest_ssid=req.dest_ssid, src_ssid=req.src_ssid,
    )
    buf = io.BytesIO(frame)
    filename = f"trame_{req.destination}_{req.source}.bin"
    return StreamingResponse(
        buf, media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@app.post("/api/frame/decode", response_model=DecodeFrameResponse)
def decode_frame(req: DecodeFrameRequest) -> DecodeFrameResponse:
    cleaned = re.sub(r"[^0-9a-fA-F]", "", req.hex)
    if not cleaned:
        raise HTTPException(status_code=400, detail="Aucune donnee hexadecimale fournie.")
    if len(cleaned) % 2 != 0:
        raise HTTPException(status_code=400, detail="Chaine hexadecimale de longueur impaire.")
    try:
        data = bytes.fromhex(cleaned)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Hexadecimal invalide: {exc}") from exc

    decoded = ax25.find_and_decode_frames(data)
    return DecodeFrameResponse(frames=_frame_out_list(decoded), raw_length_bytes=len(data))


@app.post("/api/simulate/iq")
def simulate_iq(req: SimulateRequest) -> StreamingResponse:
    result = engine.run_simulation(
        dest=req.destination, src=req.source, message=req.message,
        modulation_kind=req.modulation, snr_db=req.snr_db,
        doppler_hz=req.doppler_hz, fading_gain=req.fading_gain,
        symbol_rate=req.symbol_rate, sps=req.sps,
    )
    buf = io.BytesIO(result.rx_iq.astype(np.complex64).tobytes())
    filename = f"signal_{req.modulation}_{int(req.snr_db)}dB.iq"
    return StreamingResponse(
        buf, media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def _snr_range(req) -> list[float]:
    values = []
    v = req.snr_min
    while v <= req.snr_max + 1e-9:
        values.append(round(v, 4))
        v += req.snr_step
    return values


@app.post("/api/sweep", response_model=SweepResponse)
def sweep(req: SweepRequest) -> SweepResponse:
    snr_values = _snr_range(req)
    raw = engine.run_monte_carlo(
        req.destination, req.source, req.message, req.modulation,
        snr_values, trials=req.trials, doppler_hz=req.doppler_hz,
        fading_gain=req.fading_gain,
    )
    return SweepResponse(
        modulation=req.modulation,
        points=[SweepPoint(**p) for p in raw],
    )


@app.post("/api/sweep/compare", response_model=CompareSweepResponse)
def sweep_compare(req: CompareSweepRequest) -> CompareSweepResponse:
    snr_values = _snr_range(req)
    series = {}
    for mod in ("bpsk", "gmsk", "afsk"):
        raw = engine.run_monte_carlo(
            req.destination, req.source, req.message, mod,
            snr_values, trials=req.trials, doppler_hz=req.doppler_hz,
            fading_gain=req.fading_gain,
        )
        series[mod] = [SweepPoint(**p) for p in raw]
    return CompareSweepResponse(series=series)


app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
