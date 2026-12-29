# Choose when the agent stops for you

Pick the amount of oversight that fits this work. A team can keep a payment service at Implement and use Delegate for its reporting tool for years. The dots show how much work you delegate. They say nothing about how experienced the team is.

| Preset | Concurrent story agents by default | What you do | What the agents do |
| --- | --- | --- | --- |
| ●○○○○ Assist | 0 | Decide on each suggestion and make the changes yourself. | Explain the problem and propose changes. Leave the application untouched. |
| ●●○○○ Implement | 1 | Approve the plan, review the code before commit, authorize any push or PR and integrate the change. | Edit and test the code, then bring you the diff. |
| ●●●○○ Deliver | 2 | Approve the plan, review the PR and merge it. | Implement, test, commit, push and open the PR within the approved plan. |
| ●●●●○ Delegate | 4 | Approve the story plan and decide exceptions. | Take the approved change through review and integration where the repository allows it. |
| ●●●●● Direct | Automatic | Choose priorities and approve a feature or epic plan. Approve standalone stories individually. | Coordinate the covered stories and integrate within that scope. Return for a decision if it changes. |

The starter proposes **Deliver**. Ask the owner to choose during setup. A successful run never increases autonomy. Every preset respects mandatory organization and repository policy. Agent-built changes still need [independent review](rules.md#choose-how-much-review-a-change-needs) and the application's checks. Humans keep acceptance, releases, publication and production decisions, even when merging would trigger them.

**You only receive a pull request once it’s out of draft.** This applies at every level. While agents work, you can still get a progress update, approve an approach or review a diff. [See when a PR is ready](checks.md#from-draft-to-handoff).

## What you hear first

Try the same request at five settings. “Let Jo save her own copy of Maya’s dashboard.” Jo runs South depot. Maya runs North. These excerpts show how the conversation opens. An actual approval request also identifies the plan version, review size and reason, and the human checkpoints for that target.

| Setting | How the conversation might start |
| --- | --- |
| Assist | “A copy lets Jo switch to South without changing Maya’s view. A live link would follow Maya. I’d copy the filters, then reopen both dashboards to see which depot each shows. Want to walk through that test?” |
| Implement | “I’d give Jo a new view with its own filters. I’ll check the name again on Save and try to overwrite it from a second window. May I make the change and show you the diff before I commit?” |
| Deliver | “Jo can save South while Maya keeps North. I’ll check both views and try a duplicate name. Approve this plan? I’ll bring you the reviewed change to merge.” |
| Delegate | “Jo gets a copy she can change independently. Later edits by Maya won’t follow. If the name is taken, I recommend asking Jo for another name so she keeps both views. Approve that plan?” |
| Direct | “Jo needs her own settings for tomorrow’s shift. Live updates would serve supervisors who watch the same queue. I recommend starting with independent copies. Should we approve that feature and leave live updates for later?” |

Ask for more or less detail at any time. Try “Show me the case that could still lose Jo’s work” or “Just tell me what you need me to decide.” The agent keeps the same plan, checks and approval requirements. A short answer can still flag a serious risk.

## Brief the owner

Use the resolved `Owner briefing` guidance for plans, updates and handoffs. Write to the person deciding. Open with what changes for a specific user, what the proposal leaves out and any decision due now. Recommend a course of action and explain the tradeoff when there's a real choice. If work is already covered, report what can proceed and what would bring it back. Never manufacture a question.

- **Assist** explains how it works, an alternative and a check the person can try. Give advice only when a human owns implementation, whatever the dots say.
- **Implement** walks through the approach, affected code, failure cases and checks. Make the pre-commit review explicit.
- **Deliver** gives the outcome and the most important engineering and test details. Say what the owner will review and integrate.
- **Delegate** uses up to three short paragraphs by default. Lead with the outcome, boundary and recommendation. Bring back exceptions that require a decision.
- **Direct** puts the customer priority and the smallest useful feature or epic first. Explain what can wait. Within approved scope, group updates and escalate decisions once. Standalone stories and explicit story gates still require their own plan approval.

Show the dots, effective preset, source, shared limit and human stops compactly at the start. State applicable exceptions. Keep real approvals and material risks visible even when asked to be brief. A request for detail never changes authority. Preserve the [full numbered plan](../templates/plan.md) and evidence in the private record for agent-built work. When asked, walk through the plan or tests in the conversation. [Keep drafts private](rules.md#keep-drafts-out-of-user-updates) even in a detailed answer.

On handoff, distinguish what was proposed, what was actually verified and what remains untested. Use the same level of detail unless the owner asks otherwise. A child gives its manager the full private handoff and flags the exact human decision. The manager briefs the owner once and preserves stricter stops on each child.

## Choose how many stories run together

Every feature in a product shares one limit. A bug fix takes one story slot. Apply per-issue settings to bugs in the same `stories` map. With Deliver, if a story agent is already working on the API, only one more can start across the product. Feature and epic managers do not use story slots. All sessions still count against the assistant's own limits. **Automatic** lets the [scheduler](scheduling.md) use available capacity for independent work. Even with room for four agents, two stories that both change the same contract may need to run in sequence.

By default the limit follows the product's preset, inherited from the organization unless the product has its own preset. To set a different pace without changing approvals, ask for a positive whole number of story agents or `automatic`. Set `concurrency` on the organization for a default across products or on one product to replace it. That explicit choice survives preset changes. Remove the product override to inherit the organization setting. With neither override, the preset applies again.

Repository and story settings still govern each assignment. They cannot add another pool of agents. When a product uses Assist, humans make every change across its repositories, even if a repository specifies Direct. An Assist target or a human implementation requirement always prevents dispatch for that work. Check each target and every applicable exception before scheduling.

## Change oversight in conversation

> Use Delegate for Dispatch and run at most three stories at once. I want a human to review database migrations and handle any merge that changes sign-in. Keep the API at Implement. For story 12 on the team backlog, let me review the PR and merge it myself.

Show the owner which decisions will change, where they apply and any mandatory limits. Only make a change the responsible owner has approved. Record the decision with its scope in the brain, edit [autonomy.json](../.ai-os/autonomy.json), run the checks below and follow [the brain update procedure](rules.md#keep-the-brain-current). Never infer approval from a PR, an issue, a passing check or an agent's assessment.

For example, an approved change could leave the team's settings like this.

```json
{
  "organization": {"level": "Deliver"},
  "products": {
    "dispatch": {
      "level": "Delegate",
      "concurrency": 3,
      "exceptions": {
        "Database migrations": ["review"],
        "Sign-in changes": ["merge"]
      }
    }
  },
  "repositories": {
    "example/api": {"level": "Implement"}
  },
  "stories": {
    "example/team#12": {"level": "Deliver"}
  }
}
```

The organization sets the default. A product can choose a different preset, including when the organization suggests Assist. An application repository can override a product's preset only if that product allows agents to implement changes. A story can **only add oversight**. Its level caps delegation and combines the human checkpoints of both presets. In the example, the web app uses Delegate, story 12 in the web app uses Deliver and the same story in the API needs both human review before commit and human review of the PR. Another story starts with its own inherited settings. Retire the temporary entry when that story ends.

Use the product brief's filename stem and full GitHub names. `repositories` refers to the code destination. `stories` uses the GitHub repository that holds the issue, which can be different. Check both against the product map. A policy entry cannot register a repository.

At any scope add `"require": ["merge"]` to reserve every merge there for a human, or use `exceptions` for named conditions. Both apply across more specific scopes. Add as many of these human checkpoints as needed.

| Checkpoint | Human responsibility |
| --- | --- |
| `plan` | Approve a separate story plan even under Direct. |
| `implementation` | Make the changes yourself. The agent can only advise. |
| `commit` | Review the code before commit and authorize any push or PR. |
| `review` | Review the proposed change before integration, alongside independent review. |
| `merge` | Integrate the change yourself. |
| `validation` | Demonstrate the result in the intended environment. This is separate from acceptance. |

## Check a specific story

Run from the AI OS checkout. The first command checks the settings file. The second shows who does what for one target. Omit the target options to preview the organization default, or give just `--product dispatch` to preview the product.

```sh
python3 scripts/autonomy.py --check
python3 scripts/autonomy.py --product dispatch --repo example/web --issue 'example/team#12'
```

1. Use the confirmed identifiers for each target. Show the dots, preset, source, shared story limit and actual human stops before work starts. Repeat when the scope, settings or target changes.
2. Read each listed condition against the plan and the diff. The command cannot inspect the application. Repeat the command with `--exception 'Database migrations'` for a matching condition, once per match. If applicability is unclear, ask the owner before proceeding.
3. Only use `--parent-approved` after confirming the owner approved a feature or epic plan that explicitly covers this exact story, target and scope. Record that evidence in the handoff. A parent link alone proves nothing. Outside that scope, get story plan approval.
4. Check the repository's own rules and protections before acting. Follow all required human stops. A printout cannot grant permissions, change branch policy or authorize publication.
