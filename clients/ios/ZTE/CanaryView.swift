import SwiftUI

struct CanaryView: View {
    var screen: CanaryViewModel.Screen

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("Canary")
                            .font(.caption)
                            .textCase(.uppercase)
                            .tracking(1.6)
                            .foregroundStyle(ZTETheme.muted)
                        Text("Election")
                            .font(.largeTitle.weight(.semibold))
                    }

                    if let err = screen.error {
                        Text(err).foregroundStyle(.orange)
                    } else {
                        Text(screen.greeting)
                            .font(.title3.weight(.medium))
                            .fixedSize(horizontal: false, vertical: true)

                        if let name = screen.imageName {
                            Image(name)
                                .resizable()
                                .scaledToFit()
                                .frame(maxWidth: .infinity)
                                .background(Color.white)
                                .clipShape(RoundedRectangle(cornerRadius: 12))
                                .overlay(RoundedRectangle(cornerRadius: 12).stroke(ZTETheme.line))
                                .accessibilityLabel("Recorded ballot")
                        }

                        VStack(alignment: .leading, spacing: 16) {
                            Text("How it was recorded").font(.headline)
                            if let at = screen.revealedAt {
                                Text(at).font(.caption).foregroundStyle(ZTETheme.muted)
                            }
                            ForEach(screen.contests, id: \.name) { contest in
                                VStack(alignment: .leading, spacing: 8) {
                                    Text(contest.name).font(.subheadline.weight(.semibold))
                                    ForEach(contest.options, id: \.name) { option in
                                        HStack {
                                            Text(option.name)
                                            Spacer()
                                            Text(option.marked ? "Marked" : "Empty")
                                                .foregroundStyle(
                                                    option.marked ? ZTETheme.accent : ZTETheme.muted
                                                )
                                        }
                                        .font(.subheadline)
                                    }
                                }
                            }
                        }
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding()
                        .background(ZTETheme.card)
                        .overlay(RoundedRectangle(cornerRadius: 16).stroke(ZTETheme.line))
                        .clipShape(RoundedRectangle(cornerRadius: 16))
                    }
                }
                .padding()
            }
            .background(ZTETheme.bg.ignoresSafeArea())
            .navigationBarHidden(true)
        }
    }
}
