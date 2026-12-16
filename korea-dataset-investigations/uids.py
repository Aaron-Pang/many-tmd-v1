#!/usr/bin/env python3
#/media/sf_NOR_Data/Korea/01.원천데이터/교통수단판별
"""Count distinct file names beneath a root directory."""

# I want to add a column to the output dataframe that contains a list of IMU filenames for each UID.

import argparse
import os
import pandas as pd
from pathlib import Path

DATASET_PATH = Path("/media/sf_NOR_Data/Korea/01.원천데이터/교통수단판별")
FILE_TYPES = ["TMC-AP", "TMC-BTS", "TMC-GPS", "TMC-IMU"]


def get_unique_filenames() -> set[Path]:
    filenames: set[Path] = set()

    def raise_walk_error(error: OSError) -> None:
        raise error

    for directory, _, files in os.walk(DATASET_PATH, onerror=raise_walk_error):
        filenames.update(
            Path(directory) / filename for filename in files
            if filename.endswith("-Dataset.csv")
        )

    return filenames


def get_uid(filepath: Path) -> str:
    uid = filepath.name
    uid = uid.replace("TMC-AP-", "")
    uid = uid.replace("TMC-BTS-", "")
    uid = uid.replace("TMC-GPS-", "")
    uid = uid.replace("TMC-IMU-", "")
    uid = uid.replace("-Dataset.csv", "")
    return uid[:-1]

def get_uids(filenames: set[Path]) -> pd.DataFrame:
    uid_modes: dict[str, str] = {}
    for filepath in sorted(filenames):
        uid = get_uid(filepath)
        transport_mode = filepath.parent.name

        if uid in uid_modes and uid_modes[uid] != transport_mode:
            raise ValueError(
                f"UID {uid!r} appears under multiple transport modes: "
                f"{uid_modes[uid]!r} and {transport_mode!r}"
            )
        uid_modes[uid] = transport_mode

    return pd.DataFrame(
        [{"UID": uid, "Mode": mode} for uid, mode in sorted(uid_modes.items())]
    )

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Count unique file names recursively under a directory."
    )
    args = parser.parse_args()

    if not DATASET_PATH.is_dir():
        parser.error(f"not a directory: {DATASET_PATH}")

    try:
        filenames = get_unique_filenames()
    except OSError as error:
        parser.error(f"could not search {DATASET_PATH}: {error}")

    df = get_uids(filenames)
    df.sort_values(by=["Mode"], inplace=True)

    # For each UID, find all IMU filenames and add them as a list in a new column
    imu_filenames: dict[str, list[str]] = {}
    for uid in df["UID"]:
        data_files = []
        for path in filenames:
            if uid in path.name and "TMC-IMU" in path.name:
                data_files.append(path.name)
        imu_filenames[uid] = data_files

    df["IMU_Filenames"] = df["UID"].map(imu_filenames)
                    

    print(len(df), "Unique UIDs")
    print(df)

    df.to_csv("uids_with_imu_filenames.csv", index=False)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())