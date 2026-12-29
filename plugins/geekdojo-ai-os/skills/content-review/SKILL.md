---
name: content-review
description: Independently review a draft or series for editorial quality, factual support and continuity. Use for critique, copy checks and end-to-end reading, including technical pages, lessons and marketing. Report findings without editing.
---

# Review as a new reader

In a connected session, run `python3 -I -B PROFILE/geekdojo-ai-os/resolve-v1.py HOST ORIGINAL_FOLDER` first. Use `CLAUDE_CONFIG_DIR` (default `~/.claude`) for `claude` or `CODEX_HOME` (default `~/.codex`) for `codex`. Match the installation, brain, revision, product and application to the handoff. Stop on a missing, ambiguous or conflicting connection.

Read `AGENTS.md` and the [Content guide](../../../../process/content.md) in the verified team checkout, even when this skill runs from a plugin cache. Use the team context and the relevant format guidance there. Keep the draft, sources and working tree unchanged.

## Establish independence

Review the exact revision or supplied text. If you wrote it or can see its drafting conversation, assign this skill to a fresh reviewer. Use `fork_turns="none"` in Codex or a fresh subagent in Claude Code. Give them the audience, purpose, scope, draft, permitted source references and verified team handoff. Include entry points and adjacent pieces for a series. Omit your conclusions. A fresh reviewer performs the review directly.

If no independent reader is available, label any self-check and leave independent review pending. Supply a brief for a separate session. A changed draft needs a new verdict.

## Read twice

1. **Editorial.** Start at the reader’s entry point without the author’s explanation. Can you tell what you’ll learn and why each paragraph follows? Check grammar, syntax, pronoun references, tone, transitions and consistent terms. Flag missing prerequisites, unexplained names and anecdotes that interrupt the point even when every fact is true. Walk an entire series in order and from each advertised starting point. Try the activities and checks, looking for leaps, repetition, missing inputs or answers given away.
2. **Evidence.** Compare claims, dates, terminology, links, examples and promised outcomes with the applicable sources. Distinguish contradicted, unsupported and untested items. Check version, audience, permissions and brand requirements. Separate simulated results from observed ones. Record what you could actually inspect or try.

Use the Content guide’s collection checks. Read reference pages without their examples, trace a real task between pages, and compare each link’s promise with its destination. Check the product model, responsibilities, defaults and exceptions across the whole path. Flag missing context separately from a factual contradiction.

Report the revision, review independence and scope. Separate editorial findings from factual findings. Prioritize by reader impact. Give the location, problem, evidence and smallest useful correction for each. State what passed, remaining uncertainty and what needs rechecking. A clean fact check cannot clear a broken introduction. Review grants no authority to rewrite, approve or publish.
