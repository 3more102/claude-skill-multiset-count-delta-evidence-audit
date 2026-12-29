import importlib.util
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/audit.py"
SPEC = importlib.util.spec_from_file_location("audit", SCRIPT)
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


def reference(before, after, observations):
    order = []
    for item in [*before, *after, *(r["token"] for r in observations)]:
        if item not in order:
            order.append(item)
    rows = []
    for item in order:
        a = sum(1 for v in before if v == item)
        b = sum(1 for v in after if v == item)
        expect = {"before": a, "after": b, "delta": b-a} if a+b else None
        found = [r for r in observations if r["token"] == item]
        actual = {k:v for k,v in found[0].items() if k != "token"} if found else None
        if not expect:
            verdict = "FAIL"
        elif not found:
            verdict = "REVIEW"
        elif any(actual[k] != expect[k] for k in actual):
            verdict = "FAIL"
        elif set(actual) != set(expect):
            verdict = "REVIEW"
        else:
            verdict = "PASS"
        rows.append(dict(token=item, expected=expect, observed=actual, status=verdict))
    tally = {s:sum(r["status"]==s for r in rows) for s in ("PASS","FAIL","REVIEW")}
    status = next((s for s in ("FAIL","REVIEW") if tally[s]),"PASS")
    return dict(status=status, rows=rows, summary=tally)


