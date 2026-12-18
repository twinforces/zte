import SwiftUI

struct PublicBoardView: View {
    var board: PersonalStatusViewModel.Board

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("ZTE public board")
                            .font(.caption)
                            .textCase(.uppercase)
                            .tracking(1.6)
                            .foregroundStyle(ZTETheme.muted)
                        Text("Paper is ground truth")
                            .font(.largeTitle.weight(.semibold))
                        Text("Ordinary personal view is an ACK. Counts and name frequencies are public. Marks are not.")
                            .foregroundStyle(ZTETheme.muted)
                    }

                    VStack(alignment: .leading, spacing: 16) {
                        Text("Aggregates").font(.headline)
                        HStack {
                            metric("Active", "\(board.activeCount)")
                            metric("Removed (soft)", "\(board.removedCount)")
                        }
                        VStack(alignment: .leading, spacing: 4) {
                            Text("Freeze cutoff").font(.caption).foregroundStyle(ZTETheme.muted)
                            Text(board.cutoffAt ?? "not published")
                        }
                        HStack(alignment: .top, spacing: 16) {
                            freq("Last names", board.lastNames)
                            freq("First names", board.firstNames)
                        }
                    }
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

    private func metric(_ title: String, _ value: String) -> some View {
        VStack(alignment: .leading) {
            Text(title).font(.caption).foregroundStyle(ZTETheme.muted)
            Text(value).font(.title)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private func freq(_ title: String, _ rows: [PersonalStatusViewModel.NameCount]) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(title).font(.subheadline.weight(.medium))
            ForEach(rows, id: \.name) { row in
                HStack {
                    Text(row.name)
                    Spacer()
                    Text("\(row.count)").foregroundStyle(ZTETheme.muted)
                }
                .font(.subheadline)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}
