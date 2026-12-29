"""Check the application's named GitHub requirements for an open PR. Read only."""

import argparse
import json
import re
import subprocess
import sys
from urllib.parse import quote

SHA = r"[0-9a-f]{40}"
# Allow for gh's credential lock, token exchange and the request itself.
GH_TIMEOUT_SECONDS = 210


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def get(endpoint, *, pages=False):
    cmd = ["gh", "api", "--hostname", "github.com", "--method", "GET"]
    if pages:
        cmd += ["--paginate", "--slurp"]
    return json.loads(subprocess.check_output([*cmd, endpoint], stderr=subprocess.DEVNULL, timeout=GH_TIMEOUT_SECONDS))


def rows(pages, key):
    items = [item for page in pages for item in page[key]]
    require(pages and all(p["total_count"] == len(items) for p in pages)
            and len({i["id"] for i in items}) == len(items), f"Incomplete or changing {key}")
    return items


def open_pr(opts, repo):
    pr = get(f"{repo}/pulls/{opts.pr}")
    require(pr["number"] == opts.pr and pr["state"] == "open" and pr["merged"] is False,
            "PR must still be open")
    require(pr.get("draft") is opts.draft,
            "Expected a confirmed draft for internal work" if opts.draft
            else "PR readiness unconfirmed. Keep the handoff internal")
    require(pr["head"]["sha"] == opts.head, "PR head has moved")
    base = pr["base"]
    require(base["repo"]["full_name"].lower() == opts.repo.lower()
            and base["ref"] == opts.base_ref and base["sha"] == opts.base,
            "PR target changed or its base is stale")
    return pr


def snapshot(opts, repo):
    pr = open_pr(opts, repo)
    ref = get(f"{repo}/git/ref/heads/{quote(opts.base_ref, safe='')}")
    require(ref["ref"] == f"refs/heads/{opts.base_ref}" and ref["object"]["sha"] == opts.base,
            "Target branch has moved")
    merge = pr["merge_commit_sha"]
    require(pr["mergeable"] is True and merge and re.fullmatch(SHA, merge),
            "GitHub has no clean test merge yet")
    return merge


def evidence(repo, sha):
    """Read every result, but let the application choose which ones must pass."""
    commit = f"{repo}/commits/{sha}"
    # GitHub limits the commit endpoint to the latest 1,000 suites.
    require(get(f"{commit}/check-suites?per_page=1")["total_count"] <= 1000,
            "Too many suites to verify by commit")
    runs = rows(get(f"{commit}/check-runs?filter=latest&per_page=100", pages=True), "check_runs")
    for run in runs:
        require(run["head_sha"] == sha, f"Stale check on {sha}: {run['name']!r}")
        outcome = run["conclusion"] if run["status"] == "completed" else run["status"]
        if outcome != "success":
            print(f"Reported on {sha}: {run['name']!r} ({run['app']['slug']}): {outcome!r}")
    combined = get(f"{commit}/status?per_page=100", pages=True)
    statuses = rows(combined, "statuses")
    states = {s["state"] for s in statuses}
    if states & {"error", "failure"}:
        aggregate = "failure"
    elif not states or "pending" in states:
        aggregate = "pending"
    else:
        aggregate = "success"
    require(all(p["sha"] == sha and p["state"] == aggregate for p in combined),
            f"Inconsistent commit status on {sha}")
    for status in statuses:
        if status["state"] != "success":
            print(f"Reported on {sha}: {status['context']!r} (commit status): {status['state']!r}")
    return runs, statuses


