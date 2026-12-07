# Reproduction scope and instructions (companion 27.2)

## 1. Immediately executable checks
Run the five commands in README.md from the root. They validate the staged manifest, reconstruct historical plot inputs, check fresh aggregate arithmetic and verify the strict 323-key historical baseline against itself. None runs new inference. Quantitative Figures 1 and 2 can be regenerated with `python analysis/rebuild_figures_1_2.py . /absolute/private/plots` after installing matplotlib, numpy, Pillow and PyMuPDF. The original clinical-derived montage was omitted from V22; only quantitative figures are included in the manuscript.

## 2. Input acquisition and private execution
Retrieve BIDMC v1.0.0 numerics `bidmc01n.hea/.dat` through `bidmc10n.hea/.dat` and official SHA256SUMS.txt from https://physionet.org/files/bidmc/1.0.0/. Check every digest. Run `python code/layouts/make_docs.py <source> <private_output> 1 2 3 4 5 6 7 8 9 10` and `python code/layouts/finish_docs.py <private_output> <soffice_executable>`. Generated PDFs need not be byte-identical across fonts and renderers. Use recordings 01–02 for selection, 03–10 for evaluation; 06–09 share a patient. Original physical scans are withheld; reprinting/rescanning tests a new acquisition, not the original files.

Retrieve the pinned ICDAR snapshot according to data/icdar2013/README.md. The benchmark `bench_icdar.py` expects the directory containing the four dataset split directories. Its arguments are `<dataset_root> <private_output> <part> <nparts>` (e.g., `0 1` for a single worker). For default Docling, `run_docling_batch.py <competition_split_directory> <private_output>` for each EU/US split, and `score_docling_icdar.py <dataset_root> <EU_outputs> <US_outputs> <score_json>`. These are original script interfaces, not a newly validated portable end-to-end run. Use separate output directories and check case receipts, missing outputs, and actual configuration before comparing. Keep all native outputs private. Code paths that score directly are historical; the Codex replay preserved predictions before scoring with separate runners. Full runner release and lawful input access remain pending.

## 3. Environment and limits
Historical requirements files document archived environments, not tested cross-platform installers. Camelot 1.0.9 declares a pypdf version cap below 6 for Python 3.12+; the replay preserved archived pypdf 6.17.0 with a tested isolated installation. Do not claim a clean `pip install -r` resolves this conflict. Fresh ICDAR conventional stack: Windows Python 3.13.9, PyMuPDF 2.1 with layout module, pdfplumber 0.11.10, pdfminer.six 20260107, Camelot 1.0.9, PDFium 5.15.2, NumPy 2.5.3, OpenCV headless 5.0.0.93. Fresh clinical RapidOCR: Python 3.11.1, RapidOCR 3.10.0, ONNX Runtime 1.32.0, OpenCV headless 4.11.0.86, NumPy 1.26.4, Pillow 13.0.0, pdf2image 1.17.0, Poppler 26.11.0; CPU. Fresh Docling 2.150.1: Python 3.11.1, torch 2.6.0+cpu, EasyOCR 1.7.2, RapidOCR 3.10.0 and ONNX Runtime 1.32.0. Full private receipts contain actual loaded model hashes. Historical weight identity is unknown. Do not substitute models silently or tune test data.

## 4. Comparing results
`python -B analysis/compare_results_strict.py <complete_new_results> results --tol 0.1` requires all 323 aggregate keys and authenticated baseline bytes. A missing key, extra key, invalid number or out-of-tolerance result fails. It does not certify native prediction equivalence or independent fresh inference. The observed changed-environment discrepancies legitimately prevent treating the complete new runs as exact historical matches. Aggregate CSVs under replication/ are separate evidence, not a replacement for complete new results. Original stored scores and timings remain historical. No claim is made that all private inference or post-hoc analyses can yet be independently reproduced from this archive alone. Independent reader access to private evidence remains unverified.

CP29 adds supplementary numeric group means, not raw clinical content. These are regenerated from the original restricted prediction/reference records; a reader-complete independent replay of those private records is not yet possible through this archive alone.

## CP31 — Source acquisition improvement (companion candidate 22.1)
See `data/bidmc/README.md` for checksum-enforcing acquisition and offline verification. All 20 cached source files matched the pinned digests; ten additional generated digital reference files matched archived fields. At this checkpoint, full reader replay and original physical-scan access remained outstanding. At CP31 the manuscript V22 was unchanged.

## CP32 — Faster digital-source regeneration (candidate 22.2)
The original `code/layouts/make_docs.py` is preserved. The optional `make_docs_fast.py` caches the unmerged table cells during table construction (same row-major indexing); no scoring or layout parameters change.

```sh
python data/bidmc/acquire_bidmc.py /absolute/private/bidmc --verify-only
python code/layouts/make_docs_fast.py /absolute/private/bidmc /absolute/private/reports 1 2 3 4 5 6 7 8 9 10
```
Use a new private output folder, not the repository. In CP32, all 70 generated reference files matched all fields generated by the script in the archive (archived PDF-derived metadata is separate). All 70 main DOCX XML parts matched historical originals; all internal members matched for 60 non-hybrid documents, while the ten hybrid header images differed in bytes. All 17 prior original-generator comparison DOCX internal member sets matched. Rendering with local LibreOffice, in two batches, produced 70 PDFs with matching archived page counts and NFKC-normalized `pdftotext -layout` token multisets. This does not prove pixel, geometry, or PDF byte equivalence. See `replication/cp32_digital_regeneration_summary.json`. No L8/L9 or physical-scan regeneration, new OCR inference, or live acquisition was performed here. These are historical CP32 findings, not a statement of current release status.

CP39 prepared a separate private bundle of 30 original scans, ten matching digital parent PDFs and ten reference JSONs with SHA-256 lineage and source attribution. It is not distributed here; no reader access has been granted. New print-and-scan acquisitions cannot replace the original files for exact reproduction.

CP40: author approval of the controlled-access procedure has been reported. Requests are evaluated by the corresponding author before secure sharing of approved originals. No institutional approval, actual access or full replay is asserted.

## Companion 27.3
Data requests are handled by the first author (see DATA_ACCESS.md). No change to code or numerical files.

## Companion 27.3.1
Release correction only (see README.md). No change to code or numerical files.

## Companion 27.3.2
Adds `verification/section_4_6/` (score-level verification records for Section 4.6). The archived scripts in that folder document how the records were produced; they expect the original checkpoint layout and are not a self-contained runnable copy. `SHA256SUMS.txt` in that folder can be checked with `sha256sum -c SHA256SUMS.txt` (Linux) from inside the folder. No change to code or numerical files elsewhere.

## Companion 27.3.3
Metadata only (see README.md). No change to code or numerical files.
