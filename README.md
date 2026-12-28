# AI Explainable Fake News Detection and Verification System Using Multimodal Analysis

**ClaimTrace 4.0** is a local research application for reviewing news claims in multiple languages. Type a statement, import a headline from a supported URL or extract text from an image. You can also compare a photo with its caption. Each decision links to the passages that informed it. When the evidence is missing or conflicting, the verifier can return **Uncertain**.

[Technical guide](docs/Guide.pdf) · [IEEE-style paper](paper/ClaimTrace.pdf) · [Editable Word paper](paper/ClaimTrace.docx) · [Evaluation](evaluation/field/Field-report.pdf) · [Reproduction instructions](publication/README.md)

## Start version 4.0

Extract the project. Install 64-bit Python 3.12. On Windows run **INSTALL_4.bat** once and then **START_WINDOWS.bat**. On Linux or macOS run **sh install_4.sh** and then **sh start.sh**. The full installer downloads about 1.35 GB of model files. Tesseract is separate. Review the [model terms](THIRD_PARTY.md) before use.

Type a claim in Telugu, Hindi, English or another supported language. Detection runs locally as you type. Use **Change** only to correct the guess or choose an OCR script. Studio adds PDF search, audio transcription, sampled video frames, image credentials, experimental face screening and optional web research. Choose Save to keep a report in local browser history.

[4.0 guide and examples](docs/Studio.md) · [Auto-detected Telugu](outputs/automatic.png) · [Document search](outputs/ranking.png) · [Retrieval study](figures/retrieval.png)

Combined ranking found the target answer first for 227 of 500 AVeriTeC queries. MiniLM alone found it within five for 340 queries. These counts refer to a closed set of 496 candidate passages. Automatic language identification matched all 32 short examples across 16 languages. Broader accuracy remains unmeasured.

## Basic installation without the optional packs

