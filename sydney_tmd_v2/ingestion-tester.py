from pathlib import Path
from sydney_tmd_v2.config import load_config
from sydney_tmd_v2.data import inventory, load_session

nor_root = Path("/media/sf_NOR_Data/nor-tmd-data")
sydney_root = Path("/media/sf_NOR_Data/downloaded_sessions")
config = load_config("experiment.json")

paths, dataset = inventory(sydney_root)
#print(f"Found {len(paths)} session files")

'''
for path in paths:
    print(path)
'''

print(dataset)

'''
record, frame, reason = load_session(
    paths[0],
    config["labels"],
    max(config["windows_seconds"]),
)

print("Record:", record)
print("Exclusion reason:", reason)
if frame is not None:
    print("Shape:", frame.shape)
    print("Columns:", frame.columns.tolist())
    print(frame.head())'''