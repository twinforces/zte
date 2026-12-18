import Foundation

/// Canary personal view. Must match services/personal-view/viewmodel.py.
enum CanaryViewModel {
    static let greeting =
        "Greetings Patriot, thank you for volunteering to vote in public. Here is your ballot"

    static let pii: Set<String> = [
        "family_name", "given_name", "C", "coupon_c", "envelope_secret",
    ]

    struct Option: Hashable {
        var name: String
        var marked: Bool
    }

    struct Contest: Hashable {
        var name: String
        var options: [Option]
    }

    struct Screen: Equatable {
        var greeting: String
        var revealedAt: String?
        var contests: [Contest]
        var imageName: String?
        var error: String?
    }

    static func screen(from body: [String: Any]) -> Screen {
        guard body["@type"] as? String == "ZTE.CanaryPage" else {
            return Screen(greeting: "", contests: [], imageName: nil, error: "not_a_canary_page")
        }
        for key in pii where body[key] != nil {
            return Screen(greeting: "", contests: [], imageName: nil, error: "pii_leak")
        }
        guard let recorded = body["recorded"] as? [[String: Any]], !recorded.isEmpty else {
            return Screen(greeting: "", contests: [], imageName: nil, error: "missing_record")
        }
        var contests: [Contest] = []
        var index: [String: Int] = [:]
        for item in recorded {
            guard
                let contest = item["contest"] as? String, !contest.isEmpty,
                let option = item["option"] as? String, !option.isEmpty,
                let state = item["state"] as? String,
                state == "mark" || state == "no_mark"
            else {
                return Screen(greeting: "", contests: [], imageName: nil, error: "bad_record")
            }
            if index[contest] == nil {
                index[contest] = contests.count
                contests.append(Contest(name: contest, options: []))
            }
            let i = index[contest]!
            contests[i].options.append(Option(name: option, marked: state == "mark"))
        }
        return Screen(
            greeting: greeting,
            revealedAt: body["revealed_at"] as? String,
            contests: contests,
            imageName: body["image_asset"] as? String
        )
    }
}
