# CraftConnect — Research Angle Review

Review date: 2026-12-03. Read-only review: no product code, data, models or config were changed.
Labels used below: **[source: path]** = checked in this repository; **[web: link]** = from a web page
(strength noted: *primary* = the venue's or paper's own page, *secondary* = news, trackers or
summaries); **reasoning only** = my judgement, not checked against anything.

---

## 1. Verdict in plain language

**As it stands, CraftConnect is not a research paper.** It is a well-built product demo with no
measured evaluation of anything that would be the paper's main claim. The numbers in the README
do not survive a close look:

- **The 89.51% classifier accuracy cannot be reproduced from the repo.** The only training script
  (`scripts/train_vit.py`) builds an 81-image validation set, and no whole number out of 81 gives
  89.51%. The script also saves a file name and format different from the weights in use
  (`vit_best.pt`), and no training log or metrics file is present. The figure most likely comes
  from a different, missing script with a 162-image (80/20) split, and it is a *best-epoch*
  validation score, which is optimistic. **[source: scripts/train_vit.py; models/vit_paintings_v1/]**,
  arithmetic is reasoning only.
- **The "131 heritage documents" are 131 vector-store chunks, not documents.** 96 of them are
  one-sentence claims (62 allowed, 34 marked "disallowed") from a single hand-made JSON file
  covering 8 style entries. The other 35 are stale chunks left over from an earlier version.
  **[source: app/data/knowledge/heritage_database.json; data/chroma_db/chroma.sqlite3]**
