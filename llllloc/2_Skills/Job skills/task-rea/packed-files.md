# Packed, firmware and resource files: the full list (6 Dec 2026)

Read before the first REA command on one of these files. The route commands stay in SKILL.md, ROUTE THE TARGET. Moved here from that table on 6 Dec 2026 so SKILL.md stays under 16,500 characters.

## Packed or firmware files

First command: `inspect-artifact <file>`, then `extract-artifact` into a new folder in the job. Nothing more to install. REA never decrypts: an encrypted package stays unknown.

The formats it reads:
- a Bun `--compile` app, a Deno `deno compile` app
- an ESP32 image
- Intel HEX, S-record, UF2, DfuSe, U-Boot uImage
- a UEFI firmware volume or NVRAM store (own readers: `inspect-uefi-firmware` map, `extract-uefi-firmware` picked files, `inspect-uefi-nvram` variables)
- an iNES or NES 2.0 `.nes`
- a Unity AssetBundle, a WeChat `.wxapkg`
- an ISO 9660 disc image (never mounted; Rock Ridge, UDF, boot images not decoded)
- a macOS flat `.pkg` (install scripts never run)
- Android sparse, vbmeta, UBI, an Android DTBO
- a Qualcomm MBN, a uClinux bFLT
- a Linux romfs image (needs a rea-agents newer than 7.1.0; never mounted; links not followed, devices listed as omissions)
- an Amiga Hunk load or object file (newer than 7.1.0; relocations counted, not applied; object files extract nothing)
- a Nintendo DS or 64 ROM, a Game Boy (Color, GBA) ROM, a Switch NSO or NRO
- a PlayStation `PS-X EXE` (MIPS not disassembled)
- a Mega Drive or Genesis ROM
- an Apple Image4
- a MetaTrader `.ex4`/`.ex5` (body never decoded)
- an MCUboot image
- a Windows Prefetch `.pf` (newer than 7.1.0; v17 and v23 give the program name, its hash and the run count; a run count records prefetching, not that a user ran it; MAM-compressed files stay unsupported)
- a classic Mac OS PEF (`Joy!peff`) container (newer than 7.1.0; CFM entry points, imports and exports listed; relocations not applied)
- a Lua 5.1 to 5.4 `luac` chunk (`\x1bLua`, check `--help` first): one member per function prototype, `prototypes/NNNN/code.bin` (its instruction array). Constants and debug names are not decoded, nothing is disassembled or run: a Lua disassembler for the reported version reads the bytes. LuaJIT (`\x1bLJ`) is not recognized

Tips per format:
- A Bun or Deno app: read its extracted JavaScript with `analyze-javascript-application`.
- A Mega Drive `program.bin`: open as raw `m68k` with the entry at `rom.bus_start`.
- CPU or base unknown: `inspect-firmware-architecture-candidates`. After 7.1.0 it also finds an ELF dynamic table left in a raw dump (`objcopy -O binary` of a PIE) and gives the load base, dynamic symbols and relocations.
- An Amiga code hunk `hunk-<n>-code.bin`: open as raw `m68k` with an even entry at the chosen base.
- Vector table: `inspect-firmware-vector-table`.
- Peripheral addresses: `inspect-firmware-mmio`.
- System-register instructions: `inspect-procedure-hardware-instructions`.
- ESP32 NVS: `inspect-esp-nvs`.
- ESP8266 is never detected: only when he says so, format `esp8266-image`.

## .NET resource sets, WPF views, protobuf and feature map (REA trees 31e50b8, 2f30d13)

- A managed `.exe` or `.dll` that embeds resources lists them with `inspect-artifact` (as `dotnet-assembly`). Each embedded resource is a member holding its stored bytes. Linked resources are only named.
- A `.resources` file (magic `0xBEEFCACE`), such as a WPF app's `<Assembly>.g.resources`: `inspect-artifact` with no provider, then `extract-artifact` for the members he needs. Strings come out as UTF-8, byte arrays and streams as their payload. Serialized objects are listed by type and never deserialized: never claim what they hold. Names that collide as paths extract one at a time. `name_hash_matches` false, or root `name_hashes_sorted` false, means the app's own lookups by name fail.
- Flow for a WPF app: `inspect-artifact App.exe`, `extract-artifact App.exe` into the job, `extract-artifact` on the `App.g.resources` it gave, then `inspect-baml <view>.baml`. It shows the element tree with types, `x:Name`, dictionary keys, code-behind connection IDs, property values with converters and markup extensions, `Binding` paths and `StaticResource`/`DynamicResource` keys. WPF's own type names come from a fixed table. Geometry and system resource keys are named, not decoded.
- Feature map of a managed app (REA tree 2f30d13): `inventory-managed-features App.exe --json` lists the enums it defines (names ending in Type, Kind, Mode or Category are marked), each enum constant passed straight into a call (such as a localization key) with method token and IL offset, and GUID literals. Obfuscation renames types but keeps enum values and literals, so these sites lead to the code behind a feature. Enums defined in another assembly keep `member` null: run it again on that localization or contracts assembly to name the values. It only lists, never changes anything. Computed values and GUIDs built from bytes are in `limitations`.
- An assembly that uses Google.Protobuf: `recover-protobuf-descriptors <dll>` returns its `.proto` files and a FileDescriptorSet to pass as a capture's descriptor set. Encrypted or run-time strings are out of reach: an empty result is no proof that no protobuf is used.

