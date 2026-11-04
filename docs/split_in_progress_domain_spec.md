# Scientific Agent Architecture Specification: this domain

**Not in force.** The architecture specification in force is `meta/docs/agent_architecture_spec.md`. This file is one half of an unfinished split of it into a general specification and a domain specification; whether that split is finished is an open question in `meta/QUESTIONS.yaml`.

**Status:** Authoritative for this domain, under the general specification
**Scope:** Agent-assisted bioinformatic analysis, verification, adversarial testing, scientific review, and shared infrastructure
**Authority:** The general specification in `shared_resources/all/rules/ARCHITECTURE.md` governs where the two disagree. A rule beginning `ADOM-` completes the general rule it names. The Analysis Contract and the component implementations must conform to both.
**Scope of content:** this document states what is true of this domain's subject: its science, its own tools and the sketches of its components. The decisions behind the rules, with the incidents that prompted them, are `decisions.md` (cited as D-nn).

## Scientific Agent Architecture Specification


### 5.1 Project Analysis Agent

* ARC-C06: Understanding the project biology and experimental design.

### 5.3 Reproducibility Audit Agent

* ADOM-V13: The workflow systems ARC-V13 covers in this domain are direct
  execution, Slurm, Nextflow, RAFT and LENS.

### 5.5 Statistical Validation Audit Agent

* ADOM-X02: The replication ARC-X02 names in this domain is biological
  replication.

### 8. Canonical scripts and workflow engines

* ADOM-CS04: The workflow systems ARC-CS04 covers in this domain are Nextflow,
  RAFT and LENS.

### 9. Permissions and isolation

* ADOM-PI30: The folders ARC-PI30 covers in this domain are the project
  manager's schedule folder and the RAFT assistant's pipeline folder.

### 10. Shared skills architecture

* ADOM-SK02: The domain category in the skills collection of ARC-SK02 is
  `bioinformatics/`.
* ADOM-SK16: The skill ARC-SK16 names is `core/scientific-writing`, for prose
  that reports science.

### 11. Shared deterministic software

* ADOM-SW10: The package ecosystems ARC-SW10 searches first in this domain are
  CRAN, Bioconductor and PyPI.

### 12. Resource locking and version alignment

* ADOM-LK01: The resources a project's lock pins in this domain are the
  Analysis Contract, the agent image with its R and Bioconductor layer, and the
  shared analysis software (ARC-LK01).
* ADOM-LK08: The versioned resources ARC-LK08 names in this domain are the
  Analysis Contract and the three shared analysis software repositories.
* ADOM-LK09: The two images ARC-LK09 names in this domain are `agent_base` and
  `agent_r`, and the evaluators that need the R image are Transformation
  Fidelity, Statistical Validation and the Reproducibility Audit's rerun.
* ARC-LK10: The R image is built from the Vincent lab's R image, not from `agent_base`, because R and the Vincent lab packages come from there; the two share the layer script rather than a parent.

## 13. Audit and adversarial flow

```mermaid
flowchart TD
    PROD[Production analysis artifacts] --> AUDITS[Independent audit suite]
    AUDITS --> VIEW[Audit view, computed on demand]

    LOKI[Loki] --> MUT[Disposable mutated project]
    MUT --> TESTAUDITS[Same audit architecture]
    TESTAUDITS --> HEIMDALL[Heimdall]
    HEIMDALL --> REG[Regression tests / coverage findings]

    VIEW --> META[Meta-Agent]
    REG --> META
    META --> CHANGES[Architecture / contract / skill / tooling improvements]
```

## 14. Scientific Context Review flow

```mermaid
flowchart LR
    CLAIMS[Claims<br/>workspace/claims/claims.yaml] --> CONTEXT[Scientific Context Review]
    FIGURES[Cited figures and artifacts] --> CONTEXT
    LIT[Existing research / literature] --> CONTEXT
    CONTEXT --> REPORT[workspace/scientific_context/review.yaml + review.md]
    VIEW[Audit view] --> READER[Analysis agent and reader]
    REPORT --> READER
```

## Scientific Agent Architecture Specification


### 15. Architectural change control

* ADOM-CC03: The changes ARC-CC03 surfaces in this domain include changing
  scientific responsibilities, raw-data permissions, the analysis methodology,
  and what counts as acceptable scientific evidence.

### 16. Required architecture artifacts

* ADOM-RQ01: The required artifacts ARC-RQ01 names in this domain include the
  Analysis Contract, the audit catalogs and the audit view.
