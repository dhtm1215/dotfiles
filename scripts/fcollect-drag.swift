import AppKit

final class BatchButton: NSButton, NSDraggingSource {
    private let files: [URL]

    init(number: Int, paths: [String]) {
        files = paths.map { URL(fileURLWithPath: $0, isDirectory: false) }
        super.init(frame: .zero)
        title = String(format: "%03d", number) + " 묶음 · \(files.count)개 파일 끌기"
        bezelStyle = .rounded
        font = .systemFont(ofSize: 14)
    }

    required init?(coder: NSCoder) {
        fatalError("BatchButton must be created with file paths")
    }

    override func acceptsFirstMouse(for event: NSEvent?) -> Bool {
        true
    }

    override func mouseDown(with event: NSEvent) {
        let origin = event.locationInWindow
        while let next = NSApp.nextEvent(
            matching: [.leftMouseDragged, .leftMouseUp],
            until: .distantFuture, inMode: .eventTracking, dequeue: true
        ) {
            if next.type == .leftMouseUp { return }
            let point = next.locationInWindow
            if hypot(point.x - origin.x, point.y - origin.y) >= 4 {
                startDrag(with: event)
                return
            }
        }
    }

    private func startDrag(with event: NSEvent) {
        let image = NSImage(named: NSImage.multipleDocumentsName)
        let point = convert(event.locationInWindow, from: nil)
        let frame = NSRect(x: point.x - 16, y: point.y - 16, width: 32, height: 32)
        let items = files.enumerated().map { index, file in
            let pasteboardItem = NSPasteboardItem()
            pasteboardItem.setString(file.absoluteString, forType: .fileURL)
            let item = NSDraggingItem(pasteboardWriter: pasteboardItem)
            item.setDraggingFrame(frame, contents: index == 0 ? image : nil)
            return item
        }
        let session = beginDraggingSession(with: items, event: event, source: self)
        session.draggingFormation = .none
    }

    func draggingSession(
        _ session: NSDraggingSession, sourceOperationMaskFor context: NSDraggingContext
    ) -> NSDragOperation {
        .copy
    }
}

final class BatchList: NSStackView {
    override var isFlipped: Bool { true }
}

final class DragWindow: NSObject, NSApplicationDelegate {
    private let batches: [[String]]
    private var window: NSWindow?

    init(batches: [[String]]) {
        self.batches = batches
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        let stack = BatchList(frame: NSRect(x: 0, y: 0, width: 344, height: batches.count * 32 + 58))
        stack.orientation = .vertical
        stack.alignment = .leading
        stack.spacing = 8
        stack.edgeInsets = NSEdgeInsets(top: 14, left: 16, bottom: 14, right: 16)
        let total = batches.reduce(0) { $0 + $1.count }
        stack.addArrangedSubview(NSTextField(labelWithString: "\(total)개 파일 · 묶음을 브라우저로 끌어놓기"))
        for (index, paths) in batches.enumerated() {
            stack.addArrangedSubview(BatchButton(number: index + 1, paths: paths))
        }

        let scrollView = NSScrollView()
        scrollView.hasVerticalScroller = batches.count > 7
        scrollView.documentView = stack

        let height = CGFloat(min(batches.count, 7) * 32 + 58)
        let panel = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 365, height: height),
            styleMask: [.titled, .closable],
            backing: .buffered, defer: false
        )
        panel.title = "파일 묶음 끌어놓기"
        panel.isReleasedWhenClosed = false
        panel.level = .floating
        panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        panel.contentView = scrollView
        if let screen = NSScreen.screens.first(where: { $0.frame.contains(NSEvent.mouseLocation) }) {
            let visible = screen.visibleFrame
            panel.setFrameTopLeftPoint(NSPoint(x: visible.maxX - 385, y: visible.maxY - 48))
        }
        panel.makeKeyAndOrderFront(nil)
        window = panel
        NSApp.activate(ignoringOtherApps: true)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        true
    }
}

let input = FileHandle.standardInput.readDataToEndOfFile()
let batches = try JSONDecoder().decode([[String]].self, from: input)
let app = NSApplication.shared
let delegate = DragWindow(batches: batches)
app.setActivationPolicy(.accessory)
app.delegate = delegate
withExtendedLifetime(delegate) {
    app.run()
}
