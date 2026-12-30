#!/usr/bin/env python3
import pandas as pd
import numpy as np
import yaml
import sys

# ==== Read config ====
if len(sys.argv) != 2:
    print("Usage: merge_metadata.py config.yaml")
    sys.exit(1)

with open(sys.argv[1]) as f:
    config = yaml.safe_load(f)

# ==== File paths from config ====
microreact_file = config["microreact_out"]
pk_file = config["pk_simplified"]
external_clusters_file = config["external_clusters_out"]
amrfinder_summary = config["amrfinder_summary"]
output_file = config["microreact_output_merged"]

# ==== Load data ====
print("📥 Loading input files...")
microreact_df = pd.read_csv(microreact_file)
pk_df = pd.read_csv(pk_file, sep="\t")
gpsc_df = pd.read_csv(external_clusters_file)
amr_df = pd.read_csv(amrfinder_summary)

# ==== Merge GPSC clusters ====
gpsc_df = gpsc_df.rename(columns={"sample": "id"})
microreact_df = microreact_df.merge(gpsc_df, on="id", how="left")
microreact_df["GPSC"] = microreact_df["GPSC"].fillna("ND")

# ==== Prepare PK metadata ====
pk_df = pk_df.rename(columns={
    "SekvensID": "id",
    "SAMPLED_DATE": "date",
    "X_GENDER": "gender__autocolour",
    "FYLKE": "fylke__autocolour",
    "X_SPECIMEN_SOURCE": "specimen_source__autocolour",
    "SAMPLE_TYPE": "sample_type__autocolour",
    "ST": "ST__autocolour",
    "WGS_serotype": "WGS_serotype__autocolour",
    "Quellung_serotype": "Quellung_serotype__autocolour",
    "age_group": "age_group"
})
pk_df["date"] = pd.to_datetime(pk_df["date"], errors="coerce").dt.strftime("%Y-%m-%d")

columns_to_keep = [
    "id", "date", "gender__autocolour", "age_group", "fylke__autocolour", "specimen_source__autocolour", "sample_type__autocolour",
    "ST__autocolour", "WGS_serotype__autocolour", "Quellung_serotype__autocolour",
    "BEN_MIC", "CLI_MIC", "CTA_MIC", "CTR_MIC", "ERY_MIC", "TET_MIC", "TRS_MIC"
]
pk_df = pk_df[columns_to_keep].fillna("ND")

# ==== Merge Microreact + PK ====
merged_df = microreact_df.merge(pk_df, on="id", how="left").fillna("ND")

# ==== Merge AMRFinder summary ====
amr_df = amr_df.rename(columns={"Sample": "id"})
merged_df = merged_df.merge(amr_df, on="id", how="left").fillna("ND")

# ==== Handle duplicate IDs ====
def drop_random_duplicates(df, id_col="id", random_state=None):
    """Keep one random row per id."""
    return (
        df.groupby(id_col, group_keys=False)
          .apply(lambda x: x.sample(1, random_state=random_state))
          .reset_index(drop=True)
    )

merged_df = drop_random_duplicates(merged_df, id_col="id", random_state=42)

# ==== Add day/month/year columns ====
possible_date_cols = [c for c in merged_df.columns if "date" in c.lower()]
if possible_date_cols:
    date_col = possible_date_cols[0]
    print(f"📆 Extracting day, month, year from '{date_col}'...")
    merged_df["date_parsed"] = pd.to_datetime(merged_df[date_col], errors="coerce")
    merged_df["year"] = merged_df["date_parsed"].dt.year.astype("Int64").astype(str)
    merged_df["month"] = merged_df["date_parsed"].dt.month.astype("Int64").astype(str)
    merged_df["day"] = merged_df["date_parsed"].dt.day.astype("Int64").astype(str)
    merged_df = merged_df.drop(columns=["date_parsed"])
else:
    print("⚠️  No column containing 'date' found — skipping date breakdown.")

# ==== Replace ND values with empty cells ====
print("🧹 Replacing 'ND' with empty cells for clean export...")
merged_df = merged_df.replace("ND", "")

# ==== Output ====
merged_df.to_csv(output_file, index=False)
print(f"✅ Updated Microreact metadata (with day/month/year, cleaned ND) saved to:\n   {output_file}")
