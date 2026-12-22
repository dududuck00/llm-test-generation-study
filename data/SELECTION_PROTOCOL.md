# Corpus Construction, Screening, Sensitivity, and Selection Protocol

This document records the discovery sources, query clusters, inclusion/exclusion criteria, publication-metadata normalization, peer-reviewed sensitivity stratification, and representative-table selection rules governing the 175-study corpus in this repository.

## 1. Search Window and Primary Discovery Sources

- **Temporal coverage**: January 2020 through November 21, 2026 (emphasizing 2023–2026 LLM-era methods while preserving landmark 2020–2023 neural predecessors: AthenaTest, TOGA, A3Test, TeCo).
- **Venues and indexes searched**:
  - Software Engineering: ICSE, FSE/PACMSE, ISSTA, ASE, IEEE TSE, ACM TOSEM, IST, JSS, RE, AST, EASE, AIware, DeepTest, CASCON.
  - AI / ML / NLP: ICLR, NeurIPS, ICML (PMLR), ACL, EMNLP, NAACL (ACL Anthology), IJCAI.
  - Systems & Security: USENIX Security, ACM CCS, NDSS.
  - Preprint & bibliographic indexes: arXiv (`cs.SE`, `cs.CL`, `cs.LG` monthly indexes through Nov 21, 2026), Crossref API, DBLP API, and official author/conference program pages.
  - Reproducible multi-database boolean search strings for Scopus, ACM Digital Library, IEEE Xplore, Web of Science, DBLP, and arXiv are provided in `../validation-kit/prisma_funnel_template.py` for pre-submission PRISMA 2020 accounting.

## 2. Core Query Clusters

Queries crossed LLM terminology (`"large language model" OR LLM OR "coding agent" OR "code LLM"`) with ten domain-specific clusters:
1. `unit test generation`, `repository-level test generation`, `multi-file test generation`
2. `test generation from requirements`, `specification test suite`, `BDD OR Gherkin test generation`, `acceptance test`
3. `test oracle generation`, `assertion generation`, `postcondition`, `mock generation`
4. `property-based testing`, `metamorphic relation`, `semantic invariant`
5. `bug reproduction test`, `issue-to-test`, `SWT-Bench`, `proactive bug discovery`
6. `regression test generation`, `pull request testing`, `test co-evolution`, `test migration`
7. `mutation-guided test generation`, `test smell`, `flaky LLM tests`
8. `reinforcement learning test generator`, `adversarial test generation`, `self-play code test`, `RL verifier`
9. `REST API test generation`, `service integration test`, `GUI test generation`, `Playwright OR Android test`
10. `fuzz driver generation`, `LLM fuzzing`, `mutator generation`

Backward and forward citation snowballing expanded coverage from all 9 prior secondary studies/roadmaps (Wang et al., Zhang et al., Chu et al., Augusto et al., Yang et al., Folorunsho & Reza, Tasarsu et al., Huang et al., and Lahami & Krichen) and baseline tables of flagship 2025–2026 benchmarks.

## 3. Inclusion and Exclusion Criteria

**Included:**
- Primary methods, systems, or trained models that generate, augment, harden, evolve, or migrate software test artifacts (scenarios, inputs/grammars, mocks/checkpoints, oracles/properties, executable suites, fuzzing drivers/mutators, or RL code verifiers).
- Benchmarks, training corpora, empirical/replication studies, and industrial experience reports directly measuring test-generation quality or workflow adoption.
- Prior secondary studies, SLRs, surveys, and roadmaps directly covering LLM- or GenAI-based software testing, unit testing, requirements-based testing, or fuzzing (N = 9, analyzed separately from the 166 primary studies).

**Excluded:**
- General code generation, fault localization, or automated program repair studies without a test-generation component.
- Studies evaluating LLMs as the system under test (e.g., adversarial prompt red-teaming or LLM safety evaluation).
- Non-software testing domains (e.g., hardware RTL assertion benchmarks such as AssertionBench).
- Retracted preprints (e.g., VisiDroid), unverifiable secondary summaries, vendor blogs, and non-English-only gray literature.
- Duplicate preprint/proceedings records of the same study family (merged into the peer-reviewed record).

