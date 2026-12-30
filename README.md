# PneumoNor: pneumococcal genomic surveillance pipeline

A [Snakemake](https://snakemake.github.io) pipeline and two dashboards for *Streptococcus pneumoniae* isolates from Norway. The pipeline combines whole-genome sequence data (PopPUNK clustering, GPSC lineages, AMRFinderPlus) with laboratory metadata (age group, county, MICs, serotype, ST), and produces files for interactive exploration in Microreact. A separate R Markdown script builds an epidemiological dashboard from the same merged metadata.

## Dashboards

| Dashboard | What it shows | Link |
|---|---|---|
| Genomic (Microreact) | Core-genome tree with clusters, GPSC, serotype, ST, MICs, AMR genes and sample metadata | [Open in Microreact](https://microreact.org/project/7ZmLSTNptQJWco4PWrdudW-pneumosharedphylodash) |
| Epidemiological (RPubs) | Vaccine coverage (PCV13/15/20/21, PPV23), GPSC and serotype trends over time, penicillin MIC and non-susceptible isolates | [Open on RPubs](https://rpubs.com/vehuardo/1437720) |

## Pipeline overview

![Pipeline overview](docs/pipeline_sketch.png)

| # | Rule | What it does | Output |
|---|---|---|---|
| 1 | `extract_pk_data` | Filters the Labware (LW) export to *S. pneumoniae* and builds one row per sample: metadata, MICs, serotypes (Quellung and WGS) and ST | `PK_simplified_dataset.tsv` |
| 2 | `retrieve_sequences` | Copies assemblies, named by SekvensID, from the sequencing archive into `assemblies/` (only those not already copied) | `retrieved_sequences.done` |
| 3 | `generate_qfile` | Lists the assemblies for PopPUNK | `qfile.txt` |
| 4 | `fit_poppunk_model` | Builds the PopPUNK database and fits a BGMM model | `poppunk_db.done` |
| 5 | `poppunk_visualisation` | Exports the Microreact files (clusters, tree) | `microreact_clusters.csv` |
| 6 | `poppunk_external_clustering` | Assigns isolates to GPSC lineages using the GPS v10 reference | `external_clusters.csv` |
| 7 | `amrfinder` | Runs AMRFinderPlus per assembly (skipping those already done) and pivots to one column per drug class | `amrfinder_summary.csv` |
| 8 | `merge_metadata` | Merges clusters, GPSC, PK metadata and AMR results; keeps one row per ID; adds year, month and day | `microreact_all_merged_metadata.csv` |

The epi dashboard (`R_analyses/`) is not part of the Snakemake workflow. It reads only the merged metadata file from step 8.

## Repository layout

```
snake/                          Snakemake workflow: snakefile, scripts, config.example.yaml, dag.png
R_analyses/                     Epi dashboard (R Markdown)
Pipeline_description/           Pipeline description, sketch and Labware variable overview (PDF)
docs/                           Column descriptions, figures used in this README
PK_MLST_loci_to_ST.tsv          Lookup table: MLST allele profile to sequence type
```

## Data availability

The Labware export, the simplified dataset (`PK_simplified_dataset.tsv`), the merged metadata file, the assemblies and the PopPUNK databases contain sensitive or sample-level data and are **not** included in this repository. The columns of the simplified and merged files, and how they are derived, are described in [`docs/PK_simplified_columns.md`](docs/PK_simplified_columns.md).

The genomic data can be explored in the public Microreact project linked above, and the epi dashboard shows aggregated data only.

## Requirements

The workflow runs rules in separate [micromamba](https://mamba.readthedocs.io) environments; the names are set in `config.yaml`:

| Environment | Used for | Contents |
|---|---|---|
| `snakemake_env` | Snakemake and the Python scripts | Snakemake, Python, pandas, PyYAML |
| `poppunk` | Steps 4 to 6 | [PopPUNK](https://poppunk.net) |
| `amrfinder` | Step 7 | [AMRFinderPlus](https://github.com/ncbi/amr) and its database |

You also need the GPS v10 reference database from the [Global Pneumococcal Sequencing project](https://www.pneumogen.net/gps/) for the GPSC assignment, and, for the epi dashboard, R with `dplyr`, `ggplot2`, `wesanderson`, `scales`, `tidyr`, `lubridate`, `ggbump` and `rmarkdown`.

## Running the pipeline

```bash
cp snake/config.example.yaml snake/config.yaml   # then edit all paths
cd snake
snakemake -n          # dry run: shows the jobs without running them
snakemake -c 8        # run with 8 cores
```

Run Snakemake from the `snake/` folder, since the snakefile reads `config.yaml` from the current directory. All input and output paths, the folders searched for assemblies, and the environment names are set in `config.yaml`. The Labware export is expected as a tab-separated long-format file (`pk_tsv`).

## Epi dashboard

`R_analyses/Pneumokokk_NGS-dashboard.Rmd` reads the merged metadata file produced by step 8 (`microreact_all_merged_metadata.csv`). After the pipeline has run, set the path to that file in the `read.csv()` call near the top of the script, then knit it in RStudio or with:

```r
rmarkdown::render("R_analyses/Pneumokokk_NGS-dashboard.Rmd")
```

The rendered dashboard shows aggregated data only. The [published version](https://rpubs.com/vehuardo/1437720) is produced from this script.

## License

Released under the [MIT License](LICENSE).
