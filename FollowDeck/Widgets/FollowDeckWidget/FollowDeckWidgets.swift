//
//  FollowDeckWidgets.swift
//  FollowDeckWidget
//
//  Extension entry point: home-screen widget on every supported OS, Control
//  Centre control on iOS 18+.
//

import SwiftUI
import WidgetKit

@main
struct FollowDeckWidgets: WidgetBundle {
    var body: some Widget {
        FollowDeckWidget()

        if #available(iOS 18.0, *) {
            FollowDeckFollowUpsControl()
        }
    }
}
