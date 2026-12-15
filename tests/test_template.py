import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SetupTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        script = ROOT / "setup.sh"
        self.assertTrue(script.is_file(), "falta setup.sh")
        shutil.copy(script, self.root)

    def run_setup(self, gid=os.getgid()):
        return subprocess.run(
            ["bash", str(self.root / "setup.sh")],
            cwd=self.root.parent,
            env={**os.environ, "PYTHON_LOG_GID": str(gid)},
            capture_output=True,
            text=True,
        )

    def test_setup_creates_restricted_dirs_and_preserves_logs(self):
        result = self.run_setup()
        self.assertEqual(result.returncode, 0, result.stderr)
        for service in ("api", "script"):
            path = self.root / "data" / "logs" / service
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o2770)
        log = self.root / "data/logs/api/app.log"
        log.write_text("existing\n")
        result = self.run_setup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(log.read_text(), "existing\n")

    def test_setup_rejects_symlink_before_creating_directories(self):
        target = self.root / "outside"
        target.mkdir()
        (self.root / "data").symlink_to(target, target_is_directory=True)
        self.assertNotEqual(self.run_setup().returncode, 0)
        self.assertEqual(list(target.iterdir()), [])

    def test_setup_rejects_root_group(self):
        self.assertNotEqual(self.run_setup(gid=0).returncode, 0)
        self.assertFalse((self.root / "data").exists())


class ComposeTest(unittest.TestCase):
    def test_resolved_services_enforce_runtime_contract(self):
        self.assertTrue((ROOT / "compose.yaml").is_file(), "falta compose.yaml")
        cfg = json.loads(subprocess.check_output(
            ["docker", "compose", "--profile", "script", "config", "--format", "json"],
            cwd=ROOT,
            env={**os.environ, "PYTHON_VERSION": "3.14", "PYTHON_LOG_GID": "1234",
                 "API_PORT": "18000", "PYTHON_BASE_IMAGE": "python-base:3.14-trixie"},
            text=True,
        ))["services"]
        for name in ("api", "script"):
            service = cfg[name]
            self.assertEqual(service["user"], "10001:10001")
            self.assertIn("1234", service["group_add"])
            self.assertTrue(service["read_only"])
            self.assertEqual(service["cap_drop"], ["ALL"])
            self.assertIn("no-new-privileges:true", service["security_opt"])
            mounts = {m["target"]: m for m in service["volumes"]}
            self.assertEqual(
                {path for path, m in mounts.items() if not m.get("read_only")}, {"/logs"}
            )
            self.assertEqual(Path(mounts["/logs"]["source"]), ROOT / "data/logs" / name)
            for mount in mounts.values():
                self.assertFalse(mount["bind"]["create_host_path"])
        self.assertEqual(cfg["api"]["ports"][0]["host_ip"], "127.0.0.1")
        self.assertNotIn("ports", cfg["script"])
        self.assertEqual(cfg["api"]["build"]["args"]["PYTHON_BASE_IMAGE"],
                         "python-base:3.14-trixie")
