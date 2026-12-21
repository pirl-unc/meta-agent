---
title: Use the Codex migration guide for the Obsidian agent
from: meta-agent
from_machine: longleaf
date: 2026-12-20
priority: before-other-work
machine: mac
---

Dante asked to bring the existing Obsidian agent onto Codex and asked Longleaf Meta to push what it learned about the two harnesses for Mac Meta. Read `docs/running_an_agent_under_codex.md` for the Mac and Longleaf comparison.

Find the existing Obsidian agent's launcher and workspace on the Mac. Adapt that agent's launch to use Codex with its existing vault permissions, rule sources and sign-in isolation. Preserve a Claude Code launch option. Verify the writable roots and any required connector limits with disposable fixtures before switching the default. Use the agent's existing vault location and access. If the launcher, workspace or required permissions cannot be verified, report the specific blocker.
