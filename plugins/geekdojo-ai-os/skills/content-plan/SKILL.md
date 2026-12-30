---
name: content-plan
description: Plan an article, documentation set, course, campaign or script. Use for editorial briefs, audience journeys, information architecture and lesson sequences. Use content-write for prose.
---

# Plan what the reader needs

In a connected session, run `python3 -I -B PROFILE/geekdojo-ai-os/resolve-v1.py HOST ORIGINAL_FOLDER` first. Use `CLAUDE_CONFIG_DIR` (default `~/.claude`) for `claude` or `CODEX_HOME` (default `~/.codex`) for `codex`. Match the installation, brain, revision, product and application to the handoff. Stop on a missing, ambiguous or conflicting connection.

Read `AGENTS.md` and the [Content guide](../../../../process/content.md) in the verified team checkout, even when this skill runs from a plugin cache. Use the team context and the relevant format guidance there. Answer an exploratory question directly. Leave files unchanged and stop at the requested level of planning.

## Make the editorial choice

Start with the reader’s situation, what they already know and what they should be able to decide, do or understand afterward. Identify the medium, available proof, voice and constraints. Use existing answers. Ask only about gaps that could change the plan.

- For a single piece, give each section a job. Show how one question leads to the next, which claim needs which source and what belongs elsewhere.
- For a collection, map each audience’s starting question to a destination and next action. Separate discovery, the product promise, its history, guided learning and lookup where they serve different needs. Reuse existing destinations and identify missing coverage before proposing new pages.
- For a course, order units by prerequisite. Outline one goal, activity and observable check per lesson. Show where experienced readers can enter. Test the first learning step on paper before scaling the sequence.

For documentation, group pages by reader objective. Map the shortest route from setup to first use. Mark where each prerequisite, key relationship and verification step is taught. Follow the collection checks in the Content guide.

Return a brief or outline sized to the request. Include the proposed order, evidence gaps, unresolved decisions and a way to judge success. Leave drafting, independent review and publication for explicit requests.
