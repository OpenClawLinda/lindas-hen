# Glossary: LINDA'S HEN

**kstuff**: The kernel patch payload that lets the console run fake-signed programs and packages. It needs
exact positions inside one firmware's kernel.
_Avoid_: kernel mod, HEN (the HEN is the whole toolbox; kstuff is one part)

**Offset table**: The list of kernel positions kstuff (or libhijacker) needs for one firmware version.

**kdata entry**: An offset table entry that points into the kernel's data, so its value can be checked by
reading memory on a live console.

**Code entry**: An offset table entry that points into kernel code (gadgets, functions, patch windows). It
cannot be checked by reading on a console whose kernel code is execute-only; only a load tests it.

**Verified firmware**: A firmware version whose offset table has passed every read-only kdata check on a real
console of that version, and whose test load succeeded.
_Avoid_: supported (upstream uses "supported" for versions nobody tested on 14.x)

**Plugin**: A .sprx/.prx/.elf the plugin loader injects into a running game (e.g. mvfg for GTA).
