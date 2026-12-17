// The Mac app around the page: the window, the menus, the Dock, notifications, and the life of the engine (python3 maestro/app).
//
// What stands in the window is the same page as in a browser, and it comes out of the repository. So a `git pull` of Maestro
// brings a new version of this app too; only a change of this file needs a new build (build.py).
import Cocoa
import UserNotifications
import WebKit

/// Where this copy was built from. The user can point it at another folder, when the repository has moved.
func setting(_ key: String) -> String {
    UserDefaults.standard.string(forKey: key) ?? Bundle.main.infoDictionary?[key] as? String ?? ""
}

// ------------------------------------------------------------------ the engine
final class Engine {
    static let log = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Logs/Maestro.log")
    var ready: (URL) -> Void = { _ in }
    var failed: (_ title: String, _ text: String, _ moved: Bool) -> Void = { _, _, _ in }
    private var process: Process?
    private var life: Pipe? // its stdin: when this app is gone, also after a crash, the engine sees the end and closes by itself
    private var heard = "", address: URL?, afterStop: (() -> Void)?

    var runs: Bool { process?.isRunning == true }
    var away: Bool { process == nil && afterStop == nil } // none of ours, not even one that is about to say why it ended, or that we are closing

    func start() {
        let files = FileManager.default, repo = setting("MaestroRepo")
        guard files.fileExists(atPath: "\(repo)/app/__main__.py") else {
            return failed("Không thấy Maestro", "App này mở Maestro ở \(repo), nhưng thư mục đó không còn. Chọn lại thư mục maestro trên máy bạn.", true)
        }
        let pythons = [setting("MaestroPython"), "/opt/homebrew/bin/python3", "/usr/local/bin/python3", "/usr/bin/python3"]
        guard let python = pythons.first(where: files.isExecutableFile(atPath:)) else {
            return failed("Thiếu Python 3", "Maestro cần Python 3.9 trở lên. Cài từ python.org, rồi mở lại app.", false)
        }
        let p = Process(), out = Pipe(), hold = Pipe()
        p.executableURL = URL(fileURLWithPath: python)
        p.arguments = ["-u", "\(repo)/app", "--no-browser"]
        p.environment = ProcessInfo.processInfo.environment.merging(["MAESTRO_DESKTOP": "1", "MAESTRO_SHELL": setting("MaestroShell"), "MAESTRO_BUNDLE": Bundle.main.bundlePath]) { $1 }
        p.currentDirectoryURL = files.homeDirectoryForCurrentUser
        (p.standardOutput, p.standardInput, p.standardError) = (out, hold, Engine.openLog())
        (process, life, heard, address) = (p, hold, "", nil)
        out.fileHandleForReading.readabilityHandler = { [weak self] from in
            let data = from.availableData
            if data.isEmpty { from.readabilityHandler = nil; return }
            DispatchQueue.main.async { if self?.process === p { self?.hear(String(decoding: data, as: UTF8.self)) } }
        }
        p.terminationHandler = { [weak self] _ in // a moment later, so that its last words are here first
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { if self?.process === p { self?.ended(p.terminationStatus) } }
        }
        do { try p.run() } catch { failed("Không mở được Python", error.localizedDescription, false) }
    }

