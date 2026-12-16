#!/usr/bin/env python3
#/media/sf_NOR_Data/Korea/01.원천데이터/교통수단판별/4.IMU
"""Count distinct file names beneath a root directory."""

import argparse
import os
from pathlib import Path


def get_unique_filenames(root: Path) -> int:
    filenames: set[str] = set()

    def raise_walk_error(error: OSError) -> None:
        raise error

    for _, _, files in os.walk(root, onerror=raise_walk_error):
        filenames.update(files)

    return filenames

def get_uids(filenames) -> list[str]:
    uidsessions = []
    for i in filenames:
        i = i.replace("TMC-AP-", "")
        i = i.replace("TMC-BTS-", "")
        i = i.replace("TMC-GPS-", "")
        i = i.replace("TMC-IMU-", "")
        i = i.replace("-Dataset.csv", "")
        i = i[:-1]
        
        if i not in uidsessions:
            uidsessions.append(i)
  
    return uidsessions

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Count unique file names recursively under a directory."
    )
    parser.add_argument("root", type=Path, help="directory to search")
    args = parser.parse_args()

    if not args.root.is_dir():
        parser.error(f"not a directory: {args.root}")

    try:
        filenames = get_unique_filenames(args.root)
    except OSError as error:
        parser.error(f"could not search {args.root}: {error}")

    uidsessions = get_uids(filenames)
  
    print(len(uidsessions))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())