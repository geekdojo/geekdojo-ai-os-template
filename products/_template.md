# Product · {{FILL}}

## Customer and scope

- **Program and owner** — {{FILL}} Link the program brief using `../programs/<slug>.md` and name the person or role that accepts this product.
- **User outcome** — {{FILL}} Who needs to do what, and why? Give one example with invented data and an observable result.
- **Boundaries** — {{FILL}} What is included, excluded or reserved for later? What must keep working?
- **Product principles** — {{FILL}} What must every feature preserve? Explain why. Link relevant engineering rules and approved exceptions.
- **Decisions** — Link choices naming this product using `../decisions/0001-<slug>.md`. Check its program for shared choices. If none apply, write “No decisions yet” or omit this line.

If the product has its own branding, add its Brand profile link above using the instructions in `process/branding.md`. Otherwise the company defaults apply where present. Remove this note in the working copy.

## Where work lives

- **Issue tracker** — {{FILL}} Write only the default issue repository's OWNER/REPO slug. It resolves references such as `#12`. For each extra issues-only repository add a separate `- **Issue repository** — OWNER/REPO` line.
- **GitHub Project** — {{FILL}} Use only the base Project URL as shown in `process/boards.md`, or write Pending.
- **Priorities** — {{FILL}} Who prioritizes work? Where does the team check its current state?
- **Private evidence** — {{FILL}} Where can authorized reviewers find redacted plans, findings and test results?
- **Development records** — {{FILL}} Optional private records repository. Use only its OWNER/REPO slug. Remove this line if using an existing evidence location instead.
- **Application repositories** — {{FILL}} Repeat the following section for each codebase. A story may live in a different repository from the code it changes.

### {{FILL}} · Application responsibility

- **Source** — {{FILL}} Start with https://github.com/OWNER/REPO followed by a space, default branch, repository owner and local instructions. This also registers the repository for issue references.
- **Customer path** — {{FILL}} Entry point, affected components, interfaces, permission boundaries and data flow.
- **Local checks** — {{FILL}} Runtime, prerequisites, working directory and exact commands. How can the reviewer tell the right tests ran?
- **Continuous integration** — {{FILL}} Link the repository's own CI policy and the checks that show it passed on each commit. Identify any external services or exclusive resources.
- **Delivery and recovery** — {{FILL}} Who can merge, accept and release? Which actions publish or deploy? How can the team disable or reverse a change and prove the earlier behavior still works?

## Open questions

{{FILL}} What needs a decision before work can start? Mark unverified commands, missing repositories and untested environments explicitly. Link the authoritative instructions as soon as they exist.