## Rust libraries made with UniFFI (REA tree 31e50b8)

A PE or ELF library with `uniffi_*` or `UNIFFI_META_*` exports: `inspect-uniffi-library <file>`. It lists objects, constructors, methods, functions, callback interfaces, the contract version and checksums without loading the library. It recovers names, not argument or return types. A method two object names could own sits under the longer name: that owner is not confirmed (INFERRED).

These readers came after rea-agents 7.0.0 (7.1.0 on npm 10 Dec 2026): check `--help` first. Missing there: say it is not in the current REA yet.

## Captures (REA tree 17db1d3, 14 Dec 2026)

- Write steps go through the app's own forms and buttons, so each request carries what the app really sends; a create keeps the new object's ID with `save_response`, and IDs are never guessed.
- A recording that keeps request or response bodies: a throwaway test account and made-up data, `header_values` off. Every token, key or session value the sign-in returns is marked `secret: true` in that step's `save_response` before recording, because body capture can keep it even when the password was a secret. Unsure what needs hiding: use an already cleaned HAR. The recording stays on his Mac; check it for private values before it goes anywhere.
- A browser window that is minimized or covered can return captures and screenshots that succeed but show stale animation, canvas frames and timer text (Chromium throttles hidden pages). Repeated identical captures: ask him to bring the window to the front and capture again; until then report what was seen and flag possible throttling.
- Network captures read with Wireshark tshark 4.x or 5.x.
- JavaScript source recovery (`recover_javascript_sources`) runs only on Linux x64 with Wakaru and `prlimit`, so not on his Mac. When a recovery tool already made a modules folder, run `analyze-javascript-application` on that folder.
- A Linux kernel module also lists `CONFIG_EXTENDED_MODVERSIONS` CRCs, `__ksymtab_strings` and `__kcrctab` exports: lists only, symbol roles not assigned, `__kcrctab` CRCs not decoded.

## Visual Basic 6 native OCX or DLL (REA tree 6dc2c89, 16 Dec 2026)

A static read only, with the native tools of the SKILL.md native binary row. REA has no VB6 decoder: nothing here needs a newer rea-agents.
- A `.ocx` or `.dll` name, PE32 or an `MSVBVM60.DLL` import does not prove VB6 native code. Back it with VB project and object tables, method-table links, thunks and native entry code. P-Code is not x86: when the compile mode stays unknown, say so.
- TYPELIB gives the public interface only, never the body. Keep interface, native entry and guessed private parts apart. The same field offset or vtable slot in another class is not the same property.
- Reuse the session's evidence: one focused `analyze_function`, then page it with `inspect_analysis_view`. The last page is not full source recovery. Read the reported ranges and raw instructions: a linear window can run into padding or the next function.
- Runtime helper names and ordinals are guesses until checked. Field accessors, object Get and Set, Variant and String conversions, array bounds and error cleanup each need their own proof before a rebuild.
- Keep the behavior details: a WORD store, Empty, Null, a null BSTR and an empty String all differ. Return value, ByRef copyback, Boolean WORD, EAX and HRESULT are separate channels. A bounds-error helper may return.
- Strings and method names never prove a business rule or a database schema. A compiled match is not the original source.
- Never load, register or activate the OCX (COM) to read it. Running it is a separate question for his word (rule 2).

## Python wheels and YARA-X (REA tree 6b2fce4, 17 Dec 2026)

Both need a rea-agents newer than 7.1.0: check `--help` first.
- A Python wheel `.whl`: `inspect-python-wheel <file>`, never installed, imported or fetched from an index. It gives name, version, requirements, tags, entry points, modules and native extensions, and checks each member against the wheel's own `RECORD`. Only `verified` means hashed and matched. `hash-mismatch`, `size-mismatch` and `not-listed` are findings to report. `verified` agrees with the wheel only, not with its publisher: compare the artifact SHA-256 with the index's digest for that. Coverage `partial`: raise `max_verified_bytes`. Go on into a native extension with `extract-artifact`, into bytecode with `inspect-python-pyc`.
- `inspect-yara-matches` now also runs YARA-X `yr` when `yara` is missing (`implementation` says which). A `yr` scan error fails the call instead of giving partial matches.

## One whole evidence record (REA tree 44763ae, 18 Dec 2026)

The complete JSON of one record: `inspect-analysis-view` with view kind `evidence-json` on its evidence ID, one page at a time. For a few facts, the producer's own views are enough. A read refused for size gives the exact paging call in `error.data.next`. The MCP `resources/read` route is not used here.
