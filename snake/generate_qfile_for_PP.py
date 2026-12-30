import os
import sys
import yaml

# ==== Config (path to config.yaml may be given as first argument) ====
config_path = sys.argv[1] if len(sys.argv) > 1 else "config.yaml"
with open(config_path) as f:
    config = yaml.safe_load(f)

# Define paths
assemblies_dir = config["assemblies_dir"]
qfile_path = config["qfile"]

# Ensure poppunk directory exists
os.makedirs(os.path.dirname(qfile_path), exist_ok=True)

# Get all .fasta files in the assemblies directory
assemblies = [f for f in os.listdir(assemblies_dir) if f.endswith(".fasta")]

# Write to qfile.txt
with open(qfile_path, "w") as qfile:
    for assembly in sorted(assemblies):  # Sorting ensures consistency
        sample_name = assembly.replace(".fasta", "")  # Extract sample name
        full_path = os.path.join(assemblies_dir, assembly)
        qfile.write(f"{sample_name}\t{full_path}\n")

print(f"qfile.txt generated with {len(assemblies)} entries.")
