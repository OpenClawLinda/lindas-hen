# LINDA'S HEN phase A: kstuff on 14.22 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prove kstuff-ng v1.05's 14.22 offset table on the owner's live jailbroken 14.22 console, then ship LINDA'S HEN with kstuff (and ShadowMountPlus, which needs it) enabled on exactly 14.22.

**Architecture:** A tiny read-only payload dumps raw kernel-data words at the table's kdata entries; all judgement happens on the Mac in a tested Python checker. Only if every check passes does one kstuff-ng load run, with the owner present. The fork then swaps kstuff-lite for the pinned kstuff-ng blob and adds an exact-version allow-list to its firmware gate.

**Tech Stack:** PS5 Payload SDK (ps5-payload-dev/sdk, clang cross-toolchain, `kernel_copyout`, `KERNEL_ADDRESS_DATA_BASE`), Python 3 + unittest (stdlib) on the Mac, the fork's CMake build (`macos-debug` preset).

**Spec:** `docs/lindas-hen/DECISIONS.md` (with `GLOSSARY.md`).

## Global Constraints

- kstuff-ng release v1.05, `kstuff.elf` sha256 `9eaf97eb17fe570ae8d30d553ff4b980252304ee06826070a5c565245e20bdcf`; source commit `544e13614e605324f4614257b9e5a9959c9f79f1`; table `src/core/offsets/14_22.h`.
- Table addressing: every entry is `kdata_base + value` (`src/core/offsets.c:7`).
- Firmware words: AniketosHEN packs major.minor in the top 16 bits, so 14.22 = `0x14220000`; 13.60 = `0x13600000`.
- Console rules: the checker payload only READS kernel memory. One console action at a time, prediction written first, sent through the lab's console lane. The kstuff load happens only after every check passes AND with the owner at the console.
- **Public fork, private data:** this fork is PUBLIC. Anything read from the owner's console (dumps, kernel addresses, slides, checker reports, walks built on the trace) stays in the PRIVATE lab repo (OpenClawLinda/ps5-1422-lab), never in this repo. The fork carries code, tests with synthetic fixtures, and facts from public sources only. Publishing console-derived values is the owner's decision alone.
- Third-party binaries live in `~/ps5_lab_m1/quarantine/` with PROVENANCE.md and are never committed.
- GPL-3.0: keep upstream headers, NOTICE.md, credits; add our changes to NOTICE.md.

## Review Focus

1. **Wrong-but-plausible kdata value:** a pointer that is non-zero and kernel-shaped but points at the wrong object must FAIL. Structural checks (below), not "non-zero", decide.
2. **kdata_base read wrong or zero:** every derived address is then wrong. The checker must refuse to judge when the base isn't a canonical kernel address.
3. **A firmware other than 14.22 (e.g. 14.20) after the gate change:** kstuff must NOT load. Exact-version allow-list, tested.
4. **Payload fault mid-dump:** a partial dump must read as INCOMPLETE, never as "pass" for the missing entries.
5. **Update checker still pointing upstream:** LINDA'S HEN must never fetch AniketosHEN's releases (`update_manifest.hpp:21-22`, `payload_catalog_policy.hpp:11-12`).

---

### Task 1: Mac toolchain builds the fork unchanged

**Files:** none changed; `docs/lindas-hen/BUILD-MAC.md` (create: exact install commands that worked).

- [ ] **Step 1:** Install PS5 Payload SDK, llvm@18, cmake, ninja, xz, keystone (Homebrew); set `PS5_PAYLOAD_SDK`.
- [ ] **Step 2:** Run `scripts/build.sh --release --jobs 8`. Expected: `build/bin/AniketosHEN.elf` exists.
- [ ] **Step 3:** Record the commands and output sizes in BUILD-MAC.md; commit.

### Task 2: kdata checker (Mac side, TDD)

**Files:** Create `tools/kcheck/kcheck.py`, `tools/kcheck/rules_1422.py`, `tests/kcheck/test_kcheck.py`.

**Interfaces:**
- Produces: `judge(dump: dict, table: dict) -> Report` where `dump = {"kdata_base": int, "reads": {name: {"addr": int, "words": [int,...]}}, "complete": bool}`, `table = {name: int}` parsed from 14_22.h by `parse_table(path) -> dict[str,int]`; `Report.verdict in {"PASS","FAIL","INCOMPLETE","REFUSED"}`, `Report.rows: list[(name, verdict, reason)]`.

- [ ] **Step 1: failing tests** (`test_kcheck.py`):
  - `parse_table` on the real 14_22.h returns 78 names; `table["allproc"] == 0x28d9ea0`.
  - `judge` with `kdata_base == 0` returns `REFUSED`.
  - `judge` with `complete=False` returns `INCOMPLETE` even if all present rows pass.
  - allproc rule: first word must be a canonical kernel pointer (`>= 0xffff800000000000`), and the dump of that proc must carry `p_pid` in 0..99999 (fixture both ways).
  - sysents rule: for the first 8 entries, `sy_call` lies inside `[kdata_base - 0x8000000, kdata_base)` (kernel text sits below kdata) and `sy_narg <= 8`; one entry outside → FAIL.
  - idt rule: gate 0..31 type nibble == 0xE and handler inside the same text range.
  - a non-zero but misplaced allproc (points at a sysent-looking region) → FAIL.
