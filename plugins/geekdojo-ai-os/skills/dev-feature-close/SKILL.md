---
name: dev-feature-close
description: On explicit owner request, close out a feature by checking its child issues and combined validation. Also used inside an authorized epic closeout. Leave GitHub closure to the owner.
---

# Close out a feature

Follow [manual closeout](../../../../process/closeout.md) in the trusted team AI OS root. Require an explicit owner request for this scope or a verified parent closeout that includes it. A request to check readiness is read-only. Never trigger from a completed development session, a merge, a passing test or the autonomy level.

For a top-level request, run `python3 scripts/closeout.py feature 'REF' --product PRODUCT`. When called within a parent closeout, reuse its inventory. Return findings to the parent without cleanup or additional prompts.

For every verified child, run the inspection portion of [dev-issue-close](../dev-issue-close/SKILL.md) against the shared inventory. Handle non-code outcomes on their own evidence. Apply the [feature checks](../../../../process/closeout.md#feature-and-epic-checks) to the integrated result. A clean list of children cannot establish that they work together. If later work invalidated a story, name the regression and retain the requested scope for fixes.

Only the top-level closeout performs the [second pass](../../../../process/closeout.md#handoff-and-safe-cleanup) after the entire requested scope has been checked. Report holds and stop when evidence or ownership is uncertain. Never merge, close GitHub issues, grant acceptance, archive a session or release from this skill.
