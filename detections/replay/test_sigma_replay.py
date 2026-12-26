"""Replays each SilentNet Sigma rule against realistic synthetic log events.

sigma check (run in CI) only confirms the YAML is well formed. It never
evaluates a rule against a log line, so a rule with a typo in its field
value, like the pipe name missing its leading backslash, still passes it.
These tests build the kind of event a real Sysmon or proxy log would
contain and prove the rule's own selection actually matches the attack
event and does not match a similar but unrelated one.
"""
import unittest
from pathlib import Path

from sigma_replay import load_rule, matches

RULES = Path(__file__).resolve().parent.parent / "sigma"


class NamedPipeRuleTests(unittest.TestCase):
    def setUp(self):
        self.rule = load_rule(RULES / "silentnet_named_pipe.yml")

    def test_matches_the_real_pipe_event(self):
        event = {
            "EventID": 17,
            "Image": r"C:\Users\Public\update.exe",
            "PipeName": r"\NtProfileSync",
        }
        self.assertTrue(matches(self.rule, event))

    def test_does_not_match_an_unrelated_pipe(self):
        event = {
            "EventID": 17,
            "Image": r"C:\Windows\System32\svchost.exe",
            "PipeName": r"\mojo.5688.9136.183457",
        }
        self.assertFalse(matches(self.rule, event))

    def test_does_not_match_the_pipe_name_without_its_leading_backslash(self):
        # Before this repo's earlier fix, the rule's own PipeName value was
        # "NtProfileSync" with no leading backslash, which Sysmon never
        # logs: the rule would have matched nothing, ever. This proves the
        # live rule value, with the backslash, is what actually fires.
        event = {"EventID": 17, "PipeName": r"\NtProfileSync"}
        self.assertTrue(matches(self.rule, event))
        broken_rule = dict(self.rule)
        broken_rule["detection"] = {
            "selection": {"PipeName": "NtProfileSync"},
            "condition": "selection",
        }
        self.assertFalse(matches(broken_rule, event))


class StagingDirectoryRuleTests(unittest.TestCase):
    def setUp(self):
        self.rule = load_rule(RULES / "silentnet_staging_directory.yml")

    def test_matches_a_file_staged_under_the_fake_directory(self):
        event = {
            "EventID": 11,
            "TargetFilename": r"C:\Users\victim\AppData\Roaming\Microsoft\Windows\NtProfileIndex\loader.dll",
        }
        self.assertTrue(matches(self.rule, event))

    def test_does_not_match_a_real_windows_appdata_path(self):
        event = {
            "EventID": 11,
            "TargetFilename": r"C:\Users\victim\AppData\Roaming\Microsoft\Windows\Themes\theme.ini",
        }
        self.assertFalse(matches(self.rule, event))


class C2HeaderRuleTests(unittest.TestCase):
    def setUp(self):
        self.rule = load_rule(RULES / "silentnet_c2_headers.yml")

    def test_matches_a_request_carrying_either_c2_header(self):
        event = {
            "cs-method": "POST",
            "cs-headers": "Host: sltnnt.ru\r\nX-Runtime-Env: jre-embedded\r\nAccept: */*",
        }
        self.assertTrue(matches(self.rule, event))

    def test_matches_the_other_c2_header_alone(self):
        event = {
            "cs-headers": "Host: thisisafalsepositive.st\r\nx-cdn-origin-verify: trusted-upstream",
        }
        self.assertTrue(matches(self.rule, event))

    def test_does_not_match_an_ordinary_browser_request(self):
        event = {
            "cs-method": "GET",
            "cs-headers": "Host: example.com\r\nUser-Agent: Mozilla/5.0\r\nAccept: text/html",
        }
        self.assertFalse(matches(self.rule, event))


if __name__ == "__main__":
    unittest.main()
