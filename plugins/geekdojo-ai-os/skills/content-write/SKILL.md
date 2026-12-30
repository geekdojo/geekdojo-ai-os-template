---
name: content-write
description: Draft or revise reader-facing copy in the team’s voice, including technical documentation, tutorials, marketing pages, articles, email and scripts. Use for requested writing or edits. Use content-review for an editorial assessment.
---

# Write for this reader

In a connected session, run `python3 -I -B PROFILE/geekdojo-ai-os/resolve-v1.py HOST ORIGINAL_FOLDER` first. Use `CLAUDE_CONFIG_DIR` (default `~/.claude`) for `claude` or `CODEX_HOME` (default `~/.codex`) for `codex`. Match the installation, brain, revision, product and application to the handoff. Stop on a missing, ambiguous or conflicting connection.

Read `AGENTS.md` and the [Content guide](../../../../process/content.md) in the verified team checkout, even when this skill runs from a plugin cache. Use the team context and the relevant format guidance there. A question about wording calls for an answer. Start a draft or change text only on request.

## Draft or revise

Use the supplied brief or infer the audience, outcome and medium from the request. An in-chat draft needs no separate planning step. For file edits follow the destination’s approval rules. If the user wants a narrow edit, preserve their meaning, approved wording and surrounding material. Flag a larger problem separately.

Write the actual piece in the requested format. Keep internal notes and evidence outside the copy. For technical pages, read the opening as someone arriving from search. For a lesson, try the activity before revealing the answer. For a claim about results, trace it to evidence that applies to this audience and version. Cut or qualify anything the evidence cannot support.

For technical writing, apply the Content guide’s collection checks. Explain the task in the reader’s terms before using examples. Keep references usable without a tutorial. Show what each actor does, how to verify the result and where to go if it differs.

Read the draft through for language, transitions, undefined terms and broken promises. Check links, examples and actions where authorized. Separate what you verified from what still needs checking. Return the draft in chat unless a file change was requested and permitted. Report the exact scope of any edits.

This self-check does not count as independent review. If the user also requests review, pass this version to a fresh reader through [content-review](../content-review/SKILL.md). Stop before publication.
