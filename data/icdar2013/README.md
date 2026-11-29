# Corrected ICDAR 2013 acquisition (private working copy)

Data-bearing snapshot verified during Stage 2A and used for Stage 2D:
- Repository: https://huggingface.co/datasets/bsmock/ICDAR-2013-Table-Competition-Corrected
- Commit: `bdb9585690d261e568fd86e3db78df5f24fbf3ae`
- Downloaded archive SHA-256: `fbea3d39d186256c56cca5640c197af458d06e1f73210adb78526b92068c193a`
- 125 documents, 408 pages, 250 structure tables; competition subset 67 documents, 238 pages, 156 tables, 14,114 cells, 25,244 adjacency relations.

Use the acquisition utility with the pinned commit and a private directory **outside** the repository. The local fixture test is not a live retrieval test. Stage 2A authenticated the above archive through a separate retrieval; historical byte identity remains unknown. Verify the archive digest before using extracted files. The dataset is not the canonicalized ICDAR-2013.c variant. Exclude orphan annotations eu-009b, us-011b, us-031b, us-035b from the PDF cohort; retain structure annotations as scored (us-035a structure 5 vs location 3, us-020 structure 4 vs location 2). Never alter the scoring reference to improve agreement.

```sh
python -B data/icdar2013/download_icdar2013.py /absolute/private/icdar --revision bdb9585690d261e568fd86e3db78df5f24fbf3ae
```

Original data licence unknown; no PDFs, annotations or native outputs are redistributed. See THIRD_PARTY_NOTICES.md. Use and download subject to applicable terms.
