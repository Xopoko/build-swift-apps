# Components Index

Use this file to find component and cross-cutting guidance. Each entry lists when to use it.

## Available components

- [TabView](tabview.md) for building a tab-based app or any tabbed feature set.
- [NavigationStack](navigationstack.md) for push navigation and programmatic routing, especially per-tab history.
- [Sheets and presentation](sheets.md) for local item-driven sheets, centralized modal routing, and sheet-specific action patterns.
- [Form and Settings](form.md) for settings, grouped inputs, and structured data entry.
- [Split views and columns](split-views.md) for iPhone and iPad navigation or adaptive layouts.
- [List and Section](list.md) for feed-style content and settings rows.
- [ScrollView and Lazy stacks](scrollview.md) for custom layouts, horizontal scrollers, or grids.
- [Scroll-reveal detail surfaces](scroll-reveal.md) for revealing secondary content as a user scrolls or swipes.
- [Grids](grids.md) for icon pickers, media galleries, and tiled layouts.
- [Theming and dynamic type](theming.md) for app-wide theme tokens, colors, and type scaling.
- [Controls (toggles, pickers, sliders)](controls.md) for settings controls and input selection.
- [Input toolbar (bottom anchored)](input-toolbar.md) for chat/composer screens with a sticky input bar.
- [Top bar overlays (iOS 26+ and fallback)](top-bar.md) for pinned selectors or pills above scroll content.
- [Overlay and toasts](overlay.md) for transient UI like banners or toasts.
- [Focus handling](focus.md) for chaining fields and keyboard focus management.
- [Searchable](searchable.md) for native search UI with scopes and async results.
- [Async images and media](media.md) for remote media, previews, and media viewers.
- [Haptics](haptics.md) for tactile feedback tied to key actions.
- [Matched transitions](matched-transitions.md) for smooth source-to-destination animations.
- [Deep links and URL routing](deeplinks.md) for in-app navigation from URLs.
- [Title menus](title-menus.md) for filter or context menus in the navigation title.
- [Menu bar commands](../../macos-swiftui-architect/references/commands-menus.md) for adding or customizing macOS/iPadOS menu bar commands.
- [Loading & placeholders](loading-placeholders.md) for redacted skeletons, empty states, and loading UX.

## Cross-cutting references

- [App wiring and dependency graph](app-wiring.md) to wire the app shell, install shared dependencies, and decide what belongs in the environment.
- [Async state and task lifecycle](../../../shared/swiftui/async-state.md) for view-owned loading and search.
- [Previews](previews.md) for adding `#Preview`, fixtures, mock environments, or isolated preview setup.
- [Performance diagnosis](../../swiftui-performance-inspector/SKILL.md) for heavy scrolling and frequent updates.
