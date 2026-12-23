#!/usr/bin/env python3
"""The dumper must not compile with a fallback destination address.

A payload that reads kernel memory and posts it somewhere must never have a DEFAULT somewhere. A
default is the address of whoever wrote the file, and nobody checks it: the build succeeds, the
payload runs, and the dump goes to the wrong machine. From the Pi that looks like a FAILED dump
rather than a MISDIRECTED one, which is the worse of the two because it reads as "the read didn't
work" and invites a retry.

The Makefile already refuses without DUMP_HOST. That is not enough and the gap is the point of
this test: the Makefile is one way to build this file. `clang main.c` is another, and it silently
took 127.0.0.1 from an `#ifndef DUMP_HOST` fallback in the source. A guard in the build system
does not constrain a compiler invoked directly; only the source constrains that.
"""
import os, re, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(REPO, "tools", "kcheck", "dumper", "main.c")
MAKEFILE = os.path.join(REPO, "tools", "kcheck", "dumper", "Makefile")


def code_only(src):
    """Strip comments before matching.

    The fix for this very defect documents the old code verbatim, so the raw file contains the
    string `#define DUMP_HOST "127.0.0.1"` inside a /* */ block explaining why it was removed.
    The first version of this test matched that comment and reported the defect still present
    after it was fixed - the THIRD time in one session that a check read its own documentation as
    evidence, and the second in a file written to prevent exactly that.
    """
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


class TestNoDefaultHost(unittest.TestCase):
    def setUp(self):
        self.src = code_only(open(SRC, encoding="utf-8").read())

    def test_the_source_mentions_dump_host_at_all(self):
        """Known positive: a file that never names DUMP_HOST would pass every check below."""
        self.assertIn("DUMP_HOST", self.src, "DUMP_HOST is not in the source at all")

    def test_there_is_no_fallback_define_for_the_host(self):
        m = re.search(r"#\s*define\s+DUMP_HOST\b([^\n]*)", self.src)
        self.assertIsNone(
            m, "main.c defines a default DUMP_HOST (%s): a direct `clang main.c` would build a "
               "payload that posts a kernel dump to that address"
               % (m.group(1).strip() if m else ""))

    def test_an_undefined_host_is_a_COMPILE_error(self):
        """Refusing is not enough; it has to refuse at compile time, in the source."""
        self.assertRegex(
            self.src, r"#\s*ifndef\s+DUMP_HOST\s*\n\s*#\s*error",
            "there is no #error on an undefined DUMP_HOST; the source does not refuse on its own")

    def test_the_port_may_have_a_default_but_the_host_may_not(self):
        """A wrong port fails loudly - connect() is refused. A wrong HOST can succeed and send
        the dump somewhere else, which is why only one of them gets a default."""
        self.assertIsNotNone(re.search(r"#\s*define\s+DUMP_PORT\b", self.src),
                             "DUMP_PORT lost its default; that was not the hazard")

    def test_the_makefile_still_refuses_too(self):
        """Belt and braces: the source guard is the one that always applies, but the Makefile
        error is the one a builder actually reads first."""
        mk = open(MAKEFILE, encoding="utf-8").read()
        self.assertIn("DUMP_HOST is undefined", mk, "the Makefile no longer refuses")


if __name__ == "__main__":
    unittest.main(verbosity=2)
