"""Run from the project folder:  python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from googleapiclient.errors import HttpError
from httplib2 import Response

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "ml")]
import gmail_client  # noqa: E402
from advice import CAUTION_ADVICE, INDICATOR_TYPES, get_indicator_type  # noqa: E402
from translations import ADVICE_MS, INDICATOR_TYPES_MS  # noqa: E402


SLOW_DOWN = b'''{"error": {"code": 429, "message": "Too many requests",
"errors": [{"reason": "rateLimitExceeded", "message": "Too many requests"}]}}'''


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class FakeGmail:
    """Stands in for the Gmail API. Every request takes `seconds`; each email is
    refused `refusals` times with Google's "slow down" error before it is returned."""

    def __init__(self, clock, seconds=0.1, refusals=0):
        self.clock, self.seconds, self.refusals = clock, seconds, refusals

    def users(self):
        return self

    messages = users

    def list(self, **_):
        return FakeRequest(self, {"messages": [{"id": str(n)} for n in range(20)]}, 0)

    def get(self, id, **_):
        return FakeRequest(self, {"id": id, "payload": {"headers": []}}, self.refusals)


class FakeRequest:
    def __init__(self, gmail, answer, refusals):
        self.gmail, self.answer, self.refusals = gmail, answer, refusals

    def execute(self):
        self.gmail.clock.sleep(self.gmail.seconds)
        if self.refusals:
            self.refusals -= 1
            raise HttpError(Response({"status": 429}), SLOW_DOWN)
        return self.answer


class ScanTimeTest(unittest.TestCase):
    def fetch(self, **gmail):
        clock = FakeClock()
        with patch.object(gmail_client, "time", clock):
            try:
                return gmail_client.fetch_latest_emails(FakeGmail(clock, **gmail)), clock.now
            except (HttpError, TimeoutError) as e:
                return e, clock.now

    def test_normal_scan_returns_all_emails(self):
        emails, _ = self.fetch()
        self.assertEqual(len(emails), 20)

    def test_short_rate_limit_is_retried(self):
        clock = FakeClock()
        gmail = FakeGmail(clock)
        with patch.object(gmail_client, "time", clock):
            answer = gmail_client._execute(FakeRequest(gmail, "ok", 2), deadline=15)
        self.assertEqual(answer, "ok")

    def test_rate_limit_on_every_email_gives_up_in_time(self):
        error, seconds = self.fetch(refusals=2)
        self.assertIsInstance(error, HttpError)
        self.assertLessEqual(seconds, 16)

    def test_slow_gmail_gives_up_in_time(self):
        error, seconds = self.fetch(seconds=4)
        self.assertIsInstance(error, TimeoutError)
        self.assertLess(seconds, 20)


class AdviceTest(unittest.TestCase):
    def test_risky_emails_mention_997_in_both_languages(self):
        for label in ("Phishing", "Suspicious"):
            self.assertIn("997", CAUTION_ADVICE[label])
            self.assertIn("997", ADVICE_MS[label])

    def test_malaysian_words_get_the_right_type(self):
        for word, expected in {
            "pautan": "Suspicious URL",
            "akaun": "Credential harvesting",
            "segera": "Urgency language",
            "hadiah": "Reward or prize bait",
            "lhdn": "Often impersonated name",
        }.items():
            self.assertEqual(get_indicator_type(word, 0.1), expected)
            self.assertEqual(get_indicator_type(word, -0.1), "Safe signal")

    def test_every_type_has_a_malay_name_and_usable_words(self):
        for name, words in INDICATOR_TYPES:
            self.assertIn(name, INDICATOR_TYPES_MS)
            for word in words:
                # clean_text() leaves only single a-z words, so anything else never matches
                self.assertRegex(word, r"^[a-z]+$")


if __name__ == "__main__":
    unittest.main()
