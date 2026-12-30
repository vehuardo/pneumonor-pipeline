# Data description

The simplified dataset and the merged metadata file are not shared because they contain sensitive identifiers. This page describes their columns.

## `PK_simplified_dataset.tsv` (step 1)

Tab-separated, one row per sample. Created by `snake/extract_pk_from_LW.py` from the Labware (LW) export, which is a long-format file with one row per result. Only samples whose `Sekvensert agens` entry is *Streptococcus pneumoniae* are kept.

| Column | Content | Source in the LW export |
|---|---|---|
| `SAMPLE_NUMBER` | Internal LW sample ID (sensitive) | Sample-level column |
| `SAMPLED_DATE` | Sampling date, ISO format (`2024-04-02T00:00:00Z`) | Sample-level column |
| `X_GENDER` | Sex | Sample-level column |
| `age_group` | Age group: 0-6, 7-15, 16-44, 45-66, 67-79, 80+ | Sample-level column |
| `REGIONNR` | Health region code, often empty | Sample-level column |
| `FYLKE` | County | Sample-level column |
| `X_SPECIMEN_SOURCE` | Specimen source, mostly empty | Sample-level column |
| `SAMPLE_TYPE` | Sample material code | Sample-level column |
| `NGS_genomeLength` | Sequenced genome length, as text (e.g. `2.01Mbp`) | `Sekvensert genomlengde` |
| `SekvensID` | Sequencing ID; links the sample to its assembly file and tree tip (sensitive) | `SekvensID` |
| `Sekvensert_agens` | Species | `Sekvensert agens` |
| `BEN_MIC` | Benzylpenicillin MIC (mg/L) | `ABMBEN` / `SIRMIC` |
| `CLI_MIC` | Clindamycin MIC (mg/L) | `ABMCLI` / `SIRMIC` |
| `CTA_MIC` | Cefotaxime MIC (mg/L) | `ABMCTA` / `SIRMIC` |
| `CTR_MIC` | Ceftriaxone MIC (mg/L) | `ABMCTR` / `SIRMIC` |
| `ERY_MIC` | Erythromycin MIC (mg/L) | `ABMERY` / `SIRMIC` |
| `TET_MIC` | Tetracycline MIC (mg/L) | `ABMTET` / `SIRMIC` |
| `TRS_MIC` | Trimethoprim-sulfamethoxazole MIC (mg/L) | `ABMTRS` / `SIRMIC` |
| `Quellung_serotype` | Serotype by Quellung reaction, empty if not tested | `QUELLUNG` / `Resultat` |
| `WGS_serotype` | Serotype predicted from the genome | `PK_WGS` / `Serotype` |
| `ST` | MLST sequence type | `PK_WGS` / `MLST.Scheme` |

Notes:

- **MIC values** are the numeric part of the `SIRMIC` entry. Qualifiers such as `<=` or `>` are removed, and decimal commas are converted to points.
- **ST** is derived by parsing the seven-locus allele profile (`aroE`, `ddl`, `gdh`, `gki`, `recP`, `spi`, `xpt`) and looking it up in [`PK_MLST_loci_to_ST.tsv`](../PK_MLST_loci_to_ST.tsv). It is stored as a decimal (`180.0`) because some values are missing.
- Empty cells mean the result is missing for that sample.

## `microreact_all_merged_metadata.csv` (step 8)

Comma-separated, one row per sample ID. This is the file used by the Microreact project and the epi dashboard. The version uploaded to the public Microreact project has the same columns, with sample IDs replaced by generic labels.

| Column | Content |
|---|---|
| `id` | Sample ID (SekvensID in the original, generic label in the public Microreact version) |
| `Cluster_Cluster__autocolour` | PopPUNK cluster from the study's own model |
| `GPSC` | Global Pneumococcal Sequencing Cluster, assigned against GPS v10 (`ND` if not assigned) |
| `date` | Sampling date (`YYYY-MM-DD`) |
| `gender__autocolour`, `age_group`, `fylke__autocolour`, `specimen_source__autocolour`, `sample_type__autocolour` | Metadata as in `PK_simplified_dataset.tsv`. The suffix `__autocolour` tells Microreact to colour by the column. |
| `ST__autocolour`, `WGS_serotype__autocolour`, `Quellung_serotype__autocolour` | Sequence type and serotypes |
| `BEN_MIC`, `CLI_MIC`, `CTA_MIC`, `CTR_MIC`, `ERY_MIC`, `TET_MIC`, `TRS_MIC` | MICs (mg/L) |
| `AMINOGLYCOSIDE`, `BETA-LACTAM`, ... | One column per AMRFinderPlus drug class. The cell lists the detected genes (comma-separated), or is empty if none were found. |
| `year`, `month`, `day` | Parts of `date` |
