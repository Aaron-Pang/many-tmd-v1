from pathlib import Path
from sydney_tmd_v2.config import load_config
from sydney_tmd_v2.data import inventory, load_session
from nor_ingest import ingest_nor_tmd
from sydney_tmd_v2.core import SENSORS
from sydney_tmd_v2.data import extract

import pandas as pd
import pyarrow.dataset as ds
output_dir = Path("/home/kali/Documents/parquet-test")
real_output_dir = Path("/media/sf_NOR_Data/all-tmd-v2-work/a14ff550673dcb4dca681447532827d4619984a07a3d1b3981e6177aacf1d295/events/nor-tmd")
nor_root = Path("/media/sf_NOR_Data/nor-tmd-data")
sydney_root = Path("/media/sf_NOR_Data/downloaded_sessions")

#ingest_nor_tmd(input_dir=nor_root, labels={"bus": 0, "car": 1, "train": 2}, output_dir=Path("/home/kali/Documents/parquet-test"))

dataset = ds.dataset(
    output_dir,
    format="parquet",
    ignore_prefixes=["manifest.", "_SUCCESS"],
)
session_ids = set()
for batch in dataset.scanner(columns=["session_id"], batch_size=65_536).to_batches():
    session_ids.update(value for value in batch.column(0).to_pylist() if value is not None)
for session_id in sorted(session_ids):
    print(repr(session_id))
'''
def to_sydney_frame(events):
    axes = [c for columns in SENSORS.values() for c in columns]
    return (
        events.rename(columns={"timestamp_ms": "ts"})
        .reindex(columns=["ts", *axes])
        .sort_values("ts", kind="stable")
        .reset_index(drop=True)
    )

frame = to_sydney_frame(events)
features, generated = extract(frame, seconds=100)
print(f"Accepted {len(features)} of {generated} windows")
'''
