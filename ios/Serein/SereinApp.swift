import SwiftUI
import WebKit

@main
struct SereinApp: App {
    var body: some Scene { WindowGroup { SereinView() } }
}

@MainActor
struct SereinView: View {
    // WebKit's persistent store preserves the same 30-day memory as the web app.
    @AppStorage("serein.webURL.v2") private var address = ""
    @State private var connection = ""
    @State private var settings = false
    @State private var revision = UUID()
    @State private var loading = true
    @State private var failure: String?

    private var defaultAddress: String {
        #if targetEnvironment(simulator)
        return "http://127.0.0.1:8502"
        #else
        return ""
        #endif
    }
    private var endpoint: URL? {
        let value = address.isEmpty ? defaultAddress : address
        guard let url = URL(string: value), let host = url.host,
              url.user == nil, url.password == nil else { return nil }
        if url.scheme == "https" { return url }
        // Plain HTTP is only available for a private local rehearsal server.
        if url.scheme == "http", host == "localhost" || host == "127.0.0.1" || host.hasSuffix(".local") || privateIPv4(host) { return url }
        return nil
    }
    private func privateIPv4(_ host: String) -> Bool {
        let parts = host.split(separator: ".").compactMap { Int($0) }
        guard parts.count == 4, parts.allSatisfy({ (0...255).contains($0) }) else { return false }
        return parts[0] == 10 || (parts[0] == 192 && parts[1] == 168) || (parts[0] == 172 && (16...31).contains(parts[1]))
    }
    var body: some View {
        NavigationStack {
            ZStack {
                if let endpoint {
                    SereinWebView(url: endpoint, loading: $loading, failure: $failure)
                        .id(revision)
                } else {
                    ContentUnavailableView {
                        Label("Connect to Serein", systemImage: "leaf")
                    } description: {
                        Text("Choose your deployed Serein address or your Mac’s local server in Connection settings.")
                    } actions: {
                        Button("Set connection") { openSettings() }
                    }
                }
                if loading && endpoint != nil { ProgressView("Opening Serein…").padding().background(.regularMaterial, in: RoundedRectangle(cornerRadius: 16)) }
                if let failure {
                    VStack(spacing: 16) {
                        Label("Couldn’t open Serein", systemImage: "wifi.exclamationmark").font(.headline)
                        Text(failure).font(.callout)
                        Button("Retry") { reload() }
                        Button("Connection settings") { openSettings() }
                    }.padding(24).background(.regularMaterial, in: RoundedRectangle(cornerRadius: 20)).padding()
                }
            }
            .navigationTitle("Serein")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Connection", systemImage: "network") { openSettings() }
                }
            }
            .sheet(isPresented: $settings) {
                NavigationStack {
                    Form {
                        Section("Serein address") {
                            TextField("https://your-serein-deployment.vercel.app", text: $connection)
                                .keyboardType(.URL).textInputAutocapitalization(.never).autocorrectionDisabled()
                            Text("Use the deployment built from saksham. For a local iPhone demo, use your Mac’s Wi-Fi address on port 8502; both devices must be on the same network.")
                        }
                        Section("Your chat") {
                            Text("Name, age, text history and shopping context are remembered in this app for 30 days. Use Clear memory inside the chat to erase them. Changing the server address opens that server’s separate memory.")
                            Text("Photos need your consent. Serein offers sourced shopping guidance and cannot diagnose skin conditions. The backend runs on your server, not on this iPhone.")
                        }
                    }.navigationTitle("Connection")
                        .toolbar {
                            ToolbarItem(placement: .cancellationAction) { Button("Cancel") { settings = false } }
                            ToolbarItem(placement: .confirmationAction) {
                                Button("Save") {
                                    address = connection.trimmingCharacters(in: .whitespacesAndNewlines)
                                    settings = false; reload()
                                }
                            }
                        }
                }
            }
        }.tint(Color(red: 0.12, green: 0.32, blue: 0.23))
    }
    private func openSettings() { connection = address.isEmpty ? defaultAddress : address; settings = true }
    private func reload() { failure = nil; loading = true; revision = UUID() }
}

struct SereinWebView: UIViewRepresentable {
    let url: URL
    @Binding var loading: Bool
    @Binding var failure: String?
    func makeCoordinator() -> Coordinator { Coordinator(self) }
    func makeUIView(context: Context) -> WKWebView {
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .default()
        configuration.allowsInlineMediaPlayback = true
        let view = WKWebView(frame: .zero, configuration: configuration)
        view.navigationDelegate = context.coordinator
        view.uiDelegate = context.coordinator
        view.scrollView.keyboardDismissMode = .interactive
        view.load(URLRequest(url: url))
        return view
    }
    func updateUIView(_ view: WKWebView, context: Context) { context.coordinator.parent = self }
    @MainActor final class Coordinator: NSObject, WKNavigationDelegate, WKUIDelegate {
        var parent: SereinWebView
        init(_ parent: SereinWebView) { self.parent = parent }
        func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) { parent.loading = false; parent.failure = nil }
        func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) { failed(error) }
        func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) { failed(error) }
        private func failed(_ error: Error) {
            guard (error as NSError).code != NSURLErrorCancelled else { return }
            parent.loading = false
            parent.failure = "Check your connection and keep the Serein server running. Your saved chat has not been cleared."
        }
        func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
            guard let target = navigationAction.request.url else { decisionHandler(.cancel); return }
            if target.scheme == "about" || (target.scheme == parent.url.scheme && target.host == parent.url.host && target.port == parent.url.port) {
                decisionHandler(.allow)
            } else {
                if ["https", "http"].contains(target.scheme ?? "") { UIApplication.shared.open(target) }
                decisionHandler(.cancel)
            }
        }
        func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration, for navigationAction: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
            if let url = navigationAction.request.url, ["https", "http"].contains(url.scheme ?? "") { UIApplication.shared.open(url) }
            return nil
        }
        func webView(_ webView: WKWebView, requestMediaCapturePermissionFor origin: WKSecurityOrigin, initiatedByFrame frame: WKFrameInfo, type: WKMediaCaptureType, decisionHandler: @escaping (WKPermissionDecision) -> Void) {
            decisionHandler(origin.host == parent.url.host && type == .camera ? .prompt : .deny)
        }
    }
}
