#!/usr/bin/env python3
"""The kcheck dumper must contain no kernel write, ever.

It runs on the owner's console while it holds a jailbroken session that cost a full elnino series to
obtain. A stray write could end that session. This is the cheapest possible guard - a grep over
the source - and its whole value depends on being able to FAIL, so the last test plants a write
and checks that it is caught.
"""
import os, re, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(REPO, "tools", "kcheck", "dumper", "main.c")

# Every PS5 SDK entry point that writes kernel memory or changes kernel state.
WRITES = ["kernel_copyin", "kernel_setlong", "kernel_setint", "kernel_setshort", "kernel_setchar",
          "kernel_set_ucred", "kernel_set_proc", "kernel_write"]


def code_without_comments(src):
    """Strip comments before matching.

    A file that documents "there is no kernel_copyin here" contains the string kernel_copyin. A
    grep over raw text then reports a write that does not exist - and the fix for that, deleting
    the sentence, makes the file less clear rather than safer. Strip first.
    """
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


def writes_in(src):
    code = code_without_comments(src)
    return [w for w in WRITES if re.search(r"\b%s\s*\(" % re.escape(w), code)]


class TestDumperIsReadOnly(unittest.TestCase):
    def setUp(self):
        self.src = open(SRC, encoding="utf-8").read()

    def test_the_source_exists(self):
        self.assertTrue(os.path.exists(SRC), "the dumper source is missing: %s" % SRC)

    def test_it_does_read_kernel_memory(self):
        """The known positive. Without this, a file that reads nothing at all would 'pass' the
        read-only check while being no dumper."""
        self.assertIn("kernel_copyout", code_without_comments(self.src),
                      "no kernel_copyout: this is not a dumper, so 'no writes' proves nothing")

    def test_it_contains_no_kernel_write(self):
        found = writes_in(self.src)
        self.assertEqual(found, [], "kernel write(s) in the dumper: %s" % found)

    def test_the_check_can_fail(self):
        """Plant a write and confirm the matcher catches it. A guard nobody has seen refuse is a
        guard nobody knows works."""
        planted = self.src + "\nvoid planted(void){ kernel_copyin(0, 0, 0); }\n"
        self.assertEqual(writes_in(planted), ["kernel_copyin"],
                         "the matcher did NOT catch a planted kernel_copyin")

    def test_a_write_named_only_in_a_comment_is_not_a_finding(self):
        """The other direction: documentation must not read as a defect."""
        commented = self.src + "\n/* there is deliberately no kernel_copyin( here */\n"
        self.assertEqual(writes_in(commented), [],
                         "a mention inside a comment was counted as a real write")

    def test_complete_is_only_set_after_the_reads(self):
        """A payload that faults halfway must never read as a pass for entries never reached."""
        code = code_without_comments(self.src)
        self.assertIn('\\"complete\\":true', code.replace('"complete":true', '\\"complete\\":true'),
                      "no complete:true marker found at all")
        i_true = code.find('complete\\":true') if 'complete\\":true' in code else code.find('"complete":true')
        i_read = code.rfind("kernel_copyout")
        self.assertGreater(i_true, i_read,
                           "complete:true is emitted BEFORE the last kernel_copyout")


if __name__ == "__main__":
    unittest.main(verbosity=2)
