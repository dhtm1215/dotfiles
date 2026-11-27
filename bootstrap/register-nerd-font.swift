import AppKit
import CoreText
import Foundation

let name = "MesloLGSNF-Regular"
if NSFont(name: name, size: 12) == nil {
    let locations = [
        FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Fonts"),
        URL(fileURLWithPath: "/Library/Fonts"),
    ]
    for directory in locations {
        let files = (try? FileManager.default.contentsOfDirectory(
            at: directory, includingPropertiesForKeys: nil
        )) ?? []
        for file in files where file.lastPathComponent.hasPrefix("MesloLGSNerdFont-") {
            var error: Unmanaged<CFError>?
            _ = CTFontManagerRegisterFontsForURL(file as CFURL, .session, &error)
        }
    }
}

guard let font = NSFont(name: name, size: 12) else {
    fputs("Meslo Nerd Font is not registered. Install font-meslo-lg-nerd-font.\n", stderr)
    exit(1)
}
var characters: [UniChar] = [0xf015, 0xf017, 0xe0b0]
var glyphs = [CGGlyph](repeating: 0, count: characters.count)
guard CTFontGetGlyphsForCharacters(font as CTFont, &characters, &glyphs, characters.count) else {
    fputs("Meslo Nerd Font is missing required home/clock/powerline glyphs.\n", stderr)
    exit(1)
}
print("[terminal] Nerd Font registered and icon glyphs verified: \(font.fontName)")