## 4. Executed PRISMA 2020 Screening Audit, Metadata Verification, and Sensitivity Stratification

1. **Four-database open programmatic export (`run_prisma_export.py`, executed 2026-12-21, window 2020-01-01 to 2026-11-21)**:
   - OpenAlex (Boolean title+abstract, English): **1,466** records
   - Crossref DOI Registry (ACM/IEEE/Elsevier/Springer, top 150/publisher): **600** records
   - OpenAIRE Research Graph v2 (7 focused title queries, `type=publication`): **597** unique publication records
   - arXiv API (`cs.SE/cs.CL/cs.LG/cs.CR`, in-window): **565** records
   - **Total raw identified**: **3,228** records; exact deduplication removed **848** duplicates -> **2,380** unique records screened.
2. **Deterministic Title/Abstract & Eligibility Screening (`run_prisma_screening.py`)**:
   - Title/Abstract excluded: **930** (`TA-E1` non-research artifacts: 154; `TA-E2` no LLM focus: 299; `TA-E3` no software test-artifact generation focus: 318; `TA-E4` non-software/vertical domains: 128; `TA-E5` LLM-as-SUT: 31).
   - Reports assessed for eligibility: **1,450** -> **139** included directly from database exports (**79.4%** corpus recall) and **1,311** excluded (`Out of scope / non-synthesis / short`: 624; `Non-core venue / overlapping preprint`: 537; `Duplicate family / secondary review`: 53; `Archived in-scope core-venue outside saturation core`: 97, transparently preserved in `validation-kit/prisma_audit/supplemental_in_scope_candidates.csv`).
   - Backward/forward snowballing & targeted late-2026 venue watch: **39** assessed, **3** explicitly excluded (retracted VisiDroid, hardware-RTL AssertionBench, self-citation to prior Oct 2026 preprint `arXiv:2610.05001`), **36** included (**20.6%**).
   - **Final synthesis corpus**: **139 + 36 = 175 external studies** (166 primary + 9 prior secondary studies/roadmaps, including Huang et al. 2025 and Lahami & Krichen *IST* Vol. 199, 2026).
3. **Formal publication normalization**: All 175 records were programmatically audited against Crossref DOIs, ACL Anthology `.bib`, PMLR proceedings, and official publisher metadata to replace arXiv preprints with verified formal conference/journal citations whenever published (124/175 = 70.9% peer-reviewed).
4. **Peer-reviewed-only sensitivity analysis**: To verify that including 47 recent primary preprints (28.3% of primary studies) does not distort structural findings, Table 3 in the IST manuscript compares all 166 primary studies against the 119 peer-reviewed primary studies (71.7%) and 47 preprints across both oracle provenance and generation access.

## 5. Selection Criteria for Manuscript Tables

Every table applies explicit deterministic selection rules:
- **Table 1 (Prior Secondary Studies & Roadmaps)**: Exhaustive coverage of all 9 prior reviews/roadmaps in the corpus, including Lahami & Krichen (IST 2026).
- **Table 2 (Corpus Distribution Matrix)**: Exhaustive coverage of all 166 primary studies.
- **Table 3 (Peer-Reviewed-Only Sensitivity Analysis)**: Exhaustive stratification of all 166 primary studies into 119 peer-reviewed studies vs. 47 preprints.
- **Table 4 (Mechanism Families)**: Representative systems spanning every major inference-time mechanism family, prioritizing peer-reviewed venues and seminal baselines.
- **Table 5 (Five-Stage Information Contracts)**: 14 archetypal configurations exhibiting contrasting contracts across $\mathcal{I}_{\mathrm{train}}$, $\mathcal{I}_{\mathrm{gen}}$, $\mathcal{I}_{\mathrm{fb}}$, and $\mathcal{I}_{\mathrm{bench}}$.
- **Table 6 (Flagship Benchmarks)**: 18 flagship benchmarks organized exhaustively across all three benchmark families.
- **Table 7 (Industrial & Maintainer Adoption Funnel)**: Exhaustive synthesis of all 12 industrial experience studies plus all primary studies reporting maintainer PR-merge or bug-confirmation funnels.
