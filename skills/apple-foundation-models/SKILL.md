---
name: apple-foundation-models
description: "Build and test on-device AI features with Apple's FoundationModels, LanguageModelSession, guided generation, streaming and tool calling."
---

# Apple Foundation Models

Identify the task, language, supported devices, confidentiality and acceptable
fallback. Check [framework availability](https://developer.apple.com/documentation/foundationmodels)
in the target SDK and deployment minimum. For system integration like
Shortcuts use [App Intents](../ios-intents-architect/SKILL.md).

1. For on-device work use `SystemLanguageModel`. Check availability and the
   [requested locale](references/session.md) at use time. Distinguish device
   ineligibility, Apple Intelligence disabled and model not ready. Preserve
   user input and offer a deterministic path. Keep cloud execution a separate
   explicit choice with its own data handling.
2. Use a fresh `LanguageModelSession` for an independent task. Keep one
   session per ongoing conversation with a bounded lifetime. Serialize
   requests within each session and cancel obsolete work. Separate trusted
   instructions from untrusted input and tool output.
3. Choose plain text for prose, `@Generable` with `@Guide` for structured
   results, and scoped tools for facts or actions. Validate values and
   permissions in ordinary code before acting. For streaming update the
   visible snapshot and commit only a complete validated result.
4. Test business behavior with [controlled dependencies](../swift-testing/SKILL.md#controlled-dependencies).
   Verify model quality on eligible hardware with a fixed set of representative
   cases in each supported language. Include ambiguous, empty, long and
   adversarial input. Record model choice, OS, locale, latency, success
   criteria and failure categories without retaining private prompts.

Report compile checks, deterministic tests and real generation separately.
If hardware or a model download is missing, keep runtime quality unverified.
