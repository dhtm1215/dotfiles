import AppKit
import Foundation

let folder = FileManager.default.homeDirectoryForCurrentUser
    .appendingPathComponent("Library/Application Support/KeyboardMaestroTools/numbered_clipboard", isDirectory: true)

func slotURL(_ number: Int) -> URL { folder.appendingPathComponent("\(number).plist") }

func slot(_ argument: String) -> Int? {
    guard argument.count == 1, let number = Int(argument), (0...9).contains(number) else { return nil }
    return number
}

func snapshot(from pasteboard: NSPasteboard = .general) -> [[String: Data]] {
    pasteboard.pasteboardItems?.map { item in
        var values: [String: Data] = [:]
        for type in item.types {
            if let data = item.data(forType: type) { values[type.rawValue] = data }
        }
        return values
    } ?? []
}

func read(_ number: Int) -> [[String: Data]]? {
    guard let data = try? Data(contentsOf: slotURL(number)),
          let items = try? PropertyListDecoder().decode([[String: Data]].self, from: data),
          !items.isEmpty, items.contains(where: { !$0.isEmpty }) else { return nil }
    return items
}

func save(_ number: Int) throws {
    let items = snapshot()
    guard items.contains(where: { !$0.isEmpty }) else {
        throw NSError(domain: "NumberedClipboard", code: 1, userInfo: [NSLocalizedDescriptionKey: "복사할 클립보드 데이터가 없습니다."])
    }
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
    let data = try PropertyListEncoder().encode(items)
    try data.write(to: slotURL(number), options: [.atomic])
    try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: slotURL(number).path)
}

func write(_ items: [[String: Data]], to pasteboard: NSPasteboard = .general) throws {
    pasteboard.clearContents()
    var output: [NSPasteboardItem] = []
    for values in items {
        let item = NSPasteboardItem()
        for (type, data) in values { item.setData(data, forType: NSPasteboard.PasteboardType(type)) }
        if !values.isEmpty { output.append(item) }
    }
    guard pasteboard.writeObjects(output) else {
        throw NSError(domain: "NumberedClipboard", code: 3, userInfo: [NSLocalizedDescriptionKey: "클립보드를 복원하지 못했습니다."])
    }
}

func restore(_ number: Int) throws {
    guard let items = read(number) else {
        throw NSError(domain: "NumberedClipboard", code: 2, userInfo: [NSLocalizedDescriptionKey: "\(number)번 슬롯이 비어 있습니다."])
    }
    try write(items)
}

