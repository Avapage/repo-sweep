import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from reposweep.core import find_repos, repo_status


def make_repo(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    env = {**os.environ, "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@t.t",
           "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@t.t"}
    subprocess.run(["git", "init", "-q", "-b", "main", path], check=True, env=env)
    with open(os.path.join(path, "a.txt"), "w") as fh:
        fh.write("hello\n")
    subprocess.run(["git", "-C", path, "add", "-A"], check=True, env=env)
    subprocess.run(["git", "-C", path, "commit", "-q", "-m", "init"], check=True, env=env)
    return path


class FindReposTest(unittest.TestCase):
    def test_finds_nested_repo_and_skips_plain_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(os.path.join(tmp, "proj"))
            os.makedirs(os.path.join(tmp, "plain"))
            self.assertEqual(find_repos(tmp), [repo])

    def test_dirty_file_is_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(os.path.join(tmp, "proj"))
            with open(os.path.join(repo, "b.txt"), "w") as fh:
                fh.write("new\n")
            status = repo_status(repo)
            self.assertEqual(status.dirty_files, 1)
            self.assertTrue(status.needs_attention)
            self.assertFalse(status.has_upstream)

    def test_clean_repo_needs_no_attention(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(os.path.join(tmp, "proj"))
            status = repo_status(repo)
            self.assertEqual(status.dirty_files, 0)
            self.assertEqual(status.branch, "main")


if __name__ == "__main__":
    unittest.main()

class CliTest(unittest.TestCase):
    def test_version_flag(self):
        out = subprocess.run(
            [sys.executable, "-m", "reposweep", "--version"],
            capture_output=True, text=True,
            cwd=os.path.join(os.path.dirname(__file__), ".."),
        )
        self.assertEqual(out.returncode, 0)
        from reposweep import __version__
        self.assertIn(__version__, out.stdout)

class ReportJsonTest(unittest.TestCase):
    def test_report_json_is_valid_json(self):
        import json as jsonlib
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(os.path.join(tmp, "proj"))
            with open(os.path.join(repo, "b.txt"), "w") as fh:
                fh.write("new\n")
            out = subprocess.run(
                [sys.executable, "-m", "reposweep", "report", tmp, "--json"],
                capture_output=True, text=True,
                cwd=os.path.join(os.path.dirname(__file__), ".."),
            )
            data = jsonlib.loads(out.stdout)
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["dirty_files"], 1)

class SkipDirsTest(unittest.TestCase):
    def test_repo_inside_node_modules_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_repo(os.path.join(tmp, "node_modules", "dep"))
            visible = make_repo(os.path.join(tmp, "proj"))
            self.assertEqual(find_repos(tmp), [visible])

class BehindAttentionTest(unittest.TestCase):
    def test_behind_repo_needs_attention(self):
        from reposweep.core import RepoStatus
        status = RepoStatus(path="/x", branch="main", dirty_files=0,
                            ahead=0, behind=3, has_upstream=True)
        self.assertTrue(status.needs_attention)