class AuditTest(unittest.TestCase):
    def invoke(self, contents):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "in.json"
            p.write_bytes(contents)
            return self.call(p)

    def call(self, p):
        return subprocess.run([sys.executable, str(SCRIPT), str(p)],
                              capture_output=True, timeout=5)

    def test_exhaustive_full_report(self):
        sequences = [list(v) for n in range(4) for v in itertools.product(("A"," A","é"), repeat=n)]
        checks = 0
        for before, after in itertools.product(sequences, repeat=2):
            complete = []
            for t in reversed(list(dict.fromkeys(before+after))):
                complete.append(dict(token=t,before=before.count(t),after=after.count(t),
                                     delta=after.count(t)-before.count(t)))
            missing = [{"token":r["token"],"before":r["before"]} for r in complete]
            wrong = [dict(r,delta=r["delta"]+1) for r in complete]
            extra = complete+[{"token":"unexpected","before":0,"after":0,"delta":0}]
            for observations in ([], complete, missing, wrong, extra):
                data = dict(before=before,after=after,observed=observations)
                self.assertEqual(audit.audit(data), reference(before, after, observations))
                checks += 1
        self.assertEqual(checks,8000)

    def test_all_field_presence_and_mismatch_combinations(self):
        before, after = ["X", "X", "Z"], ["X", "Y", "Y", "Z"]
        expected = [("X", 2, 1, -1), ("Y", 0, 2, 2), ("Z", 1, 1, 0)]
        checks = 0
        # Independently vary each before/after/delta field, including a
        # missing value, correct value, and deliberately incorrect value.
        for key, a, b, delta in expected:
            for states in itertools.product(range(3), repeat=3):
                row = {"token": key}
                for field, state, value in zip(("before","after","delta"),states,(a,b,delta)):
                    if state:
                        row[field] = value if state == 1 else value+1
                observations = [row]
                self.assertEqual(audit.audit(dict(before=before,after=after,observed=observations)),
                                 reference(before,after,observations))
                checks += 1
        self.assertEqual(checks,81)

    def test_literal_and_bounds(self):
        before = [""," ","é","e\u0301","A","a","\t","😀","z"*128]*56 + ["x"]*8
        after = list(reversed(before))
        report = audit.audit(dict(before=before,after=after))
        self.assertEqual(report,reference(before,after,[]))
        self.assertEqual(report["summary"]["REVIEW"],10)
        before = [f"b{i}" for i in range(512)]
        after = [f"a{i}" for i in range(512)]
        self.assertEqual(len(audit.audit(dict(before=before,after=after))["rows"]),1024)

    def test_cli_outcomes(self):
        before,after = ["A","A"],["A","B"]
        complete = [dict(token="A",before=2,after=1,delta=-1),
                    dict(token="B",before=0,after=1,delta=1)]
        for observations,code in [(complete,0),([],3),([dict(complete[0],delta=99)],1),
                                  (complete+[dict(token="C",before=0,after=0,delta=0)],1)]:
            payload = dict(before=before,after=after,observed=observations)
            p = self.invoke(json.dumps(payload).encode())
            self.assertEqual(p.returncode,code,p.stderr)
            self.assertEqual(json.loads(p.stdout),reference(before,after,observations))
        empty = self.invoke(b'{"before":[],"after":[]}')
        self.assertEqual(empty.returncode,0)

    def test_partial_and_zero(self):
        before,after = ["A"],["B"]
        observations = [{"token":"A","before":1,"after":0,"delta":-1},{"token":"B"}]
        r = audit.audit(dict(before=before,after=after,observed=observations))
        self.assertEqual(r,reference(before,after,observations))
        self.assertEqual(r["rows"][1]["observed"],{})
        self.assertEqual(r["status"],"REVIEW")
        observations[1]["before"] = 1
        self.assertEqual(audit.audit(dict(before=before,after=after,observed=observations))["status"],"FAIL")

    def test_invalid_inputs(self):
        invalid = [b'{"before":[],"before":[],"after":[]}',
                   b'{"before":[],"after":[],"observed":[{"token":"x","before":0,"before":0}]}',
                   b'{"before":[],"after":[],"observed":[{"token":"x","delta":NaN}]}',
                   b'{"before":[],"after":[],"observed":[{"token":"x","delta":1e999}]}',
                   b'{"before":[],"after":[],"observed":[{"token":"x","delta":2147483648}]}',
                   b'{"before":[],"after":[],"observed":[{"token":"x","delta":'+b'9'*5000+b'}]}',
                   b'{"before":["\\ud800"],"after":[]}', b'\xff', b'['*2000+b']'*2000,
                   b'{"before":[],"after":[]}'+b' '*262144]
        objects = [[],{},{"before":[],"after":[],"extra":1},{"before":{},"after":[]},
                   {"before":[1],"after":[]},{"before":["z"*129],"after":[]},
                   {"before":["x"]*513,"after":[]},
                   {"before":[],"after":[],"observed":None},
                   {"before":[],"after":[],"observed":[{"token":"a"}]*2},
                   {"before":[],"after":[],"observed":[{"token":str(i)} for i in range(1025)]},
                   {"before":[],"after":[],"observed":[{"token":"a","before":-1}]},
                   {"before":[],"after":[],"observed":[{"token":"a","delta":True}]},
                   {"before":[],"after":[],"observed":[{"token":"a","delta":0.0}]},
                   {"before":[],"after":[],"observed":[{"token":"a","delta":None}]},
                   {"before":[],"after":[],"observed":[{"token":"a","delta":"0"}]},
                   {"before":[],"after":[],"observed":[{"token":"a","other":0}]},
                   {"before":[],"after":[],"observed":[{}]}]
        invalid += [json.dumps(x).encode() for x in objects]
        for payload in invalid:
            r = self.invoke(payload)
            self.assertEqual(r.returncode,2,(payload[:80],r.stderr))
            self.assertEqual(r.stdout,b"")
            self.assertIn(b"Invalid evidence:",r.stderr)

    def test_special_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root/"data"
            p.write_text('{"before":[],"after":[]}')
            names = [root, root/"missing"]
            if hasattr(os,"mkfifo"):
                fifo = root/"fifo"
                os.mkfifo(fifo)
                names.append(fifo)
            if hasattr(os,"symlink"):
                link = root/"link"
                link.symlink_to(p)
                names.append(link)
            for path in names:
                r = self.call(path)
                self.assertEqual(r.returncode,2,r.stderr)
                self.assertEqual(r.stdout,b"")


if __name__ == "__main__":
    unittest.main()
