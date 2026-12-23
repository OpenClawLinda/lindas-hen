# Building LINDA'S HEN on an Apple Silicon Mac

Exact commands that worked, in order, on macOS (Darwin 25.6, arm64). **The SDK's own release is not
enough on its own** — three of the five steps below exist only because the build failed without
them, and each failure named a different missing piece.

## 1. Homebrew packages

```bash
brew install cmake ninja keystone llvm@18 librsvg
```

| package | version installed | why |
|---|---|---|
| `cmake` | 4.5.2 | `prospero-cmake` drives it |
| `ninja` | 1.13.2 | generator |
| `keystone` | 0.9.2_1 | assembler, per the plan |
| `llvm@18` | 18.1.8 | the SDK's `bin/clang` is a **shell wrapper**, not a binary — it drives the host clang. This is why a Mac build is possible at all. |
| `librsvg` | 2.63.5 | `bootstrapper/CMakeLists.txt:23` needs `rsvg-convert` for SVG icon conversion. Not mentioned anywhere upstream; found by the build stopping on it. |

`xz` was already present (5.8.5).

## 2. The PS5 Payload SDK

Release `v0.50`, quarantined outside any repo at
`~/ps5_lab_m1/quarantine/ps5-payload-sdk/v0.50/` with `PROVENANCE.md`.

```
asset   ps5-payload-sdk.zip
sha256  2993a69e52fea04a32bf1753318fc60b3f918ab635bdf946870e7d1849557bb2
```

## 3. The part that is NOT in the SDK: PS5 libcurl

`source/util/CMakeLists.txt:102-110` hard-requires three files under
`$PS5_PAYLOAD_SDK/target/user/homebrew`:

```
include/curl/curl.h
lib/libcurl.a
etc/ca-bundle.crt
```

**The SDK release ships that directory empty** (one empty `include/`, zero files). The build stops
with `PS5 payload SDK libcurl and CA bundle are required for cheat catalog HTTP`.

`pacbrew-repo`'s README describes building these from source with `apt-get`, `pacman` and
`makepkg` — **Linux-only tooling, and it is easy to stop there and conclude a Mac build is
impossible.** It is not: the same project ships the built result as a release asset.

```bash
gh release download v0.41.1 --repo ps5-payload-dev/pacbrew-repo \
   --pattern "ps5-payload-dev.tar.gz"
tar xzf ps5-payload-dev.tar.gz -C "$PS5_PAYLOAD_SDK" \
   --strip-components=2 "opt/ps5-payload-sdk/target"
```

```
asset   ps5-payload-dev.tar.gz   (228 MB, 6891 entries)
sha256  e811bc2e4676c5bb7f80a8fe928d2985dce599996a5ca6b54da3e72699287887
```

The tarball is rooted at `opt/ps5-payload-sdk/`, hence `--strip-components=2`.

## 4. Build

```bash
export PS5_PAYLOAD_SDK=~/ps5_lab_m1/quarantine/ps5-payload-sdk/v0.50/sdk/ps5-payload-sdk
export PATH="/opt/homebrew/opt/llvm@18/bin:$PATH"
cd ~/ps5_lab_m1/lindas-hen
bash scripts/build.sh --release --jobs 8
```

`llvm@18` must be **ahead of** the system clang on `PATH`; the Homebrew caveat text says to add it
to `~/.zshrc`, which this does not do — it is set per-build so nothing else on the Mac changes.

## Notes for whoever follows

- `timeout` does not exist on macOS (it is GNU coreutils). Scripts that use it fail with
  `command not found`, not with a timeout.
- Nothing here is committed. The SDK and the package tarball stay in `quarantine/` with their
  sha256s, per `AGENTS.md`.

## Result, measured

```
build/bin/AniketosHEN.elf   8,789,232 bytes
sha256  e52b98f7a490c5f2f6d801b03cfd66e780861e9d72d10cc2bab805e447d33715
```

**It is a PS5 target binary, not a Mac one** — worth checking, because a cross-compile that
silently produced an arm64 Mach-O would exit 0 and leave a file of the right name just the same:

```
ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV), dynamically linked, stripped
class ELF64 · type DYN · machine x86-64
```

Other artefacts in `build/bin/`: `bootstrapper.elf` (46 MB, plus `.lzma`, `.lzma.size`, `.sha1`),
`daemon.elf` (23 MB), `util.elf` (15 MB), `shellui.elf` (5.7 MB), `test.elf` (44 MB),
`onion_elfldr.elf`, `kbm_agent.elf`, `ds4_agent.elf`.

Full build from clean: about 6 minutes at `--jobs 8`.

**The fork builds unchanged.** No source edit was needed — every fix was to the environment.
