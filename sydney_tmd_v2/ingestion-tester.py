from pathlib import Path
from sydney_tmd_v2.config import load_config
from sydney_tmd_v2.data import inventory, load_session
from nor_ingest import ingest_nor_tmd

nor_root = Path("/media/sf_NOR_Data/nor-tmd-data")
sydney_root = Path("/media/sf_NOR_Data/downloaded_sessions")

ingest_nor_tmd(input_dir=nor_root, labels={"bus": 0, "car": 1, "train": 2}, output_dir=Path("/home/kali/Documents/parquet-test"))
