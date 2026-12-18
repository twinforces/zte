import SwiftUI

struct AckView: View {
    var screen: PersonalStatusViewModel.Screen

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("ZTE personal view")
                            .font(.caption)
                            .textCase(.uppercase)
                            .tracking(1.6)
                            .foregroundStyle(ZTETheme.muted)
                        Text("Your status")
                            .font(.largeTitle.weight(.semibold))
                        Text("You voted. We got it. No contest list.")
                            .foregroundStyle(ZTETheme.muted)
                    }

                    VStack(alignment: .leading, spacing: 12) {
                        if let err = screen.error {
                            Text(err).foregroundStyle(.orange)
                        } else {
                            Text(screen.headline)
                                .font(.title.weight(.medium))
                            if let at = screen.at {
                                Text(at).font(.subheadline).foregroundStyle(ZTETheme.muted)
                            }
                            if let note = screen.note {
                                Text(note).font(.footnote).foregroundStyle(ZTETheme.muted)
                            }
                        }
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding()
                    .background(ZTETheme.card)
                    .overlay(RoundedRectangle(cornerRadius: 16).stroke(ZTETheme.line))
                    .clipShape(RoundedRectangle(cornerRadius: 16))
                }
                .padding()
            }
            .background(ZTETheme.bg.ignoresSafeArea())
            .navigationBarHidden(true)
        }
    }
}