def action(opts, runs, name, event):
    # A push and a pull_request may use the same job name. Select by event
    # before testing outcomes, so a second failing candidate can't disappear.
    matches = []
    for job in runs:
        if job["name"] != name or job["app"]["slug"] != "github-actions":
            continue
        link = re.fullmatch(r"https://github\.com/([^/]+/[^/]+)/actions/runs/(\d+)/job/\d+",
                            job["details_url"])
        require(link and link[1].lower() == opts.repo.lower(), f"Unknown Actions run for {name!r}")
        run = get(f"repos/{opts.repo}/actions/runs/{link[2]}")
        if run["event"] == event:
            matches.append((job, run))
    require(len(matches) == 1, f"Missing or ambiguous {event} job: {name!r}")
    job, run = matches[0]
    require(job["status"] == "completed" and job["conclusion"] == "success"
            and run["head_sha"] == opts.head and run["check_suite_id"] == job["check_suite"]["id"]
            and run["status"] == "completed" and run["conclusion"] == "success",
            f"No successful {event} run at the current head for {name!r}")
    if event == "pull_request":
        require(any(p["number"] == opts.pr and p["base"]["sha"] == opts.base
                    and p["head"]["sha"] == opts.head for p in run["pull_requests"]),
                f"Run for {name!r} does not verify this PR and revision")
    attempt = run.get("run_attempt")
    known = type(attempt) is int and attempt > 0
    print(f"{name!r} ({event}, attempt {attempt if known else 'unknown'}) from {run['path']!r} "
          f"at {job['details_url']}")
    if known and attempt > 1:
        print(f"  Workflow passed on attempt {attempt}. Review earlier attempts under the repository's CI policy.")


def verify(opts):
    require(re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", opts.repo)
            and opts.repo.split("/")[1] not in (".", "..") and opts.pr > 0,
            "Supply OWNER/REPO and a positive PR number")
    require(re.fullmatch(SHA, opts.head) and re.fullmatch(SHA, opts.base),
            "Use full lowercase current commit IDs")
    names = opts.expect + opts.expect_push + opts.expect_status
    repo = f"repos/{opts.repo}"
    if opts.before_push is not None:
        require(not names, "Run the before-push check separately from CI verification")
        head = open_pr(opts, repo)["head"]
        require(opts.before_push.strip() and head["ref"] == opts.before_push
                and head["repo"]["full_name"].lower() == opts.repo.lower(),
                "Expected the same source repository and branch before push")
        print("Confirmed open branch before push. No CI or handoff checks performed.")
        return
    require(names and all(name.strip() for name in names),
            "Name at least one required job or status from the application's CI policy")
    merge = snapshot(opts, repo)
    parents = get(f"{repo}/git/commits/{merge}")["parents"]
    require([p["sha"] for p in parents] == [opts.base, opts.head], "Stale test merge")
    runs, statuses = evidence(repo, opts.head)
    for event, jobs in (("pull_request", opts.expect), ("push", opts.expect_push)):
        for name in jobs:
            action(opts, runs, name, event)
    for name in opts.expect_status:
        matched = [status for status in statuses if status["context"] == name]
        require(len(matched) == 1 and matched[0]["state"] == "success",
                f"Missing, ambiguous or unsuccessful commit status: {name!r}")
        print(f"{name!r} (commit status) passed at {opts.head}")
    evidence(repo, merge)
    require(snapshot(opts, repo) == merge, "Test merge changed while reading checks")
    if opts.draft:
        print("Named checks passed for internal review only. Keep the draft out of user updates.")
        return
    print(f"Named checks passed for {opts.repo}#{opts.pr} head {opts.head} base {opts.base} "
          f"test merge {merge}. Verify any remaining repository requirements separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, metavar="OWNER/REPO")
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--head", required=True, help="Current head SHA")
    parser.add_argument("--base", required=True, help="Current target branch tip SHA")
    parser.add_argument("--base-ref", default="main")
    parser.add_argument("--draft", action="store_true",
                        help="Require a draft for internal work. Otherwise require a non-draft PR.")
    parser.add_argument("--before-push", metavar="BRANCH",
                        help="Only check the open PR and existing remote branch before another push. No CI check.")
    parser.add_argument("--expect", action="append", default=[], help="Expected Actions PR job")
    parser.add_argument("--expect-push", action="append", default=[], help="Expected Actions push job")
    parser.add_argument("--expect-status", action="append", default=[], help="Expected commit status")
    try:
        verify(parser.parse_args())
    except subprocess.TimeoutExpired:
        sys.exit(f"Hold for verification: GitHub CLI timed out after {GH_TIMEOUT_SECONDS} seconds. "
                 "Check your connection and run gh auth status privately before repeating the check.")
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError) as err:
        sys.exit(f"Hold for verification: {err}")


if __name__ == "__main__":
    main()
