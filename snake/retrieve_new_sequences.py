import os
import shutil
import sys
import yaml
import pandas as pd
from collections import defaultdict

# ==== Config (path to config.yaml may be given as first argument) ====
config_path = sys.argv[1] if len(sys.argv) > 1 else "config.yaml"
with open(config_path) as f:
    config = yaml.safe_load(f)

# Define paths (all from config.yaml)
tsv_file = config["pk_simplified"]
search_dirs = config["sequence_search_dirs"]
destination_dir = config["assemblies_dir"]
os.makedirs(destination_dir, exist_ok=True)

# Read SekvensID values
df = pd.read_csv(tsv_file, sep="\t")
sekvens_ids = set(df["SekvensID"].dropna().astype(str))

# Get already copied files in destination directory
existing_files = set(os.listdir(destination_dir))
missing_ids = sekvens_ids - {f.replace(".fasta", "") for f in existing_files if f.endswith(".fasta")}

print(f"{len(existing_files)} assemblies already exist. Searching for {len(missing_ids)} missing files.")

# Track found files
found_files = defaultdict(str)

# Search files efficiently
for search_dir in search_dirs:
    for root, _, files in os.walk(search_dir):
        files_set = set(files)
        for sekvens_id in list(missing_ids):  # iterate over copy to allow modification
            exact_name = sekvens_id + ".fasta"
            alt_name = sekvens_id + "_merged_clean_contigs.fasta"

            if exact_name in files_set:
                src_path = os.path.join(root, exact_name)
                dest_path = os.path.join(destination_dir, exact_name)
                shutil.copy2(src_path, dest_path)
                found_files[exact_name] = src_path
                missing_ids.remove(sekvens_id)
                print(f"Copied: {exact_name} from {src_path}")

            elif alt_name in files_set:
                src_path = os.path.join(root, alt_name)
                dest_path = os.path.join(destination_dir, sekvens_id + ".fasta")  # Rename on copy
                shutil.copy2(src_path, dest_path)
                found_files[sekvens_id + ".fasta"] = src_path
                missing_ids.remove(sekvens_id)
                print(f"Copied and renamed: {alt_name} → {sekvens_id}.fasta from {src_path}")

        if not missing_ids:
            break

print(f"Completed. {len(found_files)} new files copied. {len(existing_files) + len(found_files)} total assemblies now in destination.")
