#if os(iOS)
import SwiftUI

/// iOS/iPadOS-only support (scene phases, size-class tweaks, background tasks). Keep the hooks into
/// shared code to one line each, behind `#if os(iOS)`.
enum PlatformSupport {
    static let isPad = UIDevice.current.userInterfaceIdiom == .pad
}
#endif
