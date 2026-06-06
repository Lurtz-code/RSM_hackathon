"""Phase C Config Loader — erweitert Phase B um ReceiverConfig."""

from __future__ import annotations

from pathlib import Path
from typing import Union

import yaml
from pydantic import BaseModel, Field, model_validator


# ============================================================
# SignalConfig (unverändert aus Phase B)
# ============================================================


class SignalConfig(BaseModel):
    """Signaleigenschaften."""

    carrier_frequency_hz: float = Field(ge=0, description="Trägerfrequenz in Hz")
    bandwidth_hz: float = Field(gt=0, description="Bandbreite in Hz")
    chirp_duration_s: float = Field(gt=0, description="Chirp-Dauer in Sekunden")
    eirp_dbm: float = Field(ge=0, description="EIRP in dBm (optional)")

    @model_validator(mode="after")
    def validate(self) -> "SignalConfig":
        if self.bandwidth_hz <= 0:
            raise ValueError("signal.bandwidth_hz > 0 erforderlich")
        if self.chirp_duration_s <= 0:
            raise ValueError("signal.chirp_duration_s > 0 erforderlich")
        if self.carrier_frequency_hz <= 0:
            raise ValueError("signal.carrier_frequency_hz > 0 erforderlich")
        return self


# ============================================================
# SimulationConfig (unverändert aus Phase B)
# ============================================================


class SimulationConfig(BaseModel):
    """Simulationsparameter."""

    observation_duration_s: float = Field(gt=0, description="Beobachtungsdauer [s]")
    sample_rate_hz: float = Field(ge=0, description="Abtastrate [Hz]")
    random_seed: int | None = Field(default=None, description="Zufallssamen")
    output_dir: str = Field(default="outputs", description="Ausgabeverzeichnis")
    output_dtype: str = Field(default="complex64", description="Output-Datentyp")

    @model_validator(mode="after")
    def validate(self) -> "SimulationConfig":
        if self.sample_rate_hz <= 0:
            raise ValueError("simulation.sample_rate_hz > 0 erforderlich")
        # Wird später von AppConfig geprüft (Braucht signal.bandwidth_hz)
        if self.observation_duration_s <= 0:
            raise ValueError(
                "simulation.observation_duration_s > 0 erforderlich"
            )
        return self


# ============================================================
# TrajectoryConfig (unverändert aus Phase B, + Höhen-Validierung)
# ============================================================


class TrajectoryConfig(BaseModel):
    """Drohnen-Trajektorie per Waypoints."""

    waypoints: list[list[float]] = Field(
        min_length=2, description="Waypoint-Liste [[zeit, x, y, z], ...]"
    )

    @model_validator(mode="after")
    def validate(self) -> "TrajectoryConfig":
        for i, wp in enumerate(self.waypoints):
            if len(wp) != 4:
                raise ValueError(
                    f"Invalid trajectory.waypoints[{i}]: expected 4 values "
                    f"[time_s, x_m, y_m, z_m], got {len(wp)}"
                )

        times = [wp[0] for wp in self.waypoints]
        if abs(times[0] - 0.0) > 1e-12:
            raise ValueError(
                "Invalid trajectory.waypoints: first waypoint time must be 0.0"
            )
        if times != sorted(times):
            raise ValueError(
                "Invalid trajectory.waypoints: times must be strictly increasing"
            )

        for wp in self.waypoints:
            if wp[3] <= 0:
                raise ValueError(
                    f"Invalid trajectory.waypoints[{self.waypoints.index(wp)}]: "
                    f"z={wp[3]} must be > 0"
                )

        return self


# ============================================================
# ArrayConfig (unverändert aus Phase B)
# ============================================================


