import os
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DeployTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.git("init", "-b", "main", cwd=self.source)
        self.git("config", "user.email", "test@example.invalid", cwd=self.source)
        self.git("config", "user.name", "Test", cwd=self.source)
        (self.source / ".gitignore").write_text(".venv/\n", encoding="utf-8")
        (self.source / "requirements.txt").write_text("", encoding="utf-8")
        self.git("add", ".", cwd=self.source)
        self.git("commit", "-m", "initial", cwd=self.source)
        self.revision = self.git("rev-parse", "HEAD", cwd=self.source).stdout.strip()
        self.server = self.root / "server"
        self.git("clone", str(self.source), str(self.server), cwd=self.root)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.log = self.root / "actions"
        self.stub("flock", "exit 0")
        self.stub("sudo", 'shift; exec "$@"')
        self.stub("systemctl", 'echo "systemctl $*" >> "$DEPLOY_TEST_LOG"')
        self.stub("curl", 'echo "curl $*" >> "$DEPLOY_TEST_LOG"')
        python = self.server / ".venv/bin/python"
        python.parent.mkdir(parents=True)
        python.write_text('#!/bin/sh\necho "pip $*" >> "$DEPLOY_TEST_LOG"\n', encoding="utf-8")
        python.chmod(0o755)
        script = (ROOT / "deploy/deploy-server.sh").read_text(encoding="utf-8")
        script = script.replace("/opt/vice-companion", shlex.quote(str(self.server)))
        script = script.replace("/bin/systemctl", shlex.quote(str(self.bin / "systemctl")))
        self.script = self.root / "deploy.sh"
        self.script.write_text(script, encoding="utf-8")

    def git(self, *args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)

    def stub(self, name, body):
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
        path.chmod(0o755)

    def deploy(self, revision):
        environment = os.environ.copy()
        environment.update(PATH=str(self.bin) + os.pathsep + environment["PATH"],
                           DEPLOY_TEST_LOG=str(self.log))
        return subprocess.run(["sh", str(self.script)], input=revision + "\n", env=environment,
                              capture_output=True, text=True)

    def test_deploys_main_and_checks_service(self):
        result = self.deploy(self.revision)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Deployed revision " + self.revision, result.stdout)
        log = self.log.read_text(encoding="utf-8")
        self.assertIn("pip -m pip install -r requirements.txt", log)
        self.assertIn("systemctl restart vice-companion.service", log)
        self.assertIn("systemctl is-active --quiet vice-companion.service", log)
        self.assertIn("http://127.0.0.1:8022/api/entries", log)

    def test_rejects_dirty_tree_and_invalid_revision(self):
        (self.server / "requirements.txt").write_text("changed", encoding="utf-8")
        self.assertNotEqual(self.deploy(self.revision).returncode, 0)
        self.assertNotEqual(self.deploy("not-a-revision").returncode, 0)
        self.assertFalse(self.log.exists())

    def test_rejects_old_revision(self):
        (self.source / "requirements.txt").write_text("new\n", encoding="utf-8")
        self.git("add", ".", cwd=self.source)
        self.git("commit", "-m", "new", cwd=self.source)
        result = self.deploy(self.revision)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not the current origin/main", result.stderr)
        self.assertFalse(self.log.exists())

    def test_failed_install_does_not_restart_service(self):
        python = self.server / ".venv/bin/python"
        python.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        result = self.deploy(self.revision)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
