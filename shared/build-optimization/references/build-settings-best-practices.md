# Build settings and their tradeoffs

Trace each candidate from `xcodebuild -showBuildSettings` to the owning
target, configuration, project or generator. Check the actual command in
the log. Toolchain defaults change. Keep an override only when there is a
measured benefit and the target still satisfies its contract.

| Symptom | Check | Preserve |
| --- | --- | --- |
| One edit recompiles a module | `SWIFT_COMPILATION_MODE` (incremental, often `singlefile` for Debug), invalidated inputs and generated sources | Whole-module optimization where required for distribution |
| Expensive Debug code generation | `SWIFT_OPTIMIZATION_LEVEL` (`-Onone`), `GCC_OPTIMIZATION_LEVEL` (`0`) | Release speed or size goals, intentionally optimized test builds |
| Duplicate architecture work | `ONLY_ACTIVE_ARCH` for local Debug builds | All required architectures in distributed products and CI |
| Time in dSYM generation | `DEBUG_INFORMATION_FORMAT` and symbol upload scripts | dSYMs needed for crash reporting, profiling and archives |
| Unexpected target variants | Compare triples, SDK, deployment target, `OTHER_SWIFT_FLAGS`, compiler and optimization flags | Feature flags, extensions, platform and ABI requirements |
| Serial module or linker dependencies | Explicit module scan costs, module maps, `CLANG_ENABLE_MODULES`, integrated driver and eager linking where supported | Correct dependencies and compatibility with the pinned Xcode version |
| Repeated compilation after branch switches | Check `COMPILATION_CACHE_ENABLE_CACHING`, actual cache hits and misses, path stability and cache storage | Reproducibility and a separate cold-cache comparison |

Compare changes with matching inputs and the metric that prompted the work.
Distinguish time spent downloading packages from compiler work. Check the
[benchmark contract](benchmark-artifacts.md) before comparing numbers.
Keep `@testable` access where required. Preserve language mode, isolation,
strict concurrency, signing and other correctness settings.
