# Layout Sensitivity of Clinical Trend Report Table Extraction

**Companion materials — version 27.3.3**

Coşkun Deniz (corresponding author), Yılmaz Kılıçaslan, Mohamed Kurdi. Prepared to accompany the journal manuscript of the same title. Cite the actual version-specific repository record when available.

This archive contains original extraction/scoring code, archived numerical scores, plotting code and fresh aggregate comparison records. The historical and fresh records are kept separate. It excludes the raw ICDAR PDFs, images, annotations and extracted contents; clinical documents, reference values, native outputs and model weights are also excluded. The code is intended to be used with privately acquired inputs. No clinical or third-party source file should be committed or uploaded. See THIRD_PARTY_NOTICES.md and REPRODUCE.md.

## Data access
Code and numerical results are in this archive. The generated reports, reference records and the 30 printed and rescanned
reports are available on request: **[Request access on Zenodo](https://doi.org/10.5281/zenodo.24651326)** or
**[request by e-mail](mailto:cdeniz@adu.edu.tr?subject=Data%20request%3A%20clinical%20trend%20report%20scans%20(companion%20v27.3.3))**. ICDAR 2013 documents are not redistributed. Details and the required attribution: DATA_ACCESS.md.

## Results and verification scope
- Stage 2A: on ten L3 reports, PyMuPDF 2.1/MuPDF 1.28.6 recovered 528/600 values and two tables per document; PyMuPDF 1.26.7/MuPDF 1.26.12 recovered none. All 20 BIDMC source files matched published SHA-256 values; reference reconstruction matched 54,000 measurement slots, 13,500 timestamps and 1,440 summary entries, not regenerated PDF bytes.
- Stage 2B: 124 fresh RapidOCR cases (32 selection, 32 held-out, 60 physical); 85/92 held-out/physical numeric counts matched; largest aggregate value accuracy change 0.567 percentage points (pp), largest document change 3.5 pp. Both selection arms chose 200 dpi without line removal. Historical Tesseract controls were reused.
- Stage 2C: 180 fresh Docling conversions; 70/70 digital table value counts matched. Explicit-engine test means differed by at most 0.50 pp in table value accuracy. The undocumented historical default scan engine is not comparable to the verified fresh automatic RapidOCR configuration. The old scan batch is excluded from the primary comparison.
- Stage 2D: 750/750 conventional extractor runs on 125 ICDAR documents; 747 matched archived fields. All 67 default Docling table-data exports and adjacency scores matched. Docling 87.233% F1, Camelot stream 60.497%; both lattice means changed by -0.739 pp. The largest individual lattice F1 change was -49.518 pp. PyMuPDF used its neural layout component. Explicit default and RapidOCR reuse was supported by configuration and pilot equivalence; EasyOCR only had two fresh pilot exports (38 OCR-active documents remained without fresh explicit EasyOCR exports). No full EasyOCR replay is asserted.

These are changed-environment replications, not exact historical reproduction or replication by an independent external team. Historical model digests, some adapter settings, and ICDAR historical snapshot bytes are unknown. Fresh and historical timings must not be combined.

## Quick verification (Python standard library)
```sh
python -B verify_candidate.py
python -B analysis/verify_scores.py
python -B analysis/verify_replication_aggregates.py
python -B analysis/compare_results_strict.py results results --tol 0
python -B data/icdar2013/download_icdar2013.py --self-test
```
The strict comparison above is a historical baseline self-test, not fresh inference. See REPRODUCE.md for limitations.

Author-controlled code is licensed under MIT and original numerical results under CC BY 4.0 (see LICENSE.md). Access to withheld materials is subject to applicable institutional, privacy and rights requirements.

## CP29 supplementary checks
The numerical file `replication/supplement_aggregates.json` contains document-group averages independently recalculated from stored predictions and references. All 312 checked document-condition records matched the saved metrics, including 92 Tesseract scan records, 20 rotation conditions and 200 Docling scoring conditions. This is stored-output rescoring, not new OCR inference. The inputs and row-level traces are private. The original clinical-derived figure was omitted in V22; Table 1 retains all nine layout descriptions. The private source records are not included; independent reader access remains unverified.

## CP31 — Source acquisition improvement (companion candidate 22.1)
See `data/bidmc/README.md` for checksum-enforcing acquisition and offline verification. All 20 cached source files matched the pinned digests; ten additional generated digital reference files matched archived fields. At this checkpoint, full reader replay and original physical-scan access remained outstanding. At CP31 the manuscript V22 was unchanged.

## CP32 — Faster digital-source regeneration (candidate 22.2)
The original `code/layouts/make_docs.py` is preserved. The optional `make_docs_fast.py` caches the unmerged table cells during table construction (same row-major indexing); no scoring or layout parameters change.

```sh
python data/bidmc/acquire_bidmc.py /absolute/private/bidmc --verify-only
python code/layouts/make_docs_fast.py /absolute/private/bidmc /absolute/private/reports 1 2 3 4 5 6 7 8 9 10
```
Use a new private output folder, not the repository. In CP32, all 70 generated reference files matched all fields generated by the script in the archive (archived PDF-derived metadata is separate). All 70 main DOCX XML parts matched historical originals; all internal members matched for 60 non-hybrid documents, while the ten hybrid header images differed in bytes. All 17 prior original-generator comparison DOCX internal member sets matched. Rendering with local LibreOffice, in two batches, produced 70 PDFs with matching archived page counts and NFKC-normalized `pdftotext -layout` token multisets. This does not prove pixel, geometry, or PDF byte equivalence. See `replication/cp32_digital_regeneration_summary.json`. No L8/L9 or physical-scan regeneration, new OCR inference, or live acquisition was performed here. These are historical CP32 findings, not a statement of current release status.

## Earlier manuscript adaptation (CP38)
V25 is an earlier journal-format adaptation; the scientific data, code and results from candidate 22.2 are unchanged. CP33 separately reproduced all 40 embedded JPEGs from archived L1 parents and matched 20 references. Newly rendered parents did not establish pixel-equivalence. No new inference was performed at that checkpoint.

## Candidate 26.0 (CP39)
V26 clarifies AI provenance, related-study disclosure and the seven numerical supplementary files. The historical scientific payload is unchanged. The corresponding author is the contact for controlled access to original clinical evidence. A private verified scan/parent/reference bundle exists; access remains subject to institutional, rights and privacy clearance. No clinical input or native prediction is included here.

## Candidate 27.0 (CP40)
The authors have approved a controlled-access procedure for the original physical-scan evidence. Actual access remains subject to applicable institutional, privacy and rights clearance, through the corresponding author. No outside-reader access has yet been tested. The scientific payload is unchanged.

## Companion 27.2
This metadata and documentation update aligns the v27.1 scientific payload with manuscript V31. All scientific code, numerical evaluation files and plotting data are unchanged. The specified file-level licences have been authorized by the author representative. The archive does not certify journal acceptance, institutional clearance or complete historical reproduction. Repository identifiers are assigned by the hosting services and are not embedded as guessed values.

## Companion 27.3 — data access contact
Requests for the generated reports, reference records and the 30 printed and rescanned reports are handled by the first
author, Coşkun Deniz (cdeniz@adu.edu.tr); see DATA_ACCESS.md, which also states the attribution required when using shared
files. The ICDAR 2013 documents are not redistributed and are obtained from the maintainers' source. Scientific code,
numerical evaluation files and plotting data are unchanged from 27.2.

## Companion 27.3.1 — release correction
The GitHub release v27.3 was created from an earlier commit and does not contain the final 27.3 documentation files, so its file manifest does not match. Version 27.3.1 is the corrected release and the version cited in the manuscript. Scientific code, numerical evaluation files and plotting data are unchanged from 27.2.

## Companion 27.3.2 — Section 4.6 verification records
The folder `verification/section_4_6/` contains the records supporting the verification results reported in Section 4.6 of the manuscript: the 92 Tesseract reruns (32 simulated-scan and 60 physical-scan runs; 78 exact correct-slot matches, 13 of 16 grouped means matching to one decimal place), the deskewed physical-scan reruns, the repeated tuning experiment and the scoring-convention probe, the BIDMC03_L1 repeat and negative control, the independent parser comparison (324 outputs) and the metric checks (90 reference documents, eight synthetic cases). They are score-level records, scripts and hashes recovered from the original research checkpoints; no clinical content, scans or native OCR text is included. See `verification/section_4_6/RELEASE_NOTE.md`. Scientific code and the numerical result files outside this folder are unchanged.

## Companion 27.3.3 — journal-neutral metadata
The earlier journal submission of the manuscript was withdrawn at the authors' request, and the manuscript is being submitted to another journal, with Coşkun Deniz as corresponding author. README.md and RELEASE_IDENTITY.json therefore no longer name a specific journal. No change to code, numerical results or the verification records.
