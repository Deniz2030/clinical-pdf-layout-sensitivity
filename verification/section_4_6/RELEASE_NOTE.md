# Release note (companion 27.3.2)

This folder is the Section 4.6 evidence bundle recovered by M. Kurdi on 29 November 2026 from the original research checkpoints. Its files are included unchanged; `SHA256SUMS.txt` and `PROVENANCE.csv` list their origin and digests.

Before release, the records were checked against the manuscript and against this companion package:

- The 92 reruns comprise 32 simulated-scan and 60 physical-scan runs. Recomputation from `per_run_comparison_92.csv` gives 78 exact correct-slot matches and 13 of 16 grouped means matching to one decimal place. All 92 archived ("original") counts equal the corresponding entries in `results/layouts/scan_tesseract_deskew.json` and `results/layouts/real_scans.json`.
- `03_tuning/archived_tune_ocr.json` is byte-identical to `results/layouts/tune_ocr.json`. The 18 case-insensitive 200 dpi/PSM 4 tuning counts equal the line-removal Tesseract entries for recordings 01-02 in `results/layouts/bidmc_results.json`.
- In `05_independent_parser/INDEPENDENT_SCORE_COMPARISON.csv`, 270 of 324 expected counts equal the Tesseract entries in `results/layouts/bidmc_results.json`; the other 54 equal the tuning counts in `03_tuning/tuning_scored_runs_72.csv`.
- `source_code/scoring_layouts.py` is byte-identical to `code/layouts/scoring_layouts.py`.

The bundle README describes it as an internal handoff and asks for separate review before publication; that review is the check above, and the authors agreed to release it in this version. The records are score-level only: no original PDFs, scans, reference readings, native OCR text or patient information are included.