- **The images are scraped from Google Images** (Amazon, Etsy, Alamy, museum sites and similar).
  The MIT licence in the dataset folder covers software from a third-party compilation, not the
  artworks. The image dataset cannot be published as a dataset paper.
  **[source: Painting dataset/*/pageInfo.txt; Painting dataset/LICENSE; paintings_v1/manifest.json]**
- **A classifier paper is not new.** FolkTalent (2024) already classifies 12 Indian folk painting
  forms from 2,279 online images at 91.83% **[web: https://arxiv.org/abs/2405.08776, primary]**.

**The workable idea is Angle B (cultural hallucination in retrieval-grounded generation).** The
project already has the pieces for a small but honest experiment:

- a structured claim base with *allowed* and *disallowed* claims per art form;
- a pipeline where errors can enter at four points: classifier, visual grounding, retrieval and
  generation;
- a working "hallucination firewall" that can be switched off for comparison.

The knowledge base itself shows why the problem matters. It marks Gond painting as having no GI
tag, but Gond painting (Dindori) received a GI tag in April 2023
**[web: https://theprint.in/india/madhya-pradeshs-gond-painting-gets-gi-tag/1511637, secondary;
GI registry entry https://search.ipindia.gov.in/GIRPublicSearch/Application/Details/1374 not opened]**.

With about 14 weeks of part-time work and under about US$1,000, this can become a **workshop
paper** (ACL/NAACL-family culture or heritage workshop, or an AI-for-cultural-heritage workshop).
It is not a main-track paper on current evidence.

**Angle C (voice-first HCI) is real but needs artisans, consent and probably an ethics review.**
None of that exists yet. It is a second paper only if the owner can get access to artisans.
**Angle A (a dataset paper) is not viable** unless the images are rebuilt from licensed sources.

---

## 2. Inventory

| Item | Count / finding | Path |
|---|---|---|
| Raw image dataset | 957 images in 8 folders: Gond 100, Kalighat 247, Kangra 88, Kerala Mural 94, Madhubani 95, Mandana 140, Pichwai 96, Warli 97 (folder file counts minus one `pageInfo.txt` each). Formats: jpg/jpeg/png/webp plus 3 gif, 2 ppm, 1 `.jpg_large`. Size about 361 MB. | `Painting dataset/` |
| Raw dataset metadata | `classes.csv` (file name, width, height, class); one `pageInfo.txt` per class listing Google Images search URLs and source image URLs; MIT `LICENSE` naming a third-party 2024 compiler | `Painting dataset/classes.csv`, `*/pageInfo.txt`, `LICENSE` |
| Curated dataset | 810 active images in 7 classes (manifest says 810; 811 files on disk). 141 Mandana images quarantined. Frozen 2025-12-21. Licence field: "Proprietary / Internal". Known biases written down (studio vs real backgrounds). | `paintings_v1/manifest.json`, `paintings_v1/active/`, `paintings_v1/quarantine/` |
| Images a torchvision ImageFolder actually loads | 807 (3 gif files and 1 `.jpg_large` are skipped): Gond 98, Kalighat 242, Kangra 86, Kerala 94, Madhubani 94, Pichwai 96, Warli 97. Kalighat makes up 30% of the data. | measured, `paintings_v1/active/` |
| Per-image metadata | Empty: header row plus one "TODO" row | `paintings_v1/image_metadata.csv` |
| Cleaning log | 13 entries: 2 blacklisted, 4 below 224 px, 7 `pageInfo.txt` files; no exact duplicates found | `paintings_v1/deleted_files.log`, `scripts/harden_dataset.py` |
| Classifier training script | ViT-B/16 (ImageNet), stratified 80/10/10 split, seed 42, 20 epochs, AdamW, label smoothing. Hard-coded paths to another drive. Saves `model.pt`, `metrics.json`, `training_config.json`; **none of these are in the repo**. | `scripts/train_vit.py` |
| Classifier weights | `vit_best.pt` (343 MB), `vit_best.onnx` + `.onnx.data` (about 687 MB), `class_index.json`; a second copy is in `_local_models/` (983 MB). Not opened. | `models/vit_paintings_v1/`, `_local_models/` |
| Other classifier evaluation | `benchmark_vit.py` loads a checkpoint dict (`model_state`, `classes`), not the format `train_vit.py` saves. It samples 7 random images per class from the *whole* dataset, training images included. | `scripts/benchmarks/benchmark_vit.py` |
| End-to-end QA runs | 7 art forms × 10 images = 70 pipeline runs (March 2026); craft correct in 67/70. Under the `train_vit.py` split, 58 of these 70 images are *training* images. | `scripts/qa/reports/*_results.json`, `scripts/qa/qa_agent.py` |
| RAG knowledge base | 1 JSON file (71 KB), 8 style entries (7 art forms plus a "Pichwai_Docent" entry), **62 allowed + 34 disallowed claims = 96 chunks**. 88 source references; 76 point to a site's home page only (for example `handicrafts.gov.in/`) and 5 have no URL. Author not recorded; the file is git-ignored, so there is no history. | `app/data/knowledge/heritage_database.json` (copy in `data/knowledge/`) |
| Vector store | Collection `heritage_knowledge` = 131 rows (96 current + 35 stale `*_knowledge_v1_chunk*`); `heritage_knowledge_hash` = 96. Embeddings: all-MiniLM-L6-v2. | `data/chroma_db/`, `app/agents/vector_store.py` |
| "Hallucination firewall" | 10 hard-coded strings (radha, gopi(s), cow(s), yamuna, gopika(s), river bank). It removes sentences that mention them unless the visual-grounding step confirmed them, and it has a hard-coded Pichwai keyword allow-list (for example "1671", "nathdwara"). **The 42-entity deity list described in `docs/RESEARCH_PUBLICATION_PLAN.md` was not found in the code.** | `app/agents/listing_content_assistant.py:778-840` |
| Output validator | Checks length, forbidden patterns, entities, that a `[SOURCE_ID]` citation is *present* and valid, and hedging. It does not check that the cited source *supports* the claim. | `app/agents/output_validator.py` |
| LLM router | Fallback chain Nova 2 Lite → Groq Llama-3.3-70B → Gemini 1.5 Flash → Ollama Mistral-7B → Mock, with cooldowns. Translation uses Groq → Gemini only. **Outputs can come from different models depending on outages.** | `app/llm_backends/llm_router.py` |
| Saved pipeline outputs | 36 mission folders: 17 `story_output.json` (includes `citations` and `llm_backend_used` fields), 15 `visual_grounding.json`, 20 `vision_output.json`. | `data/missions/` |
| Voice pipeline | Hindi/Kannada STT: Sarvam `saaras:v3` → Groq Whisper → local faster-whisper → mock. TTS: Sarvam `bulbul:v3`. (The README still says Groq Whisper.) 5 fixed interview questions. | `app/services/stt_service.py`, `app/services/sarvam_client.py`, `app/agents/customization_interview_agent.py` |
| Voice data | Recordings: 119 in `data/audio/answers` (about 24 sessions) plus more in `audio/`. Interview DBs: 249 sessions (kn 197, hi 42, en 10) and 217 answers in `craftconnect.db`; 32 sessions and 131 answers in `data/craftconnect.db`. **No reference transcripts, no record of who spoke, no consent records, no user study.** | `data/audio/`, `audio/`, `craftconnect.db`, `data/craftconnect.db` |
| "Benchmark" files | 120 questions with ground-truth answers about the **code** (for example "which file defines GlobalState"), plus 20 + 27 manual questions. These are **RepoGuide evaluation data, not cultural-accuracy benchmarks**. | `craftconnect_benchmark_questions.md`, `craftconnect_ground_truth_answers.md`, `craftconnect_*_2026-09-06.md`, `generate_benchmark.py` |
| Earlier research plan | Draft dated 2026-09-11 that proposes a deity-misattribution firewall paper. It agrees nothing has been measured. | `docs/RESEARCH_PUBLICATION_PLAN.md` |
| Large or excluded folders (not read) | `.venv` 2.6 GB (broken: points to a missing Python), `craftconnect-frontend/node_modules` 404 MB, `models/` 983 MB, `_local_models/` 983 MB, `.git`, `.repoguide*`, `build/`, `craftconnect-frontend/dist` | — |
| Secrets files | `.env`, `.env.production` and the frontend `.env*` files exist and were **not opened** | — |

---

## 3. Angles

### Angle A — Dataset or benchmark paper

- **What exists:** 810 labelled images in 7 classes; region, type and confusion-risk notes per
  class (`paintings_v1/labels.json`); a 96-claim knowledge base with allowed and disallowed
  claims. **[source: paths above]**
- **What is missing:**
  - images you have the right to share (all are scraped from Google Images; the sources include
    retailers, Alamy stock and V&A Museum pages);
  - per-image metadata (empty);
  - artist, date or provenance for any image;
  - captions;
  - expert-checked labels;
  - any cultural-accuracy benchmark for listings (the "benchmark" files are about code).
- **Research question:** "Can a provenance-tracked, expert-verified dataset of Indian folk
  paintings with cultural metadata expose failure modes of vision-language models that
  web-scraped sets hide?"
- **Baseline / comparison:** FolkTalent (12 forms, 2,279 images, 91.83%)
  **[web: https://arxiv.org/abs/2405.08776, primary]**; DRISHTIKON (64k Indian-culture instances)
  **[web: https://arxiv.org/abs/2509.19274, primary]**; IndicVisionBench
  **[web: https://arxiv.org/html/2511.04727v1, primary]**; a 34-style Hugging Face compilation of
  unclear origin **[web: https://huggingface.co/datasets/Divya0001/indian-art-styles, secondary]**.
- **Cost:** 10–16 weeks to rebuild from open-licence sources (Wikimedia Commons, museum open
  access) or from artisan-contributed photos with consent. US$300–1,000 for expert labelling.
  **reasoning only**
- **What a sceptical reviewer would attack:**
  - fewer than 1,000 images is smaller than existing sets;
  - labels come from search keywords, and some studio and product photos mix styles;
  - copyright;
  - no new task is defined.
- **Verdict: not viable now.** It becomes viable only with a rebuilt, licensed image set and
  expert labels, and even then the gain over FolkTalent or DRISHTIKON is small. A *text* claim
  benchmark, the cleaned knowledge base plus annotated listings, is worth releasing **as part of
  Angle B**, not as a separate paper.

### Angle B — Cultural hallucination in retrieval-grounded listing generation (recommended)

- **What exists:**
  - a claim-level knowledge base with sourced allowed claims and explicit disallowed claims
    ("Originated 2500 years ago", invented artist names and so on);
  - a pipeline whose stages can be run on their own (classifier → Nova Lite visual grounding →
    retrieval → generation → firewall);
  - 17 saved stories with citations;
  - a firewall that can be switched off.
  **[source: app/data/knowledge/heritage_database.json; app/agents/*; data/missions/]**
- **Anecdotal motivation already in the code:** the knowledge base contains a rule that
  vision-language models call the *mor pankh* (peacock-feather fan) in Pichwai paintings "a fan".
  That is an observed cultural visual error. **[source: heritage_database.json, claim DOC-PIC-001]**
- **What is missing:**
  - any measured hallucination rate;
  - claim-level annotation of outputs;
  - a held-out image set;
  - generation runs with a fixed model (the router can switch models silently);
  - external checking of the knowledge base itself (76/88 sources are home pages; Gond GI status
    is out of date);
  - a second annotator.
- **Research question:** "When a multimodal pipeline writes marketplace descriptions of Indian
  folk art, how often does it state false or unsupported cultural facts (origin, technique,
  material, iconography, religious meaning), at which stage do these errors start, and how much
  do claim-level retrieval and a visual-confirmation filter reduce them?"
- **Baseline and comparisons** (same images, fixed models):
  1. no retrieval (model knowledge only);
  2. current retrieval;
  3. retrieval plus firewall;
  4. oracle retrieval (the knowledge-base entry for the true class);
  5. wrong-class retrieval, to simulate a classifier error and measure how errors carry
     downstream.

  Use 2–3 generators (Nova 2 Lite, Llama-3.3-70B, one small open model).
- **Metrics:**
  - per-listing share of atomic claims that are Supported, Contradicted, Unsupported-but-true or
    Unverifiable, in the style of FActScore;
  - share of listings with at least one contradicted claim;
  - error rate per claim type;
  - firewall precision and recall on sentences it removed versus kept;
  - agreement between annotators (Cohen's κ).
- **Related work:**
  - heritage "value misalignment" benchmark **[web: https://arxiv.org/abs/2501.02039v3, primary]**;
  - RAG for cultural knowledge **[web: https://arxiv.org/pdf/2511.01649, primary]**;
  - geo-cultural grounding with retrieval **[web: https://arxiv.org/html/2502.13497v4, primary]**;
  - controlled RAG for heritage storytelling **[web: https://arxiv.org/pdf/2604.02545, primary]**;
  - temporal anachronism on Indian artifacts, ACL 2026 Findings **[web: https://aclanthology.org/2026.findings-acl.1514.pdf, primary, not opened]**;
  - DOSA, community-sourced Indian cultural artifacts **[web: https://aclanthology.org/2024.lrec-main.474, primary]**;
  - multicultural SimpleQA noting that RAG is unreliable on long-tail cultural facts **[web: https://huggingface.co/papers/2607.00724.md, secondary]**.

  Searches found no paper that measures stage-by-stage cultural errors in a vision → RAG →
  commercial-text pipeline. **[web search, one pass; absence of results is weak evidence]**
- **Cost:** about 14 weeks part-time (plan in §6). APIs under US$50 for about 1,000–1,500
  generations. One or two domain annotators (art historian or craft researcher), about 15–20 hours
  each at Indian academic rates: roughly US$300–800. **reasoning only**
- **What a sceptical reviewer would attack:**
  1. The ground truth is self-written and partly wrong, which makes the test circular. *Fix:*
     audit the knowledge base against page-level sources first and report the corrections as a
     finding.
  2. Small scale (7 art forms, about 100 images).
  3. One annotator. *Fix:* a second annotator on at least 25% of items, and report κ.
  4. Results depend on commercial models that change. *Fix:* fix the model versions, log every
     call, include an open model.
  5. "Cultural hallucination" is vague. *Fix:* use a concrete taxonomy of claim types.
  6. The listings are English only.
  7. The firewall is 10 strings tuned for Pichwai, so the comparison is weak. *Fix:* present it
     honestly as a naive baseline, and optionally compare an NLI-based or LLM-judge filter.
- **Verdict: viable with specific work.** This is the strongest angle. Target: an
  ACL/NAACL-family workshop or an AI-for-cultural-heritage workshop.

### Angle C — Voice-first listing creation for low-literacy artisans (HCI)

- **What exists:**
  - a working Hindi/Kannada voice interview: 5 questions, Sarvam STT, Groq and local Whisper as
    fallbacks, TTS;
  - about 280 logged sessions and at least 119 recordings;
  - a localised frontend (28 files use i18n).
  **[source: app/services/*; craftconnect.db; data/audio/]**
- **What is missing:**
  - real artisan participants (the recordings look like developer test audio; speaker identity
    and consent are unknown);
  - reference transcripts, so no WER can be computed;
  - a study protocol and ethics approval;
  - a typed or form-based comparison condition;
  - any outcome measure (task time, listing quality, trust, SUS).
- **Research question:** "Can low-literacy folk artisans produce marketplace listings they judge
  accurate and are willing to publish, faster and with fewer errors, through a voice interview
  in their own language than through a typed form?"
- **Baseline / comparison:** the same artisans make listings with a typed form (with help) and
  with the voice interview, in counterbalanced order. Also run an ASR check: WER/CER for Sarvam
  vs Whisper on artisan speech.
- **Related work:**
  - voice vs form interfaces with low-income workers in South India, HCI+NLP 2025, n=15
    **[web: https://preview.aclanthology.org/ingest-emnlp/2025.hcinlp-1.6.pdf, primary]**;
  - Medhi et al. on text-free interfaces **[web: https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/ToCHI2711_Medhi.pdf, primary]**;
  - Resham Sutra voice app for silk artisans, unpublished evaluation **[web: https://www.asme.org/Topics-Resources/Content/Voice-AI-App-Helps-Rural-Women-Silk-Artisans, secondary]**;
  - Saaras v3 about 19% WER overall on IndicVoices, vendor-reported **[web: https://sarvam.ai/blogs/asr, primary but vendor]**;
  - a third-party table putting Kannada near 31% WER **[web: https://arxiv.org/pdf/2608.08235, unverified ID]**.

  No peer-reviewed study of voice listing tools for Indian artisans was found **[web search, weak evidence]**.
- **Cost:** 12–16 weeks, most of it recruiting and ethics review. 12–20 participants × ₹500–1,000
  compensation, plus travel, plus an interpreter or co-facilitator: about US$400–1,200.
  **reasoning only**
- **What a sceptical reviewer would attack:**
  - small n;
  - participants recruited through one NGO or cooperative;
  - novelty and interviewer effects;
  - no long-term use;
  - "low-literacy" not measured;
  - the system is not deployed;
  - ethics approval missing (CHI and similar venues expect it).
- **Verdict: viable with specific work, but only if the owner has a route to artisans** (an NGO,
  craft cooperative or university partner) and an ethics process. Not viable now.

### Angle D (added) — Classifier or fine-grained art-style recognition

- **What exists:** the ViT-B/16 weights, a training script, the curated split. Leakage check:
  - no exact duplicates;
  - no near-duplicates under a 256-bit difference hash at distance ≤ 25;
  - no thumbnail pairs with correlation ≥ 0.95 across train and val/test.

  **[measured, §4]**
- **What is missing:** a reproducible number, a test set separate from the data used to pick the
  model, licensed data, and any method contribution.
- **Verdict: not viable as a paper.** FolkTalent already covers more classes at similar accuracy.
  Use the classifier only as a component in Angle B, and report its held-out test accuracy there.

### Angle E (added) — Measuring how upstream errors carry through a multimodal pipeline

Comparison 5 in Angle B (wrong-class retrieval) can be pulled out as its own result: how often a
classifier or vision-model mistake becomes a confident false cultural claim in the final listing.
This is better kept **inside B** as its second contribution than written as a separate thin
paper. **reasoning only**

---

## 4. Verified vs unverified claims

**What I verified (read-only, no repo files changed; scripts ran from a temporary folder outside
the repo):**

| Claim | Result | How |
|---|---|---|
| 89.51% validation accuracy is reproducible from the repo | **No.** `train_vit.py` gives val = 81 images (645/81/81). 72/81 = 88.89% and 73/81 = 90.12%; no whole number out of 81 gives 89.51%. 145/162 = 89.51% fits an 80/20 split of 810 images, which is not what this script does. The script saves `model.pt` plus metrics files, but the repo has `vit_best.pt` in a different format and no metrics or logs. README says "Epoch 15 of 15"; the script uses 20 epochs with early stopping. | replicated the split with sklearn, seed 42 [source: scripts/train_vit.py; scripts/benchmarks/benchmark_vit.py; models/vit_paintings_v1/] |
| The reported number is a held-out test score | **No.** The README calls it "validation accuracy"; in the script the validation set is used to pick the best epoch. | [source: scripts/train_vit.py] |
| The train/val/test split is clean of duplicate images | **Yes for exact and near-exact copies.** 0 MD5 duplicates. 0 pairs at 256-bit difference-hash distance ≤ 25. At 64-bit distance ≤ 8 there are 37 pairs, 25 of them across classes, which on inspection of the names are hash collisions between low-texture images, not copies. Thumbnail correlation ≥ 0.92 gives 4 pairs: 2 cross train and test/val, 1 same-class (kalighat66 test vs kalighat68 train). | own script over `paintings_v1/active` |
| The split is clean of the *same artwork photographed differently* | **Not checked.** Different crops, mockups or product photos of one painting would pass these checks. Needs a CLIP/DINO embedding check plus a manual look. | — |
| The split used for the deployed weights is the script's split | **Unknown.** The script that produced `vit_best.pt` is not in the repo. | — |
| The dataset can be published | **No, as it stands.** The images come from Google Images searches of retailers, stock sites and museum pages. The MIT licence covers a third-party compilation and gives no rights to the artworks. Our own manifest says "Proprietary / Internal". A public model card trained on this data may also need a data statement. | [source: Painting dataset/*/pageInfo.txt; LICENSE; paintings_v1/manifest.json] |
| "131 heritage documents" | **Misleading.** 131 chunks = 96 one-sentence claims + 35 stale chunks. | [source: data/chroma_db/chroma.sqlite3; heritage_database.json] |
| The knowledge base is "cross-validated" against government and museum sources | **Not supported.** 76/88 source URLs are home pages, so no claim can be traced to a page. Gond GI status is wrong (GI granted April 2023, Dindori). | [source: heritage_database.json]; [web: https://theprint.in/india/madhya-pradeshs-gond-painting-gets-gi-tag/1511637, secondary] |
| The firewall covers 42 deity entities | **Not found.** The code has a 10-term list. | [source: app/agents/listing_content_assistant.py:787] |
| The pipeline QA runs show classification works | **Weak evidence.** 58/70 QA images are training images under the script's split. | own script [source: scripts/qa/reports/] |
| Voice runs on Groq Whisper (README) | **Out of date.** Hindi/Kannada go to Sarvam first. | [source: app/services/stt_service.py] |

**What I could not verify:**

- Who wrote the knowledge-base claims (a person, an LLM, or both), and whether any source was
  actually consulted.
- The GI application numbers in the knowledge base (Madhubani 75, Warli 86, Kalighat 97,
  Kerala 99, Kangra 241, Pichwai 251).
- Art-history details such as "digna and bhirri" for Gond.
- Who recorded the audio, and whether consent exists.
- The weights' actual test accuracy: I did not load the 343 MB model, and the project `.venv` is
  broken.
- Whether the public model card discloses the data source.
- The ID of the SraVaani paper.

---

## 5. Venues

Today is 2026-12-03. "Verified" means I saw the date on the venue's own page (through search
results). Anything else is marked unverified.

