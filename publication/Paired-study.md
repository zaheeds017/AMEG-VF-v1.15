# Tracing multilingual and multimodal verdicts in ClaimTrace 4.0

The [paper](../paper/ClaimTrace.pdf) asks what changes when a second judge reviews a passage and when a reader switches from typed text to a screenshot. The application uses the same local inference code in each language after translation. The two experiments below have different reference labels and populations. Do not pool them.

## Audit the reported numbers

Use Python 3.12 in a working copy at the project root. Leave assertions enabled. The first command uses only saved predictions and the standard library. The plot command needs Matplotlib 3.10.8.

    python -m scripts.judge_audit
    python -m scripts.study_figures

The [audit output](../evaluation/judge_audit.json) includes counts, Wilson intervals and paired transitions. The three [figures](../figures) use those same source rows. The PDF files are vector plots for LaTeX. PNG copies are provided for reuse.

| Paper result | Source and unit |
|---|---|
| Fig. 1 | The workflow distinguishes review of images from verification of statements. See [Studio](../docs/Studio.md) and [multimodal setup](../docs/Multimodal.md). |
| Table I and Fig. 2 | [News decisions](../evaluation/offline.csv), keyed by dev_id. Of 500 records, 427 have a binary label. |
| News evidence examples | [Six passage scores](../evaluation/case_scores.csv) for three selected records. The [field index](../evaluation/field/claims.csv) gives the original review links. |
| Retrieval comparison | [Ranks](../evaluation/retrieval.csv), indexed by the same zero-based development position. Shared pool of 496 distinct answers. |
| Table II and Fig. 3 | [Paired predictions](../evaluation/paired_inputs.csv), keyed by the zero-based XNLI validation row and route. The 450 observations describe 90 hypotheses. |

Coverage divides decisions by eligible records. Conditional accuracy divides correct decisions by decisions made. Correct share divides correct decisions by all eligible records. For example, the 21 correct dual-review answers represent 87.50% of 24 decisions and 4.92% of 427 eligible claims. The remaining 403 are open. Use the other_decided field for directional calls on nonbinary records. A Wilson interval applies to one proportion. Separate intervals are insufficient to test a difference between paired systems.

## Replay with the original models

Use a fresh Python 3.12 virtual environment and the project root. The run used Linux x86-64, Tesseract 5.5.0, Pillow with complex text layout, the offline language packs and a CPU. The model IDs and revisions are in model_setup.py and data/packs.json. See [terms](../THIRD_PARTY.md) before downloading. The translation model is restricted to noncommercial use. No provider key is required.

    python -m pip install -r requirements-research.txt -r requirements-multilingual.txt
    python model_setup.py --extended --languages

Save the [AVeriTeC development file](https://raw.githubusercontent.com/MichSchli/AVeriTeC/main/data/dev.json) unchanged as datasets/dev.json. The [field protocol](../evaluation/field/README.md) describes the earlier run. The first two commands below write new CSVs. The third reproduces the six passage scores using the same preprocessing.

    python -m scripts.compare_offline datasets/dev.json --out check-news.csv
    python -m scripts.retrieval_audit datasets/dev.json --out check-ranks.csv
    python -m scripts.case_scores datasets/dev.json --out check-cases.csv

AVeriTeC supplied the answers in advance. Record 54 illustrates a direction of change, record 141 a repeated allegation and record 182 an unresolved attribution. These cases were selected after evaluation. They illustrate mechanisms and give no estimate of how frequently each error occurs. The score is the MiniLM softmax value of the winning class before filtering. An external identifier is the zero-based position in the preprocessed answer list. The threshold column gives the cutoff for directional classes. A neutral winner cannot vote. No website count is inferred from plain text.

Save the [XNLI multilingual validation file](https://huggingface.co/datasets/facebook/xnli/resolve/b8dd5d7af51114dbda02c0e3f6133f332186418e/all_languages/validation-00000-of-00001.parquet) as datasets/xnli.parquet. For terms see the [dataset card](https://huggingface.co/datasets/facebook/xnli) and [original XNLI project](https://cims.nyu.edu/~sbowman/xnli/). This repository omits benchmark text and generated images. Use the same Noto Sans Devanagari Regular font when possible. The font SHA-256 was 79a470365ccb210fa3c7d8d8ff2e005ef9d983cfd067f735a0caf7e15070ca9f. Specify an alternative path with --font if needed. A different font, text shaping library or OCR version can change the results.

    python -m scripts.paired_inputs datasets/xnli.parquet --out check-inputs.csv

The script verifies the source checksum, then draws 30 rows per class with Python random.Random(401) from the validation file in row order. Label order is entailment, neutral and contradiction. We used an English premise as a single supplied passage, with an unchanged English evidence setting. The hypothesis was the claim. For each row the program can reuse results for identical strings with identical language settings. Compare the new predictions with the saved CSV by row and route before replacing any results.

| Route | Intervention |
|---|---|
| en_auto, es_auto, hi_auto | Identify the English, Spanish or Hindi hypothesis locally and translate as required. |
| hi_fixed | Specify Hindi for the original text. |
| hi_ocr | Render that Hindi string as a black-on-white PNG, read with Hindi Tesseract in page segmentation mode 6 and specify Hindi for translation. No manual corrections. |

The image is 1,500 pixels wide with 46-pixel type and a wrap width of 1,400 pixels. The ocr_exact field compares NFC-normalized text after whitespace collapse. It is empty for typed conditions. An input rejection counts as no decision. Rows 223, 288 and 2057 have no Devanagari characters in the Hindi field. The detector assigned Swahili, Estonian and English respectively. All three rows were retained.

Two DeBERTa decisions disappeared between hi_fixed and hi_ocr. In row 1029 OCR replaced the last digit of 2001 with punctuation. The translator kept 200 and no passage survived. In row 1312 OCR read 2 in place of 21 and a later digit mismatch stopped translation. Check the image against the recognized string before relying on the translation preview. These traces describe the observed run, including failures. They do not estimate how well the system handles real phone images.

For references see [XNLI](https://doi.org/10.18653/v1/D18-1269), [AVeriTeC](https://proceedings.neurips.cc/paper_files/paper/2023/hash/cd86a30526cd1aff61d6f89f107634e4-Abstract-Datasets_and_Benchmarks.html) and the paper bibliography. Automated model agreement cannot establish independence of sources. No paid API or live web search took part in either comparison.
