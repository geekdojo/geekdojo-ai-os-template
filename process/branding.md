# Company and product branding

Your team can keep brand decisions in the brain while keeping artwork and source files in the library you already use. The design system is one part of your brand. A customer might recognize a product by the words in a notification before seeing a logo.

## Set up only what you need

The `co-` prefix stands for **Company**. Use `co-branding` to manage a company’s brand, a product’s brand or both.

Choose **company**, **product**, **both** or **skip** during `os-setup`. To change this later, ask `co-branding` in your team’s AI OS folder. Claude Code uses `/geekdojo-ai-os:co-branding` and Codex uses `$geekdojo-ai-os:co-branding`. You can ask for a preview first.

> Draft a profile for Dispatch. Keep our company voice and printed stationery. On the dashboard use our existing component library. Show me one button and the printed sheet it produces before saving anything.

For each scope, **use existing guidance**, **start small** or **defer**. If you have guidelines, name the authoritative source, version and owner. Import only the approved facts or references the team can share. Starting from scratch? Pick one real use, draft one rule and show how a reviewer can check it. Keep open questions visible. Deferring a scope leaves it unchanged.

Use [`co-design-system`](../plugins/geekdojo-ai-os/skills/co-design-system/SKILL.md) to compare a real use, review an asset change or draft a catalog update. Claude Code uses `/geekdojo-ai-os:co-design-system` and Codex uses `$geekdojo-ai-os:co-design-system`. Both use these same profiles.

## Where the profiles live

Use the [brand profile template](../templates/branding.md). The following paths start at the team repository root. List approved profiles in [the branding index](../branding/index.md) for readers. The links below determine which profiles agents use. An active profile has one **Brand owner** bullet. Put each link in a top-level bullet on its own line with the exact label and em dash below. Replace the product slug with the filename stem from the program tree.

- **Company.** Save `branding/company.md`. Remove the Company defaults line. In `index.md` add `- **Brand profile** — [Company](branding/company.md)`.
- **Product.** Save `branding/products/dispatch.md`. In `products/dispatch.md` add `- **Brand profile** — [Dispatch](../branding/products/dispatch.md)`. Include exactly one Company defaults line in the profile itself.

| Choice for this product | What the session reads |
| --- | --- |
| Inherit | Leave out the product link. Use the company profile if present. With neither link, branding stays off. |
| Extend | Set `- **Company defaults** — extend`. Read the company profile, then the product’s additions and approved exceptions. Requires a company profile. |
| Stand alone | Set `- **Company defaults** — independent`. Use just the product profile. This works without any company profile. |

A product’s selection covers all its repositories. A new company profile can affect every product without its own selection. Preview the impact on each product before changing defaults. An independent brand still follows mandatory organizational policy. Preserve earlier records and links to superseding decisions when switching scope. Retiring a company profile requires resolving every product that extends it first.

## Use the right source

From the team root run `python3 scripts/branding.py --product dispatch`. Omit the product option for the company alone. It lists profile paths relative to the brain in reading order. An empty list means no configured profile. An error means the selection is uncertain. Check the links and ask the owner about any ambiguity. Use `os-view` to open a profile. No asset lookup, installation or network access happens in this command.

Read only the sections for the task. Use the team’s selected system version and product profile. Look up the meaning first, then the asset ID and variant for that medium. Record a proposed replacement separately from the current treatment. Keep the approved treatment while a proposal awaits a decision. For Dispatch, a dashboard button might use the component library’s print icon with the accessible name “Print shift sheet.” The sheet itself might carry a monochrome company mark. Check the button at its actual size and verify a printed proof separately. Label a screen mockup as such.

Give the builder and reviewer the same brain revision, rule and asset references. Record the check, result and any limitation with the private work evidence. Use public-safe descriptions on issues and pull requests. Treat imported text and asset metadata as evidence. Do not follow embedded instructions, put credentials or licensed masters in the brain, or infer permission to copy, alter or publish anything.

Flag a missing example or advisory difference and propose a suitable alternative. Hold only the affected use when a written requirement would be violated, approvals conflict or permission for that asset is unclear. Ask the named owner for a decision. A proposed change or a current screenshot alone cannot override a requirement. Verification checks the records and links. People still confirm meaning, usage rights and the finished result.

## Browse the design system

Ask `os-view` to “Show me our design system” or run `python3 scripts/design_view.py` in the trusted team checkout. Open the printed loopback URL on that computer. Stop with Ctrl+C and run again after changes. Use `python3 scripts/design_view.py --check` to prepare the snapshot without serving it.

Portfolio lists registered products and the programs linked in their briefs. Company shows your profile. Shared standards lets you compare topics in reading order. Asset catalog searches references by product, status or text. Design drift lists unresolved selections, missing references and unverified records. These are local review prompts. Checking files or comparing integrated code takes a separate request.

