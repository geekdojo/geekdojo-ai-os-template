"""Show who does what for one change. Read the brain without granting or changing permissions."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
import subprocess

sys.dont_write_bytecode = True

# Human checkpoints in addition to owner acceptance, release and production decisions.
PRESETS = {
    "Assist": {"plan", "implementation", "commit", "review", "merge", "validation"},
    "Implement": {"plan", "commit", "merge"},
    "Deliver": {"plan", "review", "merge"},
    "Delegate": {"plan"},
    "Direct": set(),  # The owner still approves the parent plan or the standalone story.
}
LEVELS = list(PRESETS)
STORY_LIMITS = {"Assist": 0, "Implement": 1, "Deliver": 2, "Delegate": 4, "Direct": "automatic"}
GATES = PRESETS["Assist"]
REPO = r"[A-Za-z0-9][A-Za-z0-9-]*/(?!\.{1,2}(?:#|$))[A-Za-z0-9_.-]+"
SCOPE = {
    "products": r"[A-Za-z0-9][A-Za-z0-9_-]*",
    "repositories": REPO,
    "stories": REPO + r"#[1-9][0-9]*",
}


def gates(names, where):
    if (not isinstance(names, list) or not names
            or not all(isinstance(n, str) and n in GATES for n in names)
            or len(names) != len(set(names))):
        raise ValueError(f"{where} needs a nonempty list of distinct gates from {', '.join(sorted(GATES))}")


def check_scope(scope, where, *, shared=False):
    if not isinstance(scope, dict) or not scope or scope.keys() - {"level", "require", "exceptions", "concurrency"}:
        raise ValueError(f"{where} needs a valid autonomy setting")
    if "concurrency" in scope:
        if not shared:
            raise ValueError("set concurrency on the organization or product only")
        limit = scope["concurrency"]
        if limit != "automatic" and (type(limit) is not int or limit < 1):
            raise ValueError(f"{where} concurrency must be a positive integer or 'automatic'")
    if "level" in scope and scope["level"] not in LEVELS:
        raise ValueError(f"{where} needs one of {', '.join(LEVELS)}")
    if "require" in scope:
        gates(scope["require"], where)
    if "exceptions" in scope:
        conditions = scope["exceptions"]
        if not isinstance(conditions, dict) or not conditions:
            raise ValueError(f"{where} exceptions need named conditions")
        for name, required in conditions.items():
            if not isinstance(name, str) or not name.isprintable() or name != name.strip() or not name:
                raise ValueError(f"{where} needs a plain condition name")
            gates(required, where)


def validate(policy, products=None):
    """Check all scopes, including ones outside the current story."""
    if not isinstance(policy, dict) or policy.keys() != {"organization", *SCOPE}:
        raise ValueError("autonomy.json needs organization, products, repositories and stories")
    check_scope(policy["organization"], "organization", shared=True)
    if "level" not in policy["organization"]:
        raise ValueError("set the organization level")
    for kind, pattern in SCOPE.items():
        mapping = policy[kind]
        if not isinstance(mapping, dict):
            raise ValueError(f"expected an object for {kind}")
        seen = set()
        for key, scope in mapping.items():
            if not isinstance(key, str) or not re.fullmatch(pattern, key) or key.lower() in seen:
                raise ValueError(f"invalid or duplicate key in {kind}")
            seen.add(key.lower())
            check_scope(scope, key, shared=kind == "products")
    if products is not None and policy["products"].keys() - set(products):
        raise ValueError("each autonomy product must match an indexed product slug")


def load_policy():
    """Read the whole checked-out policy. Never follow a redirect into an application."""
    from schedule import unique_object

    script = Path(__file__).absolute()
    path = script.parents[1].resolve() / ".ai-os/autonomy.json"
    if script.is_symlink() or path.resolve() != path or not path.is_file():
        raise ValueError("missing or redirected policy")
    policy = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    validate(policy)
    return policy


@dataclass(frozen=True)
class _Decision:
    level: str
    source: str
    names: list[str]
    required: set[str]
    conditions: dict[str, set[str]]
    limit: int | str
    limit_source: str


def _resolve(policy, product, repo, issue, exceptions):
    validate(policy)
    if (repo is not None and product is None) or (issue is not None and repo is None):
        raise ValueError("name the product before the repository and both before the story")

    organization = policy["organization"]
    product_scope = {}
    scopes = [("organization", "organization", organization)]
    for kind, key in (("products", product), ("repositories", repo), ("stories", issue)):
        if key is None:
            continue
        if not re.fullmatch(SCOPE[kind], key):
            raise ValueError(f"invalid identifier for {kind}")
        for name, scope in policy[kind].items():
            if name.lower() == key.lower():
                scopes.append((kind, name, scope))
                if kind == "products":
                    product_scope = scope

    # Only the organization and product set a pool. A repo or story can reserve
    # the work for a human, but cannot give itself a new pool of workers.
    product_level = product_scope.get("level", organization["level"])
    limit, origin = STORY_LIMITS[product_level], f"{product_level} preset"
    if product_level != "Assist":
        if "concurrency" in product_scope:
            limit, origin = product_scope["concurrency"], f"{product} override"
        elif "concurrency" in organization:
            limit, origin = organization["concurrency"], "organization override"
    required, conditions = set(), {}
    source, level = "organization", organization["level"]
    for kind, name, scope in scopes:
        if "level" in scope:
            chosen = scope["level"]
            if kind == "stories":
                # A story can only cap autonomy. Keep every inherited human stop.
                required.update(PRESETS[level], PRESETS[chosen])
                if LEVELS.index(chosen) < LEVELS.index(level):
                    level, source = chosen, name
            elif kind != "repositories" or product_level != "Assist":
                # Product Assist reserves implementation for humans across every repo.
                level, source = chosen, name
        required.update(scope.get("require", []))
        for condition, extra in scope.get("exceptions", {}).items():
            conditions.setdefault(condition, set()).update(extra)

    if set(exceptions) - conditions.keys():
        raise ValueError("unknown exception. Use the exact condition listed for this change")
    required.update(PRESETS[level])
    for condition in exceptions:
        required.update(conditions[condition])

    if "implementation" in required:
        limit, origin = 0, "human implementation"
    return _Decision(level, source, [name for _, name, _ in scopes], required, conditions, limit, origin)


def story_limit(policy, product=None, repo=None, issue=None, exceptions=()):
    """Return the shared story limit, 'automatic' or zero when agents cannot start."""
    return _resolve(policy, product, repo, issue, exceptions).limit


def _owner_briefing(decision, issue, covered):
    """Guide the conversation without changing the resolved human checkpoints."""
    if "implementation" in decision.required:
        focus = "Give advice only. Walk through the options and a check the owner can run."
    elif decision.level == "Implement":
        focus = "Explain the edits, tests and diff the owner will review before commit."
    elif decision.level == "Deliver":
        focus = "Summarize the approach, the key test and what to look for at review."
    elif decision.level == "Delegate":
        focus = "Use up to three short paragraphs on the behavior, tradeoff and decision."
    else:
        focus = "Compare customer priorities across features. "
        if covered:
            focus += "Cite the approved scope. Raise only new decisions or required stops."
        elif issue:
            focus += "Cite separate story plan approval or ask for it if missing."
        else:
            focus += "Identify the feature or epic plan and any proposed starts."
    return ("Owner briefing · Lead with what changes for users and any important exclusions. "
            f"{focus} When the owner needs to choose, recommend an option and explain why.")


def describe(policy, product=None, repo=None, issue=None, parent_approved=False, exceptions=()):
    if parent_approved and issue is None:
        raise ValueError("--parent-approved needs a covered story")
    decision = _resolve(policy, product, repo, issue, exceptions)
    required, conditions = decision.required, decision.conditions
    count = LEVELS.index(decision.level) + 1
    lines = [f"{'●' * count}{'○' * (len(LEVELS) - count)} {decision.level} · from {decision.source}"]
    target = " · ".join(key for key in (product, repo, issue) if key)
    lines.append(target if issue else f"Preview · {target or 'organization'}")
    lines.append("Rules applied · " + ", ".join(decision.names))
    lines.append(f"Concurrent story agents · {decision.limit} · {decision.limit_source}")
    if decision.limit:
        lines.append("All features in the product share this limit. Dependencies and available capacity still apply.")
    else:
        lines.append("Do not launch story agents for this target.")
        if product:
            # Resolve the pool exactly as the dispatcher does, without this target's restrictions.
            shared = _resolve(policy, product, None, None, ())
            if shared.limit:
                lines.append(f"Shared product limit for other eligible stories · {shared.limit} · {shared.limit_source}")
    if conditions:
        lines.append("Before acting, apply every matching condition with --exception. If uncertain, ask the owner.")
        for condition, extra in conditions.items():
            status = "Applied" if condition in exceptions else "If applicable"
            lines.append(f"  {status} · {condition} · human checkpoints ({', '.join(sorted(extra))})")
    covered = parent_approved and "plan" not in required
    if covered:
        lines.append("Stay inside the feature or epic plan the owner approved. Ask about any new scope.")
    elif "plan" in required:
        lines.append("Owner approves the story plan before work begins.")
    else:
        lines.append("Owner approves the story plan unless an approved feature or epic plan already covers it.")
    if "implementation" in required:
        lines.append("Agents suggest changes only. Humans edit, commit, review, integrate and validate.")
    else:
        lines.append("Agents implement and test within the approved plan.")
        lines.append("Human code review before commit. Get permission for any push or PR."
                     if "commit" in required else "The approved plan covers commit, push and opening a PR.")
        lines.append("Independent review plus human review before integration."
                     if "review" in required else "An independent agent reviews the change.")
        lines.append("A human integrates the change." if "merge" in required
                     else "An agent may integrate after all required checks and approvals.")
        lines.append("A human validates the result." if "validation" in required
                     else "Agents may validate the result, including in a feature or epic batch.")
    lines.append("Honor organization and repository rules. Humans retain acceptance, releases, publication and production.")
    lines.append(_owner_briefing(decision, issue, covered))
    return "\n".join(lines)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--check", action="store_true", help="validate the entire policy only")
    cli.add_argument("--product", help="product brief slug")
    cli.add_argument("--repo", help="target application OWNER/REPO")
    cli.add_argument("--issue", help="canonical story OWNER/REPO#NUMBER")
    cli.add_argument("--parent-approved", action="store_true", help="the owner approved this story in the parent plan")
    cli.add_argument("--exception", action="append", default=[], help="an applicable named condition, repeat as needed")
    args = cli.parse_args(argv)
    try:
        policy = load_policy()
        if args.check:
            if any(v is not None for v in (args.product, args.repo, args.issue)) or args.parent_approved or args.exception:
                raise ValueError("run --check on its own")
            print("Autonomy settings are valid.")
        else:
            report = describe(policy, args.product, args.repo, args.issue, args.parent_approved, args.exception)
            root = Path(__file__).resolve().parents[1]
            if (root / ".claude-plugin/marketplace.json").exists():
                from company_plugin import marketplace, STARTER
                market = marketplace(root)
                if market != STARTER:
                    from session import checkout
                    _, team = checkout(root)
                    print(" · ".join(part for part in (team["repo"], args.product, args.repo, market) if part))
            print(report)
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Check .ai-os/autonomy.json and the request. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
