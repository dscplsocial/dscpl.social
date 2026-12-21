import SwiftUI
import WebKit
import UserNotifications

// dscpl.s for iPhone: the app runs from files bundled inside it (Web folder),
// served to a full-screen web view through a private dscpl:// address so it
// works offline and keeps its saved data between launches.
//
// Launch: the launch color stays on top until the page has drawn its first
// frame, then it fades away while the page starts its opening animation,
// so the animation plays from the beginning instead of skipping ahead.

@main
struct DscplsApp: App {
    @StateObject private var launch = LaunchCover()

    init() {
        // Set before launch finishes so a tapped Daily Word notification that opened the app is caught.
        UNUserNotificationCenter.current().delegate = NotificationRouter.shared
    }

    var body: some Scene {
        WindowGroup {
            ZStack {
                AppWebView(launch: launch)
                    .ignoresSafeArea()
                if !launch.revealed {
                    Color("LaunchBackground")
                        .ignoresSafeArea()
                        .allowsHitTesting(false)
                        .transition(.opacity)
                }
            }
            .background(Color("LaunchBackground").ignoresSafeArea())
            .preferredColorScheme(.light)
        }
    }
}

/// The launch-colored cover that hides the web view until its first frame is ready.
final class LaunchCover: ObservableObject {
    @Published private(set) var revealed = false

    func reveal() {
        guard !revealed else { return }
        withAnimation(.easeOut(duration: 0.22)) {
            revealed = true
        }
    }
}

struct AppWebView: UIViewRepresentable {
    let launch: LaunchCover

    func makeCoordinator() -> Coordinator { Coordinator(launch: launch) }

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.setURLSchemeHandler(context.coordinator.files, forURLScheme: BundleFiles.scheme)
        config.userContentController.add(context.coordinator, name: "ready")
        config.userContentController.add(context.coordinator, name: "reminders")
        config.userContentController.add(context.coordinator, name: "haptic")
        config.userContentController.add(context.coordinator, name: "dailyword")
        config.websiteDataStore = .default()
        config.allowsInlineMediaPlayback = true

        let web = WKWebView(frame: .zero, configuration: config)
        web.isOpaque = false
        web.backgroundColor = .clear
        web.scrollView.backgroundColor = .clear
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.allowsLinkPreview = false
        web.allowsBackForwardNavigationGestures = false
        web.navigationDelegate = context.coordinator
        web.scrollView.keyboardDismissMode = .interactive

        // Pull down anywhere to refresh posts, Firestarters and friends.
        let refresh = UIRefreshControl()
        refresh.addTarget(context.coordinator, action: #selector(Coordinator.pullToRefresh(_:)), for: .valueChanged)
        web.scrollView.refreshControl = refresh
        #if DEBUG
        if #available(iOS 16.4, *) { web.isInspectable = true }
        #endif
        context.coordinator.webView = web
        NotificationRouter.shared.webView = web
        web.load(URLRequest(url: BundleFiles.start))

        // Safety net: never leave the cover up if the page doesn't say it's ready.
        let coordinator = context.coordinator
        Task { @MainActor in
            try? await Task.sleep(nanoseconds: 2_000_000_000)
            coordinator.revealAndStart()
        }
        return web
    }

    func updateUIView(_ web: WKWebView, context: Context) {}

    final class Coordinator: NSObject, WKNavigationDelegate, WKScriptMessageHandler {
        let files = BundleFiles()
        let launch: LaunchCover
        weak var webView: WKWebView?

        init(launch: LaunchCover) {
            self.launch = launch
        }

        private var started = false

        // Start the opening animation and fade the cover together, so there's no empty pause.
        func revealAndStart() {
            guard !started else { return }
            started = true
            webView?.evaluateJavaScript("window.dscplStartSplash && window.dscplStartSplash()")
            launch.reveal()
            NotificationRouter.shared.pageReady()
        }

        // The page posts "ready" once its first frame is on screen.
        func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
            if message.name == "ready" { revealAndStart() }
            if message.name == "reminders", let text = message.body as? String { Reminders.apply(json: text) }
            if message.name == "haptic", let kind = message.body as? String { Haptics.play(kind) }
            if message.name == "dailyword", let text = message.body as? String { DailyWord.apply(json: text) }
        }

        @objc func pullToRefresh(_ sender: UIRefreshControl) {
            guard let web = webView else { sender.endRefreshing(); return }
            Task { @MainActor in
                _ = try? await web.callAsyncJavaScript(
                    "return await (window.dscplRefresh ? window.dscplRefresh() : true);",
                    contentWorld: .page)
                sender.endRefreshing()
                Haptics.play("light")
            }
        }

