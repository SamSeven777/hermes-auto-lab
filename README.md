# Hermes Auto Lab

Runyu Qi's lab-specific operating architecture, role documents and specialist skills for computational research with Hermes Agent.

## From a research question to a decision

In the [later operating model](architecture/operating-model.md), Runyu chooses the question and assigns the specialist whose work can resolve it. A question can use any subset of the three specialists.

```mermaid
flowchart TD
    Q["Runyu defines one scientific question"]
    Q --> L["Lily · find prior work and contradictions"]
    Q --> C["Coco · prepare inputs and run workflows"]
    Q --> D["Dada · choose contrasts and interpret results"]
    L -->|Source evidence| R["Runyu reviews the evidence"]
    C -->|Verified compute artifacts| R
    D -->|Estimates and figures| R
    R -->|One more test| Q
    R --> S["Accept, narrow or reject the claim"]
    R -.->|Record decision and next action| RAM["Ram maintains project state"]
```

| Role | Responsibility and original materials |
| --- | --- |
| [Ram](profiles/ram/SOUL.md) | Project state, work packets and decisions. [Lab management and scientific skills](profiles/ram/skills) |
| [Coco](profiles/coco/SOUL.md) | Data engineering, BioHPC execution and verification. [Engineering skills](profiles/coco/skills) |
| [Lily](profiles/lily/SOUL.md) | Literature discovery, source routes, contradictions and evidence review. [Skills](profiles/lily/skills) and [library software](literature/README.md) |
| [Dada](profiles/dada/SOUL.md) | Statistical design, analysis, interpretation and figures. [Single-cell and spatial analysis skills](profiles/dada/skills) |

The roles and skills come from the archived August baseline. The [later architecture](architecture/operating-model.md) records Runyu directly steering specialists and making scientific decisions. [Work standards](standards) describe the execution and review process. Unpublished case observations were redacted. Some referenced operational artifacts and runtime environments were outside the recovery snapshots.

## Inside Lily's literature library

The catalog can answer “Which paper?” from its bibliographic records. Answering “Which passage supports this claim?” also requires the source pages. The [library tools](literature/README.md) preserve that distinction through retrieval and review.

```mermaid
flowchart TD
    Catalog["Publication catalog · title, DOI, PMID"] --> Lookup["Find a paper by identifier or title"]
    Pdf["Source PDF"] --> Pages["Extract text with page and block references"]
    Pages --> Search["Search passages by keywords or semantic similarity"]
    Lookup --> Candidates["Candidate records for review"]
    Search --> Candidates
    Candidates --> Review["Curator records support, uncertainty or an evidence gap"]
    Review --> Verify["Validator reopens cited passages when supplied"]
```

The repository includes a bibliographic snapshot and the extraction, search and review code. Reopening a passage requires the corresponding source PDF and derived page artifacts.
