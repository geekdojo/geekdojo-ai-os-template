"""Collect GitHub CI evidence for an open PR. Never approve, merge or write."""

import argparse
import json
import re
import subprocess
import sys
from urllib.parse import quote

SHA = r"[0-9a-f]{40}"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def get(endpoint, *, pages=False):
    cmd = ["gh", "api", "--hostname", "github.com", "--method", "GET"]
    if pages:
        cmd += ["--paginate", "--slurp"]
    return json.loads(subprocess.check_output([*cmd, endpoint], timeout=60))


def rows(pages, key):
    items = [item for page in pages for item in page[key]]
    require(pages and all(p["total_count"] == len(items) for p in pages)
            and len({i["id"] for i in items}) == len(items), f"Incomplete or changing {key}")
    return items


def snapshot(opts, repo):
    pr = get(f"{repo}/pulls/{opts.pr}")
    require(pr["number"] == opts.pr and pr["state"] == "open" and pr["merged"] is False,
            "PR must still be open")
    require(pr["head"]["sha"] == opts.head, "Review is stale at the PR head")
    base = pr["base"]
    require(base["repo"]["full_name"].lower() == opts.repo.lower()
            and base["ref"] == opts.base_ref and base["sha"] == opts.base,
            "PR target changed or its base is stale")
    ref = get(f"{repo}/git/ref/heads/{quote(opts.base_ref, safe='')}")
    require(ref["ref"] == f"refs/heads/{opts.base_ref}" and ref["object"]["sha"] == opts.base,
            "Target branch has moved")
    merge = pr["merge_commit_sha"]
    require(pr["mergeable"] is True and merge and re.fullmatch(SHA, merge),
            "GitHub has no clean test merge yet")
    return merge


def evidence(repo, sha):
    commit = f"{repo}/commits/{sha}"
    # GitHub limits the commit endpoint to the latest 1,000 suites.
    require(get(f"{commit}/check-suites?per_page=1")["total_count"] <= 1000,
            "Too many suites to verify by commit")
    runs = rows(get(f"{commit}/check-runs?filter=latest&per_page=100", pages=True), "check_runs")
    for run in runs:
        require(run["head_sha"] == sha and run["status"] == "completed"
                and run["conclusion"] == "success", f"Check needs attention on {sha}: {run['name']!r}")
    combined = get(f"{commit}/status?per_page=100", pages=True)
    statuses = rows(combined, "statuses")
    # GitHub returns 'pending' for zero legacy statuses, even on checks-only projects.
    state = "success" if statuses else "pending"
    require(all(p["sha"] == sha and p["state"] == state for p in combined)
            and all(s["state"] == "success" for s in statuses), f"Unclear or failing status on {sha}")
    return runs, statuses


def verify(opts):
    require(re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", opts.repo)
            and opts.repo.split("/")[1] not in (".", "..") and opts.pr > 0,
            "Supply OWNER/REPO and a positive PR number")
    require(re.fullmatch(SHA, opts.head) and re.fullmatch(SHA, opts.base),
            "Use full lowercase reviewed commit IDs")
    repo = f"repos/{opts.repo}"
    merge = snapshot(opts, repo)
    parents = get(f"{repo}/git/commits/{merge}")["parents"]
    require([p["sha"] for p in parents] == [opts.base, opts.head], "Stale test merge")
    runs, statuses = evidence(repo, opts.head)
    for name in opts.expect:
        jobs = [job for job in runs if job["name"] == name and job["app"]["slug"] == "github-actions"]
        require(len(jobs) == 1 and name.strip(), f"Missing or ambiguous Actions job: {name!r}")
        job = jobs[0]
        link = re.fullmatch(r"https://github\.com/[^/]+/[^/]+/actions/runs/(\d+)/job/\d+",
                            job["details_url"])
        require(link, f"Unknown Actions run for {name!r}")
        run = get(f"{repo}/actions/runs/{link[1]}")
        require(run["event"] == "pull_request" and run["head_sha"] == opts.head
                and run["check_suite_id"] == job["check_suite"]["id"]
                and run["status"] == "completed" and run["conclusion"] == "success"
                and any(p["number"] == opts.pr and p["base"]["sha"] == opts.base
                        and p["head"]["sha"] == opts.head for p in run["pull_requests"]),
                f"No successful run for this PR and revision: {name!r}")
        print(f"{name!r} from {run['path']!r} at {job['details_url']}")
    require(set(opts.expect_status) <= {s["context"] for s in statuses}, "Missing commit status")
    evidence(repo, merge)
    require(snapshot(opts, repo) == merge, "Test merge changed while reading checks")
    print(f"CI snapshot green for {opts.repo}#{opts.pr} head {opts.head} base {opts.base} "
          f"test merge {merge}. Review and merge decisions remain separate.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, metavar="OWNER/REPO")
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--head", required=True, help="Reviewed head SHA")
    parser.add_argument("--base", required=True, help="Reviewed target branch tip SHA")
    parser.add_argument("--base-ref", default="main")
    parser.add_argument("--expect", action="append", required=True, help="Expected Actions PR job")
    parser.add_argument("--expect-status", action="append", default=[], help="Expected commit status")
    try:
        verify(parser.parse_args())
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError) as err:
        sys.exit(f"Hold for verification: {err}")


if __name__ == "__main__":
    main()