    private func hear(_ text: String) {
        heard += text
        guard address == nil, heard.contains("\n"), let at = heard.range(of: #"http://\S+\?key=\S+"#, options: .regularExpression) else { return }
        address = URL(string: String(heard[at]))
        address.map(ready)
    }

    private func ended(_ code: Int32) {
        process = nil
        if let then = afterStop { afterStop = nil; return then() }
        if code == 0 && address != nil { return } // another engine was there already, and the window uses that one
        let last = (try? String(contentsOf: Engine.log, encoding: .utf8))?.split(separator: "\n").suffix(12).joined(separator: "\n") ?? ""
        failed("Engine của Maestro vừa dừng", last.isEmpty ? "Mã thoát \(code)." : last, false)
    }

    /// It stops the agents in a way that lets them go on later, which takes a few seconds.
    func stop(then: @escaping () -> Void) {
        guard let p = process, p.isRunning else { return then() }
        afterStop = then
        p.terminate()
        DispatchQueue.main.asyncAfter(deadline: .now() + 14) { if p.isRunning { kill(p.processIdentifier, SIGKILL) } }
    }

    private static func openLog() -> FileHandle {
        let files = FileManager.default
        try? files.createDirectory(at: log.deletingLastPathComponent(), withIntermediateDirectories: true)
        if ((try? files.attributesOfItem(atPath: log.path))?[.size] as? Int ?? .max) > 2_000_000 {
            files.createFile(atPath: log.path, contents: nil, attributes: [.posixPermissions: 0o600])
        }
        guard let file = try? FileHandle(forWritingTo: log) else { return .nullDevice }
        _ = try? file.seekToEnd()
        return file
    }
}

// ------------------------------------------------------------------ the window and all around it
final class App: NSObject, NSApplicationDelegate, NSWindowDelegate, NSMenuItemValidation, WKNavigationDelegate, WKUIDelegate,
    WKScriptMessageHandlerWithReply, UNUserNotificationCenterDelegate {
    let engine = Engine()
    var window: NSWindow!, web: WKWebView!
    var page: URL?, place = "", offers: Set<String> = [], live = 0, awake: NSObjectProtocol?, titles: NSKeyValueObservation?
    let ground = NSColor(name: nil) { $0.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua ? NSColor(red: 0.094, green: 0.106, blue: 0.125, alpha: 1) : .white }

    func applicationDidFinishLaunching(_: Notification) {
        NSWindow.allowsAutomaticWindowTabbing = false
        NSApp.mainMenu = menu()
        wear() // the first look is right already, before the page is there to say it
        makeWindow()
        UNUserNotificationCenter.current().delegate = self
        engine.ready = { [weak self] url in
            guard let self else { return }
            page = url
            web.load(URLRequest(url: URL(string: "\(url)#\(place)") ?? url)) // back where the user was, when the engine had to start again
        }
        engine.failed = { [weak self] title, text, moved in self?.say(title, text, moved ? "Chọn thư mục…" : "Mở lại", moved ? "move" : "start") }
        engine.start()
        NSApp.activate(ignoringOtherApps: true)
    }

    func makeWindow() {
        let how = WKWebViewConfiguration()
        how.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "maestro")
        if #available(macOS 14.0, *) { how.preferences.inactiveSchedulingPolicy = .none } // the count and the notifications go on while the window is closed
        web = WKWebView(frame: .zero, configuration: how)
        (web.navigationDelegate, web.uiDelegate) = (self, self)
        web.allowsBackForwardNavigationGestures = true
        web.underPageBackgroundColor = ground
        web.pageZoom = UserDefaults.standard.object(forKey: "zoom") as? Double ?? 1
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1360, height: 860), styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
                          backing: .buffered, defer: false)
        window.contentView = web
        window.minSize = NSSize(width: 420, height: 480)
        window.titlebarAppearsTransparent = true
        window.titleVisibility = .hidden
        window.toolbar = NSToolbar() // empty: it only makes the bar as tall as the one of the page, so the three buttons stand in its middle
        window.toolbarStyle = .unifiedCompact
        window.backgroundColor = ground
        window.isReleasedWhenClosed = false
        window.delegate = self
        window.center()
        window.setFrameAutosaveName("Maestro")
        titles = web.observe(\.title) { [weak self] web, _ in self?.window.title = web.title.flatMap { $0.isEmpty ? nil : $0 } ?? "Maestro" }
        say("Đang mở Maestro…")
        window.makeKeyAndOrderFront(nil)
    }

    /// A page of this app itself, for when there is no engine to ask for one.
    func say(_ title: String, _ text: String = "", _ button: String = "", _ act: String = "") {
        func plain(_ s: String) -> String { s.replacingOccurrences(of: "&", with: "&amp;").replacingOccurrences(of: "<", with: "&lt;") }
        if let url = web.url, url.host == page?.host { place = url.fragment(percentEncoded: true) ?? "" }
        web.loadHTMLString("""
        <!doctype html><html lang="vi"><meta charset="utf-8"><title>Maestro</title><style>
        :root { color-scheme: light dark } body { margin: 0; height: 100vh; display: grid; place-content: center; justify-items: start; gap: 14px; padding: 0 40px;
          font: 14px/1.5 system-ui; background: light-dark(#fff, #181b20); color: light-dark(#15171c, #e8eaee) }
        h1 { font-size: 20px; font-weight: 600; margin: 0 } pre { margin: 0; max-width: 78ch; max-height: 46vh; overflow: auto; white-space: pre-wrap; font: inherit; color: light-dark(#555c69, #a3abb8) }
        button { font: 500 14px system-ui; padding: 7px 14px; border-radius: 6px; border: 0; background: light-dark(#15171c, #e8eaee); color: light-dark(#fff, #15171c) }
        </style><h1>\(plain(title))</h1>\(text.isEmpty ? "" : "<pre>\(plain(text))</pre>")
        \(button.isEmpty ? "" : "<button autofocus onclick=\"webkit.messageHandlers.maestro.postMessage({ do: '\(act)' })\">\(plain(button))</button>")</html>
        """, baseURL: nil)
    }

    func run(_ script: String) { web.evaluateJavaScript(script) }
    func quoted(_ text: String) -> String { (try? JSONEncoder().encode(text)).map { String(decoding: $0, as: UTF8.self) } ?? "\"\"" }
    func front() { NSApp.activate(ignoringOtherApps: true); window.makeKeyAndOrderFront(nil) }

    // -------------------------------------------------------------- what the page asks for
    func userContentController(_: WKUserContentController, didReceive message: WKScriptMessage, replyHandler reply: @escaping (Any?, String?) -> Void) {
        guard message.frameInfo.isMainFrame, let m = message.body as? [String: Any] else { return reply(nil, nil) } // never a page inside the page
        func text(_ key: String) -> String { m[key] as? String ?? "" }
        switch text("do") {
        case "badge":
            let count = m["count"] as? Int ?? 0
            NSApp.dockTile.badgeLabel = count > 0 ? "\(count)" : nil
            live = m["live"] as? Int ?? 0
            stayAwake()
        case "menu": offers = Set(m["ids"] as? [String] ?? [])
        case "theme": UserDefaults.standard.set(text("theme"), forKey: "theme"); wear()
        case "allow": UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { _, _ in }
        case "notify": notify(text("title"), text("body"), text("hash"))
        case "drag": drag()
        case "zoom":
            let act = UserDefaults.standard.string(forKey: "AppleActionOnDoubleClick")
            if act == "Minimize" { window.performMiniaturize(nil) } else if act != "None" { window.performZoom(nil) }
        case "open": outside(URL(string: text("url")))
        case "pick": return pick(text("path")) { reply($0, nil) }
        case "save": return save(text("name"), text("text")) { reply($0, nil) }
        case "move": pick("") { if let path = $0 { UserDefaults.standard.set(path, forKey: "MaestroRepo"); self.engine.start() } }
        case "start": again()
        case "restart": engine.stop { self.again() }
        case "relaunch": relaunch()
        case "lost": if engine.away && page != nil { again() } // the engine in use was started by someone else, and is gone
        default: break
        }
        reply(nil, nil)
    }

    func wear() { NSApp.appearance = ["light": .aqua, "dark": .darkAqua][UserDefaults.standard.string(forKey: "theme") ?? ""].flatMap { NSAppearance(named: $0) } }

    func again() {
        say("Đang mở Maestro…")
        page = nil
        engine.start()
    }

    /// The new build of this app takes over as soon as this one is gone.
    func relaunch() {
        let next = Process()
        next.executableURL = URL(fileURLWithPath: "/bin/sh")
        next.arguments = ["-c", "while kill -0 \"$0\" 2>/dev/null; do sleep 0.2; done; open \"$1\"", "\(getpid())", Bundle.main.bundlePath]
        try? next.run()
        live = 0 // the page has asked already
        NSApp.perform(#selector(NSApplication.terminate(_:)), with: nil, afterDelay: 0) // from the run loop: called from the main queue, it would wait for itself
    }

    func drag() {
        guard NSEvent.pressedMouseButtons & 1 == 1, let e = NSEvent.mouseEvent(
            with: .leftMouseDown, location: window.mouseLocationOutsideOfEventStream, modifierFlags: [], timestamp: ProcessInfo.processInfo.systemUptime,
            windowNumber: window.windowNumber, context: nil, eventNumber: 0, clickCount: 1, pressure: 1) else { return }
        window.performDrag(with: e)
    }

    /// The Mac does not go to sleep by itself while an agent works.
    func stayAwake() {
        if live > 0, awake == nil {
            awake = ProcessInfo.processInfo.beginActivity(options: [.userInitiated, .idleSystemSleepDisabled], reason: "Agent đang làm việc trong Maestro")
        } else if live == 0, let held = awake {
            ProcessInfo.processInfo.endActivity(held)
            awake = nil
        }
    }

    func outside(_ url: URL?) {
        if let url, ["http", "https"].contains(url.scheme) { NSWorkspace.shared.open(url) }
    }

    func pick(_ path: String, then: @escaping (String?) -> Void) {
        let panel = NSOpenPanel()
        (panel.canChooseDirectories, panel.canChooseFiles, panel.canCreateDirectories, panel.prompt) = (true, false, true, "Chọn")
        if !path.isEmpty { panel.directoryURL = URL(fileURLWithPath: path) }
        panel.beginSheetModal(for: window) { then($0 == .OK ? panel.url?.path : nil) }
    }

    func save(_ name: String, _ text: String, then: @escaping (String?) -> Void) {
        let panel = NSSavePanel()
        panel.nameFieldStringValue = name
        panel.beginSheetModal(for: window) {
            guard $0 == .OK, let url = panel.url, (try? Data(text.utf8).write(to: url)) != nil else { return then(nil) }
            NSWorkspace.shared.activateFileViewerSelecting([url])
            then(url.path)
        }
    }

    // -------------------------------------------------------------- notifications
    func notify(_ title: String, _ body: String, _ hash: String) {
        let center = UNUserNotificationCenter.current(), note = UNMutableNotificationContent()
        (note.title, note.body, note.userInfo, note.threadIdentifier) = (title, body, ["hash": hash], hash)
        center.requestAuthorization(options: [.alert, .sound]) { yes, _ in
            if yes { center.add(UNNotificationRequest(identifier: UUID().uuidString, content: note, trigger: nil)) }
        }
    }

    func userNotificationCenter(_: UNUserNotificationCenter, didReceive r: UNNotificationResponse, withCompletionHandler done: @escaping () -> Void) {
        let hash = r.notification.request.content.userInfo["hash"] as? String ?? "#/"
        DispatchQueue.main.async { self.front(); self.run("location.hash = \(self.quoted(hash))"); done() }
    }

    // -------------------------------------------------------------- the page stays on the engine's address; the rest of the web opens in the browser
    func webView(_: WKWebView, decidePolicyFor act: WKNavigationAction, decisionHandler decide: @escaping (WKNavigationActionPolicy) -> Void) {
        guard act.targetFrame?.isMainFrame ?? true, let url = act.request.url, url.scheme != "about" else { return decide(.allow) }
        let ours = act.targetFrame != nil && url.host == page?.host && url.port == page?.port
        if !ours { outside(url) }
        decide(ours ? .allow : .cancel)
    }

    func webView(_: WKWebView, didFinish _: WKNavigation!) { run("document.documentElement.classList.toggle('full', \(window.styleMask.contains(.fullScreen)))") }
    func webView(_: WKWebView, didFailProvisionalNavigation _: WKNavigation!, withError _: Error) { if engine.away && page != nil { again() } }
    func webViewWebContentProcessDidTerminate(_: WKWebView) { page.map { _ = web.load(URLRequest(url: $0)) } }
    func webView(_: WKWebView, createWebViewWith _: WKWebViewConfiguration, for act: WKNavigationAction, windowFeatures _: WKWindowFeatures) -> WKWebView? { outside(act.request.url); return nil }

    // the page that is tried out inside the app may ask for a file, or put up a box
    func webView(_: WKWebView, runOpenPanelWith how: WKOpenPanelParameters, initiatedByFrame _: WKFrameInfo, completionHandler done: @escaping ([URL]?) -> Void) {
        let panel = NSOpenPanel()
        (panel.allowsMultipleSelection, panel.canChooseDirectories) = (how.allowsMultipleSelection, how.allowsDirectories)
        panel.beginSheetModal(for: window) { done($0 == .OK ? panel.urls : nil) }
    }
    func webView(_: WKWebView, runJavaScriptAlertPanelWithMessage text: String, initiatedByFrame _: WKFrameInfo, completionHandler done: @escaping () -> Void) {
        ask(text, ["OK"]) { _ in done() }
    }
    func webView(_: WKWebView, runJavaScriptConfirmPanelWithMessage text: String, initiatedByFrame _: WKFrameInfo, completionHandler done: @escaping (Bool) -> Void) {
        ask(text, ["OK", "Huỷ"]) { done($0 == 0) }
    }
    func ask(_ text: String, _ buttons: [String], more: String = "", then: @escaping (Int) -> Void) {
        let box = NSAlert()
        (box.messageText, box.informativeText) = (text, more)
        buttons.forEach { box.addButton(withTitle: $0) }
        box.beginSheetModal(for: window) { then($0.rawValue - NSApplication.ModalResponse.alertFirstButtonReturn.rawValue) }
    }

    // -------------------------------------------------------------- the window closes, the work goes on; only quitting stops it
    func windowShouldClose(_: NSWindow) -> Bool { window.orderOut(nil); return false }
    // full screen: the empty toolbar would stay on top of the page's own bar, so it goes, and the system's bar hides until the pointer asks for it
    func window(_: NSWindow, willUseFullScreenPresentationOptions _: NSApplication.PresentationOptions = []) -> NSApplication.PresentationOptions {
        [.fullScreen, .autoHideMenuBar, .autoHideToolbar]
    }
    func windowWillEnterFullScreen(_: Notification) { window.toolbar = nil }
    func windowDidEnterFullScreen(_: Notification) { run("document.documentElement.classList.add('full')") }
    func windowWillExitFullScreen(_: Notification) { run("document.documentElement.classList.remove('full')") }
    func windowDidExitFullScreen(_: Notification) { window.toolbar = NSToolbar(); window.toolbarStyle = .unifiedCompact }
    func applicationShouldHandleReopen(_: NSApplication, hasVisibleWindows _: Bool) -> Bool { window.makeKeyAndOrderFront(nil); return true }
    func applicationShouldTerminateAfterLastWindowClosed(_: NSApplication) -> Bool { false }
    func applicationSupportsSecureRestorableState(_: NSApplication) -> Bool { true }

    func applicationShouldTerminate(_: NSApplication) -> NSApplication.TerminateReply {
        guard engine.runs else { return .terminateNow }
        func leave() {
            window.orderOut(nil)
            engine.stop { NSApp.reply(toApplicationShouldTerminate: true) }
        }
        if live == 0 { leave(); return .terminateLater }
        front()
        ask("Đang có \(live) việc chạy. Vẫn đóng Maestro?", ["Để chạy tiếp", "Dừng và đóng"],
            more: "Đóng cửa sổ thì việc vẫn chạy tiếp. Đóng Maestro thì các việc này dừng lại, code đang dở còn nguyên, và lần sau làm tiếp được.") {
            if $0 == 1 { leave() } else { NSApp.reply(toApplicationShouldTerminate: false) }
        }
        return .terminateLater
    }

    // -------------------------------------------------------------- the menus. What belongs to the page is run there, by its name
    func menu() -> NSMenu {
        func item(_ title: String, _ act: Selector, _ key: String = "", _ with: NSEvent.ModifierFlags = .command) -> NSMenuItem {
            let i = NSMenuItem(title: title, action: act, keyEquivalent: key)
            i.keyEquivalentModifierMask = with
            return i
        }
        func page(_ title: String, _ id: String, _ key: String = "") -> NSMenuItem {
            let i = item(title, #selector(inPage), key)
            i.representedObject = id
            return i
        }
        let line = NSMenuItem.separator
        let parts: [(String, [NSMenuItem])] = [
            ("Maestro", [item("Giới thiệu Maestro", #selector(NSApplication.orderFrontStandardAboutPanel(_:))), line(), page("Thiết lập…", "settings", ","), line(),
                         item("Ẩn Maestro", #selector(NSApplication.hide(_:)), "h"), item("Ẩn các app khác", #selector(NSApplication.hideOtherApplications(_:)), "h", [.command, .option]),
                         item("Hiện tất cả", #selector(NSApplication.unhideAllApplications(_:))), line(), item("Đóng Maestro", #selector(NSApplication.terminate(_:)), "q")]),
            ("Tệp", [page("Giao việc mới", "new", "n"), line(), page("Tạo dự án…", "create"), page("Thêm dự án có sẵn…", "add", "o"), line(),
                     item("Đóng cửa sổ", #selector(NSWindow.performClose(_:)), "w")]),
            ("Sửa", [item("Hoàn tác", Selector(("undo:")), "z"), item("Làm lại", Selector(("redo:")), "z", [.command, .shift]), line(), item("Cắt", #selector(NSText.cut(_:)), "x"),
                     item("Chép", #selector(NSText.copy(_:)), "c"), item("Dán", #selector(NSText.paste(_:)), "v"), item("Chọn tất cả", #selector(NSText.selectAll(_:)), "a"), line(),
                     page("Tìm việc, dự án, lệnh…", "find", "k")]),
            ("Xem", [page("Tổng quan", "home", "1"), page("Việc đang chờ bạn kế tiếp", "next", "'"), line(), page("Nhật ký", "log", "j"), page("Thay đổi", "diff", "d"),
                     page("Ẩn hoặc hiện danh sách dự án", "side", "b"), line(), page("Quay lại", "back", "["), page("Đi tới", "forward", "]"), item("Tải lại", #selector(reload), "r"), line(),
                     item("To hơn", #selector(bigger), "+"), item("Nhỏ hơn", #selector(smaller), "-"), item("Cỡ gốc", #selector(usual), "0"), line(),
                     item("Toàn màn hình", #selector(NSWindow.toggleFullScreen(_:)), "f", [.command, .control])]),
            ("Việc", [page("Dừng việc đang chạy", "stop", ".")]),
            ("Cửa sổ", [item("Thu nhỏ", #selector(NSWindow.performMiniaturize(_:)), "m"), item("Phóng to", #selector(NSWindow.performZoom(_:))), line(), item("Maestro", #selector(comeBack))]),
            ("Trợ giúp", [page("Phím tắt", "keys", "/"), item("Mở nhật ký của app", #selector(showLog))]),
        ]
        let bar = NSMenu()
        for (title, items) in parts {
            let top = NSMenuItem(), below = NSMenu(title: title)
            below.items = items
            top.submenu = below
            bar.addItem(top)
            if title == "Cửa sổ" { NSApp.windowsMenu = below } else if title == "Trợ giúp" { NSApp.helpMenu = below }
        }
        return bar
    }

    func validateMenuItem(_ i: NSMenuItem) -> Bool { (i.representedObject as? String).map(offers.contains) ?? true }
    @objc func inPage(_ i: NSMenuItem) { front(); run("window.maestroMenu?.(\(quoted(i.representedObject as? String ?? "")))") }
    @objc func reload() { page.map { _ = web.load(URLRequest(url: $0)) } }
    @objc func comeBack() { front() }
    @objc func showLog() { NSWorkspace.shared.open(Engine.log) }
    @objc func bigger() { zoom(web.pageZoom + 0.1) }
    @objc func smaller() { zoom(web.pageZoom - 0.1) }
    @objc func usual() { zoom(1) }
    func zoom(_ to: Double) {
        web.pageZoom = min(2, max(0.7, to))
        UserDefaults.standard.set(web.pageZoom, forKey: "zoom")
    }

    func applicationDockMenu(_: NSApplication) -> NSMenu? {
        let dock = NSMenu(), i = NSMenuItem(title: "Giao việc mới", action: #selector(inPage), keyEquivalent: "")
        i.representedObject = "new"
        dock.addItem(i)
        return dock
    }
}

let app = App()
NSApplication.shared.delegate = app
NSApplication.shared.setActivationPolicy(.regular)
NSApplication.shared.run()
