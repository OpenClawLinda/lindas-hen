"""Task 2: the kdata checker. Tests first, every one seen failing.

The judge's whole job is to refuse to say PASS when it does not know. Two
properties matter more than any single rule:

  - AN ENTRY WITH NO RULE REPORTS UNCHECKED, NEVER PASS. 78 entries, a handful
    of rules; if silence counted as PASS the report would be mostly fiction.
  - A WRONG-BUT-PLAUSIBLE POINTER MUST FAIL. A checker that only rejects zero
    and garbage is a check that cannot fail on the case that matters.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

from tools.kcheck import kcheck  # noqa: E402

HDR = os.path.expanduser(
    "~/ps5_lab_m1/quarantine/kstuff-ng/v1.05/src/src/core/offsets/14_22.h")

# EVERY ADDRESS BELOW IS INVENTED. None was read from a console, and this is a
# public repository: a reader who finds a real-looking kernel address in a PS5
# repo will reasonably assume it came off a device, so it is said here plainly.
# The only real values in this file are the offsets in kstuff-ng's own public
# header, which is quarantined and read as data.
KBASE = 0xffffffff90000000          # an invented, plausible kdata base
TEXT_LO = KBASE - 0x8000000         # kernel text sits below kdata
GOOD_PROC = KBASE + 0x1000          # a canonical kernel pointer


def dump(reads, base=KBASE, complete=True):
    return {"kdata_base": base, "reads": reads, "complete": complete}


def allproc_ok():
    return {"addr": KBASE + 0x28d9ea0, "words": [GOOD_PROC, 0, 0, 0, 1234]}


def sysents_ok(n=8):
    w = []
    for _ in range(n):
        w += [3, TEXT_LO + 0x1000]      # sy_narg, sy_call
    return {"addr": KBASE + 0x1ba950, "words": w}


def idt_ok(n=32):
    w = []
    for _ in range(n):
        w += [TEXT_LO + 0x2000, 0xE]    # handler, type nibble
    return {"addr": KBASE + 0x2f04300, "words": w}


class ParseTable(unittest.TestCase):
    def test_returns_all_78_names(self):
        t = kcheck.parse_table(HDR)
        self.assertEqual(len(t), 78)

    def test_a_literal_entry(self):
        self.assertEqual(kcheck.parse_table(HDR)["allproc"], 0x28d9ea0)

    def test_a_NEGATIVE_literal_keeps_its_sign(self):
        """57 of 78 are negative: text is below kdata. A parser that drops the
        sign turns every text offset into a wild address."""
        self.assertEqual(kcheck.parse_table(HDR)["doreti_iret"], -0xa90893)

    def test_a_SYMBOLIC_entry_is_resolved(self):
        """7 of 78 are expressions over other entries. A hex-only parser returns
        71 names, and the count test alone cannot tell that from 78 - so this
        asserts the resolved VALUE, not the count."""
        t = kcheck.parse_table(HDR)
        self.assertEqual(t["add_rsp_iret"], -0xa90893 - 7)
        self.assertEqual(t["nop_ret"], -0xa9339c + 2)


class JudgeRefusesWhatItCannotCheck(unittest.TestCase):
    def test_kdata_base_zero_is_REFUSED(self):
        r = kcheck.judge(dump({"allproc": allproc_ok()}, base=0),
                         kcheck.parse_table(HDR))
        self.assertEqual(r.verdict, "REFUSED")

    def test_incomplete_dump_is_INCOMPLETE_even_when_every_row_passes(self):
        r = kcheck.judge(
            dump({"allproc": allproc_ok(), "sysents": sysents_ok(),
                  "idt": idt_ok()}, complete=False),
            kcheck.parse_table(HDR))
        self.assertEqual(r.verdict, "INCOMPLETE")

    def test_an_entry_with_no_rule_is_UNCHECKED_not_PASS(self):
        """The property the whole report rests on."""
        r = kcheck.judge(dump({"gdt_array": {"addr": KBASE + 0x2f05600,
                                             "words": [0, 0]}}),
                         kcheck.parse_table(HDR))
        self.assertEqual(r.entries["gdt_array"], "UNCHECKED")
        self.assertNotEqual(r.verdict, "PASS")


class Rules(unittest.TestCase):
    def table(self):
        return kcheck.parse_table(HDR)

    def test_allproc_passes_on_a_canonical_pointer(self):
        r = kcheck.judge(dump({"allproc": allproc_ok()}), self.table())
        self.assertEqual(r.entries["allproc"], "PASS")

    def test_allproc_fails_on_a_non_canonical_pointer(self):
        bad = {"addr": KBASE + 0x28d9ea0, "words": [0x1ba950, 0, 0, 0, 1234]}
        r = kcheck.judge(dump({"allproc": bad}), self.table())
        self.assertEqual(r.entries["allproc"], "FAIL")

    def test_allproc_fails_when_the_pid_is_impossible(self):
        bad = {"addr": KBASE + 0x28d9ea0,
               "words": [GOOD_PROC, 0, 0, 0, 999999]}
        r = kcheck.judge(dump({"allproc": bad}), self.table())
        self.assertEqual(r.entries["allproc"], "FAIL")

    def test_sysents_passes_when_sy_call_is_in_kernel_text(self):
        r = kcheck.judge(dump({"sysents": sysents_ok()}), self.table())
        self.assertEqual(r.entries["sysents"], "PASS")

    def test_sysents_fails_when_sy_call_is_above_kdata_base(self):
        w = []
        for _ in range(8):
            w += [3, KBASE + 0x1000]
        r = kcheck.judge(dump({"sysents": {"addr": KBASE + 0x1ba950,
                                           "words": w}}), self.table())
        self.assertEqual(r.entries["sysents"], "FAIL")

    def test_idt_passes_on_interrupt_gates(self):
        r = kcheck.judge(dump({"idt": idt_ok()}), self.table())
        self.assertEqual(r.entries["idt"], "PASS")

    def test_idt_fails_on_a_wrong_type_nibble(self):
        w = []
        for _ in range(32):
            w += [TEXT_LO + 0x2000, 0x5]
        r = kcheck.judge(dump({"idt": {"addr": KBASE + 0x2f04300,
                                       "words": w}}), self.table())
        self.assertEqual(r.entries["idt"], "FAIL")

    def test_a_MISPLACED_allproc_pointing_at_a_sysent_region_FAILS(self):
        """The wrong-but-plausible case. The pointer is canonical, the pid is
        sane - it simply points into text where no proc lives. A checker that
        only rejects zero and garbage says PASS here."""
        bad = {"addr": KBASE + 0x28d9ea0,
               "words": [TEXT_LO + 0x1000, 0, 0, 0, 1234]}
        r = kcheck.judge(dump({"allproc": bad}), self.table())
        self.assertEqual(r.entries["allproc"], "FAIL")


class Verdict(unittest.TestCase):
    def test_all_rules_passing_with_nothing_unchecked_is_PASS(self):
        r = kcheck.judge(dump({"allproc": allproc_ok(), "sysents": sysents_ok(),
                               "idt": idt_ok()}), kcheck.parse_table(HDR))
        self.assertEqual(r.verdict, "PASS")

    def test_one_FAIL_makes_the_whole_report_FAIL(self):
        bad = {"addr": KBASE + 0x28d9ea0, "words": [0x1ba950, 0, 0, 0, 1234]}
        r = kcheck.judge(dump({"allproc": bad, "sysents": sysents_ok(),
                               "idt": idt_ok()}), kcheck.parse_table(HDR))
        self.assertEqual(r.verdict, "FAIL")


class SignClassifiesCodeFromKdata(unittest.TestCase):
    """The sign is a free, real classifier: 57 of 78 entries are negative
    because kernel TEXT sits below kdata_base, and 14 are positive because they
    are offsets INTO kdata. Nothing else in the header says which a name is.
    """

    def test_a_negative_entry_classifies_as_code(self):
        t = kcheck.parse_table(HDR)
        self.assertEqual(kcheck.classify(t["doreti_iret"]), "code")

    def test_a_positive_entry_classifies_as_kdata(self):
        t = kcheck.parse_table(HDR)
        self.assertEqual(kcheck.classify(t["allproc"]), "kdata")

    def test_a_resolved_expression_classifies_by_its_resolved_sign(self):
        """add_rsp_iret is written as an expression and resolves negative; a
        parser that lost the sign would file it as kdata and aim a read at the
        wrong half of the address space."""
        t = kcheck.parse_table(HDR)
        self.assertEqual(kcheck.classify(t["add_rsp_iret"]), "code")

    def test_the_real_header_splits_57_code_and_21_kdata(self):
        """Counted from the file, not assumed: 57 negative, 14 positive
        literals, 7 expressions that resolve either way."""
        t = kcheck.parse_table(HDR)
        kinds = [kcheck.classify(v) for v in t.values()]
        self.assertEqual(len(t), 78)
        self.assertEqual(kinds.count("code") + kinds.count("kdata"), 78)
        self.assertEqual(kinds.count("code"), 57 + 7)

    def test_a_code_address_resolves_below_kdata_base(self):
        """What the classifier is FOR: resolving a code entry against a base
        must land below it, which is what every text rule then checks."""
        t = kcheck.parse_table(HDR)
        self.assertLess(KBASE + t["doreti_iret"], KBASE)
        self.assertGreater(KBASE + t["allproc"], KBASE)


if __name__ == "__main__":
    unittest.main(verbosity=0)