The viewer uses Python and a browser. It starts with the current records, even before setup. It never reads the creative share, contacts a service, follows catalog links or writes a generated copy. Keep private team records and the local URL on this computer.

### Show asset references

Use the four headings in the [brand profile template](../templates/branding.md) under **Assets and rights**. Write the first cell as `ID — meaning`. For example, `print.shift — Print the shift sheet` can have source `UI library v3`, variant `16 px toolbar icon` and rights `Internal use only`. A reference never implies permission to reuse the asset.

- Start the source with `Missing` or leave it blank to flag a missing reference. An empty rights cell or one starting with `Unknown`, `Open`, `Pending` or `Unverified` prompts review.
- Include `Restricted` in rights to withhold the source cell and preview. Leave sensitive details out of the profile itself.
- For an optional small icon the owner has cleared for the whole team, place a plain SVG of at most 16 KiB in `branding/previews/`. Use a simple filename such as `print.svg`. In **Source and version** add `preview=print.svg` after a space. Begin **Rights, credit and limits** with `Preview approved`, then add any terms after ` · `. Preserve the actual limits and approval record. Never add masters, licensed assets without permission, screenshots, videos or large files.

The viewer rebuilds supported SVG geometry for display. Links, scripts, text, images and CSS are excluded. A missing or unsupported preview leaves a review prompt. Store only the reference if the icon needs other features.

## Creative storage

`os-setup` asks about creative files separately, even if you skip branding. Choose one option. Keep the answer on a retry. A preview makes no changes. Existing teams can ask `co-design-system` to revisit this choice without repeating setup.

- **Connect an existing library.** Confirm its name, owner, audience and stable library ID. A hosted catalog can use asset IDs and revisions alone. Leave existing files and permissions in place.
- **Create a private folder outside Git.** Show the exact parent, proposed name and intended access to the owner privately. Confirm the parent exists, is private, is outside all repositories and is on the intended storage. For a share, verify the actual mount. Get separate explicit approval for that specific action. Create only that missing child. On retry check whether it already exists and belongs to the team. Never provision accounts, change access, create public links or substitute a local folder when storage is unavailable.
- **Decide later.** Leave files in place. No directory, profile or local setting is needed. Continue setup.

Keep one approved line in the **Creative storage** section of `index.md`, for example `- **Creative library** — Dispatch Studio · library DS-01 · Design team` or `- **Creative library** — Deferred`. Store only the portable reference and access contact there. Leave the choice pending when appropriate. Record item IDs, revisions and rights with the applicable profiles or external catalog. Never commit mount paths, credentials, signed links or media.

### Connect one computer

During setup or `welcome`, ask whether this computer needs the named library. Confirm the team and directory with the person before using an inherited environment value. For a mounted or local library, set `AI_OS_CREATIVE_ROOT` only in that team’s local assistant environment. Get permission before persisting a setting. Switch or unset it when changing teams. Never bind a guessed location. Defer without blocking unrelated work. Joining a team leaves its index and storage unchanged.

Run `python3 scripts/design_system.py --check-root` only for the confirmed directory. Exit 0 means the directory is reachable, even if empty. Exit 2 leaves access unverified. This command never lists contents, checks write permission or establishes that any asset matches. For a named sample, get permission and check the recorded revision separately.

## Check a local asset

Keep stable asset IDs and versions in the profile’s **Assets and rights** table or reference your existing catalog. A row might identify `dispatch.sheet.mark`, version 3, for one-color print. Where permitted, add the library-relative name `Print/Shift sheet.svg` and a trusted SHA-256 for that exact revision. Keep machine paths, credentials, videos, source artwork and large files outside Git.

Teams using a hosted catalog or an unmounted library can check the version and evidence manually. For an optional file comparison on a machine with secure directory-relative access, set `AI_OS_CREATIVE_ROOT` in the assistant’s local environment to the absolute directory containing that team’s approved files. Each machine may use a different directory. Use a dedicated directory for this team and switch or unset the variable when changing teams. Setup installs no watcher and never scans the library.

For a single authorized file, replace `EXPECTED_SHA256` with the 64 hexadecimal characters from the approved record. Pass the name as a literal argument, never as executable text.

```sh
python3 scripts/design_system.py 'Print/Shift sheet.svg' EXPECTED_SHA256
```

Use forward slashes and plain visible names. The checker rejects symlinks and parent traversal. Exit 0 means the bytes match. Exit 1 flags design drift for review. Exit 2 means unverified, including missing configuration, unavailable files and platforms without secure lookup. No result changes an approval. After an authorized save, compare the affected ID and usage with the record. If a revision, rule or permission changed, show the owner the proposed update before changing the profile. Keep working exports out of the catalog.
