"""Interactive REL Helper client. Session credentials stay in this process."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = "https://jira-release-management.derbysoftsec.com/jira-release-management/api/v1"
VERSION = "1.1.2"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class ApiError(Exception):
    def __init__(self, status, code="", key=""):
        super().__init__(f"HTTP {status}; {code or 'service error'}" +
                         (f"; check {key}" if re.fullmatch(r"REL-\d+", str(key)) else ""))


def write_once(path, obj):
    with path.open("x", encoding="utf-8") as out:
        json.dump(obj, out, ensure_ascii=False)


def call(opener, path, *, token=None, body=None, timeout=20):
    headers = {"Accept": "application/json", "X-Plugin-Version": VERSION,
               "User-Agent": "Codex-REL-Helper-Integration/1"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = Request(BASE + path, data=data, headers=headers)
    try:
        with opener.open(req, timeout=timeout) as response:
            status = response.status
            result = json.load(response)
    except HTTPError as exc:
        try:
            result = json.loads(exc.read())
        except (ValueError, UnicodeError):
            result = {}
        code = str(result.get("code", "")) if isinstance(result, dict) else ""
        detail = (result.get("details") or {}) if isinstance(result, dict) else {}
        raise ApiError(exc.code, code if re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", code) else "",
                       detail.get("relKey", "") if isinstance(detail, dict) else "") from None
    if isinstance(result, dict) and "success" in result:
        if not result["success"]:
            detail = result.get("details") or {}
            code = str(result.get("code", ""))
            raise ApiError(status, code if re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", code) else "",
                           detail.get("relKey", "") if isinstance(detail, dict) else "")
        return result.get("data")
    return result


def signin(opener):
    policy = call(opener, "/plugin/bootstrap")["versionPolicy"]
    minimum = policy.get("minSupportedVersion")
    if minimum and tuple(map(int, VERSION.split("."))) < tuple(map(int, minimum.split("."))):
        raise RuntimeError("Client version is below the supported minimum")
    flow = call(opener, "/auth/jira/authorize-url")
    if not (flow.get("immediate") and flow.get("sessionToken")):
        url = flow["authorizationUrl"]
        parts = urlsplit(url)
        if (parts.scheme, parts.hostname, parts.port, parts.path) != ("https", "auth.atlassian.com", None, "/authorize") or parts.username or parts.password:
            raise RuntimeError("Unrecognized authorization destination; no browser opened")
        query = urlencode({"state": flow["state"]})
        os.startfile(url)
        print("AUTHORIZATION_REQUIRED: complete the REL Helper consent in your default browser.", flush=True)
        for _ in range(150):
            time.sleep(2)
            flow = call(opener, "/auth/jira/callback-result?" + query)
            if flow.get("failed"):
                raise RuntimeError("Authorization was denied or expired")
            if (flow.get("immediate") or flow.get("completed")) and flow.get("sessionToken"):
                break
        else:
            raise RuntimeError("Authorization timed out without a session")
    token = flow["sessionToken"]
    session = call(opener, "/auth/session", token=token)
    if session.get("authenticated") is not True:
        raise RuntimeError("Helper did not confirm an authenticated session")
    return token


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path)
    args = parser.parse_args()
    directory = args.work_dir or Path(tempfile.mkdtemp(prefix="rel-helper-"))
    directory.mkdir(exist_ok=True, parents=True)
    if any((directory / name).exists() for name in ("mapping.json", "confirm.json", "submission.json", "result.json")):
        raise RuntimeError("This release directory has an earlier attempt. Reconcile it in Jira before starting another.")
    opener = build_opener(NoRedirect())
    token = signin(opener)
    print("AUTHENTICATED. Commands: map PG-123, confirm, quit. Staging directory:", directory, flush=True)
    task_id = None
    confirm_attempted = False
    for command in sys.stdin:
        command = command.strip()
        if command == "quit":
            break
        try:
            if re.fullmatch(r"map PG-\d+", command) and task_id is None:
                source = command.split()[1]
                task = call(opener, "/rel/mapping-tasks", token=token,
                            body={"sourceType": "ISSUE", "sourceKey": source, "projectKey": "PG"})
                task_id = str(task["taskId"])
                if not re.fullmatch(r"[\w-]+", task_id):
                    raise RuntimeError("Unexpected mapping task identifier")
                for _ in range(31):
                    if task.get("status") == "WAITING_CONFIRM" and task.get("tabSchemas"):
                        break
                    if task.get("status") == "FAILED":
                        raise RuntimeError("Mapping failed before confirmation")
                    time.sleep(2)
                    task = call(opener, "/rel/mapping-tasks/" + task_id, token=token)
                else:
                    raise RuntimeError("Mapping is not ready; no confirmation sent")
                write_once(directory / "mapping.json", task)
                print("MAPPING_READY. Inspect mapping.json and prepare confirm.json.", flush=True)
            elif command == "confirm" and task_id and task.get("status") == "WAITING_CONFIRM" and not confirm_attempted:
                data = json.loads((directory / "confirm.json").read_text(encoding="utf-8-sig"))
                if data.get("selectedTypes") != ["ISSC"] or set(data["tabFields"]) != {"COMMON", "ISSC"}:
                    raise RuntimeError("Expected exactly COMMON and ISSC for this release")
                if not data.get("idempotencyKey"):
                    raise RuntimeError("Missing confirmation identifier")
                for tab, fields in data["tabFields"].items():
                    schema = next(t for t in task["tabSchemas"] if t["tabKey"] == tab)
                    definitions = {f["fieldKey"]: f for g in schema["fieldGroups"] for f in g["fields"]}
                    if len(fields) != len(definitions) or {f["fieldKey"] for f in fields} != set(definitions) or not all(isinstance(f["value"], str) for f in fields):
                        raise RuntimeError("Mismatch between confirmation and mapping fields")
                    for item in fields:
                        definition = definitions[item["fieldKey"]]
                        if definition.get("required") and not definition.get("readonly") and not item["value"].strip():
                            raise RuntimeError("Missing required field: " + item["fieldKey"])
                write_once(directory / "submission.json", {"taskId": task_id, "idempotencyKey": data["idempotencyKey"]})
                confirm_attempted = True
                result = call(opener, "/rel/mapping-tasks/" + task_id + "/confirm", token=token, body=data, timeout=180)
                key = result.get("relKey", "")
                if not re.fullmatch(r"REL-\d+", key):
                    raise RuntimeError("Confirmation result unclear; reconcile in Jira before retrying")
                write_once(directory / "result.json", {"relKey": key})
                print("CREATED", key, flush=True)
            else:
                print("No action; command unavailable in current state.", flush=True)
        except (ApiError, RuntimeError) as exc:
            print(str(exc), flush=True)
        except Exception as exc:
            print(f"{type(exc).__name__}; check current task state before retrying.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (ApiError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"Connection failed: {type(exc).__name__}", file=sys.stderr)
        sys.exit(1)
