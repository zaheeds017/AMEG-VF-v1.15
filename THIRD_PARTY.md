# Academic use and third-party material

This academic prototype is supplied for research and teaching. Retain author attribution, model licenses and dataset restrictions. No endorsement by publishers, IEEE, or the named institution is implied.

* The quantized model, tokenizer and configuration in models/ come from https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768 at revision b95119ce93d3e065de6214e38cd4a97b0f2f2c6d. We use the published ONNX model_quint8_avx2.onnx without modifying the weights. Apache 2.0 terms are in models/LICENSE. Model provenance and references are in the paper. Model SHA-256 is 44391a5241a62e0083c1a8899a71e69a092b95aea5ba89e14062925468eceac7.
* W. Y. Wang, LIAR, ACL 2017, https://aclanthology.org/P17-2067/ . Research purposes only. Original rights remain with the sources. The package supplies derived classifier coefficients and per-ID predictions. The original TSV statements are omitted. Check the dataset README before reuse.
* S. R. Bowman et al., SNLI, EMNLP 2015, https://nlp.stanford.edu/projects/snli/ and https://huggingface.co/datasets/stanfordnlp/snli . The SNLI evaluation files with derived predictions are available under CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0/ . We retain original row indexes and remap labels, excluding missing consensus labels. No underlying captions are included.
* data/evidence.json contains attributed educational extracts with whitespace normalized, sourced from NASA, ISRO and the US National Archives. Each item links to the publisher. The bundle is a static selection, not a live feed. Check each site's terms before further distribution.
* The unmodified IEEEtran.cls v1.8b by Michael Shell and earlier contributors is from https://ctan.org/pkg/ieeetran . See the class header for notices and the LaTeX Project Public License, https://www.latex-project.org/lppl/ . It is a paper layout template. No IEEE publication or acceptance is implied.
* Runtime and research packages are listed in requirements.txt and requirements-research.txt. Their respective licenses apply. Tesseract OCR is an optional separate installation.

## Additional resources for 3.0

* sentence-transformers/all-MiniLM-L6-v2, revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41. https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 . Apache 2.0 terms are in models/LICENSE. Quantized ONNX and tokenizer files have a semantic- prefix. The published model has SHA-256 b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21.
* The capital subset in data/capitals.json is adapted from https://github.com/mledoze/countries and distributed under the Open Database License 1.0 in data/ODbL.md. We selected 177 country records and rendered the common name and capital fields as short sentences. These are generated summaries, not quotations. The selection omits several countries with ambiguous or changing arrangements and does not imply recognition of geopolitical boundaries. Check a current primary source for consequential use.
* CLIMATE-FEVER by Diggelmann et al., https://arxiv.org/abs/2012.00614 . The public Hugging Face dataset card lists its license as unknown. No raw claims or evidence are redistributed here. Only row identifiers, prediction labels, summary results and evaluation code are included. Confirm permitted use before downloading. This is an additional research evaluation on supplied evidence.
* Online discovery requests current English Wikipedia articles and the feeds from FactCheck.org, Full Fact and Alt News. Wikipedia text is subject to applicable CC BY-SA terms and article history attribution. Follow the supplied source URLs to review and credit each article. Feed titles link to their original publishers as reading suggestions. Publishers do not endorse the software. Live material is not bundled.

## Field study

See evaluation/field/README.md for AVeriTeC attribution, CC BY-NC 4.0 terms, changes to records, and publisher links. Derived results are intended for noncommercial research.

## Optional offline model and source grouping in 3.1

The DeBERTa option downloads an [ONNX conversion by Xenova](https://huggingface.co/Xenova/DeBERTa-v3-base-mnli-fever-anli/tree/72a1ce83a0144efaf828b3c3844320a61197a53d) of [Moritz Laurer's DeBERTa-v3-base-mnli-fever-anli](https://huggingface.co/MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli). The upstream model card specifies MIT. Check the conversion and upstream terms before redistribution. The conversion and its tokenizer are downloaded separately by model_setup.py with pinned SHA-256 values. The class order is entailment, neutral, contradiction.

The publicsuffixlist Python package uses a bundled copy of the [Public Suffix List](https://publicsuffix.org/) to group hosts without a network lookup. Domain grouping is a heuristic. Services under a single parent can be independent and different sites can share editorial control.

Optional cloud reviews are subject to the selected provider's account, data and pricing terms. Users supply their own API credentials privately. No API access is bundled.

## Multilingual and visual inputs in 3.2

- [Meta NLLB-200 distilled 600M](https://huggingface.co/facebook/nllb-200-distilled-600M), NLLB Team. The model is distributed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) for noncommercial use. The app downloads the [JustFrederik CTranslate2 int8 conversion](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8), uses SentencePiece and translates short inputs into English. The label catalog uses NLLB language tokens and English names derived from the Debian [iso-codes](https://salsa.debian.org/iso-codes-team/iso-codes) ISO 639-3 data, with selected display names and scripts clarified.
- [OpenAI CLIP ViT-B/32](https://huggingface.co/openai/clip-vit-base-patch32), using the [Xenova ONNX quantization](https://huggingface.co/Xenova/clip-vit-base-patch32). Consult the original and converted model cards before redistribution. CLIP similarity can reflect biases in its training material.
- [Tesseract fast language data](https://github.com/tesseract-ocr/tessdata_fast) under Apache 2.0. Install Tesseract separately. All model and OCR downloads use fixed revisions and SHA-256 digests in data/packs.json.
- Visual examples reference the [scikit-image v0.24.0 data collection](https://github.com/scikit-image/scikit-image/tree/v0.24.0/skimage/data) by filename and checksum. The astronaut, coffee and Chelsea photos are fetched separately by the researcher. See the source collection for credits and terms.

## Studio and automatic input language in 4.0

- [fastText identification models](https://fasttext.cc/docs/en/language-identification.html) by Facebook AI Research. The [fast-langdetect](https://pypi.org/project/fast-langdetect/) wheel provides the unchanged lid.176.ftz file under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The application reads it locally through fasttext-predict with langdetect as a fallback on weak predictions. Display language and script labels follow the 3.2 catalog.
- [pypdf](https://pypdf.readthedocs.io/) extracts PDF text. [PyAV](https://pyav.org/) uses FFmpeg for local decoding. The sample audio uses FFmpeg's Flite speech synthesizer and the supplied video pairs it with a project screenshot.
- [Whisper Tiny](https://huggingface.co/openai/whisper-tiny) is loaded from [Systran’s conversion](https://huggingface.co/Systran/faster-whisper-tiny) with [faster-whisper](https://github.com/SYSTRAN/faster-whisper). The optional installer uses pinned files and the bundled speech activity detector.
- [C2PA Python bindings](https://github.com/contentauth/c2pa-python) inspect embedded Content Credentials. [Dima806's face classifier](https://huggingface.co/dima806/deepfake_vs_real_image_detection) is used via the [ONNX Community conversion](https://huggingface.co/onnx-community/deepfake_vs_real_image_detection-ONNX). The quantized classifier is downloaded separately. Review the original dataset and model terms before any redistribution or deployment. This demonstration has no validated manipulation detection rate.
- [Google Fact Check](https://developers.google.com/fact-check/tools/api/reference/rest/v1alpha1/claims/search), [Brave Search](https://api.search.brave.com/), [Wikidata](https://www.wikidata.org/), [GDELT](https://www.gdeltproject.org/) and [Google Vision](https://cloud.google.com/vision/docs/detecting-web) are independent services subject to their own access and data terms.
