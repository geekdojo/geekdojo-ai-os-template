"""Resolve decisions in a disposable brain. No app checkout, account or GitHub access needed."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from itertools import product
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import autonomy


def policy(level="Deliver"):
    return {"organization": {"level": level}, "products": {}, "repositories": {}, "stories": {}}


CHANGE = ("dispatch", "example/web", "example/backlog#12")


def briefing(report):
    line, = [line for line in report.splitlines() if line.startswith("Owner briefing · ")]
    return line.lower()


class AutonomyTests(unittest.TestCase):
    def test_briefing_emphasizes_the_owner_role_at_each_level(self):
        for level, focus in (("Assist", "advice only"), ("Implement", "diff"),
                             ("Deliver", "key test"), ("Delegate", "tradeoff"),
                             ("Direct", "priorities")):
            with self.subTest(level=level):
                guide = briefing(autonomy.describe(policy(level), *CHANGE))
                for concept in ("users", "exclusions", "recommend", focus):
                    self.assertIn(concept, guide)
                if level != "Direct":
                    self.assertEqual(guide, briefing(autonomy.describe(policy(level), *CHANGE, parent_approved=True)))

    def test_briefing_respects_scope_and_human_implementation_overrides(self):
        config = policy("Direct")
        config["organization"]["concurrency"] = 4
        config["repositories"][CHANGE[1]] = {"level": "Delegate"}
        config["stories"][CHANGE[2]] = {"exceptions": {"Manual": ["implementation"]}}
        self.assertEqual(briefing(autonomy.describe(config, *CHANGE)),
                         briefing(autonomy.describe(policy("Delegate"), *CHANGE)))
        with patch.dict(config["stories"][CHANGE[2]], level="Implement"):
            self.assertEqual(briefing(autonomy.describe(config, *CHANGE)),
                             briefing(autonomy.describe(policy("Implement"), *CHANGE)))
        del config["repositories"][CHANGE[1]]
        manual = autonomy.describe(config, *CHANGE, parent_approved=True, exceptions=["Manual"])
        self.assertEqual(briefing(manual), briefing(autonomy.describe(policy("Assist"), *CHANGE)))

    def test_direct_briefing_distinguishes_coverage_from_mandatory_stops(self):
        config = policy("Direct")
        config["organization"]["exceptions"] = {"Separate plan": ["plan"], "Human merge": ["merge"]}
        self.assertIn("feature or epic", briefing(autonomy.describe(config, *CHANGE[:2])))
        standalone = briefing(autonomy.describe(config, *CHANGE))
        self.assertIn("story plan approval", standalone)
        covered = autonomy.describe(config, *CHANGE, parent_approved=True, exceptions=["Human merge"])
        self.assertIn("approved scope", briefing(covered))
        self.assertNotIn("story plan approval", briefing(covered))
        self.assertIn("A human integrates", covered)
        separate = autonomy.describe(config, *CHANGE, parent_approved=True, exceptions=["Separate plan"])
        self.assertEqual(briefing(separate), standalone)

    def test_story_defaults_and_all_product_repo_story_combinations(self):
        defaults = {"Assist": 0, "Implement": 1, "Deliver": 2, "Delegate": 4, "Direct": "automatic"}
        for preset, expected in defaults.items():
            config = policy(preset)
            self.assertEqual(autonomy.story_limit(config), expected)
            self.assertIn(f"Concurrent story agents · {expected} ·", autonomy.describe(config))
        choices = [None, *defaults]
        for org, app, repo, story in product(defaults, choices, choices, choices):
            config = policy(org)
            for kind, key, level in zip(("products", "repositories", "stories"), CHANGE, (app, repo, story)):
                if level:
                    config[kind][key] = {"level": level}
            shared = defaults[app or org]
            expected = 0 if "Assist" in (repo, story) else shared
            self.assertEqual(autonomy.story_limit(config, *CHANGE), expected, config)
            self.assertIn(f"Concurrent story agents · {expected} ·", autonomy.describe(config, *CHANGE), config)

    def test_shared_limit_survives_preset_changes_until_owner_removes_it(self):
        config = policy("Implement")
        config["organization"]["concurrency"] = 3
        config["products"]["Dispatch"] = {"level": "Direct"}
        config["repositories"]["Example/Web"] = {"level": "Deliver"}
        self.assertEqual(autonomy.story_limit(config, *CHANGE), 3)
        self.assertIn("3 · organization override", autonomy.describe(config, *CHANGE))
        config["products"]["Dispatch"]["concurrency"] = 1
        for app in ("example/web", "example/api"):
            self.assertEqual(autonomy.story_limit(config, "dispatch", app), 1)
        self.assertEqual(autonomy.story_limit(config, "another"), 3)
        config["products"]["Dispatch"] = {"concurrency": "automatic"}
        self.assertEqual(autonomy.story_limit(config, *CHANGE), "automatic")
        self.assertIn("automatic · dispatch override", autonomy.describe(config, *CHANGE))
        self.assertIn("Human code review before commit", autonomy.describe(config, "dispatch"))
        del config["products"]["Dispatch"]
        del config["organization"]["concurrency"]
        self.assertEqual(autonomy.story_limit(config, *CHANGE), 1)

    def test_human_target_still_shows_shared_limit_for_other_stories(self):
        config = policy("Direct")
        config["repositories"][CHANGE[1]] = {"level": "Assist"}
        report = autonomy.describe(config, *CHANGE)
        self.assertIn("Concurrent story agents · 0 · human implementation", report)
        self.assertIn("this target", report)
        self.assertIn("other eligible stories · automatic · Direct preset", report)
        self.assertEqual(autonomy.story_limit(config, *CHANGE), 0)

        config["repositories"].clear()
        config["organization"]["concurrency"] = 5
        config["stories"][CHANGE[2]] = {"require": ["implementation"]}
        report = autonomy.describe(config, *CHANGE)
        self.assertIn("other eligible stories · 5 · organization override", report)
        self.assertEqual(autonomy.story_limit(config, *CHANGE), 0)

        config["stories"].clear()
        config["products"]["dispatch"] = {"concurrency": 3, "exceptions": {"Manual": ["implementation"]}}
        report = autonomy.describe(config, *CHANGE, exceptions=["Manual"])
        self.assertIn("other eligible stories · 3 · dispatch override", report)
        self.assertEqual(autonomy.story_limit(config, *CHANGE, exceptions=["Manual"]), 0)
        self.assertEqual(autonomy.story_limit(config, *CHANGE), 3)
        self.assertNotIn("other eligible stories", autonomy.describe(config, *CHANGE))

    def test_product_wide_human_work_never_advertises_spare_capacity(self):
        for block in ({"level": "Assist"}, {"require": ["implementation"]}):
            for scope in ("organization", "product"):
                with self.subTest(scope=scope, block=block):
                    config = policy("Direct")
                    config["organization"]["concurrency"] = 4
                    if scope == "organization":
                        config["organization"].update(block)
                    else:
                        config["products"]["dispatch"] = block
                    config["repositories"][CHANGE[1]] = {"level": "Direct"}
                    report = autonomy.describe(config, *CHANGE)
                    self.assertIn("Concurrent story agents · 0 · human implementation", report)
                    self.assertNotIn("other eligible stories", report)
                    self.assertEqual(autonomy.story_limit(config, "dispatch"), 0)

    def test_overrides_never_authorize_human_work(self):
        config = policy("Direct")
        config["organization"]["concurrency"] = 4
        config["products"]["dispatch"] = {"concurrency": "automatic"}
        config["stories"][CHANGE[2]] = {"exceptions": {"Manual": ["implementation"]}}
        self.assertEqual(autonomy.story_limit(config, *CHANGE), "automatic")
        self.assertEqual(autonomy.story_limit(config, *CHANGE, exceptions=["Manual"]), 0)
        with self.assertRaisesRegex(ValueError, "unknown exception"):
            autonomy.story_limit(config, *CHANGE, exceptions=["Typo"])
        for kind, key in zip(("products", "repositories", "stories"), CHANGE):
            for gate in ({"level": "Assist"}, {"require": ["implementation"]}):
                with self.subTest(kind=kind, gate=gate):
                    with patch.dict(config[kind], {key: config[kind].get(key, {}) | gate}):
                        self.assertEqual(autonomy.story_limit(config, *CHANGE), 0)
                        self.assertIn("Do not launch", autonomy.describe(config, *CHANGE))
        config["organization"]["require"] = ["implementation"]
        self.assertEqual(autonomy.story_limit(config, *CHANGE), 0)

    def test_invalid_limits_fail_even_outside_the_target_scope(self):
        for bad in (None, True, False, 0, -1, 1.0, "2", "auto", [], {}):
            config = policy()
            config["products"]["other"] = {"concurrency": bad}
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "positive integer"):
                autonomy.story_limit(config, *CHANGE)
        for kind, key in zip(("repositories", "stories"), CHANGE[1:]):
            config = policy()
            config[kind][key] = {"concurrency": 3}
            with self.assertRaisesRegex(ValueError, "organization or product"):
                autonomy.story_limit(config)
        with self.assertRaisesRegex(ValueError, "name the product"):
            autonomy.story_limit(policy(), repo=CHANGE[1])

    def test_integration_and_plan_stops_across_all_preset_combinations(self):
        levels = ["Assist", "Implement", "Deliver", "Delegate", "Direct"]
        choices = [None, *levels]
        for org, app, repo, story, parent in product(levels, choices, choices, choices, [False, True]):
            config = policy(org)
            for kind, key, level in zip(("products", "repositories", "stories"), CHANGE, (app, repo, story)):
                if level:
                    config[kind][key] = {"level": level}
            inherited = "Assist" if (app or org) == "Assist" else repo or app or org
            rank = min(levels.index(inherited), levels.index(story or inherited))
            report = autonomy.describe(config, *CHANGE, parent_approved=parent)
            self.assertEqual(report.count("●"), rank + 1, config)
            self.assertEqual("Stay inside" in report, parent and rank == 4, config)
            self.assertEqual("An agent may integrate" in report, rank >= 3, config)
            self.assertEqual("Humans edit" in report, rank == 0, config)

    def test_product_assist_blocks_repository_escalation_and_explicit_product_override_works(self):
        config = policy("Direct")
        config["products"]["dispatch"] = {"level": "Assist", "concurrency": "automatic"}
        config["repositories"][CHANGE[1]] = {"level": "Direct"}
        report = autonomy.describe(config, *CHANGE, parent_approved=True)
        self.assertTrue(report.startswith("●○○○○ Assist · from dispatch"))
        self.assertIn("Concurrent story agents · 0", report)
        self.assertIn("Humans edit", report)
        self.assertNotIn("Agents implement", report)
        self.assertNotIn("An agent may integrate", report)

        config["organization"]["level"] = "Assist"
        config["products"]["dispatch"] = {"level": "Delegate"}
        self.assertEqual(autonomy.story_limit(config, *CHANGE), 4)
        self.assertIn("Agents implement", autonomy.describe(config, *CHANGE))

    def test_presets_and_plan_boundary(self):
        for level, dots, expected in (
            ("Assist", "●○○○○", ("suggest changes only", "Humans edit")),
            ("Implement", "●●○○○", ("review before commit", "permission for any push or PR", "A human integrates")),
            ("Deliver", "●●●○○", ("covers commit", "human review before integration", "A human integrates")),
            ("Delegate", "●●●●○", ("independent agent", "An agent may integrate")),
            ("Direct", "●●●●●", ("approved feature or epic", "An agent may integrate")),
        ):
            with self.subTest(level=level):
                report = autonomy.describe(policy(level), *CHANGE)
                self.assertTrue(report.startswith(f"{dots} {level} · from organization"))
                self.assertIn("Owner approves the story plan", report)
                self.assertIn("Humans retain acceptance, releases, publication and production", report)
                for text in expected:
                    self.assertIn(text, report)
                covered = autonomy.describe(policy(level), *CHANGE, parent_approved=True)
                self.assertEqual("Stay inside" in covered, level == "Direct")

    def test_inherit_each_scope_without_relaxing_mandatory_gates(self):
        config = policy()
        config["organization"]["require"] = ["validation"]
        config["products"]["dispatch"] = {"level": "Delegate", "require": ["review"]}
        config["repositories"]["Example/WEB"] = {"level": "Direct"}
        config["stories"]["Example/Backlog#12"] = {"require": ["plan", "merge"]}
        self.assertIn("Deliver", autonomy.describe(config))
        self.assertIn("Delegate · from dispatch", autonomy.describe(config, "dispatch"))
        here = autonomy.describe(config, *CHANGE, parent_approved=True)
        self.assertIn("Direct · from Example/WEB", here)
        self.assertIn("Owner approves the story plan", here)
        self.assertIn("human review before integration", here)
        self.assertIn("A human integrates", here)
        self.assertIn("A human validates", here)
        for other in ("example/backlog#123", "example/web#12"):
            report = autonomy.describe(config, *CHANGE[:2], other, parent_approved=True)
            self.assertIn("Stay inside", report)
            self.assertIn("An agent may integrate", report)
            self.assertIn("A human validates", report)

    def test_temporary_cap_never_increases_authority_or_removes_a_gate(self):
        for cap, effective in (("Implement", "Implement"), ("Direct", "Deliver")):
            config = policy()
            config["stories"][CHANGE[2]] = {"level": cap}
            report = autonomy.describe(config, *CHANGE, parent_approved=True)
            self.assertIn(effective, report)
            self.assertIn("human review before integration", report)
            self.assertIn("A human integrates", report)
            self.assertIn("Owner approves the story plan", report)
            self.assertEqual("review before commit" in report, cap == "Implement")
            self.assertTrue(autonomy.describe(config, *CHANGE[:2]).startswith("●●●○○ Deliver"))

        config = policy("Implement")
        config["stories"][CHANGE[2]] = {"level": "Deliver"}
        report = autonomy.describe(config, *CHANGE)
        self.assertIn("Implement", report)
        self.assertIn("review before commit", report)
        self.assertIn("human review before integration", report)

    def test_conditions_add_across_scopes_and_unknown_names_stop(self):
        config = policy("Delegate")
        config["organization"]["exceptions"] = {"Database migrations": ["review"]}
        config["repositories"][CHANGE[1]] = {
            "exceptions": {"Database migrations": ["validation"], "Authentication": ["merge"]}}
        report = autonomy.describe(config, *CHANGE)
        self.assertIn("If applicable · Database migrations", report)
        self.assertIn("If applicable · Authentication", report)
        applied = autonomy.describe(config, *CHANGE, exceptions=["Database migrations", "Authentication"])
        self.assertIn("Applied · Database migrations", applied)
        self.assertIn("human review before integration", applied)
        self.assertIn("A human integrates", applied)
        self.assertIn("A human validates", applied)
        with self.assertRaisesRegex(ValueError, "unknown exception"):
            autonomy.describe(config, "dispatch", exceptions=["Authentication"])

    def test_invalid_scopes_and_inputs(self):
        invalid = {"level": "Anything"}
        for bad in (None, {}, [], policy() | {"unknown": {}}, policy([]), policy(None),
                    policy() | {"organization": {"require": ["plan"]}},
                    policy() | {"repositories": {"example/web": invalid}},
                    policy() | {"stories": {"example/web#12": {"approvals": ["review"]}}},
                    policy() | {"stories": {"example/web#12": {"require": []}}},
                    policy() | {"stories": {"example/web#12": {"require": ["merge", "merge"]}}},
                    policy() | {"stories": {"example/web#12": {"require": ["automatic"]}}},
                    policy() | {"stories": {"example/web#12": {"exceptions": {"\n": ["plan"]}}}},
                    policy() | {"repositories": {"example/web": {"level": "Direct"}, "EXAMPLE/Web": {"level": "Assist"}}}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                autonomy.validate(bad)
        with self.assertRaisesRegex(ValueError, "indexed product"):
            autonomy.validate(policy() | {"products": {"missing": {"level": "Assist"}}}, {"dispatch": ""})
        for values in ((None, CHANGE[1]), ("../app",), ("dispatch", "example/."), ("app", None, CHANGE[2]),
                       ("app", "repo"), ("app", "example/repo#2")):
            with self.subTest(values=values), self.assertRaises(ValueError):
                autonomy.describe(policy(), *values)
        for bad in ("#12", "repo#12", "org/..#1", "example/web#0", "example/web#012", "example/web#Ⅲ",
                    "https://github.com/org/repo/issues/1"):
            with self.subTest(story=bad), self.assertRaises(ValueError):
                autonomy.describe(policy(), *CHANGE[:2], bad)
        with self.assertRaisesRegex(ValueError, "covered story"):
            autonomy.describe(policy("Direct"), *CHANGE[:2], parent_approved=True)

    def test_read_only_command_and_redirects(self):
        def run(*args, ok=True):
            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(autonomy.main(list(args)), 0 if ok else 1)
            self.assertEqual((err if ok else out).getvalue(), "")
            return (out if ok else err).getvalue()

        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder).resolve()
            path = home / ".ai-os/autonomy.json"
            path.parent.mkdir(parents=True)
            with patch.object(autonomy, "__file__", str(home / "scripts/autonomy.py")):
                run(ok=False)
                path.write_text('{"organization":{}, "organization":{}}', encoding="utf-8")
                self.assertIn("duplicate JSON key", run("--check", ok=False))
                with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                    autonomy.load_policy()
                path.write_text(json.dumps(policy() | {"organization": {"level": "Assist", "concurrency": 0}}))
                with self.assertRaisesRegex(ValueError, "positive integer"):
                    autonomy.load_policy()
                original = json.dumps(policy("Direct"))
                path.write_text(original, encoding="utf-8")
                self.assertEqual(autonomy.story_limit(autonomy.load_policy()), "automatic")
                checked = run("--check")
                self.assertIn("valid", checked)
                self.assertNotIn("Owner briefing", checked)
                run("--check", "--product", "dispatch", ok=False)
                self.assertIn("Stay inside", run("--product", CHANGE[0], "--repo", CHANGE[1],
                                                  "--issue", CHANGE[2], "--parent-approved"))
                self.assertEqual(path.read_text(encoding="utf-8"), original)
                target = path.rename(home / "elsewhere.json")
                path.symlink_to(target)
                run(ok=False)
                with self.assertRaisesRegex(ValueError, "redirected"):
                    autonomy.load_policy()
