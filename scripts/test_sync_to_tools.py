"""Exercise local sync with a copied script and a synthetic home."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import pytest


SCRIPT = Path(__file__).with_name("sync-to-tools.sh")


@pytest.mark.parametrize("source", ["missing", "file", "empty"])
@pytest.mark.parametrize("dry_run", [False, True])
def test_sync_source_availability(source, dry_run):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        scripts = root / "checkout" / "scripts"
        scripts.mkdir(parents=True)
        shutil.copyfile(SCRIPT, scripts / SCRIPT.name)
        skills = scripts.parent / "plugins" / "whetstone" / "skills"
        skills.parent.mkdir(parents=True)
        if source == "file":
            skills.write_text("not a directory")
        elif source == "empty":
            skills.mkdir()

        home = root / "home"
        codex = home / ".codex"
        fake_bin = root / "bin"
        fake_bin.mkdir()
        probe = root / "codex-probed"
        helper = root / "helper-called"
        (fake_bin / "codex").write_text(
            '#!/bin/sh\ntouch "$PROBE"\nprintf \'%s\\n\' '
            '\'{"installed":[{"pluginId":"whetstone@whetstone","installed":true,"enabled":true}]}\'\n'
        )
        (fake_bin / "codex").chmod(0o755)
        (scripts / "configure-codex-skill-sources.py").write_text(
            'import os\nfrom pathlib import Path\nPath(os.environ["HELPER"]).touch()\n'
        )

        links = []
        for parent in (home / ".agents", home / ".kilocode", codex):
            dest = parent / "skills"
            dest.mkdir(parents=True)
            link = dest / "ia-retired"
            link.symlink_to(skills / link.name)
            links.append(link)
            (dest / "unowned").write_text("preserve")
        result = subprocess.run(
            ["bash", str(scripts / SCRIPT.name), *(["--dry-run"] if dry_run else [])],
            env={**os.environ, "HOME": str(home), "CODEX_HOME": str(codex),
                 "PATH": str(fake_bin) + os.pathsep + os.environ["PATH"],
                 "PROBE": str(probe), "HELPER": str(helper)},
            capture_output=True, text=True, timeout=10,
        )
        if source != "empty":
            assert result.returncode == 1, result
            assert f"Skills source directory is missing or not a directory: {skills}" in result.stderr
            assert "Synced" not in result.stdout
            assert not probe.exists()
            assert not helper.exists()
        else:
            assert result.returncode == 0, result
            assert "Synced 0 skills to 2 tools: +0 -3 =0" in result.stdout
            assert probe.is_file()
            assert helper.is_file()

        for link in links:
            assert link.is_symlink() == (source != "empty" or dry_run)
            assert (link.parent / "unowned").read_text() == "preserve"


@pytest.mark.parametrize("dry_run", [False, True], ids=["sync", "preview"])
def test_sync_removes_only_links_inside_checkout_skills(tmp_path, dry_run):
    scripts = tmp_path / "checkout" / "scripts"
    scripts.mkdir(parents=True)
    script = scripts / SCRIPT.name
    shutil.copyfile(SCRIPT, script)
    skills = scripts.parent / "plugins" / "whetstone" / "skills"
    skills.mkdir(parents=True)
    sibling = skills.with_name("skills-archive")
    sibling.mkdir()

    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake_codex = fake_bin / "codex"
    fake_codex.write_text(
        "#!/bin/sh\n"
        "printf '%s\\n' "
        "'{\"installed\":[{\"pluginId\":\"whetstone@whetstone\",\"installed\":true,\"enabled\":true}]}'\n"
    )
    fake_codex.chmod(0o755)
    (scripts / "configure-codex-skill-sources.py").write_text("pass\n")

    home = tmp_path / "home"
    codex = home / ".codex"
    owned = []
    unowned = []
    for parent in (home / ".agents", home / ".kilocode", codex):
        dest = parent / "skills"
        dest.mkdir(parents=True)
        for name, target in [
            ("ia-retired-absolute", skills / "ia-retired-absolute"),
            ("ia-retired-relative", os.path.relpath(skills / "ia-retired-relative", dest)),
            ("archived", sibling / "archived"),
            ("archived-via-parent", skills / ".." / sibling.name / "archived"),
        ]:
            link = dest / name
            link.symlink_to(target)
            (owned if name.startswith("ia-retired-") else unowned).append((link, target))

    argv = ["bash", str(script)]
    if dry_run:
        argv.append("--dry-run")
    result = subprocess.run(
        argv,
        env={
            **os.environ, "HOME": str(home), "CODEX_HOME": str(codex),
            "PATH": str(fake_bin) + os.pathsep + os.environ["PATH"],
        },
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0, result
    for link, target in unowned:
        assert os.readlink(link) == str(target)
        assert link.name not in result.stdout
    for link, target in owned:
        assert link.is_symlink() == dry_run
        if dry_run:
            assert os.readlink(link) == str(target)
        assert link.name in result.stdout
    assert "Synced 0 skills to 2 tools: +0 -6 =0" in result.stdout


@pytest.mark.parametrize("kind", ["directory", "file"])
def test_sync_leaves_an_installed_copy_alone(tmp_path, kind):
    scripts = tmp_path / "checkout" / "scripts"
    scripts.mkdir(parents=True)
    shutil.copyfile(SCRIPT, scripts / SCRIPT.name)
    (scripts / "configure-codex-skill-sources.py").write_text("pass\n")
    skill = scripts.parent / "plugins" / "whetstone" / "skills" / "ia-demo"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("new")

    home = tmp_path / "home"
    copy = home / ".agents" / "skills" / "ia-demo"
    copy.parent.mkdir(parents=True)
    if kind == "directory":
        copy.mkdir()
        (copy / "SKILL.md").write_text("old")
    else:
        copy.write_text("old")
    result = subprocess.run(
        ["bash", str(scripts / SCRIPT.name)],
        env={**os.environ, "HOME": str(home), "CODEX_HOME": str(home / ".codex")},
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0, result
    assert f"{copy} is not a symlink" in result.stderr
    assert "Synced 1 skills to 2 tools: +1 -0 =0" in result.stdout
    assert not copy.is_symlink()
    assert (sorted(p.name for p in copy.iterdir()) == ["SKILL.md"] if kind == "directory"
            else copy.read_text() == "old")
    assert (home / ".kilocode" / "skills" / "ia-demo").resolve() == skill
