"""One rule per kdata entry. A name with no function here is UNCHECKED.

The rules exist to fail on a WRONG-BUT-PLAUSIBLE value, not only on zero and
garbage. Each returns (ok: bool, why: str).
"""

CANONICAL = 0xffff800000000000     # a kernel pointer has the high half set
TEXT_SPAN = 0x8000000              # kernel text sits in [kdata - span, kdata)


def _canonical(v):
    return v >= CANONICAL


def _in_text(v, kdata_base):
    return (kdata_base - TEXT_SPAN) <= v < kdata_base


def allproc(words, kdata_base):
    """words = [p_next, _, _, _, p_pid]. The first proc must be a canonical
    kernel pointer that lives in DATA, not text, and carry a possible pid.

    The data check is what catches a pointer that is canonical and sane-looking
    but aimed into the text segment - no proc is ever there."""
    if not words:
        return False, "no words"
    p = words[0]
    if not _canonical(p):
        return False, "p_next 0x%x is not a kernel pointer" % p
    if _in_text(p, kdata_base):
        return False, "p_next 0x%x is inside kernel text; no proc lives there" % p
    if len(words) > 4:
        pid = words[4]
        if not (0 <= pid <= 9999):
            return False, "p_pid %d is outside 0..9999" % pid
    return True, "p_next in data, pid plausible"


def sysents(words, kdata_base):
    """words = [sy_narg, sy_call] x N. Each sy_call must point into kernel
    text, which is BELOW kdata_base - a sy_call at or above it is not code."""
    if len(words) < 16:
        return False, "need 8 entries, got %d words" % len(words)
    for i in range(8):
        narg, call = words[i * 2], words[i * 2 + 1]
        if not _in_text(call, kdata_base):
            return False, "sysent[%d].sy_call 0x%x is not in kernel text" % (i, call)
        if not (0 <= narg <= 8):
            return False, "sysent[%d].sy_narg %d is outside 0..8" % (i, narg)
    return True, "8 sysents, sy_call in text, sy_narg sane"


def idt(words, kdata_base):
    """words = [handler, type] x N. Gates 0..31 are interrupt gates: the type
    nibble is 0xE and the handler points into kernel text."""
    if len(words) < 64:
        return False, "need 32 gates, got %d words" % len(words)
    for i in range(32):
        handler, typ = words[i * 2], words[i * 2 + 1]
        if (typ & 0xF) != 0xE:
            return False, "gate %d type nibble 0x%x is not 0xE" % (i, typ & 0xF)
        if not _in_text(handler, kdata_base):
            return False, "gate %d handler 0x%x is not in kernel text" % (i, handler)
    return True, "32 interrupt gates, handlers in text"


RULES = {"allproc": allproc, "sysents": sysents, "idt": idt}
