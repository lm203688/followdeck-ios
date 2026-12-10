//
//  FollowDeckControls.swift
//  FollowDeckWidget
//
//  Control Centre / lock-screen control (iOS 18+). The control only hands the tap
//  back to the app; follow-up data stays inside the app and the shared snapshot.
//

import AppIntents
import SwiftUI
import WidgetKit

/// Hand-off intent: the only job is to bring the app forward.
struct FollowDeckOpenIntent: AppIntent {
    static var title: LocalizedStringResource = "Open FollowDeck"
    static var openAppWhenRun: Bool = true

    func perform() async throws -> some IntentResult {
        return .result()
    }
}

@available(iOS 18.0, *)
struct FollowDeckFollowUpsControl: ControlWidget {
    static let kind = "com.lixing.followdeck.control.followups"

    var body: some ControlWidgetConfiguration {
        StaticControlConfiguration(kind: Self.kind) {
            ControlWidgetButton(action: FollowDeckOpenIntent()) {
                Label("Follow-ups", systemImage: "person.crop.circle.badge.clock")
            }
        }
        .displayName("Open follow-ups")
        .description("Pick up the clients and follow-ups you queued today.")
    }
}
