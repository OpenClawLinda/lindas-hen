"""kcheck: judge a kdata dump against kstuff-ng's 14.22 offset table.

The judge's first duty is to refuse. It says PASS only when a rule ran and
passed; a name with no rule is UNCHECKED and keeps the report off PASS. 78
entries carry rules for three, so silence counting as PASS would make the
report mostly fiction.
"""
import re
import sys

from tools.kcheck.rules_1422 import RULES

_DEF = re.compile(r"^\s*DEF\(\s*([A-Za-z_][A-Za-z_0-9]*)\s*,\s*(.+?)\s*\)\s*$")
_LITERAL = re.compile(r"^-?0[xX][0-9a-fA-F]+$|^-?\d+$")
# 7 of 78 entries are expressions over earlier names: DEF(nop_ret, wrmsr_ret + 2).
# A hex-only parser silently returns 71 and no count test can tell that from 78.
_EXPR = re.compile(r"^([A-Za-z_][A-Za-z_0-9]*)\s*([+-])\s*(-?0[xX][0-9a-fA-F]+|\d+)$")


class Report:
    def __init__(self, verdict, entries, reasons):
        self.verdict = verdict
        self.entries = entries
        self.reasons = reasons

    def text(self):
        out = ["VERDICT: %s" % self.verdict]
        for name in sorted(self.entries):
            out.append("  %-10s %-9s %s"
                       % (name, self.entries[name], self.reasons.get(name, "")))
        return "\n".join(out)


def parse_table(path):
    """name -> int for every DEF in the header, expressions resolved.

    Values are kept SIGNED: 57 of 78 are negative because kernel text sits
    below kdata_base. Dropping the sign turns every text offset into a wild
    address that still looks like a number.
    """
    table = {}
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = _DEF.match(line)
            if not m:
                continue
            name, raw = m.group(1), m.group(2)
            if _LITERAL.match(raw):
                table[name] = int(raw, 0)
                continue
            e = _EXPR.match(raw)
            if e and e.group(1) in table:
                base = table[e.group(1)]
                delta = int(e.group(3), 0)
                table[name] = base + delta if e.group(2) == "+" else base - delta
                continue
            raise ValueError("%s: cannot resolve DEF(%s, %s)" % (path, name, raw))
    return table



def classify(offset):
    """"code" or "kdata", from the SIGN alone.

    Kernel text sits BELOW kdata_base, so a code entry is stored negative and a
    kdata entry positive: 57 of 78 negative, 14 positive, 7 expressions that
    resolve either way. Nothing else in the header distinguishes them, which is
    why dropping the sign is not a cosmetic bug - it files a text offset as a
    kdata one and aims the read at the wrong half of the address space.
    """
    return "code" if offset < 0 else "kdata"


def judge(dump, table):
    """Report on a dump. REFUSED > FAIL > INCOMPLETE > UNCHECKED > PASS."""
    base = dump.get("kdata_base") or 0
    reads = dump.get("reads") or {}
    entries, reasons = {}, {}

    if not base:
        return Report("REFUSED", {}, {"": "kdata_base is 0: nothing can be judged"})

    for name, read in reads.items():
        rule = RULES.get(name)
        if rule is None:
            entries[name] = "UNCHECKED"
            reasons[name] = "no rule for this entry"
            continue
        ok, why = rule(read.get("words") or [], base)
        entries[name] = "PASS" if ok else "FAIL"
        reasons[name] = why

    if any(v == "FAIL" for v in entries.values()):
        return Report("FAIL", entries, reasons)
    if not dump.get("complete", False):
        return Report("INCOMPLETE", entries, reasons)
    if any(v == "UNCHECKED" for v in entries.values()):
        return Report("UNCHECKED", entries, reasons)
    return Report("PASS", entries, reasons)


def main(argv):
    if len(argv) >= 4 and argv[1] == "judge":
        import json
        with open(argv[2], encoding="utf-8") as fh:
            d = json.load(fh)
        r = judge(d, parse_table(argv[3]))
        print(r.text())
        return 0 if r.verdict == "PASS" else 1
    if len(argv) >= 3 and argv[1] == "--emit-reads":
        # KDATA_READ EMITS KDATA ONLY. The first version emitted all 78 entries,
        # 64 of them negative - kernel TEXT by classify() - each wrapped in a
        # macro called KDATA_READ. The name said kdata, the value said text, and
        # nobody reads 78 hex numbers while everybody reads the macro name. The
        # dumper only reads, so nothing would have failed loudly: 64 pointless
        # console reads, every one mislabelled.
        table = parse_table(argv[2])
        kdata = sorted(n for n, v in table.items() if classify(v) == "kdata")
        code = sorted(n for n, v in table.items() if classify(v) == "code")
        print("// %d kdata entries. %d CODE/TEXT entries excluded: a negative"
              % (len(kdata), len(code)))
        print("// offset is below kdata_base and is not a kdata read.")
        print("// Excluded: %s" % ", ".join(code))
        for name in kdata:
            print("KDATA_READ(%s, 0x%x)" % (name, table[name]))
        return 0
    sys.stderr.write("usage: kcheck.py judge <dump.json> <table.h>\n"
                     "       kcheck.py --emit-reads <table.h>\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
