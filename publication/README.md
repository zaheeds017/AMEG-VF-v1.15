# ClaimTrace research companion

The manuscript is **AI Explainable Fake News Detection and Verification System Using Multimodal Analysis**. See [the paired experiment](Paired-study.md) for both tables, the three figures and model replay instructions. The earlier six-rule analysis is retained below for the technical guide. The study is exploratory. It does not establish a universally optimal threshold.

## Review saved outcomes without model downloads

Extract the research archive and open a terminal inside ClaimTrace. Use a working copy because the reporting scripts regenerate JSON summaries. The following commands need only Python 3.12 with assertions enabled.

    python -m scripts.field_audit
    python -m scripts.policy_study
    python -m scripts.policy_climate
    python -m scripts.publication_results --check-only

The 500 development JSON indices in policies.csv correspond to evaluation/field/claims.csv. The 300 climate identifiers in climate_policies.csv correspond to evaluation/upgrade.csv. The six columns are raw (winning pair label), guards (contextual checks), fixed80, fixed92, fixed97 and adaptive (application behavior). Exact-copy suppression, conflicting directions and segmentation handling remain common within each collection. The earlier policy comparison uses the binary-label counts from statistics.json and climate_statistics.json. The field named ambiguous_called supplies U. Coverage and conditional accuracy use different denominators. Transitions compare each alternative against adaptive on the same rows. The climate claims with unresolved reference labels are outside the binary subset.

For a GitHub checkout, run `python model_setup.py` from the project root before a fresh model replay. The offline audit commands above use saved rows and do not require model downloads. To regenerate the earlier policy plot from the rows, install matplotlib 3.10.8 and run python -m scripts.publication_results without --check-only after the commands above. For a fresh model replay, use the full project and the procedure on page 19 of docs/Guide.pdf. The original datasets require separate download under their terms. See THIRD_PARTY.md for original licenses and noncommercial research terms. Raw benchmark downloads stay outside version control.

## Compile editable sources

The review package and full project use paper/ClaimTrace.tex and docs/Guide.tex with sibling folders. In each folder run pdflatex twice on the named file. The separate Overleaf ZIP is an independent paper project, with main.tex, IEEEtran.cls and three vector figures. Upload that ZIP directly to a new Overleaf project or run pdflatex main.tex twice in its root.

## Source and data trail

- The model origin, exact revisions and terms appear in THIRD_PARTY.md in the project root.
- The claim source, preprocessing, 2020 dates, headlines and public links are documented in evaluation/field/README.md.
- scripts/fetch_data.py records the three additional dataset inputs and their SHA-256 values. scripts/field_eval.py identifies the AVeriTeC input and checksum.
- The climate replay uses the stored ID list. scripts/climate_eval.py documents the original seeded sampling procedure.
- components.json reconciles the climate subsets and the text screening and inference component evaluations. Model checks do not validate the truth of individual source passages.

## Offline extension in version 3.1

Follow the setup in the main README, then download the original AVeriTeC development JSON as described in [the field study](../evaluation/field/README.md). Run these commands from the repository root.

    python model_setup.py --extended
    python -m scripts.compare_offline datasets/dev.json --out check.csv

Compare check.csv with [the stored predictions](../evaluation/offline.csv) by dev_id. The script validates the dataset checksum, reuses the same retrieved pairs, and writes check.json alongside the CSV. To regenerate the figure from the archived JSON, install the research requirements and run `python -m scripts.offline_figure`.

All 500 MiniLM outcomes matched the earlier adaptive policy. The three local policies share the same evidence. Agreement is a decision rule, not two independent news sources. Case 182 is an example where withholding judgment avoided a false refutation. The comparison is exploratory and measures no cloud model. The reviewer protocol tests in tests/test_review.py use simulated responses.
