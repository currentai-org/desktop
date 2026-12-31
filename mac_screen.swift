// A person's eyes and hands on a Mac, for check-macos.sh, mac_day.py and mac-first-open.sh. No WebDriver opens a Mac app as it ships.
//   read <picture>    each line of text on it: its middle in points across and down, and the words
//   front             the program in front
//   click <x> <y>     scroll <x> <y>     type <words>     enter
//   page <program>            what its web page holds for a screen reader: the kind of each thing, and its words
//   press <program> <words>   the link or button on that page with those words, as a screen reader presses it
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
func held(_ thing: AXUIElement, _ what: String) -> CFTypeRef? {
    var value: CFTypeRef?
    return AXUIElementCopyAttributeValue(thing, what as CFString, &value) == .success ? value : nil
}
func kind(_ thing: AXUIElement) -> String { held(thing, kAXRoleAttribute) as? String ?? "" }
func words(_ thing: AXUIElement) -> String {
    [kAXTitleAttribute, kAXDescriptionAttribute, kAXValueAttribute].compactMap { held(thing, $0) as? String }.filter { !$0.isEmpty }.joined(separator: " ")
}
func under(_ top: [AXUIElement]) -> [AXUIElement] {
    var all = top, at = 0
    while at < all.count && all.count < 5000 {
        all += held(all[at], kAXChildrenAttribute) as? [AXUIElement] ?? []
        at += 1
    }
    return all
}
/// The program's windows, by title, and everything on the web page in them. Where macOS refuses, it says so and stops with 3.
func page(_ program: String) -> [AXUIElement] {
    guard let running = NSRunningApplication.runningApplications(withBundleIdentifier: program).first else { return [] }
    let app = AXUIElementCreateApplication(running.processIdentifier)
    AXUIElementSetMessagingTimeout(app, 5)
    var windows: CFTypeRef?
    let answer = AXUIElementCopyAttributeValue(app, kAXWindowsAttribute as CFString, &windows)
    if answer != .success {
        print("macOS gives no windows of \(program): error \(answer.rawValue), trusted: \(AXIsProcessTrusted())")
        exit(3)
    }
    let open = windows as? [AXUIElement] ?? []
    return open + under(under(open).filter { kind($0) == "AXWebArea" })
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
case "scroll":
    post(CGEvent(mouseEventSource: nil, mouseType: .mouseMoved, mouseCursorPosition: CGPoint(x: Double(said[2])!, y: Double(said[3])!), mouseButton: .left))
    post(CGEvent(scrollWheelEvent2Source: nil, units: .line, wheelCount: 1, wheel1: -10, wheel2: 0, wheel3: 0))
case "type": for letter in said[2] { key(0, String(letter)) }
case "enter": key(36)
case "page": for thing in page(said[2]) where !words(thing).isEmpty { print("\(kind(thing))\t\(words(thing))") }
case "press":
    let things = page(said[2]).filter { ["AXLink", "AXButton"].contains(kind($0)) }
    guard let found = things.first(where: { thing in under([thing]).contains(where: { words($0).contains(said[3]) }) }) else {
        print("nothing to press says \(said[3])")
        exit(4)
    }
    let answer = AXUIElementPerformAction(found, kAXPressAction as CFString)
    print("\(kind(found)): \(answer == .success ? "pressed" : "error \(answer.rawValue)")")
default: exit(2)
}
