"""Small wrapper around the Swytchcode CLI (`swy exec`).

Every Salesforce call in this demo goes through here, so Swytchcode's policy
checks apply to all of them.

Exit codes from `swy exec`:
  0 = ran, 3 = auth failed, 4 = network error, 6 = blocked by policy,
  7 = waiting for human approval.
Note: a 4xx/5xx from Salesforce still exits 0 - check `http_status`.
"""
import json
import os
import shutil
import subprocess
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path

SWY = os.environ.get("SWY_CMD", "swy")
API_VERSION = "66.0"
CALLS_DIR = Path(__file__).parent / "out" / "calls"

QUERY = "salesforce_platform_apis.data.queryAll.list"
UPDATE = "salesforce_platform_apis.data.records.update"
CREATE = "salesforce_platform_apis.data.sobjects.create2"
TOOLING_CREATE = "salesforce_platform_apis.data.sobjects.create3"


@dataclass
class Result:
    exit_code: int
    data: dict
    stdout: str
    stderr: str

    @property
    def blocked(self):
        return self.exit_code == 6

    @property
    def pending_approval(self):
        return self.exit_code == 7

    @property
    def http_status(self):
        return self.data.get("status_code")

    @property
    def ok(self):
        return self.exit_code == 0 and (self.http_status or 200) < 400

    @property
    def message(self):
        """Best short explanation of what happened, for printing."""
        if self.data:
            body = self.data.get("data")
            if isinstance(body, list) and body and isinstance(body[0], dict):
                return body[0].get("message", str(body[0]))
            return json.dumps(self.data)[:300]
        text = (self.stdout + "\n" + self.stderr).strip()
        return text[-300:]


def _last_json_line(text):
    found = {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                found = json.loads(line)
            except ValueError:
                pass
    return found


def exec_tool(tool, inputs=None, body=None, dry_run=False, timeout=180):
    """Run one Swytchcode tool and return a Result."""
    exe = shutil.which(SWY) or SWY
    cmd = [exe, "exec", tool]
    for key, value in (inputs or {}).items():
        cmd += ["--input", f"{key}={value}"]
    if body is not None:
        # Body files are kept (not deleted): when a call is held for approval,
        # Swytchcode may read its arguments again after approval.
        CALLS_DIR.mkdir(parents=True, exist_ok=True)
        body_file = CALLS_DIR / f"{uuid.uuid4().hex}.json"
        body_file.write_text(json.dumps(body), encoding="utf-8")
        cmd += ["--body", str(body_file)]
    if dry_run:
        cmd.append("--dry-run")

    # Output goes to temp files, not pipes: a call waiting for approval leaves a
    # background process running, and pipes would make us wait for it.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.run(
            cmd, stdout=out, stderr=err, stdin=subprocess.DEVNULL, timeout=timeout
        )
        out.seek(0)
        err.seek(0)
        stdout = out.read().decode("utf-8", errors="replace")
        stderr = err.read().decode("utf-8", errors="replace")
    return Result(proc.returncode, _last_json_line(stdout), stdout, stderr)


def soql(query):
    """Run a SOQL query and return the list of records."""
    result = exec_tool(QUERY, {"version": API_VERSION, "q": query})
    if not result.ok:
        raise RuntimeError(f"Salesforce query failed: {result.message}")
    return result.data["data"]["records"]


def update_opportunity(opp_id, amount, discount_percent, dry_run=False):
    """Set the discounted amount and the discount percent on an Opportunity.

    The policy in policies.json looks at fields.Discount_Percent__c, so it must
    always be sent (a rule on a missing field stops the call with an error).
    Values are SET, never incremented, so a retry cannot double-discount.
    """
    body = {"fields": {"Amount": amount, "Discount_Percent__c": discount_percent}}
    return exec_tool(
        UPDATE,
        {"version": API_VERSION, "RECORD_ID": opp_id},
        body=body,
        dry_run=dry_run,
    )
