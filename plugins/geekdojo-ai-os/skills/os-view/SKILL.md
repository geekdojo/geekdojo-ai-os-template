---
name: os-view
description: Show the team's brain, a named page or a requested private issue handoff. Use for “view the brain”, “take a look at the wiki” or requests to find a product brief or decision. Read Markdown, open a local DocFX preview or show the interactive design system, product brand guides and asset catalog.
---

# View the brain

In a connected session, first run the assistant profile’s `geekdojo-ai-os/resolve-v1.py` with `python3 -I -B`, the host (`claude` or `codex`) and the session’s original folder. Use `CLAUDE_CONFIG_DIR` or `CODEX_HOME` (defaults `~/.claude` or `~/.codex`). Match the team, product and brain to the handoff. Stop on a conflict or missing connection. Follow [project routing](../../../../process/installations.md#connect) in the verified brain.

Use the trusted team AI OS folder, separate from the app. Confirm the resolved path with the owner if needed. Keep the plugin cache separate from the brain. This is a read-only request. Do not pull, edit, commit, audit, publish or install anything as part of viewing. Tell the reader the preview reflects this checkout.

For a request to see a specific issue handoff, use the [private record instructions](../../../../process/records.md) and the verified product's approved location. For a configured records clone use `python3 scripts/records.py 'REF' --product PRODUCT --records PATH` first. Link only authorized, requested Markdown files. Follow the [user update rule](../../../../process/rules.md#keep-drafts-out-of-user-updates). Summarize the story without disclosing or linking a draft or unverified PR. Keep them outside the brain and its DocFX site. Stop if access or identity is unclear.

For “show me our design system”, a visual brand guide or the interactive asset catalog, follow [Browse the design system](../../../../process/branding.md#browse-the-design-system). Run `python3 scripts/design_view.py` in the trusted team checkout as a background process the host can keep alive. Verify HTTP 200 on the exact printed loopback URL and its `data.json`. Return the local URL and how to stop this process. For a requested tab append `#company`, `#standards`, `#catalog` or `#health`. For a registered product append `#guide/product-SLUG` using the exact slug. Stop here. No setup, creative storage connection, audit, DocFX or preference change is needed. Keep missing or restricted sources visible. Never substitute sample data.

For brand guidance, run `python3 scripts/branding.py --product SLUG` with the registered product or omit the option for company guidance. Offer links to each returned profile in order. An empty list means no profile applies. Never create a profile during a lookup.

1. Start at `index.md`. If the user names a page, follow its link or find the matching program, product or numbered decision in this brain. Check the actual path. Offer the matches if ambiguous. Never invent a page or silently open a different one.
2. Run `python3 scripts/preferences.py` from the AI OS root. Follow `viewer`. A request for one view can override the team setting with `--mode markdown` or `--mode docfx`. Changing the team default is a separate owner decision. `driftAudit` never runs here.
3. Run `python3 scripts/view.py` for the home page. For an individual page pass one verified Markdown path relative to the team repository root, e.g. `python3 scripts/view.py products/dispatch.md`. Pass paths as literal arguments.

**Markdown.** Give the reader a clickable link to the returned file and its title. If they want the GitHub view, verify the team remote, branch and path and link the existing file in their repository. Mention local edits the remote won't show. No rendering tools are needed.

**DocFX.** Use the installed DocFX tool. Run the viewer as a background process your host can keep alive. It builds a fresh local copy with navigation and search. Wait for a successful build and verify HTTP 200 on the exact loopback URL it prints. Hand back that page link and say how to stop this preview. A busy port may change the URL. Stop only your own preview, never another service. For a refresh, build again and return the new verified URL.

If the tool is missing or the build fails, explain what happened and offer the same page with `--mode markdown`. Refer to `process/setup.md` for the optional dependency. Never claim a previous build is current. Do not expose a server outside localhost or upload the brain.
