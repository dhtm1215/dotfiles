import AppKit
import Foundation

struct QuoteRow: Decodable {
    let code: String
    let name: String
    let price: String
    let change: String
    let direction: Int
    let status: String
    let timeLabel: String
    let cached: Bool
    let error: Bool
}

struct Payload: Decodable {
    let duration: Double
    let headerTime: String
    let rows: [QuoteRow]
    let source: String
}

func position(mouse: NSPoint, visible: NSRect, size: NSSize) -> NSPoint {
    var x = mouse.x + 16
    var y = mouse.y - size.height - 16
    if x + size.width > visible.maxX - 8 { x = mouse.x - size.width - 16 }
    if y < visible.minY + 8 { y = mouse.y + 16 }
    x = max(visible.minX + 8, min(x, visible.maxX - size.width - 8))
    y = max(visible.minY + 8, min(y, visible.maxY - size.height - 8))
    return NSPoint(x: x, y: y)
}

final class HUDController: NSObject, NSApplicationDelegate {
    var panel: NSPanel?
    var timer: Timer?
    var countdownTimer: Timer?
    let payload: Payload

    init(payload: Payload) { self.payload = payload; super.init() }

    func text(_ value: String, x: CGFloat, y: CGFloat, width: CGFloat, height: CGFloat,
              size: CGFloat, color: NSColor = .white, bold: Bool = false,
              right: Bool = false, digits: Bool = false) -> NSTextField {
        let label = NSTextField(labelWithString: value)
        label.frame = NSRect(x: x, y: y, width: width, height: height)
        label.font = digits ? .monospacedDigitSystemFont(ofSize: size, weight: bold ? .semibold : .regular)
                            : .systemFont(ofSize: size, weight: bold ? .semibold : .regular)
        label.textColor = color
        label.alignment = right ? .right : .left
        label.lineBreakMode = .byTruncatingTail
        label.maximumNumberOfLines = 1
        return label
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let duration = min(30, max(1, payload.duration))
        let mouse = NSEvent.mouseLocation
        let screen = NSScreen.screens.first(where: { $0.frame.contains(mouse) }) ?? NSScreen.main!
        let width: CGFloat = 460
        let maximumRows = max(1, Int((screen.visibleFrame.height - 100) / 42))
        let rows = Array(payload.rows.prefix(maximumRows))
        let height: CGFloat = max(108, 64 + CGFloat(rows.count) * 42)
        let origin = position(mouse: mouse, visible: screen.visibleFrame, size: NSSize(width: width, height: height))
        let window = NSPanel(contentRect: NSRect(origin: origin, size: NSSize(width: width, height: height)),
                             styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        window.level = .floating
        window.isOpaque = false
        window.backgroundColor = .clear
        window.hasShadow = true
        window.hidesOnDeactivate = false
        window.ignoresMouseEvents = true
        window.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary, .ignoresCycle]
        window.appearance = NSAppearance(named: .darkAqua)

        let view = NSVisualEffectView(frame: NSRect(x: 0, y: 0, width: width, height: height))
        view.material = .hudWindow
        view.blendingMode = .behindWindow
        view.state = .active
        view.wantsLayer = true
        view.layer?.cornerRadius = 13
        view.layer?.masksToBounds = true
        let muted = NSColor(white: 0.72, alpha: 1)
        view.addSubview(text("관심 종목", x: 15, y: height - 31, width: 120, height: 18, size: 12.5, bold: true))
        let countdown = text(payload.headerTime + String(format: " · %.1f초 후 닫힘", duration), x: 225, y: height - 30, width: 220, height: 16, size: 10.5, color: muted, right: true, digits: true)
        view.addSubview(countdown)
        let separator = NSBox(frame: NSRect(x: 14, y: height - 39, width: width - 28, height: 1))
        separator.boxType = .separator
        view.addSubview(separator)
        let progress = NSView(frame: NSRect(x: 14, y: height - 43, width: width - 28, height: 2))
        progress.wantsLayer = true
        progress.layer?.backgroundColor = NSColor.white.withAlphaComponent(0.13).cgColor
        let fill = NSView(frame: progress.bounds)
        fill.wantsLayer = true
        fill.layer?.backgroundColor = NSColor.systemBlue.withAlphaComponent(0.9).cgColor
        progress.addSubview(fill)
        view.addSubview(progress)
        for (index, row) in rows.enumerated() {
            let y = height - 80 - CGFloat(index) * 42
            let changeColor: NSColor = row.error ? muted : row.direction > 0
                ? NSColor(red: 1, green: 0.46, blue: 0.46, alpha: 1)
                : row.direction < 0 ? NSColor(red: 0.45, green: 0.66, blue: 1, alpha: 1) : muted
            view.addSubview(text(row.name, x: 15, y: y + 15, width: 233, height: 18, size: 12.2, bold: true))
            view.addSubview(text(row.code + " · " + row.status, x: 15, y: y, width: 233, height: 13, size: 9.2, color: muted))
            view.addSubview(text(row.price, x: 246, y: y + 15, width: 115, height: 18, size: 13, bold: true, right: true, digits: true))
            view.addSubview(text(row.change, x: 367, y: y + 15, width: 78, height: 18, size: 12.5, color: changeColor, bold: true, right: true, digits: true))
            view.addSubview(text((row.cached ? "캐시 · " : "") + row.timeLabel, x: 250, y: y, width: 195, height: 13, size: 9.2, color: row.cached ? .systemOrange : muted, right: true, digits: true))
        }
        let footer = rows.count < payload.rows.count
            ? payload.source + " · 외 \(payload.rows.count - rows.count)종목(화면 공간 부족)"
            : payload.source
        view.addSubview(text(footer, x: 15, y: 9, width: width - 30, height: 13, size: 9, color: muted))
        if rows.isEmpty { view.addSubview(text("stocks.txt에 종목 코드를 입력하세요", x: 15, y: 42, width: width - 30, height: 20, size: 12, color: muted)) }
        window.contentView = view
        panel = window
        window.orderFrontRegardless()
        let deadline = ProcessInfo.processInfo.systemUptime + duration
        let headerTime = payload.headerTime
        countdownTimer = Timer.scheduledTimer(withTimeInterval: 0.05, repeats: true) { _ in
            let remaining = max(0, deadline - ProcessInfo.processInfo.systemUptime)
            countdown.stringValue = headerTime + String(format: " · %.1f초 후 닫힘", remaining)
            fill.frame.size.width = progress.bounds.width * CGFloat(remaining / duration)
        }
        timer = Timer.scheduledTimer(withTimeInterval: duration, repeats: false) { _ in
            NSApplication.shared.terminate(nil)
        }
    }
}

if CommandLine.arguments.contains("--self-test") {
    let screen = NSRect(x: -1440, y: -100, width: 1440, height: 900)
    let point = position(mouse: NSPoint(x: -5, y: -90), visible: screen, size: NSSize(width: 460, height: 358))
    guard point.x >= screen.minX, point.y >= screen.minY,
          point.x + 460 <= screen.maxX, point.y + 358 <= screen.maxY else { exit(1) }
    print("PLACEMENT_SELF_TEST_PASS")
    exit(0)
}
guard let index = CommandLine.arguments.firstIndex(of: "--payload"), index + 1 < CommandLine.arguments.count,
      let data = try? Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[index + 1])),
      let payload = try? JSONDecoder().decode(Payload.self, from: data) else { exit(2) }
let application = NSApplication.shared
application.setActivationPolicy(.accessory)
let controller = HUDController(payload: payload)
application.delegate = controller
application.run()
