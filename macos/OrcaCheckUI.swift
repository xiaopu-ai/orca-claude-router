import AppKit

private struct Indicator {
    let symbol: String
    let color: NSColor
    let label: String

    init(_ state: String) {
        switch state {
        case "ok":   (symbol, color, label) = ("checkmark.circle.fill", .systemGreen, "通过")
        case "warn": (symbol, color, label) = ("exclamationmark.triangle.fill", .systemOrange, "提醒")
        case "fail": (symbol, color, label) = ("xmark.circle.fill", .systemRed, "异常")
        default:     (symbol, color, label) = ("info.circle.fill", .systemBlue, "说明")
        }
    }

    func apply(to view: NSImageView, size: CGFloat) {
        view.image = NSImage(systemSymbolName: symbol, accessibilityDescription: label)
        view.symbolConfiguration = .init(pointSize: size, weight: .medium)
        view.contentTintColor = color
    }
}

private final class ReportList: NSView {
    override var isFlipped: Bool { true }

    func present(_ items: [CheckItem]) {
        subviews.forEach { $0.removeFromSuperview() }
        var top = topAnchor
        for (index, item) in items.enumerated() {
            let state = Indicator(item.state)
            let icon = NSImageView()
            state.apply(to: icon, size: 16)
            let name = NSTextField(wrappingLabelWithString: item.title)
            name.font = .systemFont(ofSize: 14, weight: .semibold)
            let detail = NSTextField(wrappingLabelWithString: item.detail)
            detail.font = .systemFont(ofSize: 13)
            detail.textColor = .secondaryLabelColor
            detail.isSelectable = true
            let status = NSTextField(labelWithString: state.label)
            status.font = .systemFont(ofSize: 12, weight: .medium)
            status.textColor = .secondaryLabelColor
            for label in [name, detail] {
                label.maximumNumberOfLines = 0
                label.lineBreakMode = .byCharWrapping
                label.setContentCompressionResistancePriority(.required, for: .vertical)
                label.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)
            }
            for view in [icon, name, detail, status] as [NSView] {
                view.translatesAutoresizingMaskIntoConstraints = false
                addSubview(view)
            }
            NSLayoutConstraint.activate([
                icon.leadingAnchor.constraint(equalTo: leadingAnchor, constant: 16),
                icon.topAnchor.constraint(equalTo: top, constant: 14),
                icon.widthAnchor.constraint(equalToConstant: 20),
                icon.heightAnchor.constraint(equalToConstant: 20),
                name.leadingAnchor.constraint(equalTo: icon.trailingAnchor, constant: 10),
                name.topAnchor.constraint(equalTo: top, constant: 14),
                name.trailingAnchor.constraint(equalTo: status.leadingAnchor, constant: -10),
                status.firstBaselineAnchor.constraint(equalTo: name.firstBaselineAnchor),
                status.trailingAnchor.constraint(equalTo: trailingAnchor, constant: -21),
                detail.topAnchor.constraint(equalTo: name.bottomAnchor, constant: 4),
                detail.leadingAnchor.constraint(equalTo: name.leadingAnchor),
                detail.trailingAnchor.constraint(equalTo: status.trailingAnchor)
            ])
            if index + 1 == items.count {
                bottomAnchor.constraint(equalTo: detail.bottomAnchor, constant: 15).isActive = true
            } else {
                let line = NSBox()
                line.boxType = .separator
                line.translatesAutoresizingMaskIntoConstraints = false
                addSubview(line)
                NSLayoutConstraint.activate([
                    line.topAnchor.constraint(equalTo: detail.bottomAnchor, constant: 13),
                    line.leadingAnchor.constraint(equalTo: name.leadingAnchor),
                    line.trailingAnchor.constraint(equalTo: status.trailingAnchor),
                    line.heightAnchor.constraint(equalToConstant: 1)
                ])
                top = line.bottomAnchor
            }
        }
    }
}

@main
private final class OrcaCheckApp: NSObject, NSApplicationDelegate {
    private var window: NSWindow!
    private let heading = NSTextField(labelWithString: "")
    private let summary = NSTextField(labelWithString: "")
    private let timestamp = NSTextField(labelWithString: "")
    private let glyph = NSImageView()
    private let spinner = NSProgressIndicator()
    private let refresh = NSButton()
    private let list = ReportList()
    private let scroll = NSScrollView()