| Venue | Fit | Deadline | Status | Link |
|---|---|---|---|---|
| ACL 2027 main (via ARR), Kyoto, Aug 17–22 2027 | Too strong for current evidence | ARR submission 2027-01-04 | verified (ACL call) | https://www.aclweb.org/portal/content/acl-2027-first-call-papers |
| ARR cycle after January (feeds ACL/EMNLP 2027 workshops) | Angle B | likely Feb–Mar 2027 (two-month ARR cycles) | **unverified** | https://aclrollingreview.org |
| ACL/NAACL/EMNLP 2027 workshops (C3NLP, SIGHUM, etc.) | Angle B, best fit | workshop deadlines usually 6–10 weeks before the event; NAACL 2027 is Jun 1–5, ACL 2027 Aug 17–22 | **unverified** (accepted-workshop list not found; workshop proposals closed 2026-09-04) | https://www.aclweb.org/portal/content/joint-call-workshops-proposals-2027 ; https://www.aclweb.org/portal/node/14640 |
| C3NLP (Cross-Cultural Considerations in NLP) | Angle B | 2026 edition closed; 2027 edition not announced | **unverified** | https://c3nlp.github.io/ |
| CVPR 2027 workshops (Seattle, Jun 20–21 2027) | Angle B, multimodal version; possibly an AI-for-visual-arts workshop | workshop paper deadlines usually Mar–Apr 2027 | conference dates verified, paper deadlines **unverified** | https://cvpr.thecvf.com/Conferences/2027/Dates |
| VISART IX / AI4VA (ECCV/CVPR art and vision workshops) | Angle B, multimodal version | VISART VIII closed 2026-06-29; next edition not announced | **unverified** | https://visarts.eu |
| IAI4CH (AI for Cultural Heritage, at AIxIA) | Angle B | 2027 edition not found | **unverified** | https://ai4ch.di.unito.it/ |
| FAccT 2027 (Jun 21–24 2027) | Angle B with a harms framing | abstract 2026-10-27, paper 2026-11-03: **passed** | verified | https://facctconference.org/2027/cfp.html |
| CHI 2027 Posters (the former late-breaking-work role) | Angle C pilot | 2027-01-21 | verified (CHI 2027 posters page, via search) | https://chi2027.acm.org/authors/posters/ |
| ACM COMPASS 2027 | Angle C, best HCI4D fit | 2026 rounds were Mar 27 and May 15; 2027 not posted | **unverified** | https://compass.acm.org/ |
| IndiaHCI 2027 | Angle C | 2026 deadline was about 2026-06-01/07 | **unverified** | https://sigchi.org/events/india-hci-2026/ |
| ICTD (next edition) | Angle C | no 2026/2027 call found | **unverified** | https://ictd.org |
| NeurIPS 2027 Datasets & Benchmarks | Angle A (not recommended) | usually May | **unverified** | https://neurips.cc |
| arXiv | Any | anytime | — | https://arxiv.org |

