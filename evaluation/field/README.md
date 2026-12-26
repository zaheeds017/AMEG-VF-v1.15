# ClaimTrace 3.0 | Real-world evaluation

Open **Field-report.pdf** for findings. The model files, evidence store, app code and decision rules are unchanged from release 3.0. These are research tests of public material in English. No person or private account was observed. Avoid generalizing from a news benchmark to current posts or from selected feeds to the open web.

## Replay the public claims

In a Python 3.12 environment, from the extracted ClaimTrace directory, install the application requirements. Download the [original development file](https://raw.githubusercontent.com/MichSchli/AVeriTeC/main/data/dev.json) as dev.json. Retain its original bytes. The script checks its SHA-256 against the tested edition. There is no network call in this benchmark.

    python -m pip install -r requirements.txt
    python -m scripts.field_eval dev.json --out replay

* claims.csv preserves all 500 records, with zero-based dev_id, original label, archived review URL, source channel and location when available. Index dev.json by dev_id for the claim and annotated answers. Treat all statements as claims under review. Review URLs can point to inactive archives. The raw dataset is not included.
* The verifier first processes the full claim with the fixed local library. It then independently processes the claim with up to six unique answers in source order. Each answer is flattened, trimmed and capped at 990 characters. For yes/no answers it uses the accompanying explanation. Unanswerable items are skipped. Review verdicts, justification fields, questions, speaker, links and publication metadata are withheld. Some answer texts may themselves describe fact checks. They are human-curated and can be fragments or paraphrases. Source reliability and temporal availability are untested.
* The same label must be returned on every split part to count as a decision. Mixed results map to Uncertain. No evidence and Invalid are separately recorded nondecisions. No cases are silently dropped. The screen column maps the independent text classifier's upper and lower groups to Supported and Refuted for an exploratory comparison. The classifier never determines the app verdict.
* metrics.json separates 427 Supported or Refuted rows from 73 ambiguous rows. Coverage is decisions divided by the first 427. Selective accuracy is correct decisions divided by decisions, undefined when none were made. The ambiguous group records directional calls separately. No abstention earns credit. Counts by location and social channel overlap and use exact metadata values. Timing reflects one run with concurrent workloads. The p95 index is floor(0.95 times n), zero-based. This is a custom evaluation and is not the official AVeriTeC shared-task score.

## Replay publisher and live discovery tests

    python -m scripts.field_inputs links --out replay
    python -m scripts.field_inputs live --out replay

articles.json fixes the first four headlines from each public RSS snapshot in feed order, including dates and links. Sources are [Alt News](https://www.altnews.in/feed/), [Full Fact](https://fullfact.org/feed/) and [FactCheck.org](https://www.factcheck.org/feed/). The links test makes public HTTPS calls through /api/import. In links.csv, exact requires equal normalized sequences. Contains allows extra text, such as a publisher suffix. A title alone cannot settle the truth of a story.

discovery_cases.json contains paraphrases based on the first two stories per publisher. Reference categories are manual interpretations of the headline and feed description, with absence of evidence kept distinct from a refutation. Only the claim is passed to /api/verify, using discover mode. The app sends query keywords to English Wikipedia and fetches the three public feeds. No target URL is supplied. discovery.csv records provider status, evidence-pair count, returned links and exact target-URL hits among up to four suggestions. The target articles were selected from the feeds being queried. This is a favorable integration test. It gives no open-web recall estimate. Feed turnover, metadata changes and network failures affect replay.

## Replay image tests

Install Tesseract with English data and Chromium on PATH. Alternatively, install Playwright's Chromium with the second command below. The tested system used Linux x86-64, Chromium 156.0.8078.79, Pillow 13.0.0 and Tesseract 5.5.0.

    python -m pip install playwright==1.62.0
    python -m playwright install chromium
    python -m scripts.field_inputs ocr --out replay --images replay/renders
    python -m scripts.field_pages --out replay --images replay/pages

ocr.csv uses the same 12 feed headlines rendered as clean image crops with a serif font in Chromium. Desktop is 1000 px wide with 38 px text. Mobile is 390 px with 24 px text. The compressed version downsizes mobile to 260 px, applies a Gaussian blur of radius 0.45 and uses JPEG quality 38. These 36 controlled images are repeated measurements on 12 texts.

web_ocr.csv uses live publisher HTML, the first visible H1 at a 1280 x 900 viewport, and the site's inline and available same-host CSS. Scripts, extra fonts, images and third-party resources are disabled. Compare displayed with transcript and check feed_match. A page failure is recorded separately. Both tests upload crops to /api/ocr. Normalization uses case folding and Unicode alphanumeric tokens. Word error rate is total word insertions, deletions and substitutions divided by total reference words. Punctuation and capitalization errors can be hidden. Neither test measures photo authenticity, video context, handwriting, full-page segmentation or the quality of user-submitted photos.

## Attribution and terms

M. Schlichtkrull, Z. Guo and A. Vlachos, [AVeriTeC, A Dataset for Real-world Claim Verification with Evidence from the Web](https://arxiv.org/abs/2305.13117), NeurIPS 2023. The [dataset repository](https://github.com/MichSchli/AVeriTeC) identifies [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The derived claim records are for noncommercial research under that license. Changes consist of selecting fields, normalizing answer excerpts for inference and adding model results. Publisher headlines remain attributable to the linked publishers. See THIRD_PARTY.md for model and other dataset terms.

## Audit this run without a network connection

The captures directory contains the 12 headline-only crops. Match the numeric filename to the publisher, title and URL in articles.json. Inspect article-07.png next to row 7 in web_ocr.csv for the merged words described in the report. Use python -m scripts.field_audit to check counts against the saved CSV files and confirm the image files are present. This requires only Python. To regenerate the figures from the saved results, install the research requirements and run python -m scripts.field_figures.
