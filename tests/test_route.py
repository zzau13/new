"""Check navigation offline. No Rust toolchain or experiment execution required."""
import subprocess
import sys
import unittest

import route
from run import SUITES


def lookup(*args):
    return subprocess.check_output(
        [sys.executable, "-B", str(route.ROOT / "route.py"), *args],
        cwd=route.ROOT / "docs", encoding="utf-8",
    )


class RouteTests(unittest.TestCase):
    def test_all_targets(self):
        self.assertIn("Checked", lookup("--check"))

    def test_missing_heading_is_reported(self):
        with self.assertRaisesRegex(ValueError, "missing heading"):
            route.target(route.ROOT / "AGENTS.md", "[Link](README.md#nonexistent-heading)")

    def test_selection_stays_within_one_section(self):
        case = lookup("inline", "case")
        self.assertIn("### Cross-crate inlining", case)
        self.assertNotIn("How should rustc identify a provider?", case)
        self.assertNotIn("## Decisions under review", case)

    def test_fenced_heading_is_part_of_template(self):
        template = lookup("workflow", "details")
        self.assertIn("### Descriptive question", template)
        self.assertIn("Observed result", template)
        self.assertNotIn("## After an experiment", template)

    def test_commands_and_logs_are_only_references(self):
        self.assertEqual(lookup("inline", "run").strip(),
                         "python3 -B experiments/per-monomorphization-probes/inline/run.py")
        self.assertEqual(lookup("inline", "log").strip(),
                         "experiments/per-monomorphization-probes/inline/results.txt")
        self.assertEqual(lookup("matrix", "log").strip(), "Pending")

    def test_source_search_is_bounded(self):
        lines = lookup("sources", "rust").splitlines()
        self.assertLessEqual(len(lines), 7)
        self.assertIn("more in docs/agents/sources.md", lines[-1])

    def test_experiment_coverage(self):
        _, topics = route.load_routes()
        suites, logs = set(), set()
        for index, row in topics.values():
            if "run" not in row:
                continue
            command = route.target(index, row["run"])
            for arg in command.split():
                if arg.endswith((".py", ".toml")):
                    self.assertTrue((route.ROOT / arg).is_file(), command)
            if "--suite " in command:
                suites.add(command.split("--suite ")[1])
            logs.add(route.target(index, row["log"]))
        self.assertEqual(suites, set(SUITES))
        for pattern in ("experiments/*/*results.txt", "experiments/*/*/*results.txt"):
            for path in route.ROOT.glob(pattern):
                if path.name in ("results.txt", "elf-results.txt", "current-results.txt"):
                    self.assertIn(path.relative_to(route.ROOT).as_posix(), logs)
