"""Bundle the authoritative fixtures without maintaining duplicate source copies."""

from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildWithFixtures(build_py):
    def run(self):
        super().run()
        for relative in ("contracts/v1.json", "contracts/v2.json", "docs/changelog.md"):
            target = Path(self.build_lib) / "app" / "fixtures" / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            self.copy_file(relative, str(target))


setup(cmdclass={"build_py": BuildWithFixtures})
