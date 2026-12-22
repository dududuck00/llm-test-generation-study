# Analytical Codebook for the 175-Study LLM Test Generation Corpus

This codebook defines every attribute, category boundary, and coding decision rule applied to the 175 external studies (166 primary studies and 9 prior secondary studies/surveys/roadmaps through November 21, 2026) in `coded-corpus-175.csv`.

## 1. Bibliographic and Metadata Fields

| Field | Allowed Values | Operational Definition |
|---|---|---|
| `num` | `001`–`175` | Stable integer record identifier across corpus files (`001`–`173` from the expanded register; `174` adds Huang et al.'s LLM fuzzing survey; `175` adds Lahami and Krichen's 2026 *Information and Software Technology* SLR). |
| `bibkey` | ASCII key | Unique semantic BibTeX key (`firstauthorYYYYshortname`) matching `../references.bib`. |
| `year` | `2020`–`2026` | Formal publication year for peer-reviewed venues, or initial public release year for preprints. |
| `pub_status` | `Journal`, `Conference/Workshop`, `Preprint` | Peer-reviewed archival journal (including PACMSE/FSE/ISSTA issues), peer-reviewed conference/workshop proceedings, or unrefereed preprint/technical report. |
| `community` | `SE`, `AI/ML/NLP`, `Security` | Primary venue community (or primary domain for preprints): Software Engineering (ICSE, FSE, ISSTA, ASE, TSE, TOSEM, IST, JSS, RE, AST, EASE, etc.), AI/ML/NLP (ICLR, NeurIPS, ICML, ACL, EMNLP, NAACL, IJCAI), or Systems & Security (USENIX Security, CCS, NDSS). |
| `role` | `Method/System`, `Benchmark/Dataset`, `Empirical/Replication`, `Industrial Experience`, `Survey/Roadmap` | Primary scholarly contribution of the work. Studies contributing both a benchmark and baseline are coded by their dominant reusable artifact; industrial experience reports require deployment or practitioner evaluation inside production software workflows. |

## 2. Axis 1 — Primary Testing Setting and Generated Artifact

Every primary study (N = 166) is assigned one dominant **Primary Testing Setting** (mutually exclusive for clean corpus accounting; secondary mechanisms are cross-referenced in Sections 5–8):

1. **`Unit & Repository`**: Function-, class-, file-, or repository-level unit test generation, mutation-guided test strengthening, repository benchmarks, and empirical unit-test quality studies.
2. **`Requirements & Acceptance`**: Natural-language requirements, long software specifications, formal domain models, user stories, or Gherkin/BDD acceptance test generation.
3. **`Oracle & Assertion`**: Standalone assertion/exception oracle synthesis, postcondition translation, multi-agent oracle consensus, oracle validation, and multi-implementation oracle evaluation.
4. **`Property & Metamorphic`**: Property-based testing (PBT) invariants and input-strategy synthesis, executable metamorphic relations, and template-based formal/PBT verification.
5. **`Issue Repro & Discovery`**: Bug-reproducing test generation from issue reports, fail-to-pass (F2P) patch hardening, and symptom-free proactive bug discovery.
6. **`PR Regression & Evolution`**: Pull-request diff-aware regression testing, behavioral divergence triage, source–test co-evolution updates, and cross-library/app test migration.
7. **`API, Service & GUI`**: REST/web API integration testing, service dependency mocking and traffic carving, mobile/web GUI exploration, replayable browser scripts, and deep-state checkpoints.
8. **`Fuzzing & Input Infra`**: Direct fuzzing input-program synthesis, stateful protocol grammars, fuzzing drivers/harnesses, non-textual input generators, and greybox mutators.
9. **`Learned Generators`**: Pretraining alignment, supervised fine-tuning, CoT distillation, domain adaptation, static-quality RL, and adversarial/co-evolutionary RL training of dedicated test-generator weights.
10. **`Algorithmic & RL Verifiers`**: Grammar-constrained algorithmic input generation, output-derivation decoupling, candidate code reranking, debugging tests, and large-scale RL verifier test suites for coding LLMs.

