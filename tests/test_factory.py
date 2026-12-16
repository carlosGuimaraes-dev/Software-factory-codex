"""Offline integration tests with real Git, local bare origin and stub CLIs."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
CODEX = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
prompt = sys.stdin.read()
a = sys.argv
role = prompt.split()[3]
mode = a[a.index("--sandbox")+1]
assert mode == ("workspace-write" if role == "builder" else "read-only")
assert a[1] == "exec" and "--json" in a and a[-1] == "-"
assert Path(a[a.index("--cd")+1]) == Path.cwd()
assert "UNTRUSTED_PAYLOAD" not in prompt
folder = Path(prompt.split("Job folder: ")[1].splitlines()[0])
assert (folder/"issue.md").exists()
j = json.loads((folder/"job.json").read_text())
n = j["round"]
case = os.environ["CASE"]
with (Path(os.environ["STUB"])/"roles").open("a") as log:
    print(role, n, file=log)
if role == "intake":
    decision = {"reject":"REJECT","ask":"NEEDS-INFO"}.get(case,"ACCEPT")
    surface = "ui, security" if case == "all" else "none"
    header = f"DECISION: {decision}\nRISK: low\nSURFACES: {surface}\nRESCOPED: no"
elif role == "spec-writer":
    header = "# Add a file\n\n## Acceptance criteria\n1. Must work"
elif role == "builder":
    header = "STATUS: READY"
    if case == "blocked": header = "STATUS: BLOCKED\n\n## Blocked\nMissing requirement"
    else:
        Path("result.txt").write_text(str(n))
        if case == "protected": Path("factory/checks.sh").write_text("exit 0")
elif role == "approver":
    header = "ESCALATE" if case == "escalate" else "APPROVE"
else:
    header = "VERDICT: CHANGES" if case == "changes" and n == 1 else "VERDICT: PASS"
    if case == "invalid": header = "I think PASS"
msg = {"markdown":header+"\n\n## Summary\n- Example report"}
schema = json.loads(Path(a[a.index("--output-schema")+1]).read_text())
if "paths" in schema["properties"]:
    msg["paths"] = ["result.txt"] + (["factory/checks.sh"] if case == "protected" else [])
    if case == "unlisted": msg["paths"] = []
Path(a[a.index("--output-last-message")+1]).write_text(json.dumps(msg))
print(json.dumps({"type":"turn.completed","usage":{"input_tokens":12,"output_tokens":3,"cached_input_tokens":2}}))
'''
GH = r'''#!/usr/bin/env python3
import json,sys,os,subprocess
from pathlib import Path
a=sys.argv[1:]
d=Path(os.environ["STUB"])
with (d/"gh.log").open("a") as log: print(a[:2],file=log)
def output(data): print(json.dumps(data))
def git(*args):return subprocess.check_output(["git",*args],text=True).strip()
if a[0]=="api": print("operator")
elif a[:2]==["issue","list"]:
    rows = [{"number":7,"title":"Test feature"}]
    if os.environ["CASE"] == "targeted": rows.insert(0,{"number":1,"title":"Earlier"})
    output(rows)
elif a[:2]==["issue","view"]:
    output(dict(number=7,title="Test feature",body="UNTRUSTED_PAYLOAD",author={"login":"author"},
        state="OPEN",url="https://example.invalid/i/7",comments=[],
        labels=[dict(name="factory" if os.environ["CASE"]!="unlabelled" else "other")]))
elif a[:2]==["pr","list"]:
    output([dict(number=11,url="https://example.invalid/p/11")] if (d/"branch").exists() else [])
elif a[:2]==["pr","create"]:
    assert "--draft" in a and "Closes #7" in a[a.index("--body")+1]
    (d/"branch").write_text(a[a.index("--head")+1])
elif a[:2]==["pr","view"]:
    branch=(d/"branch").read_text()
    output(dict(state="MERGED" if (d/"merged").exists() else "OPEN",isDraft=True,
        isCrossRepository=False,headRefName=branch,baseRefName="main",headRefOid=git("rev-parse",branch)))
elif a[:2]==["pr","merge"]:
    branch=(d/"branch").read_text()
    assert a[a.index("--match-head-commit")+1]==git("rev-parse",branch)
    (d/"merged").touch()
elif a[:2] not in [["issue","comment"],["issue","edit"],["pr","ready"],["pr","comment"]]:
    sys.exit(f"unexpected gh invocation: {a}")
'''


class Factory(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "sample project"
        self.root.mkdir()
        self.env = dict(os.environ, PATH=str(self.base)+os.pathsep+os.environ["PATH"],
                        STUB=str(self.base), CASE="default", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file")
        for name, source in [("gh", GH), ("codex", CODEX)]:
            path = self.base / name
            path.write_text(source)
            path.chmod(0o755)
        self.exec("git", "init", "-q", "-b", "main")
        self.exec("git", "config", "user.name", "Test")
        self.exec("git", "config", "user.email", "test@example.invalid")
        self.exec("git", "init", "--bare", "-q", str(self.base / "origin.git"))
        self.exec("git", "remote", "add", "origin", str(self.base / "origin.git"))
        shutil.copytree(SOURCE/"factory", self.root/"factory", ignore=shutil.ignore_patterns("jobs","__pycache__"))
        (self.root/".gitignore").write_text("/factory/jobs/\n/.worktrees/\n")
        self.config = self.root/"factory/config.json"
        self.checks = self.root/"factory/checks.sh"

    def exec(self, *cmd, ok=True):
        result = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True, env=self.env, timeout=40)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def setup_case(self, case="default", checks="test -s result.txt", auto=False):
        self.env["CASE"] = case
        config = json.loads(self.config.read_text())
        config.update(auto_merge=auto, max_rounds=2)
        self.config.write_text(json.dumps(config))
        if checks is not None:
            self.checks.write_text("set -eu\n"+checks+"\n")
        self.exec("git", "add", ".")
        self.exec("git", "commit", "-qm", "initial")
        self.exec("git", "push", "-qu", "origin", "main")

    def run_job(self, ok=True):
        return self.exec("factory/bin/run", "--apply", "7", ok=ok)

    def state(self):
        return json.loads(next(self.root.glob("factory/jobs/*/job.json")).read_text())

    def roles(self):
        return (self.base/"roles").read_text().splitlines()

    def test_all_reviews_manual_merge(self):
        self.setup_case("all")
        self.run_job()
        j = self.state()
        self.assertEqual(j["stage"], "needs-human")
        self.assertEqual(j["reviews"], dict.fromkeys(["code","ui","ux","security"], "PASS"))
        self.assertEqual(j["tokens"], 8*15)
        self.assertFalse((self.base/"merged").exists())
        self.exec("factory/bin/job", "merge", "7", ok=False)
        self.assertEqual(self.exec("git","status","--porcelain"), "")

    def test_auto_merge_regates(self):
        self.setup_case(auto=True)
        self.run_job()
        self.assertEqual(self.state()["stage"], "merged")
        self.assertTrue(next(self.root.glob("factory/jobs/*/round-1/merge-checks.md")).exists())

    def test_gate_blocks_review(self):
        self.setup_case(checks="exit 1")
        self.run_job()
        self.assertEqual(self.roles(), ["intake 0","spec-writer 0","builder 1","builder 2"])
        self.assertEqual(self.state()["stage"], "needs-human")

    def test_gate_recovery(self):
        self.setup_case(checks='test "$(cat result.txt)" = 2')
        self.run_job()
        self.assertNotIn("reviewer-code 1", self.roles())
        self.assertIn("reviewer-code 2", self.roles())

    def test_review_retry(self):
        self.setup_case("changes")
        self.run_job()
        self.assertEqual(self.roles()[-4:], ["reviewer-code 1","builder 2","reviewer-code 2","approver 2"])

    def test_invalid_review_then_resume(self):
        self.setup_case("invalid")
        self.run_job(ok=False)
        self.assertEqual(self.state()["stage"], "review")
        self.env["CASE"]="default"
        self.run_job()
        self.assertEqual(self.roles().count("builder 1"),1)
        self.assertEqual(self.roles()[-1], "approver 1")

    def test_no_unlisted_files(self):
        self.setup_case("unlisted")
        self.assertIn("file list differs", self.run_job(ok=False))
        self.assertFalse((self.base/"branch").exists())

    def test_targeted_issue_bypasses_earlier_issue(self):
        self.setup_case("targeted")
        self.run_job()
        self.assertEqual(self.state()["issue"],7)
        self.assertNotIn("['issue', 'list']", (self.base/"gh.log").read_text())

    def test_queue(self):
        self.setup_case()
        self.exec("factory/bin/run","--apply")
        self.assertEqual(self.state()["stage"],"needs-human")
        self.assertEqual(self.roles().count("builder 1"),1)

    def test_reject(self):
        self.setup_case("reject")
        self.run_job()
        self.assertEqual(self.state()["stage"], "rejected")
        self.assertEqual(self.roles(), ["intake 0"])

    def test_ask(self):
        self.setup_case("ask")
        self.run_job()
        self.assertEqual(self.state()["stage"], "needs-info")

    def test_blocked(self):
        self.setup_case("blocked")
        self.run_job()
        self.assertEqual(self.state()["stage"], "needs-human")
        self.assertIsNone(self.state()["pr"])

    def test_protected(self):
        self.setup_case("protected")
        self.assertIn("Protected change", self.run_job(ok=False))
        self.assertFalse((self.base/"branch").exists())

    def test_no_writes_without_apply(self):
        self.setup_case()
        self.exec("factory/bin/run")
        self.assertFalse((self.base/"gh.log").exists())
        self.assertFalse((self.base/"roles").exists())

    def test_no_checks(self):
        self.setup_case(checks=None)
        self.assertIn("Install real checks", self.run_job(ok=False))
        self.assertFalse((self.base/"gh.log").exists())

    def test_unlabelled(self):
        self.setup_case("unlabelled")
        self.run_job(ok=False)
        self.assertFalse((self.base/"roles").exists())

    def test_escalation_wins(self):
        self.setup_case("escalate",auto=True)
        self.run_job()
        self.assertEqual(self.state()["stage"], "needs-human")
        self.assertFalse((self.base/"merged").exists())


if __name__ == "__main__":
    unittest.main()
