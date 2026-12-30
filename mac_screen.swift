// A person's eyes and hands on a Mac, for check-macos.sh and mac_day.py. No WebDriver opens a Mac app as it ships.
//   read <picture>    each line of text on it: its middle in points across and down, and the words
//   front             the program in front
//   click <x> <y>     type <words>     enter
import AppKit
import Vision

func post(_ event: CGEvent?) { event!.post(tap: .cghidEventTap); usleep(60_000) }
func key(_ code: CGKeyCode, _ words: String = "") {
    for down in [true, false] {
        let event = CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: down)!
        if !words.isEmpty { event.keyboardSetUnicodeString(stringLength: words.utf16.count, unicodeString: Array(words.utf16)) }
        post(event)
    }
}
let said = CommandLine.arguments
switch said[1] {
case "read":
    let picture = NSImage(contentsOfFile: said[2])!.cgImage(forProposedRect: nil, context: nil, hints: nil)!
    let request = VNRecognizeTextRequest(), screen = CGDisplayBounds(CGMainDisplayID())
    request.recognitionLevel = .accurate
    try VNImageRequestHandler(cgImage: picture).perform([request])
    for line in request.results ?? [] {
        let box = line.boundingBox
        print("\(Int(box.midX * screen.width))\t\(Int((1 - box.midY) * screen.height))\t\(line.topCandidates(1)[0].string)")
    }
case "front": print(NSWorkspace.shared.frontmostApplication?.bundleIdentifier ?? "nothing")
case "click":
    let at = CGPoint(x: Double(said[2])!, y: Double(said[3])!)
    for type in [CGEventType.mouseMoved, .leftMouseDown, .leftMouseUp] {
        post(CGEvent(mouseEventSource: nil, mouseType: type, mouseCursorPosition: at, mouseButton: .left))
    }
case "type": for letter in said[2] { key(0, String(letter)) }
case "enter": key(36)
default: exit(2)
}
