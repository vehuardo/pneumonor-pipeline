import os
import subprocess
import pandas as pd
import shutil
from glob import glob
from collections import defaultdict
import sys
import yaml

# ==== Config ====
if len(sys.argv) != 2:
    print("Usage: run_amrfinder.py config.yaml")
    sys.exit(1)

with open(sys.argv[1]) as f:
    config = yaml.safe_load(f)

assembly_dir = config["assemblies_dir"]
output_dir = config["amrfinder_output_dir"]
summary_file = config["amrfinder_summary"]
organism = config["organism"]

# ---- Locate the AMRFinder executable ----
# Order: config["amrfinder_exe"] (optional override), then PATH. The snakefile
# runs this script inside the amrfinder environment, so PATH is enough.
amrfinder_exe = (
    config.get("amrfinder_exe")
    or shutil.which("amrfinderplus")
    or shutil.which("amrfinder")
)
if not amrfinder_exe or not os.path.exists(amrfinder_exe):
    raise FileNotFoundError(
        "AMRFinder executable not found. Activate the amrfinder environment "
        "or set amrfinder_exe in config.yaml."
    )

print(f"✅ Using AMRFinder executable: {amrfinder_exe}")

# ==== Prepare output directory ====
os.makedirs(output_dir, exist_ok=True)

# ==== Find new fastas to process ====
fasta_files = glob(os.path.join(assembly_dir, "*.fasta"))
print(f"Found {len(fasta_files)} total assemblies.")

# Check which samples already have output files
existing_outputs = set()
for output_file in glob(os.path.join(output_dir, "*_amrfinder.tsv")):
    sample_name = os.path.basename(output_file).replace("_amrfinder.tsv", "")
    existing_outputs.add(sample_name)

# Filter to only new fastas that need processing
new_fastas = []
for fasta in fasta_files:
    sample_name = os.path.splitext(os.path.basename(fasta))[0]
    if sample_name not in existing_outputs:
        new_fastas.append(fasta)

print(f"Found {len(existing_outputs)} existing results.")
print(f"Need to process {len(new_fastas)} new assemblies.")

# Keep track of all samples for later processing
all_samples = []
for fasta in fasta_files:
    sample_name = os.path.splitext(os.path.basename(fasta))[0]
    all_samples.append(sample_name)

# ==== Run amrfinder on new fastas only ====
if new_fastas:
    print("Running AMRFinderPlus on new assemblies...")

    for fasta in new_fastas:
        sample_name = os.path.splitext(os.path.basename(fasta))[0]
        output_file = os.path.join(output_dir, f"{sample_name}_amrfinder.tsv")

        # ---- Run AMRFinderPlus ----
        cmd = [
            amrfinder_exe,
            "--nucleotide", fasta,
            "--organism", organism,
            "--database", config["amrfinder_db"],
            "--output", output_file
        ]

        print(f"Running command: {' '.join(cmd)}")
        subprocess.run(cmd, check=True)

    print("All new AMRFinder runs complete.")
else:
    print("No new assemblies to process.")

# ==== Merge to wide-format CSV ====
print("Parsing reports and building wide-format summary...")

data = defaultdict(dict)
all_classes = set()

# Process all report files (both existing and newly generated)
for report_file in glob(os.path.join(output_dir, "*_amrfinder.tsv")):
    sample = os.path.basename(report_file).split("_amrfinder.tsv")[0]
    
    try:
        df = pd.read_csv(report_file, sep="\t")
        
        # Check if the dataframe has any data rows (not just headers)
        if len(df) == 0:
            print(f"Empty report for sample: {sample}")
            # Initialize sample in data dict but don't add any classes
            # This ensures the sample appears in final output
            if sample not in data:
                data[sample] = {}
        else:
            for _, row in df.iterrows():
                drug_class = row["Class"]
                gene = row["Element symbol"]

                # Join multiple genes per class with comma
                if drug_class in data[sample]:
                    data[sample][drug_class] += f",{gene}"
                else:
                    data[sample][drug_class] = gene

                all_classes.add(drug_class)
    
    except Exception as e:
        print(f"Error processing {report_file}: {e}")
        # Ensure sample is still included even if there's an error
        if sample not in data:
            data[sample] = {}

# Ensure ALL samples from input files are represented, even if no report was generated
for sample in all_samples:
    if sample not in data:
        print(f"No data found for sample: {sample} - adding as empty")
        data[sample] = {}

# Build final dataframe
all_classes = sorted(all_classes)
rows = []

for sample in all_samples:  # Use all_samples to maintain original order
    row = {"Sample": sample}
    for drug_class in all_classes:
        row[drug_class] = data[sample].get(drug_class, "ND")
    rows.append(row)

summary_df = pd.DataFrame(rows)
summary_df = summary_df[["Sample"] + all_classes]
summary_df.to_csv(summary_file, index=False)

print(f"Summary written to: {summary_file}")
print(f"Processed {len(all_samples)} total samples, {len([s for s in all_samples if data[s]])} with AMR hits")

# os.rmdir(output_dir)
print("Done.")