Page limits (not checked on each venue page, **unverified**): ACL-family workshops usually take
4-page short or 8-page long papers plus a required Limitations section (the ACL 2027 call confirms
that Limitations is required). CHI posters are usually 4–6 pages excluding references.

---

## 6. Recommended plan

**Pursue Angle B first. Pursue Angle C second, and only if artisan access exists.**
Do not pursue A or D as separate papers.

**Minimum experiment set for Angle B:**

1. **Audit the knowledge base.**
   - Check each of the 62 allowed claims against a specific page, not a home page.
   - Fix or remove wrong claims (start with Gond GI).
   - Log every change.
   - The cleaned knowledge base and its change log are a releasable artifact.
2. **Fix the pipeline for experiments.**
   - Turn off router fallback.
   - Pin the model IDs.
   - Log the prompt, model and retrieved chunk IDs for every output.
3. **Choose the evaluation images.**
   - Use the 81 test-split images (not val, not train).
   - Add 20–40 openly licensed museum or Wikimedia images as an out-of-distribution set.
4. **Run 5 conditions × 2–3 generators.** Conditions: no retrieval, current retrieval, retrieval
   plus firewall, oracle retrieval, wrong-class retrieval. That is roughly 1,000–1,500 listings;
   subsample about 300 for human annotation.
