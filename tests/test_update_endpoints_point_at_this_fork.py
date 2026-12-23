"""Every live update endpoint must point at this fork, not upstream.

WHY THIS IS A SAFETY TEST, not a branding one. The update manifest and the payload catalog are
fetched at runtime and their contents are installed. A fork whose endpoints still name the upstream
repository takes its updates and its payload list from a project it does not control, while
presenting itself as this one. Repointing them is the whole of the safety fix; this test is what
keeps them repointed.

COMMENTS ARE STRIPPED BEFORE MATCHING. A grep that counts its own explanatory comment reports a bug
that is already fixed, and a rule written to catch that would fire forever on the sentence
describing it. Credits, NOTICE and licence text legitimately name upstream and are not endpoints.
"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
UPSTREAM = re.compile(r"https?://[^\s\"'<>]*xS3Cx/AniketosHEN", re.I)
EXEMPT_NAMES = {"NOTICE.md", "THIRD_PARTY_LICENSES", "CREDITS.md"}
CODE_SUFFIXES = {".c", ".h", ".cpp", ".hpp", ".sh", ".py", ".json"}


def strip_comments(text, suffix):
    """Remove comment bodies so a URL inside an explanation is not read as an endpoint."""
    if suffix in {".c", ".h", ".cpp", ".hpp"}:
        text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
        text = re.sub(r"(?<!:)//[^\n]*", " ", text)   # (?<!:) so https:// is not a comment
    elif suffix in {".sh", ".py"}:
        text = re.sub(r"(?m)#[^\n]*", " ", text)
        text = re.sub(r'"""".*?"""', " ", text, flags=re.S)
        text = re.sub(r'"""' + r".*?" + r'"""', " ", text, flags=re.S)
    return text


def live_files():
    for p in (ROOT / "source").rglob("*"):
        if p.is_file() and p.suffix in CODE_SUFFIXES and p.name not in EXEMPT_NAMES:
            if "/tests/" in p.as_posix():
                continue          # fixtures deliberately carry upstream URLs; see the other test
            yield p
    for extra in ("scripts/release_hen.sh", "tools/sign_update.py"):
        p = ROOT / extra
        if p.is_file():
            yield p


class EndpointsPointAtThisFork(unittest.TestCase):
    def test_no_upstream_endpoint_in_live_code(self):
        offenders = []
        for p in live_files():
            body = strip_comments(p.read_text(errors="replace"), p.suffix)
            for m in UPSTREAM.finditer(body):
                offenders.append("%s: %s" % (p.relative_to(ROOT), m.group(0)))
        self.assertEqual(offenders, [], "live upstream endpoint(s):\n  " + "\n  ".join(offenders))

    def test_the_check_can_fail(self):
        """A known positive: the matcher must find an upstream URL when one is really there.

        Without this the test above passes equally well when the pattern is broken, which is the
        failure mode it exists to prevent.
        """
        sample = 'const char *u = "https://api.github.com/repos/xS3Cx/AniketosHEN/releases/latest";'
        self.assertTrue(UPSTREAM.search(strip_comments(sample, ".c")),
                        "the matcher cannot find a real upstream URL")

    def test_a_commented_url_is_not_an_endpoint(self):
        """The rule that makes this test honest: an explanation is not a live endpoint."""
        for suffix, sample in ((".c", '// was https://github.com/xS3Cx/AniketosHEN/releases\nint x;'),
                               (".sh", '# old: https://github.com/xS3Cx/AniketosHEN\ntrue')):
            self.assertIsNone(UPSTREAM.search(strip_comments(sample, suffix)),
                              "a commented URL was read as a live endpoint (%s)" % suffix)


if __name__ == "__main__":
    unittest.main(verbosity=2)