        // Pages inside the app stay in the app; any outside link opens in Safari.
        func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction) async -> WKNavigationActionPolicy {
            guard let url = navigationAction.request.url else { return .cancel }
            let inside: Set<String> = [BundleFiles.scheme, "about", "data", "blob"]
            if inside.contains(url.scheme?.lowercased() ?? "") { return .allow }
            await MainActor.run { UIApplication.shared.open(url) }
            return .cancel
        }

        func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
            webView.reload()
        }
    }
}

/// Small taps the page asks for: "light" for a tap, "success" when something is sent, "warning" when it fails.
enum Haptics {
    static func play(_ kind: String) {
        switch kind {
        case "success": UINotificationFeedbackGenerator().notificationOccurred(.success)
        case "warning": UINotificationFeedbackGenerator().notificationOccurred(.warning)
        default: UIImpactFeedbackGenerator(style: .light).impactOccurred()
        }
    }
}

/// Daily reminders from the Profile screen, scheduled on the phone itself.
/// The page sends its settings on launch and whenever they change; the app only
/// asks for notification permission after the person changes a reminder.
enum Reminders {
    struct Slot: Decodable { let on: Bool; let t: String }
    struct Settings: Decodable { let am: Slot; let pm: Slot; let ask: Bool? }
    private static let ids = ["dscpl.am", "dscpl.pm"]

    static func apply(json: String) {
        guard let data = json.data(using: .utf8),
              let s = try? JSONDecoder().decode(Settings.self, from: data) else { return }
        let center = UNUserNotificationCenter.current()
        let wantsAny = s.am.on || s.pm.on
        center.getNotificationSettings { settings in
            let schedule = {
                center.removePendingNotificationRequests(withIdentifiers: ids)
                if s.am.on { add(center, id: "dscpl.am", time: s.am.t, body: "Today\u{2019}s lesson is ready.") }
                if s.pm.on { add(center, id: "dscpl.pm", time: s.pm.t, body: "How are you today? Check in.") }
            }
            switch settings.authorizationStatus {
            case .authorized, .provisional, .ephemeral:
                schedule()
            case .notDetermined where wantsAny && (s.ask ?? false):
                center.requestAuthorization(options: [.alert, .sound]) { granted, _ in
                    if granted { schedule() }
                }
            default:
                if !wantsAny { center.removePendingNotificationRequests(withIdentifiers: ids) }
            }
        }
    }

    private static func add(_ center: UNUserNotificationCenter, id: String, time: String, body: String) {
        let parts = time.split(separator: ":").compactMap { Int($0) }
        guard parts.count >= 2 else { return }
        var when = DateComponents()
        when.hour = parts[0]
        when.minute = parts[1]
        let content = UNMutableNotificationContent()
        content.title = "dscpl.s"
        content.body = body
        content.sound = .default
        let trigger = UNCalendarNotificationTrigger(dateMatching: when, repeats: true)
        center.add(UNNotificationRequest(identifier: id, content: content, trigger: trigger))
    }
}

/// Daily Word: a Proverb every morning and a Psalm every night, each with its full KJV chapter.
/// The page works out the readings and sends the next 28 days; the phone schedules one
/// notification per reading (iOS keeps at most 64 waiting, so 56 plus the 2 reminders fits).
/// A new batch replaces the old one each time the app opens.
enum DailyWord {
    struct Item: Decodable {
        let id: String
        let y: Int, mo: Int, d: Int, h: Int, mi: Int
        let title: String, sub: String, body: String, kind: String, day: String
    }
    struct Batch: Decodable { let ask: Bool?; let items: [Item] }
    static let prefix = "dscpl.word."

    static func apply(json: String) {
        guard let data = json.data(using: .utf8),
              let batch = try? JSONDecoder().decode(Batch.self, from: data) else { return }
        let center = UNUserNotificationCenter.current()
        center.getNotificationSettings { settings in
            let schedule = {
                center.getPendingNotificationRequests { pending in
                    let old = pending.map(\.identifier).filter { $0.hasPrefix(prefix) }
                    center.removePendingNotificationRequests(withIdentifiers: old)
                    for item in batch.items.prefix(56) { add(center, item) }
                }
            }
            switch settings.authorizationStatus {
            case .authorized, .provisional, .ephemeral:
                schedule()
            case .notDetermined where !batch.items.isEmpty && (batch.ask ?? false):
                center.requestAuthorization(options: [.alert, .sound]) { granted, _ in
                    if granted { schedule() }
                }
            default:
                if batch.items.isEmpty { schedule() }
            }
        }
    }