func summary(_ number: Int) -> String {
    guard let items = read(number) else { return "비어 있음" }
    let textType = NSPasteboard.PasteboardType.string.rawValue
    if let data = items.compactMap({ $0[textType] }).first,
       let text = String(data: data, encoding: .utf8) {
        let cleaned = text.replacingOccurrences(of: #"\s+"#, with: " ", options: .regularExpression).trimmingCharacters(in: .whitespacesAndNewlines)
        return cleaned.isEmpty ? "(빈 텍스트)" : String(cleaned.prefix(90))
    }
    if items.contains(where: { $0.keys.contains(where: { $0.contains("file-url") }) }) { return "📁 파일 \(items.count)개" }
    if items.contains(where: { $0.keys.contains(where: { $0.contains("image") || $0.contains("tiff") || $0.contains("png") || $0.contains("pdf") }) }) { return "🖼 이미지 / 문서" }
    return "서식 또는 기타 데이터"
}

func position(mouse: NSPoint, visible: NSRect, size: NSSize) -> NSPoint {
    var x = mouse.x + 16
    var y = mouse.y - size.height - 16
    if x + size.width > visible.maxX - 8 { x = mouse.x - size.width - 16 }
    if y < visible.minY + 8 { y = mouse.y + 16 }
    return NSPoint(x: max(visible.minX + 8, min(x, visible.maxX - size.width - 8)),
                   y: max(visible.minY + 8, min(y, visible.maxY - size.height - 8)))
}

final class ClipboardHUD: NSObject, NSApplicationDelegate {
    var panel: NSPanel?
    var labels: [NSTextField] = []
    var lastModification: [Date?] = Array(repeating: nil, count: 10)

    func label(_ value: String, x: CGFloat, y: CGFloat, width: CGFloat, color: NSColor = .white, size: CGFloat = 12) -> NSTextField {
        let field = NSTextField(labelWithString: value)
        field.frame = NSRect(x: x, y: y, width: width, height: 19)
        field.font = .systemFont(ofSize: size)
        field.textColor = color
        field.lineBreakMode = .byTruncatingTail
        field.maximumNumberOfLines = 1
        return field
    }

    func refresh() {
        for number in 0...9 {
            let date = (try? slotURL(number).resourceValues(forKeys: [.contentModificationDateKey]))?.contentModificationDate
            if date != lastModification[number] || labels[number].stringValue.isEmpty {
                lastModification[number] = date
                labels[number].stringValue = summary(number)
            }
        }
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let mouse = NSEvent.mouseLocation
        let screen = NSScreen.screens.first(where: { $0.frame.contains(mouse) }) ?? NSScreen.main!
        let width: CGFloat = 390
        let height: CGFloat = 326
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
        view.addSubview(label("번호 클립보드", x: 16, y: height - 31, width: 170, size: 14))
        view.addSubview(label("F10 닫기", x: width - 88, y: height - 30, width: 80, color: .lightGray, size: 10))
        for number in 0...9 {
            let y = height - 62 - CGFloat(number) * 27
            view.addSubview(label("\(number)", x: 18, y: y, width: 24, color: .systemBlue, size: 13))
            let field = label("", x: 48, y: y, width: width - 62, size: 12)
            labels.append(field)
            view.addSubview(field)
        }
        view.addSubview(label("⌘⌃C 저장 · ⌘⌃V 붙여넣기 → 번호", x: 17, y: 9, width: width - 25, color: .lightGray, size: 10))
        window.contentView = view
        panel = window
        refresh()
        window.orderFrontRegardless()
        Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { [weak self] _ in self?.refresh() }
    }
}

let arguments = Array(CommandLine.arguments.dropFirst())
do {
    guard let command = arguments.first else { throw NSError(domain: "NumberedClipboard", code: 4, userInfo: [NSLocalizedDescriptionKey: "명령을 지정하세요."]) }
    if command == "self-test" {
        let board = NSPasteboard.withUniqueName()
        defer { board.releaseGlobally() }
        let item = NSPasteboardItem()
        item.setString("한글 text", forType: .string)
        item.setData(Data([0, 1, 2, 255]), forType: .init("public.png"))
        board.clearContents()
        guard board.writeObjects([item]) else { fatalError("test setup") }
        let before = snapshot(from: board)
        try write(before, to: board)
        guard snapshot(from: board) == before else { fatalError("pasteboard roundtrip") }
        let encoded = try PropertyListEncoder().encode(before)
        guard try PropertyListDecoder().decode([[String: Data]].self, from: encoded) == before else {
            fatalError("plist roundtrip")
        }
        print("PASTEBOARD_ROUNDTRIP_PASS")
    } else if command == "hud" {
        let app = NSApplication.shared
        app.setActivationPolicy(.accessory)
        let controller = ClipboardHUD()
        app.delegate = controller
        app.run()
    } else {
        guard arguments.count == 2, let number = slot(arguments[1]) else {
            throw NSError(domain: "NumberedClipboard", code: 5, userInfo: [NSLocalizedDescriptionKey: "0–9 슬롯을 지정하세요."])
        }
        switch command {
        case "save": try save(number)
        case "load": try restore(number)
        case "preview": print(summary(number))
        default: throw NSError(domain: "NumberedClipboard", code: 6, userInfo: [NSLocalizedDescriptionKey: "알 수 없는 명령입니다."])
        }
    }
} catch {
    fputs(error.localizedDescription + "\n", stderr)
    exit(1)
}
