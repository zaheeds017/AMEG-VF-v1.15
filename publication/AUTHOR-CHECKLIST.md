# Author review before submission

**Proposed manuscript**  
AI Explainable Fake News Detection and Verification System Using Multimodal Analysis

**Contribution**  
The paper examines the cost of a second judge on AVeriTeC and changes in decisions across five input conditions on XNLI. It traces one shared error to a headline and two missing verdicts to OCR errors. Confirm the [paired calculations](Paired-study.md) before drawing conclusions.

## Decision points for the research team

- Confirm whether the target is a conference or journal. This draft uses the general IEEEtran conference layout. Apply the selected venue's page limit, template, review anonymity and supplement instructions. No event name, DOI, copyright footer or acceptance claim has been added.
- Confirm author eligibility and order for CH.Rajeswari, S ZAHEED, T S Rakshitha and P Harika. Personal email addresses are omitted from the public copies. Add the corresponding author and institutional contact details where requested. Confirm each contribution and each author's approval. Do not submit under another person's name without permission.
- Verify every reference, the implementation, the reported outcomes and the wording of the AI assistance disclosure. ChatGPT with Codex assisted with code, evaluation, analysis, diagrams and drafting throughout. Check the selected venue's rules for admissibility, placement, tool identification and required disclosures. The authors remain responsible for the manuscript.
- Assess ethics requirements for public claims and publisher material with the institution. Record actual funding, competing interests, approvals or exemptions only when confirmed. Review rights for every screenshot, model, dataset and derived file before public distribution. The main paper uses original analysis figures. The project guide includes a publisher headline crop.
- Run python -m scripts.judge_audit and the four earlier offline audit commands in publication/README.md. Independently inspect at least one correct decision, error, retrieval miss and conflict. Run the original models if available. The evaluation was designed after inspecting earlier outcomes, uses public development data and is not a blind challenge evaluation.
- If the venue requires anonymous review, remove author identifiers from the manuscript and metadata. Check the guide, file names, screenshots and supplemental archive independently. Do not send the entire private project ZIP to a review system.
- If a persistent repository or data statement is required, prepare a rights-cleared supplement. Supply a real link only after it exists. Validate the final PDF with the conference's accepted checker and keep confirmation of all co-author approvals.

## Optional note to adapt for a submission form

Requiring two models to agree prevented six mistakes but withheld 28 correct answers on the binary AVeriTeC development subset. A separate study kept the English premise fixed and varied the language and medium of the hypothesis. Replaying the lost Hindi screenshot decisions showed how a missing digit can escape a later translation check. We provide decisions by record and separate the news study from the controlled inference experiment.

## Strongest next experiment

Freeze the intended decision policy and sample newer claims prospectively. Group repeated events and near duplicates before splitting data. Have independent annotators rate retrieval relevance, citation support and publication timing. Report the fraction with usable evidence, decision accuracy at matched coverage and human review time. This additional experiment has not been performed.
