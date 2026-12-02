"""Keep workflow definitions and private activities under their declared owners."""

import ast
import unittest
from importlib.util import resolve_name
from pathlib import Path

import iaqf

_PACKAGE = Path(iaqf.__file__).parent
_WORKFLOWS = _PACKAGE / "workflow"


def imported_names(path: Path, tree: ast.Module):
    """Resolve both absolute and relative imports for a production module."""
    package = ".".join(("iaqf", *path.parent.relative_to(_PACKAGE).parts))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (entry.name for entry in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = resolve_name("." * node.level + (node.module or ""), package)
            yield from (f"{module}.{entry.name}" for entry in node.names)


class WorkflowLayoutTests(unittest.TestCase):
    """Catch activities drifting back into shared folders or other workflows."""

    def test_one_workflow_per_folder_and_one_activity_per_file(self) -> None:
        """Every owner has its own definition, package and concrete activity files."""
        owners = set()
        for path in _WORKFLOWS.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            workflows = [
                node
                for node in tree.body
                if isinstance(node, ast.ClassDef) and node.name.endswith("Workflow")
            ]
            if not workflows:
                continue
            with self.subTest(definition=path):
                self.assertEqual(len(workflows), 1)
                owner = path.parent
                self.assertEqual(path.name, owner.name + "_workflow.py")
                self.assertTrue((owner / "__init__.py").is_file())
                activities = owner / "activities"
                self.assertTrue((activities / "__init__.py").is_file())
                init = ast.parse(
                    (activities / "__init__.py").read_text(encoding="utf-8")
                )
                self.assertFalse(
                    any(
                        isinstance(
                            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                        )
                        for node in init.body
                    ),
                    "Define activities in their own files.",
                )
                files = sorted(
                    p for p in activities.glob("*.py") if p.name != "__init__.py"
                )
                self.assertTrue(files, f"{owner.name} has no private activities")
                for activity in files:
                    self.assertTrue(activity.stem.endswith("_activity"), activity)
                    definitions = [
                        node.name
                        for node in ast.parse(activity.read_text(encoding="utf-8")).body
                        if isinstance(
                            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                        )
                    ]
                    self.assertEqual(
                        definitions, [activity.stem.removesuffix("_activity")], activity
                    )
                owners.add(owner)
        self.assertTrue(owners)
        self.assertSetEqual(
            owners, {p.parent for p in _WORKFLOWS.rglob("activities") if p.is_dir()}
        )

    def test_production_modules_only_import_their_own_private_activities(self) -> None:
        """Other workflows and shared library modules must use the public workflow API."""
        unused = {
            ".".join(("iaqf", *p.relative_to(_PACKAGE).with_suffix("").parts))
            for p in _WORKFLOWS.rglob("*_activity.py")
        }
        for path in _PACKAGE.rglob("*.py"):
            caller = ".".join(
                ("iaqf", *path.relative_to(_PACKAGE).with_suffix("").parts)
            )
            for name in imported_names(
                path, ast.parse(path.read_text(encoding="utf-8"))
            ):
                parts = name.split(".")
                if parts[:2] == ["iaqf", "workflow"] and "activities" in parts:
                    owner = ".".join(parts[: parts.index("activities")])
                    self.assertTrue(
                        caller.startswith(owner + "."), f"{caller} imported {name}"
                    )
                    if path.parent.name != "activities":
                        unused.discard(name)
                        unused.discard(name.rpartition(".")[0])
        self.assertFalse(
            unused, f"Activity files never imported by their workflow: {sorted(unused)}"
        )
