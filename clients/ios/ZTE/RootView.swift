import SwiftUI

struct RootView: View {
    @State private var tab: Tab = ScreenshotFixtures.wantsAck ? .ack : .board

    enum Tab: Hashable {
        case board
        case ack
    }

    var body: some View {
        TabView(selection: $tab) {
            PublicBoardView(board: ScreenshotFixtures.board)
                .tabItem { Label("Board", systemImage: "chart.bar") }
                .tag(Tab.board)
            AckView(screen: PersonalStatusViewModel.screen(from: ScreenshotFixtures.ackBody))
                .tabItem { Label("Your status", systemImage: "checkmark.seal") }
                .tag(Tab.ack)
        }
        .tint(ZTETheme.accent)
        .preferredColorScheme(.dark)
    }
}

enum ZTETheme {
    static let bg = Color(red: 2 / 255, green: 6 / 255, blue: 23 / 255)
    static let card = Color(red: 15 / 255, green: 23 / 255, blue: 42 / 255)
    static let line = Color(red: 30 / 255, green: 41 / 255, blue: 59 / 255)
    static let muted = Color(red: 148 / 255, green: 163 / 255, blue: 184 / 255)
    static let accent = Color(red: 52 / 255, green: 211 / 255, blue: 153 / 255)
}
