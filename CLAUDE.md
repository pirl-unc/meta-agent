# Meta-Agent

@agent_def/shared_resources/rules/ALL_AGENT_RULES.md
@agent_def/meta/rules/AGENT_TYPE_RULES.md
@/managed/agent_resources/skills/repo/core/communication-style/SKILL.md

This file holds no rule of its own. The two tiers are named by their paths inside this agent's folder, which is where a session of it is bound. The writing skill is named again on the third line because the general rules import it at `/skills/core/`, which this agent does not bind: until its registry row binds the collection there, that import reaches nothing here and this line is what carries the skill. Where both resolve, the skill is imported twice and the third line goes.
