import pandas as pd
import os
import sys
import yaml

# ==== Config (path to config.yaml may be given as first argument) ====
config_path = sys.argv[1] if len(sys.argv) > 1 else "config.yaml"
with open(config_path) as f:
    config = yaml.safe_load(f)

# Load dataset
df = pd.read_csv(config["pk_tsv"], sep='\t', encoding='ISO-8859-1')

# Strict filtering: only include samples with 'Sekvensert agens' == 'Streptococcus pneumoniae'
pk_samples = set(df[(df["NAME"] == "Sekvensert agens") & 
                    (df["ENTRY"] == "Streptococcus pneumoniae")]["SAMPLE_NUMBER"])

# Filter dataset
pk_filtered = df[df["SAMPLE_NUMBER"].isin(pk_samples)].copy()

# Basic metadata columns
columns_base = ["SAMPLE_NUMBER", "SAMPLED_DATE", "X_GENDER", "age_group", "REGIONNR", "FYLKE", "X_SPECIMEN_SOURCE", "SAMPLE_TYPE"
]
pk_final = pk_filtered[columns_base].drop_duplicates(subset=["SAMPLE_NUMBER"])

# Add NGS genome length
genome_length = pk_filtered[pk_filtered["NAME"] == "Sekvensert genomlengde"][["SAMPLE_NUMBER", "ENTRY"]].rename(columns={"ENTRY": "NGS_genomeLength"})

# Add SekvensID
sekvensid = pk_filtered[pk_filtered["NAME"] == "SekvensID"][["SAMPLE_NUMBER", "ENTRY"]].rename(columns={"ENTRY": "SekvensID"})

# Add Sekvensert agens (one entry per sample)
agens_data = pk_filtered[pk_filtered["NAME"] == "Sekvensert agens"][["SAMPLE_NUMBER", "ENTRY"]].rename(columns={"ENTRY": "Sekvensert_agens"}).drop_duplicates(subset=["SAMPLE_NUMBER"])

# Merge everything
pk_final = pk_final.merge(genome_length, on="SAMPLE_NUMBER", how="left")
pk_final = pk_final.merge(sekvensid, on="SAMPLE_NUMBER", how="left")
pk_final = pk_final.merge(agens_data, on="SAMPLE_NUMBER", how="left")

# Define mapping of antibiotic codes to target MIC column names
pk_mic_map = {
    "ABMCTA": "CTA_MIC",
    "ABMCTR": "CTR_MIC",
    "ABMCLI": "CLI_MIC",
    "ABMERY": "ERY_MIC",
    "ABMBEN": "BEN_MIC",
    "ABMTET": "TET_MIC",
    "ABMTRS": "TRS_MIC"
}

# Extract SIRMIC entries for these antibiotics
pk_mic_data = pk_filtered[(pk_filtered["NAME"] == "SIRMIC") & (pk_filtered["ANALYSIS"].isin(pk_mic_map.keys()))].copy()

# Extract numeric MIC value from ENTRY
pk_mic_data["MIC"] = pk_mic_data["ENTRY"].str.extract(r"([\d.,]+)")
pk_mic_data["MIC"] = pk_mic_data["MIC"].str.replace(",", ".").astype(float)

# Pivot and rename columns according to the mapping
pk_mic_pivot = pk_mic_data.pivot(index="SAMPLE_NUMBER", columns="ANALYSIS", values="MIC").rename(columns=pk_mic_map)

# Merge into the simplified dataset
pk_final = pk_final.merge(pk_mic_pivot, on="SAMPLE_NUMBER", how="left")

# --- 1. Quellung serotype ---
quellung = pk_filtered[
    (pk_filtered["ANALYSIS"] == "QUELLUNG") &
    (pk_filtered["NAME"] == "Resultat")
][["SAMPLE_NUMBER", "ENTRY"]].rename(columns={"ENTRY": "Quellung_serotype"}).drop_duplicates(subset=["SAMPLE_NUMBER"])

# --- 2. WGS serotype ---
wgs_serotype = pk_filtered[
    (pk_filtered["ANALYSIS"] == "PK_WGS") &
    (pk_filtered["NAME"] == "Serotype")
][["SAMPLE_NUMBER", "ENTRY"]].rename(columns={"ENTRY": "WGS_serotype"}).drop_duplicates(subset=["SAMPLE_NUMBER"])

# --- 3. MLST scheme parsing ---
mlst_raw = pk_filtered[
    (pk_filtered["ANALYSIS"] == "PK_WGS") &
    (pk_filtered["NAME"] == "MLST.Scheme")
][["SAMPLE_NUMBER", "ENTRY"]].drop_duplicates(subset=["SAMPLE_NUMBER"])

# Function to parse MLST scheme entry string into dict of alleles
def parse_mlst(entry):
    allele_dict = {}
    for token in entry.split("|"):
        token = token.strip()
        if ":" in token:
            gene, allele = token.split(":")
            try:
                allele_dict[gene.strip()] = int(allele.strip())
            except ValueError:
                allele_dict[gene.strip()] = allele.strip()
    return allele_dict

# Parse and construct a dataframe of allele profiles
mlst_expanded = pd.DataFrame([
    {"SAMPLE_NUMBER": row.SAMPLE_NUMBER, **parse_mlst(row.ENTRY)}
    for row in mlst_raw.itertuples(index=False)
])

# Load MLST conversion table (again, if not already loaded)
mlst_table = pd.read_csv(config["mlst_table"], sep="\t")

# Merge on all 7 gene columns to get ST
mlst_merged = mlst_expanded.merge(mlst_table, how="left", on=["aroE", "ddl", "gdh", "gki", "recP", "spi", "xpt"])
mlst_final = mlst_merged[["SAMPLE_NUMBER", "ST"]]

# --- Merge all into pk_final ---
pk_final = pk_final.merge(quellung, on="SAMPLE_NUMBER", how="left")
pk_final = pk_final.merge(wgs_serotype, on="SAMPLE_NUMBER", how="left")
pk_final = pk_final.merge(mlst_final, on="SAMPLE_NUMBER", how="left")

# Save result
out_file = config["pk_simplified"]
os.makedirs(os.path.dirname(out_file) or ".", exist_ok=True)
pk_final.to_csv(out_file, sep='\t', index=False)

print(f"Total unique Streptococcus pneumoniae samples included (strict filter): {len(pk_final)}")
