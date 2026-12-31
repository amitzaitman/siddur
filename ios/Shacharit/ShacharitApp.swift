import SwiftUI
import WebKit

@main
struct ShacharitApp: App {
    var body: some Scene {
        WindowGroup {
            ReaderView()
                .environment(\.layoutDirection, .rightToLeft)
        }
    }
}

private struct ReaderView: View {
    @State private var bar = Color(red: 1, green: 253/255, blue: 248/255)
    @State private var paper = Color(red: 1, green: 253/255, blue: 248/255)
    @State private var dark = false
    @State private var license: License?
    @State private var failed = false

    var body: some View {
        ZStack {
            VStack(spacing: 0) {
                bar.frame(height: 100)
                paper
            }
            .ignoresSafeArea()
            if failed {
                VStack(spacing: 16) {
                    Text("לא ניתן לפתוח את הסידור")
                    Button("ניסיון נוסף") { failed = false }
                        .buttonStyle(.borderedProminent)
                }
                .padding()
                .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 16))
            } else {
                PrayerReader(bar: $bar, paper: $paper, dark: $dark, license: $license, failed: $failed)
            }
        }
        .preferredColorScheme(dark ? .dark : .light) // Status icons that stand out from the header.
        .sheet(item: $license) { item in
            NavigationStack {
                ScrollView {
                    Text(item.text)
                        .font(.callout)
                        .textSelection(.enabled)
                        .padding()
                        .environment(\.layoutDirection, .leftToRight)
                }
                .navigationTitle("רישיון גופן")
                .navigationBarTitleDisplayMode(.inline)
                .toolbar { Button("סגירה") { license = nil } }
            }
        }
    }
}

private struct License: Identifiable {
    let id: String
    let text: String
}

private struct PrayerReader: UIViewRepresentable {
    @Binding var bar: Color
    @Binding var paper: Color
    @Binding var dark: Bool
    @Binding var license: License?
    @Binding var failed: Bool

    func makeCoordinator() -> Coordinator { Coordinator(self) }

    func makeUIView(context: Context) -> WKWebView {
        let configuration = WKWebViewConfiguration()
        let controller = configuration.userContentController
        // Only the isolated script can send colors to the native safe areas.
        controller.add(context.coordinator, contentWorld: .defaultClient, name: "palette")
        controller.addUserScript(WKUserScript(source: """
            const paint = () => {
                const css = getComputedStyle(document.body);
                const colors = ['--bar', '--paper'].map(k => css.getPropertyValue(k).trim());
                window.webkit.messageHandlers.palette.postMessage(colors);
            };
            new MutationObserver(paint).observe(document.body, {
                attributes: true, attributeFilter: ['data-skin']
            });
            paint();
            """, injectionTime: .atDocumentEnd, forMainFrameOnly: true, in: .defaultClient))

        let view = WKWebView(frame: .zero, configuration: configuration)
        view.navigationDelegate = context.coordinator
        view.scrollView.contentInsetAdjustmentBehavior = .never
        view.isOpaque = false
        view.backgroundColor = .clear
        view.overrideUserInterfaceStyle = .light
        context.coordinator.load(view)
        return view
    }

    func updateUIView(_ view: WKWebView, context: Context) {
        // SwiftUI state changes must not reload the book or reset its scroll position.
    }

    static func dismantleUIView(_ view: WKWebView, coordinator: Coordinator) {
        view.navigationDelegate = nil
        view.configuration.userContentController.removeScriptMessageHandler(
            forName: "palette", contentWorld: .defaultClient)
    }

    @MainActor
    final class Coordinator: NSObject, WKNavigationDelegate, WKScriptMessageHandler {
        private let reader: PrayerReader
        private let page = Bundle.main.url(forResource: "Shacharit", withExtension: "html",
                                           subdirectory: "Reader")

        init(_ reader: PrayerReader) { self.reader = reader }

        func load(_ view: WKWebView) {
            guard let page else {
                DispatchQueue.main.async { self.reader.failed = true }
                return
            }
            view.loadFileURL(page, allowingReadAccessTo: page.deletingLastPathComponent())
        }

        func userContentController(_ controller: WKUserContentController,
                                   didReceive message: WKScriptMessage) {
            guard message.frameInfo.isMainFrame, let values = message.body as? [String],
                  values.count == 2 else { return }
            let colors = values.compactMap { value -> Color? in
                guard value.count == 7, value.first == "#",
                      let rgb = UInt32(value.dropFirst(), radix: 16) else { return nil }
                return Color(red: Double(rgb >> 16) / 255, green: Double(rgb >> 8 & 255) / 255,
                             blue: Double(rgb & 255) / 255)
            }
            guard colors.count == 2 else { return }
            reader.bar = colors[0]
            reader.paper = colors[1]
            // The red channel is enough to tell the light header from the night one.
            reader.dark = (UInt32(values[0].dropFirst(), radix: 16) ?? 0) >> 16 < 128
        }

        func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                     decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
            guard let url = action.request.url else { return decisionHandler(.cancel) }
            if url.isFileURL, url.standardizedFileURL.path == page?.standardizedFileURL.path {
                return decisionHandler(.allow) // Includes prayer anchors.
            }
            decisionHandler(.cancel)
            guard action.navigationType == .linkActivated else { return }
            if url.scheme == "https" {
                UIApplication.shared.open(url)
            } else if url.isFileURL, let page,
                      ["culmus.txt", "frankruhllibre.txt"].contains(url.lastPathComponent) {
                let file = page.deletingLastPathComponent().appendingPathComponent(url.lastPathComponent)
                if let text = try? String(contentsOf: file, encoding: .utf8) {
                    reader.license = License(id: file.lastPathComponent, text: text)
                }
            }
        }

        func webViewWebContentProcessDidTerminate(_ webView: WKWebView) { load(webView) }

        func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!,
                     withError error: Error) {
            if (error as NSError).code != NSURLErrorCancelled { reader.failed = true }
        }
    }
}
