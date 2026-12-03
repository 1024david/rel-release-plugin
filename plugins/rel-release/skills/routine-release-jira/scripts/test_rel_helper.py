"""Offline release-client checks; all network and browser calls are mocked."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import rel_helper as helper


class ClientTest(unittest.TestCase):
    def test_login_waits_for_the_users_grant_and_checks_the_session(self):
        data = [{"versionPolicy": {"minSupportedVersion": "1.1.0"}},
                {"state": "fixture-state", "authorizationUrl": "https://auth.atlassian.com/authorize"},
                {"completed": True, "sessionToken": "fixture-session"}, {"authenticated": True}]
        with patch.object(helper, "call", side_effect=data) as request, \
             patch.object(helper.os, "startfile", create=True) as launch, \
             patch.object(helper.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(helper.signin(Mock()), "fixture-session")
        launch.assert_called_once_with("https://auth.atlassian.com/authorize")
        self.assertEqual(request.call_args_list[-1].kwargs["token"], "fixture-session")

    def test_lost_confirmation_response_prevents_a_second_submit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            posted = []
            rows = [{"fieldKey": "value", "value": "fixture"}]
            tabs = [{"tabKey": k, "fieldGroups": [{"fields": rows}]} for k in ("COMMON", "ISSC")]

            def request(opener, endpoint, **options):
                if endpoint == "/rel/mapping-tasks":
                    return {"taskId": "fixture", "status": "WAITING_CONFIRM", "tabSchemas": tabs}
                self.assertEqual(endpoint, "/rel/mapping-tasks/fixture/confirm")
                self.assertTrue((root / "submission.json").exists())
                posted.append(options["body"])
                raise TimeoutError("response lost")

            def commands():
                yield "map PG-1"
                args = {"selectedTypes": ["ISSC"], "tabFields": {k: rows for k in ("COMMON", "ISSC")},
                        "idempotencyKey": "idem-fixture"}
                (root / "confirm.json").write_text(json.dumps(args), encoding="utf-8")
                yield "confirm"
                yield "confirm"
                yield "quit"

            with patch.object(helper.sys, "argv", ["client", "--work-dir", folder]), \
                 patch.object(helper.sys, "stdin", commands()), patch.object(helper, "signin", return_value="fixture"), \
                 patch.object(helper, "call", side_effect=request), contextlib.redirect_stdout(io.StringIO()):
                helper.main()
                with self.assertRaisesRegex(RuntimeError, "earlier attempt"):
                    helper.main()
            self.assertEqual(len(posted), 1)
            self.assertFalse((root / "result.json").exists())


if __name__ == "__main__":
    unittest.main()
