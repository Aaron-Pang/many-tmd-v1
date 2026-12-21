from pathlib import Path
from sydney_tmd_v2.config import load_config
from sydney_tmd_v2.data import inventory_nor, load_session, discover_nor, nor_to_sydney_frame
from sydney_tmd_v2.nor_ingest import ingest_nor_tmd
from sydney_tmd_v2.core import SENSORS
from sydney_tmd_v2.data import extract

import pandas as pd
import pyarrow.dataset as ds
output_dir = Path("/home/aaron/Documents/NOR Data/NOR-Parquets/parquet-test-2")
real_output_dir = Path("/home/aaron/Documents/NOR Data/all-tmd-v2-work/a14ff550673dcb4dca681447532827d4619984a07a3d1b3981e6177aacf1d295/events/nor-tmd")
nor_root = Path("/home/aaron/Documents/NOR Data/nor-tmd-data")
sydney_root = Path("/home/aaron/Documents/NOR_Data/downloaded_sessions")

#ingest_nor_tmd(input_dir=nor_root, labels={"bus": 0, "car": 1, "train": 2}, output_dir=Path("/home/kali/Documents/parquet-test-2"))

print(discover_nor(output_dir))

inventory_nor(output_dir)

'''
def is_unique(s):
    a = s.to_numpy()
    return (a[0] == a).all()

dataset = ds.dataset(
    real_output_dir,
    format="parquet",
    ignore_prefixes=["manifest.", "_SUCCESS"],
)


session_ids = set()
for batch in dataset.scanner(columns=["session_id"], batch_size=50_000).to_batches():
    session_ids.update(value for value in batch.column(0).to_pylist() if value is not None)


ids = ["21a6a305-1c95-4159-bcff-2d3e61cb66dd#11#1"]
    
for session in session_ids:
    #print(f"Reading session {session}...")
    table = dataset.to_table(
        filter=ds.field("session_id") == session
    )
    events = table.to_pandas()
    #print(events["vehicle_type"])
    if(is_unique(events["vehicle_type"])):
        print(events["vehicle_type"].iloc[0])
    else:
        print("Something's wrong!")
    frame = nor_to_sydney_frame(events)
    
    print(frame["ts"].max() - frame["ts"].min())
    features, generated = extract(frame, seconds=100)
    print(f"Accepted {len(features)} of {generated} windows")
    '''