**Primary Artifact** records the core output object: `Executable Unit/Suite`, `Oracle/Assertion`, `Property/MR`, `Scenario/Spec`, `Repro/Discovery Test`, `Regression/Migrated Test`, `API/Integration Test`, `GUI Action/Script`, `Mock/Env/Checkpoint`, `Input Grammar`, `Input Program`, `Fuzz Driver/Generator`, or `Survey`.

## 3. Axis 2 — Five-Stage Information Contract and Oracle Provenance

Generation-time information access ($\mathcal{I}_{\mathrm{gen}}$) is coded into five mutually exclusive regimes:

- **`Code-Conditioned`**: Generator reads focal source code, repository dependencies, or existing tests directly when drafting candidates.
- **`Spec/NL-Only`**: Generator receives only natural-language requirements, problem descriptions, API contracts, or minimal signatures—without access to the target implementation body.
- **`Spec+Context/Hybrid`**: Generator combines natural-language specifications, documentation, Gherkin scenarios, or API schemas with partial code context, repository structure, sampled candidate implementations, or live traffic.
- **`Issue/Change-Diff`**: Generator receives a bug report, PR diff, commit history, or before/after software versions.
- **`Live UI State`**: Interactive agent observes dynamic GUI hierarchies or rendered screens step-by-step during exploration.

Primary **Oracle Provenance** classifies where expected behavioral judgments originate:

- **`Impl/Regression`**: Current system implementation or existing test suite defines baseline expected behavior.
- **`Spec/Multi-Impl`**: External requirements, formal contracts, requirement-derived mutants, or multiple independently validated legal/faulty implementations ($\mathcal{P}^{+}, \mathcal{P}^{-}$).
- **`Differential/F2P`**: Version comparison separating buggy and fixed commits (fail-to-pass) or flagging unintended PR divergence guided by change intent.
- **`Reference/Gold-Pool`**: Trusted reference code, official test judges, or labeled human submission pools (primarily algorithmic benchmarks and RL trainers).
- **`Property/MR`**: Universally quantified invariants, algebraic postconditions, or cross-execution metamorphic relations.
- **`Crash/Sanitizer`**: Runtime crashes, memory sanitizers, assertion violations, or HTTP 5xx server errors.
- **`Candidate-Consensus`**: Cross-execution agreement among sampled implementations/tests, multi-agent panels, or uncertainty classifiers without a pre-existing reference.
- **`Human-Interactive`**: Direct interactive developer confirmation of test intent.

## 4. Boundary, Sensitivity, and Validation Rules

- **Study-family deduplication**: Preprint and subsequent published conference/journal versions (including title revisions such as TELPA, ScenGen, VALTEST, and MultiFileTest) are merged into a single record citing the verified formal publication. Independent external replications addressing separate research questions (e.g., Hossain et al.'s large-scale replication of TOGA) are coded as distinct records.
- **Stage separation**: A system trained with reference execution ($\mathcal{I}_{\mathrm{train}}$) that consumes only text at inference ($\mathcal{I}_{\mathrm{gen}}$) is coded by its inference regime in `info_access` and explicitly separated in Table 5 of the IST manuscript (e.g., PyTester, CURE).
- **Peer-reviewed sensitivity stratification**: Publication status (`Journal`, `Conference/Workshop`, `Preprint`) is preserved verbatim so all corpus distributions can be audited strictly on the 119 peer-reviewed primary studies alongside the full 166-study primary set (reported in Table 3 of the IST manuscript).
- **Auditability and deterministic verification**: All 175 coded records in `coded-corpus-175.csv` and summary/sensitivity statistics in `corpus_stats.json` are released alongside this codebook so external readers can reproduce every table and audit any classification directly.
- **No silent inference**: Unreported attributes are never inferred as absent; quantitative corpus tables report only attributes explicitly verified from primary metadata and source descriptions.