    static func main() {
        let app = NSApplication.shared
        let controller = OrcaCheckApp()
        app.setActivationPolicy(.regular)
        app.delegate = controller
        withExtendedLifetime(controller) { app.run() }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let name = "Orca 环境检查"
        let menu = NSMenu()
        let appMenu = NSMenu()
        appMenu.addItem(withTitle: "退出" + name, action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        menu.addItem(withTitle: name, action: nil, keyEquivalent: "").submenu = appMenu
        let edit = NSMenu(title: "编辑")
        edit.addItem(withTitle: "拷贝", action: #selector(NSText.copy(_:)), keyEquivalent: "c")
        edit.addItem(withTitle: "全选", action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")
        menu.addItem(withTitle: "编辑", action: nil, keyEquivalent: "").submenu = edit
        NSApp.mainMenu = menu

        let height = min(718, (NSScreen.main?.visibleFrame.height ?? 830) - 92)
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 738, height: max(430, height)),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable],
                          backing: .buffered, defer: false)
        window.title = name
        window.contentMinSize = NSSize(width: 585, height: 410)
        window.isReleasedWhenClosed = false
        buildWindow(window.contentView!)
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        check()
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    private func buildWindow(_ root: NSView) {
        heading.font = .systemFont(ofSize: 22, weight: .semibold)
        summary.font = .systemFont(ofSize: 13)
        summary.textColor = .secondaryLabelColor
        timestamp.font = .monospacedDigitSystemFont(ofSize: 12, weight: .regular)
        timestamp.textColor = .secondaryLabelColor
        spinner.style = .spinning
        spinner.controlSize = .regular
        spinner.isDisplayedWhenStopped = false
        let section = NSTextField(labelWithString: "检查明细")
        section.font = .systemFont(ofSize: 14, weight: .semibold)
        let note = NSTextField(wrappingLabelWithString: "只读检查，不修改配置。无法验证会员额度或评估封号风险。")
        note.textColor = .secondaryLabelColor
        note.font = .systemFont(ofSize: 12)
        let folder = NSButton()
        for (button, title, icon, action) in [
            (refresh, "重新检测", "arrow.clockwise", #selector(check)),
            (folder, "打开备份", "folder", #selector(openBackup))
        ] {
            button.bezelStyle = .rounded
            button.title = title
            button.image = NSImage(systemSymbolName: icon, accessibilityDescription: nil)
            button.imagePosition = .imageLeading
            button.target = self
            button.action = action
            button.setContentCompressionResistancePriority(.required, for: .horizontal)
        }
        refresh.keyEquivalent = "r"
        refresh.keyEquivalentModifierMask = .command
        refresh.bezelColor = .controlAccentColor
        scroll.hasVerticalScroller = true
        scroll.autohidesScrollers = true
        scroll.drawsBackground = true
        scroll.backgroundColor = .controlBackgroundColor
        scroll.wantsLayer = true
        scroll.layer?.cornerRadius = 12
        scroll.layer?.masksToBounds = true
        for view in [glyph, spinner, heading, summary, refresh, section, timestamp, scroll, note, folder] as [NSView] {
            view.translatesAutoresizingMaskIntoConstraints = false
            root.addSubview(view)
        }
        list.translatesAutoresizingMaskIntoConstraints = false
        scroll.documentView = list
        let clip = scroll.contentView
        NSLayoutConstraint.activate([
            glyph.leadingAnchor.constraint(equalTo: root.leadingAnchor, constant: 23),
            glyph.widthAnchor.constraint(equalToConstant: 44),
            glyph.heightAnchor.constraint(equalToConstant: 44),
            glyph.topAnchor.constraint(equalTo: root.topAnchor, constant: 27),
            spinner.centerXAnchor.constraint(equalTo: glyph.centerXAnchor),
            spinner.centerYAnchor.constraint(equalTo: glyph.centerYAnchor),
            heading.topAnchor.constraint(equalTo: root.topAnchor, constant: 21),
            heading.leadingAnchor.constraint(equalTo: glyph.trailingAnchor, constant: 12),
            summary.leadingAnchor.constraint(equalTo: heading.leadingAnchor),
            summary.topAnchor.constraint(equalTo: heading.bottomAnchor, constant: 4),
            summary.trailingAnchor.constraint(lessThanOrEqualTo: refresh.leadingAnchor, constant: -12),
            refresh.trailingAnchor.constraint(equalTo: scroll.trailingAnchor),
            refresh.centerYAnchor.constraint(equalTo: glyph.centerYAnchor),
            section.leadingAnchor.constraint(equalTo: scroll.leadingAnchor, constant: 2),
            section.topAnchor.constraint(equalTo: summary.bottomAnchor, constant: 24),
            timestamp.trailingAnchor.constraint(equalTo: scroll.trailingAnchor, constant: -2),
            timestamp.firstBaselineAnchor.constraint(equalTo: section.firstBaselineAnchor),
            scroll.leadingAnchor.constraint(equalTo: root.leadingAnchor, constant: 24),
            scroll.trailingAnchor.constraint(equalTo: root.trailingAnchor, constant: -24),
            scroll.topAnchor.constraint(equalTo: section.bottomAnchor, constant: 9),
            list.topAnchor.constraint(equalTo: clip.topAnchor),
            list.leadingAnchor.constraint(equalTo: clip.leadingAnchor),
            list.widthAnchor.constraint(equalTo: clip.widthAnchor),
            folder.topAnchor.constraint(equalTo: scroll.bottomAnchor, constant: 15),
            folder.trailingAnchor.constraint(equalTo: scroll.trailingAnchor),
            folder.bottomAnchor.constraint(equalTo: root.bottomAnchor, constant: -17),
            note.leadingAnchor.constraint(equalTo: section.leadingAnchor),
            note.centerYAnchor.constraint(equalTo: folder.centerYAnchor),
            note.trailingAnchor.constraint(lessThanOrEqualTo: folder.leadingAnchor, constant: -12)
        ])
    }

    @objc private func check() {
        guard refresh.isEnabled else { return }
        refresh.isEnabled = false
        glyph.isHidden = true
        spinner.startAnimation(nil)
        heading.stringValue = "正在检查本机环境"
        summary.stringValue = "正在读取 Orca 和 Claude Code 配置…"
        timestamp.stringValue = ""
        DispatchQueue.global(qos: .userInitiated).async {
            let results = runChecks()
            DispatchQueue.main.async { [weak self] in self?.finish(results) }
        }
    }

    private func finish(_ results: [CheckItem]) {
        let items = results.isEmpty
            ? [CheckItem(state: "fail", title: "未收到检查结果", detail: "请重新检测。")]
            : results
        let groups = Dictionary(grouping: items, by: { $0.state })
        let states = ["fail", "warn", "ok", "info"]
        let worst = states.first(where: { groups[$0] != nil }) ?? "info"
        Indicator(worst).apply(to: glyph, size: 36)
        heading.stringValue = ["fail": "发现配置异常", "warn": "有项目需要确认", "ok": "未发现配置异常"][worst] ?? "检查完成"
        let counts = states.compactMap { key -> String? in
            guard let entries = groups[key] else { return nil }
            return "\(entries.count) 项\(Indicator(key).label)"
        }
        summary.stringValue = (["共 \(items.count) 项"] + counts).joined(separator: "  ·  ")
        let time = DateFormatter()
        time.dateFormat = "HH:mm:ss"
        timestamp.stringValue = "更新于 " + time.string(from: Date())
        list.present(items)
        window.contentView?.layoutSubtreeIfNeeded()
        list.scroll(.zero)
        spinner.stopAnimation(nil)
        glyph.isHidden = false
        refresh.isEnabled = true
    }

    @objc private func openBackup() {
        var isDirectory: ObjCBool = false
        guard let url = backupFolder(),
              FileManager.default.fileExists(atPath: url.path, isDirectory: &isDirectory),
              isDirectory.boolValue,
              NSWorkspace.shared.selectFile(nil, inFileViewerRootedAtPath: url.path) else {
            let alert = NSAlert()
            alert.messageText = "无法打开备份文件夹"
            alert.informativeText = "请确认已创建备份，且备份文件夹仍在原位置。"
            alert.addButton(withTitle: "好")
            alert.beginSheetModal(for: window, completionHandler: nil)
            return
        }
    }
}
