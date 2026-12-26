# Multilingual claims and photograph review

ClaimTrace 4.0 translates claims and supplied evidence into English locally. The interface, reasoning and discovery queries use English. A separate visual model compares one photograph with one or two captions. Only the evidence check can issue a factual verdict.

## Set up once

Use an extracted copy of the project with 64-bit Python 3.12. Stop any running server. On Windows run **INSTALL_MULTIMODAL.bat** and then **START_WINDOWS.bat**. On Linux or macOS run **sh install_multimodal.sh** and then **sh start.sh**. Linux x86-64 was tested. Translation uses NLLB under CC BY-NC 4.0 for noncommercial research. Check [model terms](../THIRD_PARTY.md) before use.

For a manual install in an activated Python environment, run these commands from the project root.

```sh
python -m pip install -r requirements.txt -r requirements-multilingual.txt
python model_setup.py --multimodal
python run.py
```

Allow about 105 MB for the two baseline models and another 831 MB for the optional packs, plus Python dependencies. Use --languages for NLLB and OCR or --vision for CLIP. Add --extended for DeBERTa. The optional files are stored under models/packs. Setup checks downloaded files against [pinned checksums](../data/packs.json). Retry an interrupted setup with the same command. Install the [Tesseract executable](https://tesseract-ocr.github.io/tessdoc/Installation.html) separately for screenshot transcription and confirm that tesseract --version works.

Open http://127.0.0.1:8765 and check /api/languages for installation status. After setup, the offline library, translation, photo comparison and OCR work without a provider key. A URL import may contact the publisher. Discovery can send English keywords to remote sources. Optional cloud review sends English claims and matching excerpts with the user's consent. The photo itself stays local. Check permission before exporting original or translated material.

## Try the workflows

1. Choose **Change**, select **Telugu** and upload [the test screenshot](../samples/tel_Telu.png) with **Read image**. Review the transcript. **Preview English translation** should produce “The capital of India is New Delhi.” Verify with the offline library and inspect the supporting passage. [View a completed check](../outputs/telugu.png).
2. Enter “मंगल ग्रह के दो चंद्रमा हैं।” and choose **Compare multiple sources**. Select Spanish for one excerpt and enter “Marte tiene dos lunas llamadas Fobos y Deimos.” Enter “Mars has two moons named Phobos and Deimos.” for another in English. Review the English and original versions. These teaching examples repeat a single fact. Real corroboration requires independently sourced reporting.
3. For a photo, enter a short caption, expand **Check a photo against its caption** and attach a PNG, JPEG or WebP. Optionally add another caption in the same language. CLIP compares the central crop with the English captions. A higher cosine indicates a closer visual match. A date, author, location, alteration or event cannot be established from this score. The **Images** tab still compares two files. Use **Read image** to extract text.
4. Check the exact names, numerical values, dates, attribution and negative words against the original text. When a translation is wrong, switch to English and supply a corrected translation before verifying. Use **Save JSON** for the full trace.

## Language coverage

The [catalog](../data/languages.json) lists **202 language and script combinations**, including English, across **196 distinct three-letter identifiers**. Some languages have several scripts and some identifiers are regional varieties. The app detects typed claims locally. Use Change for a manual override. An entry in the catalog does not establish translation quality.

The 20 OCR selections are Arabic (Standard), Bengali, Chinese (Simplified), English, French, German, Gujarati, Hindi, Japanese, Kannada, Malayalam, Marathi, Odia, Portuguese, Punjabi, Russian, Spanish, Tamil, Telugu and Urdu. Other options work with typed or pasted text. Mixed scripts, handwriting, slang, transliteration and low-resolution images may require manual correction. The existing URL allowlist and English online discovery coverage are unchanged.

## API examples

The local API reference is at http://127.0.0.1:8765/docs. With the server running, try the following examples in a POSIX shell.

```sh
curl http://127.0.0.1:8765/api/languages
curl -F language=tel_Telu -F file=@samples/tel_Telu.png http://127.0.0.1:8765/api/ocr
curl -H 'Content-Type: application/json' -d '{"language":"tel_Telu","text":"భారతదేశ రాజధాని న్యూఢిల్లీ."}' http://127.0.0.1:8765/api/translate
curl -H 'Content-Type: application/json' -d '{"text":"मंगल ग्रह के दो चंद्रमा हैं।","language":"hin_Deva","mode":"bundle","references":[{"language":"spa_Latn","text":"Marte tiene dos lunas llamadas Fobos y Deimos."}]}' http://127.0.0.1:8765/api/verify
curl -F file=@photos/astronaut.png -F 'payload={"text":"Una fotografía de una astronauta.","language":"spa_Latn"}' -F 'alternative=Una taza de café.' http://127.0.0.1:8765/api/multimodal
```

Use language for the claim and evidence_language for the default pasted evidence. Each reference may override the default. The translation object retains originals and English text. The visual object contains captions, cosine values and metadata. Neither is an independent news source.

Use one statement per line, at most eight claims of 500 characters each. Paste up to six evidence excerpts of 1,000 characters each. Translation allows up to 480 input tokens per segment. The service rejects changes to digit groups when the original contains decimal digits. This check can miss reordered quantities or numbers written as words. For photo checks use one claim, captions of at most 77 CLIP tokens each, and a still image up to 5 MiB and 12 megapixels.

## Reproduce the checks

The language check repeats two authored statements in 16 languages including English. It covers only these examples. The [32 outputs](../evaluation/languages.csv) contain 27 matching decisions, five abstentions and zero opposing verdicts. Four abstentions concerned Mars in Marathi, Bengali, Urdu and Gujarati. The remaining Chinese example translated “capital” as “headquarters”. These results cannot estimate accuracy on multilingual news. English research benchmarks were run separately.

For the visual check, obtain the three sample images from [scikit-image v0.24.0](https://github.com/scikit-image/scikit-image/tree/v0.24.0/skimage/data). The script checks the SHA-256 of each image before inference. Run in a working copy because these commands regenerate the result files.

```sh
mkdir -p photos
for name in astronaut coffee chelsea; do
  curl -fL "https://raw.githubusercontent.com/scikit-image/scikit-image/v0.24.0/skimage/data/$name.png" -o "photos/$name.png"
done
python -m scripts.language_check
python -m scripts.visual_check photos
python -m pip install matplotlib==3.10.8
python -m scripts.multimodal_figure
python -m unittest discover -v
```

In the [photo comparisons](../evaluation/vision.csv) the matching caption had the highest cosine for each of three clearly different subjects. The check is too small to estimate real-world caption accuracy. It does not test subtle factual differences, deepfakes or image provenance.

![Verdict counts and three caption comparisons](../figures/multimodal.png)

For the browser checks, follow the Playwright setup in the main README, start ClaimTrace, and run `python scripts/multimodal_smoke.py` from a second terminal. This uses photos/astronaut.png from the previous step. It reads Telugu text, compares Spanish captions and verifies a Hindi claim against Spanish and English excerpts on a mobile viewport.
