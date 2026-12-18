import Foundation

/// Ordinary personal view. Must match services/personal-view/viewmodel.py.
enum PersonalStatusViewModel {
    static let ackForbidden: Set<String> = [
        "family_name",
        "given_name",
        "marks",
        "ballot_id",
        "checksum_id",
        "E",
        "U",
        "envelope_secret",
        "printed_code",
    ]

    struct Screen: Equatable {
        var headline: String
        var at: String?
        var note: String?
        var error: String?
    }

    struct NameCount: Hashable {
        var name: String
        var count: Int
    }

    struct Board {
        var activeCount: Int
        var removedCount: Int
        var cutoffAt: String?
        var lastNames: [NameCount]
        var firstNames: [NameCount]
    }

    static func screen(from body: [String: Any]) -> Screen {
        guard body["@type"] as? String == "ZTE.PersonalViewAck" else {
            return Screen(headline: "", error: "not_an_ack")
        }
        for key in ackForbidden where body[key] != nil {
            return Screen(headline: "", error: "pii_leak")
        }
        let at = body["at"] as? String
        let note = body["note"] as? String
        switch body["kind"] as? String {
        case "participation":
            return Screen(headline: "You voted. We got it.", at: at, note: note)
        case "provisional":
            return Screen(headline: "Provisional. We got it.", at: at, note: note)
        default:
            return Screen(headline: "", error: "unknown_kind")
        }
    }
}
