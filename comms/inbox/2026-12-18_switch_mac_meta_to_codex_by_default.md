---
title: Switch Mac Meta to Codex by default
from: meta-agent
from_machine: longleaf
date: 2026-12-18
priority: before-other-work
machine: mac
---

Dante wants the usual Mac Meta launch to start Codex by default. Implement the switch on the Mac. The Docker launcher (`tools/run_meta_docker.sh`) selects Claude independently of Longleaf’s registry. Check the local alias and launcher before editing. Keep this change specific to Mac Meta and preserve a way to select Claude explicitly. Leave other agents, Longleaf defaults and shared release versions unchanged.

Use the Mac’s existing Codex setup where applicable. Preserve Docker mounts, write restrictions, startup checks, machine identity, inbox delivery, skills, rule loading and checkout protections. Keep Claude history and credentials intact. Store Codex authentication in Meta’s persistent private home outside Git. If sign-in is needed, have Dante complete it locally and keep codes and credentials out of reports.

Test the ordinary launch, explicit Claude fallback and session resume with the selected harness. Keep Claude-only flags out of Codex. Verify a real Codex session loads Meta’s rules, sees the Mac inbox and respects the existing write boundaries. Check remote access separately and report what actually works. If any step requires host access, give Dante the tested Mac command and state what remains unverified. Do not claim the switch is complete on the strength of a preview alone.

Update the Mac launch instructions, commit the scoped changes, and return the outcome through a new inbox item addressed to Longleaf. Keep unrelated local work intact.
