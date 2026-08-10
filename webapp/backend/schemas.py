from __future__ import annotations

from pydantic import BaseModel, Field


class SimulateRequest(BaseModel):
    destination: str = Field(default="CSUM", max_length=6)
    source: str = Field(default="DIAMNIA", max_length=6)
    message: str = Field(default="Bonjour Cheikh", max_length=200)
    modulation: str = Field(default="gmsk", pattern="^(bpsk|gmsk|afsk)$")
    snr_db: float = Field(default=12.0, ge=-10, le=40)
    doppler_hz: float = Field(default=0.0, ge=-3000, le=3000)
    fading_gain: float = Field(default=0.0, ge=0, le=1)
    symbol_rate: float = Field(default=9600.0, ge=300, le=38400)
    sps: int = Field(default=8, ge=2, le=16)


class FrameOut(BaseModel):
    destination: str
    source: str
    control: int
    pid: int
    info: str
    fcs_received: int
    fcs_calculated: int
    crc_ok: bool


class CountryOut(BaseModel):
    pays: str
    capitale: str
    lat: str
    lon: str
    message: str


class BuildFrameRequest(BaseModel):
    destination: str = Field(default="CSUM", max_length=6)
    source: str = Field(default="DIAMNI", max_length=6)
    message: str = Field(default="Bonjour Cheikh", max_length=200)
    dest_ssid: int = Field(default=0, ge=0, le=15)
    src_ssid: int = Field(default=0, ge=0, le=15)


class BuildFrameResponse(BaseModel):
    hex: str
    length_bytes: int


class DecodeFrameRequest(BaseModel):
    hex: str = Field(default="", max_length=8000)


class DecodeFrameResponse(BaseModel):
    frames: list[FrameOut]
    raw_length_bytes: int


class SimulateResponse(BaseModel):
    tx_frame_hex: str
    frames: list[FrameOut]
    crc_ok: bool
    ber: float
    errors: int
    bits_compared: int
    tx_bit_count: int
    rx_bit_count: int
    constellation: list[list[float]]
    spectrum_freq: list[float]
    spectrum_db: list[float]
    waveform_i: list[float]
    waveform_q: list[float]
    sample_rate: float


class SweepRequest(BaseModel):
    destination: str = Field(default="CSUM", max_length=6)
    source: str = Field(default="DIAMNIA", max_length=6)
    message: str = Field(default="Bonjour Cheikh", max_length=200)
    modulation: str = Field(default="gmsk", pattern="^(bpsk|gmsk|afsk)$")
    doppler_hz: float = Field(default=0.0, ge=-3000, le=3000)
    fading_gain: float = Field(default=0.0, ge=0, le=1)
    snr_min: float = Field(default=0.0)
    snr_max: float = Field(default=20.0)
    snr_step: float = Field(default=2.0, gt=0)
    trials: int = Field(default=15, ge=1, le=100)


class SweepPoint(BaseModel):
    snr_db: float
    ber_mean: float
    per: float
    trials: int


class SweepResponse(BaseModel):
    modulation: str
    points: list[SweepPoint]


class CompareSweepRequest(BaseModel):
    destination: str = Field(default="CSUM", max_length=6)
    source: str = Field(default="DIAMNIA", max_length=6)
    message: str = Field(default="Bonjour Cheikh", max_length=200)
    doppler_hz: float = Field(default=0.0, ge=-3000, le=3000)
    fading_gain: float = Field(default=0.0, ge=0, le=1)
    snr_min: float = Field(default=0.0)
    snr_max: float = Field(default=20.0)
    snr_step: float = Field(default=2.0, gt=0)
    trials: int = Field(default=15, ge=1, le=100)


class CompareSweepResponse(BaseModel):
    series: dict[str, list[SweepPoint]]
