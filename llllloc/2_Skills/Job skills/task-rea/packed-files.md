# Packed, firmware and resource files: the full list (6 Dec 2026)

Read before the first REA command on one of these files. The route commands stay in SKILL.md, ROUTE THE TARGET. Moved here from that table on 6 Dec 2026 so SKILL.md stays under 16,500 characters.

## Packed or firmware files

First command: `inspect-artifact <file>`, then `extract-artifact` into a new folder in the job. Nothing more to install. REA never decrypts: an encrypted package stays unknown.

The formats it reads:
- a Bun `--compile` app, a Deno `deno compile` app
- an ESP32 image
- Intel HEX, S-record, UF2, DfuSe, U-Boot uImage
- a UEFI firmware volume or NVRAM store
- an iNES or NES 2.0 `.nes`
- a Unity AssetBundle, a WeChat `.wxapkg`
- an ISO 9660 disc image (never mounted; Rock Ridge, UDF, boot images not decoded)
- a macOS flat `.pkg` (install scripts never run)
- Android sparse, vbmeta, UBI, an Android DTBO
- a Qualcomm MBN, a uClinux bFLT
- a Nintendo DS or 64 ROM, a Game Boy (Color, GBA) ROM, a Switch NSO or NRO
- a PlayStation `PS-X EXE` (MIPS not disassembled)
- a Mega Drive or Genesis ROM
- an Apple Image4
- a MetaTrader `.ex4`/`.ex5` (body never decoded)
- an MCUboot image

Tips per format:
- A Bun or Deno app: read its extracted JavaScript with `analyze-javascript-application`.
- A Mega Drive `program.bin`: open as raw `m68k` with the entry at `rom.bus_start`.
- CPU or base unknown: `inspect-firmware-architecture-candidates`.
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

These readers came after rea-agents 7.0.0 (npm still 7.0.0 on 6 Dec 2026): check `--help` first. Missing there: say it is not in the current REA yet.
