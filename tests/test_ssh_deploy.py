import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class SshDeployTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.bin = root / "bin"
        self.bin.mkdir()
        self.log = root / "ssh-log"
        self.stub("ssh-agent", 'shift 2; SSH_AUTH_SOCK=fake; export SSH_AUTH_SOCK; exec "$@"')
        self.stub("setsid", 'shift; exec "$@"')
        self.stub("ssh-add", 'test "$("$SSH_ASKPASS")" = "$EXPECTED_PASSPHRASE"')
        self.stub("ssh", 'printf "%s\\n" "$@" > "$SSH_TEST_LOG"; cat >> "$SSH_TEST_LOG"')
        self.env = os.environ.copy()
        self.env.update(PATH=str(self.bin) + os.pathsep + self.env["PATH"], RUNNER_TEMP=str(root),
                        SSH_HOST="olduser@example.com:22097", SSH_USERNAME="csx",
                        SSH_PRIVATE_KEY="example-private-key", SSH_PASSPHRASE="test-passphrase",
                        EXPECTED_PASSPHRASE="test-passphrase", SSH_KNOWN_HOSTS="verified-host-key",
                        GITHUB_SHA="a" * 40, SSH_TEST_LOG=str(self.log))

    def stub(self, name, body):
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
        path.chmod(0o755)

    def run_deploy(self):
        return subprocess.run(["bash", str(ROOT / "deploy/ssh-deploy.sh")], env=self.env,
                              capture_output=True, text=True)

    def test_existing_secrets_and_passphrase_use_configured_host_and_port(self):
        result = self.run_deploy()
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.log.read_text(encoding="utf-8").splitlines()
        self.assertIn("22097", args)
        self.assertIn("csx@example.com", args)
        self.assertIn("StrictHostKeyChecking=yes", args)
        self.assertIn("/usr/local/sbin/vice-companion-deploy", args)
        self.assertEqual(args[-1], "a" * 40)
        self.assertNotIn("test-passphrase", result.stdout + result.stderr)

    def test_host_port_default_and_missing_verified_host_key(self):
        self.env["SSH_HOST"] = "example.com"
        self.assertEqual(self.run_deploy().returncode, 0)
        self.assertIn("22097", self.log.read_text(encoding="utf-8").splitlines())
        self.log.unlink()
        self.env["SSH_KNOWN_HOSTS"] = ""
        result = self.run_deploy()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SSH_KNOWN_HOSTS", result.stderr)
        self.assertFalse(self.log.exists())

    def test_explicit_port_and_invalid_host(self):
        self.env["SSH_HOST"] = "example.com:2222"
        self.assertEqual(self.run_deploy().returncode, 0)
        self.assertIn("2222", self.log.read_text(encoding="utf-8").splitlines())
        self.log.unlink()
        self.env["SSH_HOST"] = "-oProxyCommand=unsafe"
        self.assertNotEqual(self.run_deploy().returncode, 0)
        self.assertFalse(self.log.exists())

    @unittest.skipUnless(all(shutil.which(name) for name in ("ssh-agent", "ssh-add", "ssh-keygen")),
                         "OpenSSH tools are required")
    def test_encrypted_key_loads_into_real_ssh_agent(self):
        (self.bin / "ssh-agent").unlink()
        (self.bin / "ssh-add").unlink()
        key = self.bin.parent / "test-key"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "test-passphrase", "-f", str(key)],
                       check=True, capture_output=True, text=True)
        self.env["SSH_PRIVATE_KEY"] = key.read_text(encoding="utf-8")
        result = self.run_deploy()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.log.exists())


if __name__ == "__main__":
    unittest.main()