class ArrayConfig(BaseModel):
    """4-Antennenarray-Koordinaten."""

    antennas: list[list[float]] = Field(
        min_length=2, description="Antennen-Liste [[x, y, z], ...]"
    )

    @model_validator(mode="after")
    def validate(self) -> "ArrayConfig":
        if len(self.antennas) != 4:
            raise ValueError("Invalid array.antennas: exactly 4 antennas are required")

        for i, antenna in enumerate(self.antennas):
            if len(antenna) != 3:
                raise ValueError(
                    f"Invalid array.antennas[{i}]: expected 3 values [x_m, y_m, z_m], "
                    f"got {len(antenna)}"
                )

        # Duplicate check
        for i in range(len(self.antennas)):
            x1, y1, z1 = self.antennas[i]
            for j in range(i + 1, len(self.antennas)):
                x2, y2, z2 = self.antennas[j]
                if (x1, y1, z1) == (x2, y2, z2):
                    raise ValueError(
                        f"Invalid array.antennas[{i}] and [{j}]: "
                        f"antennas must not share identical positions"
                    )

        return self


# ============================================================
# ReceiverConfig (NEU — Phase C)
# ============================================================


class ReceiverConfig(BaseModel):
    """Receiver-Effekte für Phase C: Rauschen und ADC."""

    snr_db: float = Field(ge=0, description="SNR in dB")
    adc_bits: int = Field(ge=2, le=24, description="ADC-Bit-Tiefe (2-24)")
    enable_noise: bool = Field(default=True, description="AWGN-Rauschen ein/aus")
    enable_adc: bool = Field(default=True, description="ADC-Quantisierung ein/aus")
    reference_antenna_index: int = Field(ge=0, le=3, description="Referenzantenne für TDOA")


# ============================================================
# AppConfig (erweitert um Receiver)
# ============================================================


class AppConfig(BaseModel):
    """Gesamtkonfiguration — Signal + Simulation + Trajektorie + Array + Receiver."""

    signal: SignalConfig
    simulation: SimulationConfig
    trajectory: TrajectoryConfig
    array: ArrayConfig
    receiver: ReceiverConfig  # NEU — Phase C

    @model_validator(mode="after")
    def validate_cross(self) -> "AppConfig":
        sim = self.simulation
        sig = self.signal

        if sim.sample_rate_hz < 2 * sig.bandwidth_hz:
            raise ValueError(
                f"simulation.sample_rate_hz ({sim.sample_rate_hz}) >= "
                f"2 * signal.bandwidth_hz {sig.bandwidth_hz} erforderlich"
            )

        chirp_samples = int(sig.chirp_duration_s * sim.sample_rate_hz)
        if chirp_samples < 10:
            raise ValueError(
                f"chirp_duration_s ({sig.chirp_duration_s}) * sample_rate_hz "
                f"({sim.sample_rate_hz}) >= 10 erforderlich (erhalten: {chirp_samples} samples)"
            )

        traj = self.trajectory
        waypoints_sorted = sorted(traj.waypoints, key=lambda w: w[0])
        last_time = waypoints_sorted[-1][0]
        if last_time < sim.observation_duration_s:
            raise ValueError(
                f"Invalid trajectory.waypoints: last waypoint time {last_time} must "
                f"cover observation_duration_s {sim.observation_duration_s}"
            )

        return self


# ============================================================
# Loader-Funktionen
# ============================================================


def _load_yaml(path: Path) -> dict:
    """YAML-Datei laden."""
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with open(path, "r") as f:
        return yaml.safe_load(f) or {}


def load_config(config_dir: Union[str, Path]) -> AppConfig:
    """Lädt alle YAML-Configs und validiert sie."""
    base = Path(config_dir) if isinstance(config_dir, str) else config_dir
    cfg_dir = base.resolve()

    signal_data = _load_yaml(cfg_dir / "signal.yaml")
    sim_data = _load_yaml(cfg_dir / "simulation.yaml")
    traj_data = _load_yaml(cfg_dir / "trajectory.yaml")
    arr_data = _load_yaml(cfg_dir / "array.yaml")
    recv_data = _load_yaml(cfg_dir / "receiver.yaml")  # NEU

    return AppConfig(
        signal=SignalConfig(**signal_data),
        simulation=SimulationConfig(**sim_data),
        trajectory=TrajectoryConfig(**traj_data),
        array=ArrayConfig(**arr_data),
        receiver=ReceiverConfig(**recv_data),
    )


def resolve_output_dir(app_config: AppConfig) -> Path:
    """Bestimmt das Output-Verzeichnis relativ zum Config-Pfad."""
    output_name = app_config.simulation.output_dir or "outputs"
    return Path(__file__).resolve().parent.parent / output_name
