# Engineering principles

Record standards that apply across products. Put a product's specific constraints in its product brief. A reviewer should be able to cite a rule and show a concrete way a change could violate it.

## Add a principle

Use one level-three heading per agreed rule. Start it with a stable ID, for example `### TEST-01 Check saved values`. Replace the prompts with your decisions.

### {{FILL}}

- **Scope and owner** — {{FILL}} Which code or contracts does this cover? Who approved it and when?
- **Rule** — {{FILL}} What must a builder do?
- **Reason** — {{FILL}} What failure or customer harm does it prevent?
- **Review** — {{FILL}} Which code path, test or observation would reveal a violation?
- **Exceptions** — Link any [approved departures](standard-exceptions.md) that apply.

## Worked example

*Illustration only. Decide whether to adopt it during setup.*

**TEST-01 · Check what the user gets back.** When a feature saves a user's settings, reopen the result through the product and compare the values that matter. A successful save can leave the wrong filter in place. Have a reviewer change one saved value in a disposable test and confirm the check fails for that reason.

Start with the few principles you can explain and test today. Good first topics include data ownership, compatible changes, error handling, permission checks and recovery.
