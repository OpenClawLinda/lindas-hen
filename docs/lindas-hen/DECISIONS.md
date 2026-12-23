# LINDA'S HEN: decisions (spec)

LINDA'S HEN is OpenClawLinda's fork of AniketosHEN v0.04w (GPL-3.0), made to work on PS5 firmware 14.22.
Decided with the owner on 2026-12-22.

1. **"100% compatible"** means every feature that can work on 14.22 works, kstuff included, once its 14.22
   kernel offsets are proven on a real 14.22 console. Anything that truly cannot work is labeled in the UI.
   Nothing is faked or silently enabled.
2. **kstuff source:** replace the bundled kstuff-lite v1.11 (1.00-13.60) with kstuff-ng v1.05
   (EchoStretch/kstuff-ng, release sha256 9eaf97eb17fe570ae8d30d553ff4b980252304ee06826070a5c565245e20bdcf),
   whose source carries a 14.22 offset table (src/core/offsets/14_22.h, 78 entries, retail kernel
   SHA-256 c2ee7796...b17d). That table is not release-claimed and not tested. Measuring our own table is the
   fallback, used only if theirs fails our checks.
3. **Verification before any kernel write:** read-only checks on the owner's live jailbroken 14.22 console of every
   table entry that can be checked by reading (kernel data). Every checked entry must pass, and the owner sees the
   results before anything loads.
4. **Final load risk accepted:** one kstuff-ng test load, with the owner at the console. A wrong code-side entry can
   panic the kernel (crash and restart, ending the jailbreak session). Patches are RAM-only.
5. **Public fork** at github.com/OpenClawLinda/lindas-hen (the owner's choice). AniketosHEN/OnionHEN credits,
   NOTICE.md, per-file headers and THIRD_PARTY_LICENSES stay. AniketosHEN's GPLv3 7(e) term requires our own
   name and logo.
6. **mvfg** (owner): frame generation and other settings for GTA, a game plugin. Plugins load through the
   plugin loader, which injects with libhijacker; libhijacker's offsets.cpp has no 14.22 entries. That is
   phase B.
7. **Gate shape:** kstuff loads on 13.60 and below (upstream behavior) and on firmware versions on an explicit
   verified list. Today that list is exactly 14.22. Never a "<= 14.22" range that would admit unverified
   14.00-14.21.

Open: logo (design from the OpenClawLinda launcher style, the owner approves) and rebrand depth (visible rebrand,
keep the onion_* internals).
