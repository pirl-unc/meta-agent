# What every domain repository looks like

A domain is a kind of work, data analysis being one of them. Each domain has a definition repository beside the Meta-Agent's clone, `analysis_agent_def` on the cluster and one folder of the same shape on the second machine, holding that domain's agent types whole and, for a type `meta/agent_def/` already defines, a folder of the same name holding only what the domain adds (`MQ75`, `MQ76`, `MQ77`).

This page says what shape they all take, so that a session that has read one domain can read the next, and so that a new domain is laid out the way the others are rather than the way its first session happened to choose. `python3 tools/domain_layout.py` checks a domain folder against it and prints what is missing and what is extra; what is actually on a machine is reported there, never typed here (`META-D06`).

## The five parts

* **`<type>/rules/`, one folder per agent type.** The rules of that type: its question, its boundaries, its interfaces, and the decisions the user has made about it. The folder also holds what only that type reads, such as the procedure it follows or the document it maintains for every project of the domain. A type the domain defines whole names its rules `AGENT_TYPE_RULES.md`; a type the general definitions already carry gets a folder of the same name whose rules are `DOMAIN_TYPE_RULES.md` and hold only what the domain adds. Both are agent types of the domain, and `tools/domain_layout.py` counts both.
* **`shared_resources/DOMAIN_RULES.md`.** What every agent of the domain reads, whatever its type: the second of the three rule tiers, under the general rules and over the type's. Where a rule holds for every agent of every domain it is promoted out of here into the general rules (`META-R06`).
* **`shared_resources/<resource>/`.** The domain's shared code and released resources, each a source folder tracked here with its released copies beside it and ignored: the Analysis Contract and the shared R package in the analysis domain, and whatever script carries a pass of the work in another.
* **`QUESTIONS.yaml`.** The domain's own decisions, each as the question it answers with its decision, who decided it, the date, and what prompted it. Decisions about the general machinery every domain reads stay in the Meta-Agent's own file (`MQ124`).
* **`shared_resources/diagrams/<name>/`.** A design picture of the domain with the script that draws it, its generated PDF and SVG untracked, as the Meta-Agent's own charts are kept (`META-D09`).

## What never goes in one

* **A machine's settings**, which are `system/config.yaml` on that machine and in no repository (`setting_up_a_machine.md`).
* **A project's content**: the analysis, the claims, each agent's output, and whatever else a domain's work produces. A project is its own repository under a folder of projects beside the domain's, `analyses/` on the cluster and the same arrangement elsewhere.
* **Anything general.** A rule, a skill, an image or a tool that holds whatever the domain is belongs in the Meta-Agent's repository, which every machine clones, and reaches the domain from there.

## Where the domains differ today

The analysis domain predates this page, so two of its parts sit elsewhere: its domain rules are at `shared_resources/DOMAIN_RULES.md` as above, and the open question about finishing the rule split (`MQ41`) names that file as one of the four halves it is about. The two domains on the second machine were laid out to this page from the start and have neither an exception nor a missing part, which `tools/domain_layout.py` reports for each of them.

## Three kinds of folder the five parts do not describe

Each is a folder `tools/domain_layout.py` reports as neither a type nor a named part, and each is a thing this page has no slot for rather than a mistake in the folder. Which folders they are on a given machine is what that tool prints.

* **A type whose rules live in each project instead of here.** The gamer's folder holds its shared tools and their tests and no `rules/`, because the rules of that type are written per project, in the project's own agent folder. A type like it is an agent type of the domain that this page would have to find by its tools.
* **An agent's working data, where the agent belongs to no project.** Heimdall's trust records and the improvement entries it keeps for each auditor sit in a folder of this repository, while its type rules are in the general definitions. The page says a project's content never goes in a domain repository, and says nothing about an agent that has no project, so its records have no stated home.
* **An agent that lives whole inside the domain repository.** The RAFT assistant keeps its rule file, its own Claude home, its documents, tools, tests, run script and its `meta_comms/` channel here, which is the shape every agent had before the channels were renamed and before an agent's folder moved beside its project.

What to settle, in the order it bites: whether an agent that belongs to no project keeps its records in the domain repository or in a folder beside it; whether a type with no rules of its own is still listed as a type here; and whether the RAFT assistant is moved to the shape the other agents have.
