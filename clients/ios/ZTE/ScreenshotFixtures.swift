import Foundation

/// Frozen CQRS JSON for Simulator screenshots. Not a live election. No App Store.
enum ScreenshotFixtures {
    static let ackBody: [String: Any] = [
        "@type": "ZTE.PersonalViewAck",
        "kind": "participation",
        "at": "2026-11-03T20:15:00Z",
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

    static let canaryBody: [String: Any] = [
        "@type": "ZTE.CanaryPage",
        "revealed_at": "2026-11-03T21:04:00Z",
        "image_asset": "CanaryBallot",
        "recorded": [
            ["contest": "Mayor", "option": "Dan Sullivan", "state": "no_mark"],
            ["contest": "Mayor", "option": "Ada Lovelace", "state": "mark"],
            ["contest": "Mayor", "option": "Write-in", "state": "no_mark"],
            [
                "contest": "Shall the city keep the parks in trust?",
                "option": "Yes",
                "state": "mark",
            ],
            [
                "contest": "Shall the city keep the parks in trust?",
                "option": "No",
                "state": "no_mark",
            ],
        ],
    ]

    static var wantsAck: Bool {
        ProcessInfo.processInfo.arguments.contains("--screenshot-ack")
    }

    static var wantsCanary: Bool {
        ProcessInfo.processInfo.arguments.contains("--screenshot-canary")
    }

    static var wantsBoard: Bool {
        ProcessInfo.processInfo.arguments.contains("--screenshot-board")
            || (!wantsAck && !wantsCanary)
    }
}
