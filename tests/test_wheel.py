"""The wheel holds no module spec, and holds the templates and every skill file.

The specs (``<module>.md`` beside each module) are for the people who work
on the package, not for its users (decision 14). A skill folder
(``sphinxcontrib/matlab/skills/<skill>/``) is package data that ``scmd
skills`` copies out, Markdown files and scripts alike. The test builds a
wheel of a copy of the package with a skill folder added beside the shipped
ones, which holds a file in a folder of its own. The five default templates
of ``scmd apidoc`` and the five templates of the docs folder that ``scmd
quickstart`` writes are package data too: the commands read them from the
installed package.
"""

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = "sphinxcontrib/matlab/skills/a-skill"
SKILL_FILES = {
    f"{SKILL}/SKILL.md",
    f"{SKILL}/references/notes.md",
    f"{SKILL}/scripts/check.py",
}
TEMPLATES = {
    f"sphinxcontrib/matlab/apidoc/templates/{name}.rst.jinja"
    for name in ("namespace", "folder", "object", "sidecar", "root")
} | {
    f"sphinxcontrib/matlab/quickstart/templates/{name}.jinja"
    for name in ("conf.py", "index.rst", "Makefile", "make.bat", "BUILDING_DOCS.md")
}
BUILD_WHEEL = (
    "import sys; from setuptools import build_meta; build_meta.build_wheel(sys.argv[1])"
)


def test_the_wheel_leaves_out_the_specs_and_keeps_the_templates_and_skill_files(
    tmp_path,
):
    source = tmp_path / "source"
    shutil.copytree(
        ROOT / "sphinxcontrib",
        source / "sphinxcontrib",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    for name in ("pyproject.toml", "README.rst", "LICENSE"):
        shutil.copyfile(ROOT / name, source / name)
    for name in SKILL_FILES:
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        (source / name).write_text("A file of the skill.\n", encoding="utf-8")
    # The copy is not a git checkout, so setuptools_scm is given a version.
    environment = {**os.environ, "SETUPTOOLS_SCM_PRETEND_VERSION": "1.0.0"}

    built = subprocess.run(
        [sys.executable, "-c", BUILD_WHEEL, str(tmp_path / "dist")],
        cwd=source,
        env=environment,
        capture_output=True,
        text=True,
    )
    assert built.returncode == 0, built.stdout + built.stderr

    (wheel,) = (tmp_path / "dist").glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
    skill_files = {
        path.relative_to(source).as_posix()
        for path in (source / SKILL).parent.glob("*/**/*")
        if path.is_file()
    }
    specs = {
        path.relative_to(source).as_posix()
        for path in (source / "sphinxcontrib").rglob("*.md")
    } - skill_files
    assert "sphinxcontrib/matlab/package_version.md" in specs
    assert "sphinxcontrib/matlab/skills/command.md" in specs
    assert names & specs == set()
    assert skill_files > SKILL_FILES
    assert names >= skill_files
    assert {
        "sphinxcontrib/matlab/skills/setting-up-a-project/SKILL.md",
        "sphinxcontrib/matlab/skills/setting-up-a-project/scripts/group_warnings.py",
        "sphinxcontrib/matlab/skills/migrating-from-0x/SKILL.md",
        "sphinxcontrib/matlab/skills/migrating-from-0x/scripts/compare_inventories.py",
        "sphinxcontrib/matlab/skills/migrating-from-0x/scripts/find_help_before_declaration.py",
        "sphinxcontrib/matlab/skills/migrating-from-0x/scripts/group_warnings.py",
        "sphinxcontrib/matlab/skills/migrating-from-0x/scripts/rewrite_pages.py",
    } <= names
    assert names >= TEMPLATES
    assert "sphinxcontrib/matlab/package_version.py" in names
    assert "sphinxcontrib/matlab/filetypes/m/parser.py" in names
    assert "sphinxcontrib/matlab/filetypes/m/parser.md" in specs
    assert "sphinxcontrib/matlab/quickstart/write.md" in specs
