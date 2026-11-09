# What every domain repository looks like

A domain is a kind of work, data analysis being one of them. Each domain has a definition repository beside the Meta-Agent's clone, `analysis_agent_def` on the cluster and one folder of the same shape on the second machine, holding that domain's agent types whole and, for a type `meta/agent_def/` already defines, a folder of the same name holding only what the domain adds (`MQ75`, `MQ76`, `MQ77`).

This page says what shape they all take, so that a session that has read one domain can read the next, and so that a new domain is laid out the way the others are rather than the way its first session happened to choose. `python3 tools/domain_layout.py` checks a domain folder against it and prints what is missing and what is extra; what is actually on a machine is reported there, never typed here (`META-D06`).

## The five parts

* **`<type>/rules/AGENT_TYPE_RULES.md`, one folder per agent type.** The rules of that type: its question, its boundaries, its interfaces, and the decisions the user has made about it. The folder also holds what only that type reads, such as the procedure it follows or the document it maintains for every project of the domain. A type the general definitions already carry gets a folder of the same name holding only the domain's additions.
* **`shared_resources/DOMAIN_RULES.md`.** What every agent of the domain reads, whatever its type: the second of the three rule tiers, under the general rules and over the type's. Where a rule holds for every agent of every domain it is promoted out of here into the general rules (`META-R06`).
* **`shared_resources/<resource>/`.** The domain's shared code and released resources, each a source folder tracked here with its released copies beside it and ignored: the Analysis Contract and the shared R package in the analysis domain, and whatever script carries a pass of the work in another.
* **`QUESTIONS.yaml`.** The domain's own decisions, each as the question it answers with its decision, who decided it, the date, and what prompted it. Decisions about the general machinery every domain reads stay in the Meta-Agent's own file (`MQ124`).
* **`shared_resources/diagrams/<name>/`.** A design picture of the domain with the script that draws it, its generated PDF and SVG untracked, as the Meta-Agent's own charts are kept (`META-D09`).

## What never goes in one

* **A machine's settings**, which are `system/config.yaml` on that machine and in no repository (`setting_up_a_machine.md`).
* **A project's content**: the analysis, the claims, each agent's output, and whatever else a domain's work produces. A project is its own repository under a folder of projects beside the domain's, `analyses/` on the cluster and the same arrangement elsewhere.
* **Anything general.** A rule, a skill, an image or a tool that holds whatever the domain is belongs in the Meta-Agent's repository, which every machine clones, and reaches the domain from there.

## Where the two domains differ today

The analysis domain predates this page, so two of its parts sit elsewhere: its domain rules are at `shared_resources/DOMAIN_RULES.md` as above, and the open question about finishing the rule split (`MQ41`) names that file as one of the four halves it is about. The second domain was laid out to this page from the start and has no exception.