- [ ] **Step 2:** Run `python3 -m unittest discover -s tests/kcheck -v`. Expected: FAIL (module missing).
- [ ] **Step 3:** Implement `parse_table`, `judge` and the rules in `rules_1422.py` (one function per kdata entry; entries with no rule are reported `UNCHECKED`, never PASS).
- [ ] **Step 4:** `python3 -m unittest discover -s tests/kcheck -v` → PASS. Commit.

### Task 3: kdata dumper payload (console side)

**Files:** Create `tools/kcheck/dumper/main.c`, `tools/kcheck/dumper/Makefile`.

**Interfaces:** Consumes the read list from Task 2 (`names + offsets + word counts`, generated into `reads_1422.h` by `kcheck.py --emit-reads`). Produces a JSON dump (Task 2's `dump` shape) sent over TCP to the Pi (host and port as build-time defines).

- [ ] **Step 1:** `kcheck.py --emit-reads 14_22.h > reads_1422.h`; test: the header lists every kdata entry from DECISIONS.md section 3 and no code entry.
- [ ] **Step 2:** `main.c`: read `KERNEL_ADDRESS_DATA_BASE`, then `kernel_copyout` each entry's words; second-level reads only where a rule needs them (allproc's first proc). `complete=true` only after the last read. No kernel writes anywhere: grep test that the source contains no `kernel_copyin`/`kernel_setlong`.
- [ ] **Step 3:** Build with the SDK. Record the ELF sha256 in the lab authorisation.
- [ ] **Step 4:** Commit.

### Task 4: run the check on the owner's console (lab console lane)

- [ ] **Step 1:** Lab authorisation file quoting the owner ("q4 yes q5 yes q6 yes"), prediction written: PASS expected on every ruled entry, with what FAIL/INCOMPLETE would mean.
- [ ] **Step 2:** Console lane sends the dumper ELF once to the loader; the Pi receives the dump.
- [ ] **Step 3:** `kcheck.py judge dump.json 14_22.h` → report. the owner sees it. Anything but PASS on all ruled entries: stop; phase A falls back to measuring our own table.

### Task 5: the one kstuff-ng load (the owner present)

- [ ] **Step 1:** Prediction: success = kstuff reports running and a known homebrew FSELF launches; failure = kernel panic (console restarts).
- [ ] **Step 2:** Console lane sends the pinned kstuff-ng `kstuff.elf` once. the owner reports what the screen shows.
- [ ] **Step 3:** On success, record 14.22 as a *verified firmware* (GLOSSARY) in the PRIVATE lab repo only. A public statement that it works on a real console is a disclosure even with no addresses in it; that, and pushing Task 6's allow-list (which implies it) to this public repo, is the owner's call at release time.

### Task 6: wire kstuff-ng into the fork with an exact allow-list

> Develop on a LOCAL branch; push to this public repo only on the owner's go (see Task 5 Step 3).

**Files:** Modify `scripts/sync_dependencies.sh:24-31`, `payloads.json` (id `kstuff-lite`), `.gitmodules`, `source/bootstrapper/source/bootstrap_safety.cpp:18-25,90-100`, `source/bootstrapper/source/launch_pipeline.c` (`ONION_KSTUFF_MAX_FIRMWARE`). Test: the fork's existing host tests dir (`bootstrap_safety` test; create `test_kstuff_gate` if none).

**Interfaces:** Produces `bool bootstrap_kstuff_allowed(uint32_t firmware_version)`: true for `<= 0x13600000` and for each value in `kKstuffVerifiedFirmware[] = {0x14220000}`; replaces `bootstrap_kstuff_too_new` at its call sites.

- [ ] **Step 1: failing tests:** allowed(0x13600000) true; allowed(0x14220000) true; allowed(0x14200000) false; allowed(0x14230000) false; allowed(0x14400000) false.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement; repoint the kstuff pin to kstuff-ng v1.05 with the sha256 from Global Constraints.
- [ ] **Step 4:** Tests PASS; full build PASS. Commit.

### Task 7: never fetch upstream releases

**Files:** Modify `source/include/onion/update_manifest.hpp:21-22`, `source/libonion_payload_catalog/include/onion/payload_catalog_policy.hpp:11-12`, `scripts/release_hen.sh`.

- [ ] **Step 1: failing test:** grep test asserting no `xS3Cx/AniketosHEN` URL remains in source/ outside NOTICE/credits and comments (strip comments before matching).
- [ ] **Step 2:** Repoint to `OpenClawLinda/lindas-hen`. Tests PASS. Commit.

(Rebrand, logo and phase B, libhijacker 14.22 for plugins such as mvfg, are separate plans once the owner answers Q7/Q8 and the libhijacker map lands.)
