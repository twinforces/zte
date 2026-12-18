import Foundation

/// Frozen CQRS JSON for Simulator screenshots. Not a live election. No App Store.
enum ScreenshotFixtures {
    static let ackBody: [String: Any] = [
        "@type": "ZTE.PersonalViewAck",
        "kind": "participation",
        "at": "2026-11-03T20:15:00Z",
        "note": "Participation only. No contest list.",
    ]

    static let board = PersonalStatusViewModel.Board(
        activeCount: 3,
        removedCount: 1,
        cutoffAt: "2026-10-27T00:00:00Z",
        lastNames: [
            .init(name: "Lovelace", count: 2),
            .init(name: "Babbage", count: 1),
        ],
        firstNames: [
            .init(name: "Ada", count: 2),
            .init(name: "Charles", count: 1),
        ]
    )

    static var wantsAck: Bool {
        ProcessInfo.processInfo.arguments.contains("--screenshot-ack")
    }

    static var wantsBoard: Bool {
        ProcessInfo.processInfo.arguments.contains("--screenshot-board")
            || !wantsAck
    }
}