Download [the current source ZIP](https://github.com/zaheeds017/AMEG-VF-v1.15/archive/refs/heads/main.zip) and extract it, or clone the project with Git. The file `AMEGVF_v15.zip` at the repository root is the original archive and contains only the earlier folder structure.

```sh
git clone https://github.com/zaheeds017/AMEG-VF-v1.15.git
cd AMEG-VF-v1.15
```

1. Install 64-bit Python 3.12. On Windows, enable the Python launcher during setup.
2. On Windows, double-click **START_WINDOWS.bat**. On Linux or macOS, run **sh start.sh** in the project folder. The launchers create a virtual environment and install the dependencies.
3. On the first start, allow time for two ONNX models to download from Hugging Face (about 105 MB). The setup script checks each SHA-256 digest against the version documented in [THIRD_PARTY.md](THIRD_PARTY.md). You can use the local library offline after setup.
4. Open [ClaimTrace on your computer](http://127.0.0.1:8765) and select **Try three examples**. Keep the terminal open. Press Ctrl+C to stop. Set `CLAIMTRACE_NO_BROWSER=1` to disable browser launch or `CLAIMTRACE_PORT` to change the port.

The tested configuration is Linux x86-64 with Python 3.12 and an AVX2-capable CPU. Image transcription requires [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html) with the selected language data.

## Add multilingual and photo review

Stop the server. On Windows run **INSTALL_MULTIMODAL.bat** and then **START_WINDOWS.bat**. On Linux or macOS run **sh install_multimodal.sh** and then **sh start.sh**. The optional packs download about 831 MB once. Install Tesseract separately for OCR. NLLB is for noncommercial use under CC BY-NC 4.0.

- The manual override lists 202 language and script options covering 196 codes. Detection supports a subset. Inspect the English translations. Verification, discovery and the interface use English.
- Read screenshots in 20 languages, including Telugu, Hindi, Tamil and Kannada. Choose **Change**, then **Telugu** for [the sample image](samples/tel_Telu.png).
- Compare a photograph with one or two captions using local CLIP. The score measures visual similarity. Source evidence determines the factual verdict.

[Setup, examples and language coverage](docs/Multimodal.md) · [Telugu screenshot](outputs/telugu.png) · [Input checks](figures/multimodal.png)

The language check used two statements in 16 languages. Of 32 results, 27 matched and five were uncertain. All three photos ranked highest with the matching caption. These small checks do not establish multilingual news accuracy. The benchmark below used English claims.

A [paired study](publication/Paired-study.md) held the English evidence fixed across five input conditions for 90 XNLI examples. DeBERTa answered 21 of the 60 binary cases in English, 16 in Spanish, 10 in Hindi and eight after Hindi OCR. Two errors in reading numbers removed correct verdicts. See [all 450 observations](evaluation/paired_inputs.csv) and [the summary](evaluation/judge_audit.json).

![ClaimTrace results for sample claims](outputs/results.png)

## Verification options

MiniLM is the default offline engine. For a second, FEVER-trained model, run the following command in the project environment and refresh the page. Allow about 253 MB for the extra files.

```sh
python model_setup.py --extended
```

Select **DeBERTa** for its decisions or **Dual review** to require both models to confirm the same passage. For corroboration, use **Compare multiple sources** and select **Require two cited domains**. Repeated wording and subdomains of the same registrable domain cannot supply independent confirmation. Check each date, publisher and quoted passage yourself. Pasted citations are user-supplied.

**Optional cloud second opinion.** Copy `.env.example` to `.env` beside `run.py` and fill in just one of `GEMINI_API_KEY`, `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`. The model names are configurable. Keep .env private and run the app on localhost. Select a provider and consent to each check. The app sends claim text and matching excerpts, including text extracted from an image, to that provider. Up to three claims can incur charges per run. A provider can withhold a decision but cannot reverse it or supply a new source. It must cite an existing passage ID and return an exact quote. Provider responses were tested with simulated API calls only.

**If ClaimTrace reports an invalid model name**, clear the value of the selected provider’s `GEMINI_MODEL`, `OPENAI_MODEL` or `ANTHROPIC_MODEL` in the file beside `run.py`. For example, `GEMINI_MODEL=` selects the default. Keep the separate API key unchanged. A variable set by your terminal or launcher overrides the same setting in `.env`. If the error identifies the process environment, change the variable there and restart ClaimTrace. Refresh the page after editing settings.

**Gemini upgrade.** ClaimTrace uses [Gemini 3.5 Flash-Lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) by default for Google review. If you previously set `GEMINI_MODEL=gemini-2.5-flash`, ClaimTrace now uses `gemini-3.5-flash-lite` automatically. This also works with the `models/` prefix. You can update the line in `.env` to match. Your API key stays unchanged.

For a custom model, enter the provider’s model ID. Gemini accepts both `gemini-3.5-flash-lite` and `models/gemini-3.5-flash-lite`. Keep URLs, display names and API keys out of model fields. The provider determines which models your account can use.

## Offline model comparison

We replayed [500 AVeriTeC development records](evaluation/offline.csv) with annotated passages. The table separates the 427 claims with clear labels from the 73 ambiguous cases. Accuracy counts only the decisions in the first group.

| Model policy | Correct / decided | Decision accuracy | Coverage | Verdicts on ambiguous records |
| --- | ---: | ---: | ---: | ---: |
| MiniLM | 24 / 29 | 82.76% | 6.79% | 2 |
| DeBERTa | 49 / 58 | 84.48% | 13.58% | 8 |
| Dual review | 21 / 24 | 87.50% | 5.62% | 2 |

The two classifiers agreed on three wrong answers. DeBERTa returned the most correct answers, but it also returned nine incorrect verdicts. The policies use different thresholds. These figures do not predict performance on breaking news. See [the intervals](figures/offline_review.png) and [the audit procedure](publication/README.md).

## Publication companion

The [IEEE-format draft](paper/ClaimTrace.pdf) and [editable Word version](paper/ClaimTrace.docx) trace news verdicts and two OCR failures. The [technical guide](docs/Guide.pdf) covers operation and evaluation. Pages 26–28 explain the paired experiment and judge accuracy. See publication/README.md for checks that use only the saved rows. The manuscript uses the IEEEtran conference template. Its preparation involved AI assistance. Read publication/AUTHOR-CHECKLIST.md before any submission.

The new analysis uses 427 binary AVeriTeC labels and 171 binary CLIMATE-FEVER labels. It separately counts decisions on the 73 and 129 ambiguous records. The earlier climate results below use all 300 records. The difference in denominator explains why both 19/20 and 19/25 describe the same 3.0 outputs.

## Real-world test results

Open **evaluation/field/Field-report.pdf** for the 500-claim AVeriTeC study, public article imports, OCR and live discovery. The offline library abstained on all 500 claims. With annotated answers the app decided 29 of 427 clear cases, with 24 correct and five wrong. Two more verdicts occurred on conflicting cases. Use the app to review evidence with a person. Read **evaluation/field/README.md** for sources, license and replay instructions. The updated IEEE-format draft includes the same results.

## Manual setup

For manual setup, run from the extracted project root with a fresh activated Python 3.12 environment.

    python -m pip install -r requirements.txt
    python run.py

### Input and evidence

* Text accepts up to eight short statements. Each verdict is relative to the selected reference material.
* **Read image** uses local Tesseract with the selected language data. Install it separately from https://tesseract-ocr.github.io/tessdoc/Installation.html and ensure it is on PATH. Test samples/mars.png. Review the text before submitting. There is no photo manipulation or deepfake detector.
* **Import URL** reads an editable headline from selected public sites, an English Wikipedia introductory sentence, or the first excerpt of a saved page. Example https://en.wikipedia.org/wiki/Mars . Direct import supports the exact hosts listed in app/collectors/sources.py. Some publishers may return generic titles or deny automated access. Paste the statement yourself in that case. The app filters matching input URLs from references.
* For new news, select **Paste evidence** and supply an independent source passage and optional citation link. The offline library has 212 entries, covering space science, selected public documents and a country-capital directory. Wikipedia reference mode is optional and online. The app does not discover arbitrary breaking news or certify sources.
* Select **Save JSON** to retain per-claim results and the graph. Browser print can produce a PDF. The screening model never determines the evidence verdict.

### What is included

- app/ and web/ contain backend and browser code. models/ contains the tokenizers, model license and trained LIAR coefficients. Running `python model_setup.py` installs the two MiniLM models without starting the application.
- docs/Guide.pdf and its editable source document the project. paper/ClaimTrace.pdf and paper/ClaimTrace.tex form the IEEE conference-format manuscript draft. Confirm authorship and school policies before submission. To compile, run pdflatex ClaimTrace.tex twice from paper/ with ../figures/ in place. Run pdflatex Guide.tex twice from docs/.
- evaluation/ contains test logs, confusion matrices, anonymized row indices or statement IDs, predictions and 30 development cases. figures/ provides PDF and PNG graphs. outputs/ contains actual desktop, mobile and image workflow screenshots and a JSON export.
- THIRD_PARTY.md covers model and source terms. LIAR is restricted to research use.

### Checks and reproduction

From an activated environment, run the commands below. Only the research commands need the extra requirements. Use a copy because the scripts update outputs and refit the text model.

    python model_setup.py
    python -m unittest discover -v
    python -m scripts.demo_eval
    python -m pip install -r requirements-research.txt
    python -m scripts.fetch_data
    python -m scripts.evaluate
    python -m scripts.figures

The research fetcher downloads datasets/liar.zip, datasets/test.parquet and datasets/climate.parquet. Check third-party terms first. Downloads are hash checked. If a remote mirror is down, copy those exact files into datasets/ and run the fetch step again. No downloads are needed to regenerate plots from the bundled JSON and CSV files. For architecture and trace diagrams the Graphviz DOT sources are included. Example command from project root

    dot -Tpdf figures/trace.dot -o figures/trace.pdf

Optional browser regression requires Tesseract and the running app. It rewrites screenshots and sample JSON.

    python -m pip install playwright
    python -m playwright install chromium
    python scripts/browser_smoke.py

Set CHROMIUM_PATH for an existing Chromium binary or CLAIMTRACE_TEST_URL for another local address. The software tests cover 81 behaviors, including optional checks for Tesseract, DeBERTa, NLLB and CLIP. A test client deprecation warning is recorded.

### How to describe performance

LIAR binary test accuracy was 62.43% on 1,283 statements, with half-true mapped to the upper group. SNLI sentence-pair accuracy was 90.67% on 9,824 labeled pairs. Neither measures end-to-end real-world fact checking. In 30 authored development examples the app matched all expected outcomes, including 10 abstentions. The 300-claim CLIMATE-FEVER evaluation better illustrates the limits. With five supplied evidence sentences per claim, the app abstained 275 times, made 19 correct decisions and made 6 wrong ones. Version 2.0 made 20 correct and 6 wrong decisions on the same sample. The comparison does not establish a general accuracy improvement.

### Features introduced in 3.0

- Text files, OCR on PNG, JPEG and WebP, URL headline or description selection, and image-to-image distance in the Images tab. Uploading the same image twice demonstrates an identical-file check. Image differences cannot establish manipulation.
- Find sources online + offline is opt-in. It sends keywords from up to three statements to English Wikipedia. It reads recent public feeds from Alt News, Full Fact and FactCheck.org. Article introductions can contribute evidence. Related fact checks are links for human review only. Inspect Source lookup for failed requests and the queries actually used. No external API key is required.
- Compare multiple sources accepts up to six pasted excerpts with dates and links. Two cited domains mode asks for two different matching domains. The links and dates are user-provided, not proof of authorship or publication. Duplicate text is counted once, and a URL matching an imported claim is excluded. The multi-source sample uses synthetic example.org and example.com addresses purely to demonstrate interface behavior.
- Semantic reranking, date and subject checks, explicit count comparison and uncertainty explanations. A separate LIAR screen has no vote. Click CSV for an evidence-level export, Save JSON for the complete graph, and Print to save a formatted report.
- For reproducibility, run the research commands above, then run the following additional benchmark with the CLIMATE-FEVER file, subject to dataset terms.

    python -m scripts.climate_eval datasets/climate.parquet evaluation/upgrade --final
    python -m scripts.figures

The evaluation scripts use a 200-item development sample (seed 2026) and a separate 300-item sample from the remaining rows (seed 301). The reference outcomes in evaluation/control.csv are from the archived v2.0 implementation. For a baseline rerun, use this same script with version 2.0 on the Python import path and a different output name. For both versions, NOT_ENOUGH_INFO and DISPUTED map to Uncertain, as do rejected or multi-statement inputs. The exploratory files record development variants. See docs/Guide.pdf for details.
