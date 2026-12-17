"""Standalone NOR-TMD CSV normalization and parquet ingestion."""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path
from typing import Mapping, Sequence
from uuid import uuid4

import numpy as np
import pandas as pd
from datetime import datetime, timezone

EVENT_COLUMNS = [
    "domain",
    "participant_id",
    "device_id",
    "session_id",
    "trip_id",
    "group_id",
    "vehicle_type",
    "label",
    "phone_position",
    "timestamp_ms",
    "ax",
    "ay",
    "az",
    "gx",
    "gy",
    "gz",
    "mx",
    "my",
    "mz",
    "p",
]
SENSOR_COLUMNS = ("ax", "ay", "az", "gx", "gy", "gz", "mx", "my", "mz", "p")
NOR_RAW_COLUMNS = [
    "installationId",
    "journeyNumber",
    "tripNumber",
    "manufacturer",
    "model",
    "timestamp",
    "transportType",
    "typeString",
    "deviceLocation",
    "value_0",
    "value_1",
    "value_2",
    "OS",
]
GRAVITY_METRES_PER_SECOND_SQUARED = 9.80665

def ingest_nor_tmd(
    input_dir: str | Path,
    labels: Mapping[str, int],
    output_dir: str | Path,
    *,
    #ingestion_hash: str,
    include_globs: Sequence[str] = ("**/*.csv",),
    chunk_rows: int = 50_000,
) -> Path:
    """Normalize NOR-TMD CSVs and write event data as parquet parts.

    ``labels`` should map lowercase transport types to integer labels.
    An existing output directory with a ``_SUCCESS`` marker is reused.
    An existing directory without that marker is left untouched and raises
    ``FileExistsError`` to avoid deleting unrelated data.
    """
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    if chunk_rows <= 0:
        raise ValueError("chunk_rows must be greater than zero")

    success_path = output_dir / "_SUCCESS"
    if success_path.exists():
        return output_dir
    if output_dir.exists():
        raise FileExistsError(
            f"Output directory exists without a _SUCCESS marker: {output_dir}"
        )

    files = _data_files(input_dir, include_globs)
    if not files:
        raise FileNotFoundError(f"No NOR-TMD CSV files found at or under {input_dir}")

    output_dir.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = output_dir.with_name(f".{output_dir.name}.building-{uuid4().hex}")
    temp_dir.mkdir()

    try:
        rows = 0
        parts = 0
        for file_index, path in enumerate(files, start=1):
            for chunk in pd.read_csv(
                path,
                chunksize=chunk_rows,
                usecols=NOR_RAW_COLUMNS,
                low_memory=False,
            ):
                frame = normalize_nor_frame(chunk, labels)
                if frame.empty:
                    continue
                part_path = temp_dir / f"part-{parts:06d}.parquet"
                frame.to_parquet(part_path, index=False)
                rows += len(frame)
                parts += 1
                progress(
                    "NOR-TMD ingest progress: rows=%s, parts=%s",
                    f"{rows:,}",
                    f"{parts:,}",
                )
            progress("NOR-TMD ingest file %s/%s: %s", file_index, len(files), path)

        if parts == 0:
            raise ValueError("NOR-TMD ingestion produced no rows for configured labels")

        (temp_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "adapter": "nor-tmd",
                    "adapter_schema_version": 1,
                    #"ingestion_hash": ingestion_hash,
                    "rows": rows,
                    "parts": parts,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        (temp_dir / "_SUCCESS").write_text("", encoding="utf-8")
        temp_dir.replace(output_dir)
        progress(
            "NOR-TMD ingest complete: rows=%s, parts=%s, output=%s",
            f"{rows:,}",
            f"{parts:,}",
            output_dir,
        )
        return output_dir
    finally:
        if temp_dir.exists():
            shutil.rmtree(temp_dir)


def normalize_nor_frame(
    frame: pd.DataFrame,
    labels: Mapping[str, int],
) -> pd.DataFrame:
    """Convert raw NOR-TMD sensor rows to the common event schema."""
    missing = sorted(set(NOR_RAW_COLUMNS) - set(frame.columns))
    if missing:
        raise ValueError("NOR-TMD CSV is missing columns: " + ", ".join(missing))

    raw = frame.loc[:, NOR_RAW_COLUMNS].copy()
    raw["transportType"] = raw["transportType"].astype("string").str.upper()
    raw = raw[raw["transportType"].isin({mode.upper() for mode in labels})]
    raw["sensor"] = raw["typeString"].astype("string").map(_canonical_nor_sensor)
    raw = raw[raw["sensor"].notna()]
    raw["timestamp"] = pd.to_datetime(raw["timestamp"], errors="coerce", utc=True)
    for column in ("value_0", "value_1", "value_2"):
        raw[column] = pd.to_numeric(raw[column], errors="coerce")
    raw = raw.dropna(
        subset=["installationId", "timestamp", "transportType", "sensor", "value_0"]
    )

    platform = raw["OS"].astype("string").str.upper()
    ios_acceleration = (platform == "IOS") & (raw["sensor"] == "accelerometer")
    raw.loc[ios_acceleration, ["value_0", "value_1", "value_2"]] *= (
        GRAVITY_METRES_PER_SECOND_SQUARED
    )
    raw.loc[(platform == "IOS") & (raw["sensor"] == "pressure"), "value_0"] *= 10.0
    raw = raw[
        (raw["sensor"] == "pressure")
        | raw[["value_1", "value_2"]].notna().all(axis=1)
    ]
    if raw.empty:
        return _empty_events()

    participant = raw["installationId"].astype("string")
    trip_id = (
        raw["journeyNumber"].astype("string")
        + "#"
        + raw["tripNumber"].astype("string")
    )
    session_id = participant + "#" + trip_id
    device = (
        platform
        + ":"
        + raw["manufacturer"].astype("string").fillna("unknown")
        + ":"
        + raw["model"].astype("string").fillna("unknown")
    ).str.lower()
    vehicle = raw["transportType"].astype("string").str.lower()

    out = _event_metadata_frame(
        raw.index,
        participant_id=participant,
        device_id=device,
        session_id=session_id,
        trip_id=trip_id,
        vehicle_type=vehicle,
        label=vehicle.map(labels),
        phone_position=raw["deviceLocation"].astype("string").str.lower(),
        timestamp_ms=raw["timestamp"].astype("int64") // 1_000_000,
    )
    _assign_sensor_columns(out, raw)
    return _coerce_event_frame(out)


def _data_files(input_path: Path, include_globs: Sequence[str]) -> list[Path]:
    if input_path.is_file():
        return [input_path] if input_path.suffix.lower() == ".csv" else []

    seen: set[Path] = set()
    files: list[Path] = []
    for pattern in include_globs:
        for path in input_path.glob(pattern):
            if path.is_file() and path.suffix.lower() == ".csv" and path not in seen:
                seen.add(path)
                files.append(path)
    return sorted(files)


def _canonical_nor_sensor(value: str) -> str | None:
    value = str(value).strip().lower()
    if "pressure" in value or "altimeter" in value:
        return "pressure"
    return {
        "android.sensor.accelerometer": "accelerometer",
        "cmaccelerometerdata": "accelerometer",
        "android.sensor.gyroscope": "gyroscope",
        "cmgyrodata": "gyroscope",
        "android.sensor.magnetic_field": "magnetometer",
        "cmmagnetometerdata": "magnetometer",
    }.get(value)


def _event_metadata_frame(
    index: pd.Index,
    *,
    participant_id: pd.Series,
    device_id: pd.Series,
    session_id: pd.Series,
    trip_id: pd.Series,
    vehicle_type: pd.Series,
    label: pd.Series,
    phone_position: pd.Series,
    timestamp_ms: pd.Series,
) -> pd.DataFrame:
    out = pd.DataFrame(index=index, columns=EVENT_COLUMNS)
    out["domain"] = "nor-tmd"
    out["participant_id"] = participant_id
    out["device_id"] = device_id
    out["session_id"] = session_id
    out["trip_id"] = trip_id
    out["vehicle_type"] = vehicle_type
    out["label"] = label
    out["phone_position"] = phone_position
    out["timestamp_ms"] = timestamp_ms
    out["group_id"] = make_group_id(out)
    return out


def _assign_sensor_columns(out: pd.DataFrame, raw: pd.DataFrame) -> None:
    for column in SENSOR_COLUMNS:
        out[column] = np.nan

    mappings = {
        "accelerometer": ("ax", "ay", "az"),
        "gyroscope": ("gx", "gy", "gz"),
        "magnetometer": ("mx", "my", "mz"),
    }
    for sensor, columns in mappings.items():
        mask = raw["sensor"] == sensor
        out.loc[mask, list(columns)] = raw.loc[
            mask, ["value_0", "value_1", "value_2"]
        ].to_numpy()

    pressure = raw["sensor"] == "pressure"
    out.loc[pressure, "p"] = raw.loc[pressure, "value_0"].to_numpy()


def make_group_id(frame: pd.DataFrame) -> pd.Series:
    return (
        frame["participant_id"].astype(str)
        + "#"
        + frame["device_id"].astype(str)
        + "#"
        + frame["session_id"].astype(str)
    )


def _coerce_event_frame(frame: pd.DataFrame) -> pd.DataFrame:
    for column in ("timestamp_ms", *SENSOR_COLUMNS):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna(subset=["timestamp_ms", "label", "group_id"]).copy()
    frame["timestamp_ms"] = frame["timestamp_ms"].astype("int64")
    frame["label"] = frame["label"].astype("int64")
    return (
        frame.loc[:, EVENT_COLUMNS]
        .sort_values(["session_id", "timestamp_ms"])
        .reset_index(drop=True)
    )


def _empty_events() -> pd.DataFrame:
    return pd.DataFrame(columns=EVENT_COLUMNS)

def progress(message: str) -> None:
    timestamp = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    print(f"[{timestamp}] {message}", flush=True)
