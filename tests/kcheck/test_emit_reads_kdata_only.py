#!/usr/bin/env python3
"""The read list the dumper consumes must contain kdata entries ONLY.

MERGED 2026-12-23 from two files written independently at this same path, by
coverage and not by line count. Five assertions came from the builder lane's
spec, four from this one; the duplicates were collapsed deliberately and every
distinct behaviour is kept. Neither original was a subset of the other.

kstuff-ng stores kernel TEXT offsets as negative and kdata offsets as positive
against the same base, which is what kcheck's classify() is built on. A read list
carrying the negative entries aims the dumper at kernel text:

  - pointless: the rules that judge the table are kdata rules; a text byte has none
  - misleading: each line is emitted as KDATA_READ(...), a macro whose NAME says
    kdata while its value says text, and reading the name instead of the value is
    how a wrong list passes review
  - 64 of 78 entries are text, so it is also 64 console reads for nothing

Not a safety issue - the dumper only ever reads - which is PRECISELY why nothing
would fail loudly if this were wrong.
"""
import os
import re
import subprocess
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TABLE = os.path.expanduser(
    "~/ps5_lab_m1/quarantine/kstuff-ng/v1.05/src/src/core/offsets/14_22.h")


def emit():
    r = subprocess.run([sys.executable, "-m", "tools.kcheck.kcheck",
                        "--emit-reads", TABLE],
                       capture_output=True, text=True, cwd=REPO)
    # A FAILING COMMAND FAILS THE TEST; it does not skip it. Skipping on a
    # non-zero exit would turn a broken emit-reads into a green run, which is
    # the shape this whole file exists to catch.
    if r.returncode != 0:
        raise AssertionError("emit-reads exited %d: %s"
                             % (r.returncode, r.stderr.strip()[:200]))
    return r.stdout


@unittest.skipUnless(os.path.exists(TABLE), "quarantined table not on this machine")
class TestEmitReadsIsKdataOnly(unittest.TestCase):
    def setUp(self):
        self.out = emit()
        self.entries = re.findall(
            r"KDATA_READ\(\s*([A-Za-z_]\w*)\s*,\s*(-?0x[0-9a-fA-F]+)\s*\)", self.out)

    def test_it_emits_something(self):
        """THE CONTROL, and the only test that fails honestly on empty output.
        Every assertion below is universal - "none are negative", "none are
        code" - and a universal claim over an empty list is TRUE. This one is
        existential, so it is false instead. It looks like filler and it is the
        only one that cannot pass vacuously."""
        self.assertTrue(self.entries, "emit-reads produced no KDATA_READ lines")

    def test_every_emitted_entry_is_positive(self):
        """Stated this way round on purpose: "are any negative" and "are all
        positive" differ the moment a value is NEITHER - 0, or unparsed."""
        for name, val in self.entries:
            self.assertGreater(int(val, 16), 0, "%s = %s is not a kdata offset" % (name, val))

    def test_no_code_entry_is_emitted(self):
        for name, val in self.entries:
            self.assertFalse(val.startswith("-"), "code entry %s emitted" % name)

    def test_named_code_entries_are_absent(self):
        """By NAME, so this holds even if classify() is wrong in the same
        direction as the filter: a check that shares its subject's bug is no
        check. These three are negative in the header, read by eye."""
        got = {n for n, _ in self.entries}
        for name in ("add_rsp_iret", "doreti_iret", "aslr_fix_end"):
            self.assertNotIn(name, got)

    def test_the_known_kdata_anchors_survive(self):
        """Excluding code must not also drop the entries the rules judge. A
        filter that dropped EVERYTHING would pass every exclusion test above."""
        got = {n for n, _ in self.entries}
        for name in ("allproc", "idt", "sysents"):
            self.assertIn(name, got)

    def test_the_macro_name_matches_what_the_line_holds(self):
        """KDATA_READ must not be the label on a text address. A name that lies
        about its value is how the wrong list gets reviewed and approved."""
        for name, val in self.entries:
            self.assertNotIn("-", val, "KDATA_READ labels a text offset: %s" % name)

    def test_exactly_the_14_kdata_entries_are_emitted(self):
        """Counted from the header: 78 total, 64 code, 14 kdata."""
        self.assertEqual(len(self.entries), 14)

    def test_the_excluded_entries_are_ACCOUNTED_FOR(self):
        """Absent and UNNAMED would pass every test above while leaving the next
        reader unable to tell "considered and excluded" from "forgotten"."""
        self.assertIn("64", self.out)
        self.assertRegex(self.out, r"(?i)code|text")


if __name__ == "__main__":
    unittest.main(verbosity=0)