    private static func add(_ center: UNUserNotificationCenter, _ item: Item) {
        var when = DateComponents()
        when.year = item.y; when.month = item.mo; when.day = item.d
        when.hour = item.h; when.minute = item.mi
        let content = UNMutableNotificationContent()
        content.title = item.title
        content.subtitle = item.sub
        content.body = item.body
        content.sound = .default
        content.threadIdentifier = "dscpl.word." + item.kind
        content.userInfo = ["word": item.kind, "day": item.day]
        let trigger = UNCalendarNotificationTrigger(dateMatching: when, repeats: false)
        center.add(UNNotificationRequest(identifier: item.id, content: content, trigger: trigger))
    }
}

/// Shows notifications while the app is open, and opens the chapter when a Daily Word one is tapped.
final class NotificationRouter: NSObject, UNUserNotificationCenterDelegate {
    static let shared = NotificationRouter()
    weak var webView: WKWebView?
    private var ready = false
    private var pending: (kind: String, day: String)?

    func pageReady() {
        ready = true
        if let p = pending { pending = nil; open(p.kind, p.day) }
    }

    private func open(_ kind: String, _ day: String) {
        let safeKind = kind == "psalm" ? "psalm" : "proverb"
        let safeDay = day.filter { $0.isNumber || $0 == "-" }
        // Give the page a moment after launch so it has loaded its saved data.
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) { [weak self] in
            self?.webView?.evaluateJavaScript("window.dscplOpenWord && window.dscplOpenWord('\(safeKind)', '\(safeDay)')")
        }
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification,
                                withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void) {
        completionHandler([.banner, .list, .sound])
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
                                withCompletionHandler completionHandler: @escaping () -> Void) {
        let info = response.notification.request.content.userInfo
        if let kind = info["word"] as? String, let day = info["day"] as? String {
            DispatchQueue.main.async {
                if self.ready { self.open(kind, day) } else { self.pending = (kind, day) }
            }
        }
        completionHandler()
    }
}

/// Serves files from the app bundle's Web folder at dscpl://app/...
final class BundleFiles: NSObject, WKURLSchemeHandler {
    static let scheme = "dscpl"
    static let start = URL(string: "dscpl://app/index.html")!

    private let root: URL = (Bundle.main.resourceURL ?? Bundle.main.bundleURL)
        .appendingPathComponent("Web", isDirectory: true)
        .standardizedFileURL

    private static let types: [String: String] = [
        "html": "text/html; charset=utf-8",
        "js": "text/javascript; charset=utf-8",
        "css": "text/css; charset=utf-8",
        "json": "application/json; charset=utf-8",
        "svg": "image/svg+xml",
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
        "woff2": "font/woff2",
        "woff": "font/woff",
        "mp4": "video/mp4",
        "mp3": "audio/mpeg"
    ]

    func webView(_ webView: WKWebView, start urlSchemeTask: WKURLSchemeTask) {
        guard let url = urlSchemeTask.request.url else {
            urlSchemeTask.didFailWithError(URLError(.badURL))
            return
        }
        var path = url.path
        if path.isEmpty || path == "/" { path = "/index.html" }
        let file = root.appendingPathComponent(String(path.dropFirst())).standardizedFileURL

        guard file.path.hasPrefix(root.path + "/"), let data = try? Data(contentsOf: file) else {
            let missing = HTTPURLResponse(url: url, statusCode: 404, httpVersion: "HTTP/1.1",
                                          headerFields: ["Content-Type": "text/plain; charset=utf-8"])!
            urlSchemeTask.didReceive(missing)
            urlSchemeTask.didReceive(Data())
            urlSchemeTask.didFinish()
            return
        }

        let type = Self.types[file.pathExtension.lowercased()] ?? "application/octet-stream"
        let ok = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1",
                                 headerFields: ["Content-Type": type,
                                                "Content-Length": String(data.count),
                                                "Cache-Control": "no-cache"])!
        urlSchemeTask.didReceive(ok)
        urlSchemeTask.didReceive(data)
        urlSchemeTask.didFinish()
    }

    func webView(_ webView: WKWebView, stop urlSchemeTask: WKURLSchemeTask) {}
}
