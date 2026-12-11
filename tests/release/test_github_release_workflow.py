from __future__ import annotations

import re
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).parents[2]
FEATURE_PATH = REPO_ROOT / "tests" / "release" / "features" / "github-release.feature"


class GitHubReleaseWorkflowTests(unittest.TestCase):
    def test_release_feature_has_stable_scenarios(self) -> None:
        feature = FEATURE_PATH.read_text(encoding="utf-8")
        self.assertIn("Feature: GitHub release automation", feature)
        scenario_ids = re.findall(r"Scenario: \[(BDD-[A-Z0-9-]+)\]", feature)
        self.assertEqual(
            scenario_ids,
            [
                "BDD-RELEASE-001",
                "BDD-RELEASE-002",
                "BDD-RELEASE-003",
                "BDD-RELEASE-004",
            ],
        )
        self.assertIn("@manual", feature)

    def test_public_release_uses_the_selected_mit_license(self) -> None:
        license_text = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
        for required in (
            "MIT License",
            "Copyright (c) 2026 dennis8499",
            'THE SOFTWARE IS PROVIDED "AS IS"',
        ):
            with self.subTest(required=required):
                self.assertIn(required, license_text)


if __name__ == "__main__":
    unittest.main()
