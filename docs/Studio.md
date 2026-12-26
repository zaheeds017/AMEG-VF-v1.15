# ClaimTrace 4.0 user guide

## Install and start

Use an extracted project folder, a 64-bit Python 3.12 installation and an AVX2-capable processor. For all local models, allow about 1.35 GB for downloads plus space for Python packages. The heavy weights are separate and setup checks them against pinned hashes. The app binds to 127.0.0.1 by default. Open http://127.0.0.1:8765 after startup.

| System | Install full model set once | Start or restart |
|---|---|---|
| Windows | INSTALL_4.bat | START_WINDOWS.bat |
| Linux or macOS | sh install_4.sh | sh start.sh |

Linux x86-64 was tested. Install Tesseract separately for OCR. Review [the model terms](../THIRD_PARTY.md), especially the noncommercial NLLB license and the experimental face model. You can skip the full installer and use the regular launcher for English verification, automatic language detection and text PDFs. Translation requires the language pack.

In an activated virtual environment the full commands are

```sh
python -m pip install -r requirements.txt -r requirements-studio.txt
python model_setup.py --multimodal --extended --studio
python run.py
```

## Type a claim

Paste “భారతదేశ రాజధాని న్యూఢిల్లీ.” in the claim box. After 320 milliseconds without a new edit, the browser asks the local service to identify the language. It ignores older replies after a new edit and rechecks on submission. The label should say **Telugu · detected**. Choose **Preview English translation** to inspect the claim. For the sample, the offline library supports New Delhi as the capital of India.

**Change** lets you correct the detected language or set a script before reading a screenshot. Choose **Auto** or clear the box to restore detection. The 202 language and script menu entries represent translation options. fastText has a different inventory and cannot identify every option. Very short, transliterated or mixed-language phrases can be ambiguous. Use one language per batch of claims. With **Compare multiple sources**, the language of each pasted reference can be detected separately. A single pasted block in **Paste evidence** uses one language.

The API keeps English as the default for old clients. Send language and evidence_language as "auto" to activate detection. Try this local request in a POSIX shell.

```sh
curl -H 'Content-Type: application/json' -d '{"text":"भारत की राजधानी नई दिल्ली है।","language":"auto"}' http://127.0.0.1:8765/api/verify
```

## Use Studio

| Tool | A short exercise | Important limits |
|---|---|---|
| PDF and passages | Open samples/reference.pdf and rank against “Mars has two moons.” Review the passage naming Phobos and Deimos. Use **Add as evidence** for a source or **Use as claim** for a statement. | Text PDFs up to 8 MiB and 20 pages. At most 40 excerpts of 1,000 characters, up to eight translated. Review cuts, headings and page boundaries. Use screenshot OCR for scans. |
| Audio and video | Upload samples/briefing.mp4 or samples/spoken.wav. Edit the transcript into separate statements. Use **Compare with caption** on a frame and type a short caption. | WAV, MP3, M4A, MP4 and WebM up to 25 MiB and 60 seconds. Three frames at most. The recording may contain events between sampled frames. |
| Image origin | Open a PNG, JPEG or WebP up to 5 MiB. Check the C2PA status. Optionally score a cropped portrait or find matching pages using Google Vision. | Missing credentials cannot establish fabrication. The face score is experimental and uncalibrated. No accuracy on manipulated media has been established. |
| Search the web | Choose services, check the search wording and grant consent. Read the publication and paste relevant original passages with their HTTPS citations. | Web results are leads. A snippet, search rank, rating, face score or media credential cannot vote on a claim. |
| History | Choose **Save** on a report, then **History** to inspect or delete it. Use **Print / PDF** and the browser’s Save as PDF option for a portable report. | Up to 20 reports in this browser’s local storage. Content includes claims, evidence and translations. Avoid storing sensitive reports on shared devices. |

Uploaded media are processed locally unless you explicitly enable image matching. The web matching option sends a resized JPEG. Cloud text review can send transcripts and translated passages after separate consent. Use trusted files on a personal installation. This project has no multiuser accounts or public upload service.

## Provider settings

Copy .env.example to .env beside run.py and configure only the services you intend to use. Restart the app. Keep API keys out of Git and screenshots. Purchasable services may incur charges.

| Service | Configuration | Role |
|---|---|---|
| Wikidata | No key | Candidate entities and their descriptions |
| GDELT DOC | No key | Recent news articles, subject to service availability |
| Google Fact Check Tools | GOOGLE_FACTCHECK_API_KEY | Claim reviews and publisher ratings |
| Brave Search | BRAVE_SEARCH_API_KEY | Web search results |
| Google Cloud Vision | GOOGLE_VISION_API_KEY | Pages with matching photos |
| Gemini, OpenAI or Anthropic | GEMINI_API_KEY, OPENAI_API_KEY or ANTHROPIC_API_KEY | Optional review of an existing decision |

Wikidata returned live results for Mars. GDELT was intermittently unavailable and returned HTTP 503 on retry. The credentialed provider paths were exercised with simulated responses. Check quotas, consent and provider results before a live demonstration.

## Evaluation and reproduction

Run from the project root. Each retrieval query uses an English AVeriTeC development claim and targets the first usable annotated answer in dataset order. We use the accompanying explanation for a Boolean answer, keep up to 990 characters and collapse identical texts. The 500 queries share 496 candidates. A relevant alternative may score higher than the single target. Ties receive the mean rank. Runtime document search returns up to six candidates, whereas the study reports rank one and top five.

| Method | Rank one | Within five | Mean reciprocal rank |
|---|---:|---:|---:|
| Keyword overlap | 155 | 248 | 0.3947 |
| MiniLM cosine | 224 | 340 | 0.5556 |
| 40% keyword and 60% cosine | 227 | 338 | 0.5550 |

The experiment uses a closed collection. These figures measure answer retrieval separately from verdict accuracy. The 32 language examples use two distinct facts in 16 languages. All 32 matched their expected language codes. Of the subsequent verification results, 27 matched the expected verdict and five remained uncertain. A demonstration speech clip assembled from two sentences yielded one combined sentence. The short examples do not establish general performance.

Obtain dev.json under the terms described in [the field evaluation](../evaluation/field/README.md) and place it in datasets. The script validates its checksum. Run in a working copy since output files are regenerated.

```sh
python -m unittest discover -v
python -m scripts.detection_audit
python -m scripts.retrieval_audit datasets/dev.json
python -m pip install matplotlib==3.10.8
python -m scripts.retrieval_figure
```

With the server running and Playwright Chromium installed, run python scripts/studio_smoke.py. The exercise uses only local examples. The browser test adds and deletes a test report in its temporary browser profile. See the interactive API at http://127.0.0.1:8765/docs for /api/detect, /api/pdf, /api/rank, /api/clip, /api/inspect, /api/research and /api/capabilities.
