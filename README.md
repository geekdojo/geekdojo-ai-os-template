# Geekdojo AI OS

A repository starter for teams using Codex or Claude Code to plan changes, test them and challenge the results in a fresh session. Humans approve plans, review changes and merge by default.

## See what a good test catches

From a trusted checkout with Python 3.10 or newer, run these commands one at a time.

```sh
python3 .ai-os/examples/expense.py --broken
python3 .ai-os/examples/expense.py
python3 .ai-os/schedule.py .ai-os/examples/queue.json
python3 .ai-os/verify.py
```

The first command **should fail**. A comma splits `Market, East` into two fields. The second uses a CSV writer and checks every value after parsing, including names with quotes and line breaks. Deleting the comma would keep three columns but lose the merchant's name.

The scheduler starts the export and empty-list tasks on paper. The import test must wait for a working export. The last command tests the starter itself. No project tests are configured yet.

## Put it to work

Follow [setup](.ai-os/setup.md) for a new private copy or the preview-first installer for an existing project. The bundle is repository-local. Open the root, choose a skill and supply a real brief. The first request can be as small as “inspect this project, propose verification commands and stop before changing files.”

| Task | Codex | Claude Code | What to expect |
| --- | --- | --- | --- |
| Connect the project | `$os-setup` | `/os-setup` | Inspect existing rules and CI, then propose the smallest patch |
| Work on a story or bug | `$dev-issue` | `/dev-issue` | Plan or reproduce, wait for approval, implement, then collect independent evidence |
| Manage related issues | `$dev-feature` | `/dev-feature` | Run separate sessions for independent work and hold conflicts |
| Manage several features | `$dev-epic` | `/dev-epic` | Route decisions to one session and keep the product releasable between features |

These are instructions for your assistant. They do not run a background service. Where session tools are unavailable, carry the supplied briefs and reports between separate sessions.

After setup, require `python3 .ai-os/verify.py --project` locally and in CI. Have a fresh non-author challenge the exact change. A skipped check or a new commit reopens review. The workflow has no publishing, deployment or merge steps.

## Find the working materials

- [Project rules](.ai-os/rules.md), [knowledge and backlog](.ai-os/knowledge/index.md) and [decision record](.ai-os/knowledge/decisions/template.md)
- [Work brief](.ai-os/templates/work.md), [test evidence and handoff](.ai-os/templates/record.md) and [fresh reviewer brief](.ai-os/templates/review.md)
- [Dependency scheduling](.ai-os/scheduling.md), [GitHub checks](.ai-os/checks.md) and [read-only CI workflow](.github/workflows/ai-os.yml)
- [Optional CI examples](.ai-os/recipes/README.md) for checking the decision index and proving a regression test can catch a known failure

## License

Geekdojo AI OS is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0). The existing-project installer places a copy in `.ai-os/LICENSE` and leaves your project's root license file untouched.