5. **Annotate.**
   - Split each listing into atomic claims (LLM-assisted, then checked by a person).
   - Label each claim with a type (origin, technique, material, iconography, religious meaning,
     market) and a verdict (Supported, Contradicted, Unsupported-true, Unverifiable).
   - A second annotator labels at least 25% of items; report κ.
6. **Analyse.**
   - Error rate by condition, model and claim type.
   - Firewall precision and recall.
   - How classifier and visual-grounding errors carry through (Angle E).
   - Classifier held-out test accuracy, reported honestly.

**Week-by-week plan** (part-time, about 10 hours a week; starting the week of 2026-12-07):

| Week | Work |
|---|---|
| 1 | Write the 1-page protocol and claim taxonomy. Freeze the pipeline config; add an experiment mode that pins models and logs everything (a separate script, not product changes). |
| 2–3 | Knowledge-base audit with page-level sources. Contact 1–2 domain annotators now (this is the slowest dependency). |
| 4 | Build the evaluation image set (test split plus licensed out-of-distribution images). Run the classifier on the test split and record accuracy and a confusion matrix. |
| 5 | Run all generation conditions. Spot-check 20 outputs. |
| 6–7 | Claim extraction and the owner's own annotation of about 300 listings. |
| 8–9 | Second annotator on 25% of items; settle disagreements; compute κ. Optional: LLM-judge vs human agreement. |
| 10 | Analysis: tables, error carry-through, firewall precision and recall, worked examples. |
| 11–12 | Write a 4–8 page paper with Limitations and an Ethics/data statement (scraped images not released; knowledge base released). |
| 13 | Outside read by one researcher; revise. Post to arXiv. |
| 14 | Submit to the first open ACL/NAACL-family culture or heritage workshop, or the ARR cycle feeding them. Check the actual deadlines in January. |

