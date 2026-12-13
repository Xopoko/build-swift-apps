---
name: apple-firmware-inspector
description: Inspect IPSWs, kernelcaches, dyld shared caches, entitlements and Mach-O files with ipsw.
---

# Apple Firmware Inspector

Identify the binary, OS build, device or platform and architecture. Prefer
the supplied artifact. For a required download, confirm the build and size
before fetching. An arbitrary latest firmware may have different symbols.

Use `ipsw version` and subcommand help to check the installed CLI. For a
symbol lookup verify the UUID and address space first. Limit output to the
needed image, class or symbol. Work on a copy when extracting files.

| Question | Reference |
| --- | --- |
| Locate or extract the correct IPSW, OTA or SDK | [Downloads](references/download.md) |
| Inspect a framework or resolve a dyld cache symbol | [dyld](references/dyld.md) |
| Identify a kernelcache or KEXT version | [Kernel](references/kernel.md) |
| Read entitlements from a binary or inventory | [Entitlements](references/entitlements.md) |
| Inspect Objective-C or Swift declarations | [Class dumps](references/class-dump.md) |
| Identify slices, load commands or symbols | [Mach-O](references/macho.md) |

Report the artifact version and identity, commands used, evidence and
remaining uncertainty. Private declarations do not establish supported API
availability. For an app's local trust failure use `macos-signing-inspector`.
