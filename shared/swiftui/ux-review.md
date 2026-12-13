# Review one user journey

Identify the user's goal and a concrete end state. For a review request
preserve the current app. Use [runtime evidence](verification.md) when
available and label source-only hypotheses. Use synthetic data for side
effects. Do not complete purchases, deletion or external sends during review.

- Follow entry, decision, confirmation, completion and return. Include
  the first launch, denied permission or interrupted account flow when
  relevant. Test cancellation, back navigation and retry for lost drafts,
  duplicate writes, traps or hidden costs.
- Compare loading, empty, offline and failed states. Check whether recovery
  is actionable. Use a narrow window, a long localization, keyboard, large
  text and VoiceOver for controls most likely to fail.
- Rank reproducible blockers before recoverable friction and cosmetic
  preferences. Give the shortest reproduction, device and state, actual
  result, user impact, proposed change and retest. Distinguish a preference
  from an [App Review risk](../../skills/appstore-compliance-auditor/SKILL.md).
  A screen image alone cannot establish behavior.