**Target venue per paper:**

- **Paper 1 (Angle B):** an ACL/NAACL 2027 workshop on culture or heritage (C3NLP or SIGHUM if
  they run in 2027), or a CVPR 2027 art/vision workshop for a more multimodal framing, plus
  arXiv. This is a stretch goal for EMNLP 2027 Findings only if the scale grows to about
  15 art forms and 3+ annotators.
- **Paper 2 (Angle C, optional):** a pilot with 6–8 artisans for the CHI 2027 Posters deadline
  (2027-01-21) is unrealistic given ethics and recruiting. Aim instead for COMPASS 2027 or
  IndiaHCI 2027 (dates unverified) with 12–20 participants.

**The three biggest risks:**

1. **Circular ground truth.** If the knowledge base used for retrieval is also the answer key and
   is partly wrong, every number is suspect. The external audit (weeks 2–3) and a second
   annotator are not optional.
2. **No domain expert.** A paper about cultural correctness that no one from the culture or field
   has checked will be rejected at culture-focused workshops. Start outreach in week 2.
3. **Overclaiming.** The README's 89.51% and "131 documents" figures would not survive review.
   The paper must report only what is re-measured, and the README should be corrected (the owner
   decides; I did not change it).

**If even Angle B cannot be done** (no annotator, no time): CraftConnect is a good portfolio and
systems project, not a paper. In that case, describe it in the application as engineering work,
and put the research effort into RepoGuide.

