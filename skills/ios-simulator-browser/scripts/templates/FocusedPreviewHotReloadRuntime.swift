import Darwin
import Foundation
import SwiftUI

// This file is compiled into the reload dylib; the running host resolves these exports with dlsym.
@MainActor private let cachedHotReloadPreviewVariants = previewBrowserPreviewVariants()

private func hotReloadPreviewCString(_ value: String) -> UnsafeMutablePointer<CChar>? {
  strdup(value)
}

#if compiler(>=6.3)
@c(focused_preview_hot_reload_preview_count)
#else
@_cdecl("focused_preview_hot_reload_preview_count")
#endif
public func focusedPreviewHotReloadPreviewCount() -> Int {
  MainActor.assumeIsolated {
    cachedHotReloadPreviewVariants.count
  }
}

#if compiler(>=6.3)
@c(focused_preview_hot_reload_preview_id)
#else
@_cdecl("focused_preview_hot_reload_preview_id")
#endif
@MainActor
public func focusedPreviewHotReloadPreviewID(_ previewIndex: Int) -> UnsafeMutablePointer<CChar>? {
  hotReloadPreviewCString(cachedHotReloadPreviewVariants[previewIndex].id)
}

#if compiler(>=6.3)
@c(focused_preview_hot_reload_group_display_name)
#else
@_cdecl("focused_preview_hot_reload_group_display_name")
#endif
@MainActor
public func focusedPreviewHotReloadGroupDisplayName(
  _ previewIndex: Int
) -> UnsafeMutablePointer<CChar>? {
  hotReloadPreviewCString(cachedHotReloadPreviewVariants[previewIndex].groupDisplayName)
}

#if compiler(>=6.3)
@c(focused_preview_hot_reload_preview_display_name)
#else
@_cdecl("focused_preview_hot_reload_preview_display_name")
#endif
@MainActor
public func focusedPreviewHotReloadPreviewDisplayName(
  _ previewIndex: Int
) -> UnsafeMutablePointer<CChar>? {
  hotReloadPreviewCString(cachedHotReloadPreviewVariants[previewIndex].displayName)
}

#if compiler(>=6.3)
@c(focused_preview_hot_reload_free_string)
#else
@_cdecl("focused_preview_hot_reload_free_string")
#endif
public func focusedPreviewHotReloadFreeString(_ pointer: UnsafeMutablePointer<CChar>?) {
  free(pointer)
}

@MainActor
#if compiler(>=6.3)
@c(focused_preview_hot_reload_make_view)
#else
@_cdecl("focused_preview_hot_reload_make_view")
#endif
public func focusedPreviewHotReloadMakeView(
  _ previewIndex: Int
) -> UnsafeMutableRawPointer? {
  let previewVariant = cachedHotReloadPreviewVariants[previewIndex]
  // The host moves the AnyView out of this box and deallocates the storage.
  let view = UnsafeMutablePointer<AnyView>.allocate(capacity: 1)
  view.initialize(to: previewVariant.makeView())
  return UnsafeMutableRawPointer(view)
}
