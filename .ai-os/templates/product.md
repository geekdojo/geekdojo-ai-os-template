# Product · {{FILL}}

## Customer and scope

- **Program and owner** — {{FILL}} Link the program brief using `../programs/<slug>.md` and name the person or role that accepts this product.
- **User outcome** — {{FILL}} Who needs to do what, and why? Give one example with invented data and an observable result.
- **Boundaries** — {{FILL}} What is included, excluded or reserved for later? What must keep working?
- **Product principles** — {{FILL}} What must every feature preserve? Explain why. Link relevant engineering rules, approved exceptions and numbered decisions using `../decisions/0001-<slug>.md`.

## Where work lives

- **Issue tracker** — {{FILL}} Use only the plain OWNER/REPO slug.
- **GitHub Project** — {{FILL}} Use only the base Project URL as shown in `.ai-os/boards.md`, or write Pending.
- **Priorities** — {{FILL}} Who prioritizes work? Where does the team check its current state?
- **Private evidence** — {{FILL}} Where can authorized reviewers find redacted plans, findings and test results?
- **Application repositories** — {{FILL}} Repeat the following section for each codebase. A story may live in a different repository from the code it changes.

### {{FILL}} · Application responsibility

- **Source** — {{FILL}} Application URL, default branch, repository owner and local instructions to read.
- **Customer path** — {{FILL}} Entry point, affected components, interfaces, permission boundaries and data flow.
- **Local checks** — {{FILL}} Runtime, prerequisites, working directory and exact commands. How can the reviewer tell the right tests ran?
- **Continuous integration** — {{FILL}} Required job names, providers, triggers and the revision they verify. Identify any external services or exclusive resources.
- **Delivery and recovery** — {{FILL}} Who can merge, accept and release? Which actions publish or deploy? How can the team disable or reverse a change and prove the earlier behavior still works?

## Open questions

{{FILL}} What needs a decision before work can start? Mark unverified commands, missing repositories and untested environments explicitly. Link the authoritative instructions as soon as they exist.