---

## 7. Overlap with RepoGuide

- **Shared idea:** both projects (a) take free-text claims from an LLM, (b) check them against a
  trusted source (code facts vs a heritage claim base), and (c) gate or remove what is not
  supported. RepoGuide's notes describe the same failure: a gate that checks *quoted* artifacts
  but not prose claims. CraftConnect's validator checks that a citation is *present*, not that it
  *supports* the claim. **[source: RepoGuide_SmallModel_Reasoning_Research.md;
  app/agents/output_validator.py]**
- **Shared infrastructure:** claim extraction, verdict labels, and annotation and agreement
  scripts can be one codebase used by both projects. **reasoning only**
- **One paper or two?** The communities differ (software engineering vs culture/NLP), and a
  combined "claim verification across domains" paper with two small case studies would likely
  read as two half-papers. **Recommendation: keep two papers, share the method and code**, and
  cite one from the other. Both together tell one consistent research story for a master's
  application: *checking what LLMs claim against trusted sources.* **reasoning only**
- **Data collision:** `craftconnect_benchmark_questions.md`, `craftconnect_ground_truth_answers.md`,
  the two `*_2026-09-06.md` files and `generate_benchmark.py` are RepoGuide evaluation data (code
  questions about this repo). Keep them out of any CraftConnect paper so they are not mistaken for
  cultural benchmarks.

---

## 8. Questions for the owner

1. Who wrote the 96 claims in `heritage_database.json`: you, an LLM, or both? Which sources did
   you actually open?
2. Where is the script and log that produced `vit_best.pt` and the 89.51% figure? Was the split
   80/20?
3. Who is speaking in the recorded Hindi and Kannada audio, and did they agree to its use?
4. Do you have any route to real artisans (NGO, cooperative, family, university lab) for a study?
5. Can you find one art historian or craft researcher to annotate for about 15–20 hours, and is
   there a budget (about US$300–800)?
6. Do you have a university or mentor who could provide an ethics review and co-supervision?
7. Which application deadlines are you working to? That decides whether an arXiv preprint by
   about March 2027 is enough or a workshop acceptance is needed.
8. Are you willing to correct the README figures (89.51% wording, "131 documents") before
   reviewers or admissions readers see them?
