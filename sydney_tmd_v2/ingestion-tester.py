from pathlib import Path
from sydney_tmd_v2.config import load_config
from sydney_tmd_v2.data import inventory, load_session

root = Path("/media/sf_NOR_Data/nor-tmd-data")
config = load_config("experiment.json")

paths = inventory(root)
#print(f"Found {len(paths)} session files")

'''
for path in paths:
    print(path)
'''

print(paths)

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