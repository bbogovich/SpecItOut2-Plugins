// ref-pdf — PDF outline and page text for sio-ref (PDFKit, OS only).
//
//     ref-pdf <file.pdf>
//
// Prints one JSON object: {"pages": n, "outline": [{"title", "depth", "page"}], "text": [page text…]}
// (pages are 0-based), or {"error": "..."} with exit status 1. A PDF without a text layer has empty page
// text; sio-ref reports it instead of indexing it.
import Foundation
import PDFKit

func fail(_ message: String) -> Never {
    let data = try! JSONSerialization.data(withJSONObject: ["error": message])
    FileHandle.standardOutput.write(data)
    exit(1)
}

let args = CommandLine.arguments
guard args.count == 2 else { fail("usage: ref-pdf <file.pdf>") }
guard let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else { fail("cannot open PDF") }
if doc.isLocked { fail("encrypted PDF") }

var outline: [[String: Any]] = []
func walk(_ node: PDFOutline, _ depth: Int) {
    for i in 0..<node.numberOfChildren {
        guard let child = node.child(at: i) else { continue }
        var page = -1
        if let dest = child.destination, let p = dest.page {
            page = doc.index(for: p)
        } else if let action = child.action as? PDFActionGoTo, let p = action.destination.page {
            page = doc.index(for: p)
        }
        outline.append(["title": child.label ?? "", "depth": depth, "page": page])
        walk(child, depth + 1)
    }
}
if let root = doc.outlineRoot { walk(root, 0) }

var text: [String] = []
for i in 0..<doc.pageCount {
    text.append(doc.page(at: i)?.string ?? "")
}
let out: [String: Any] = ["pages": doc.pageCount, "outline": outline, "text": text]
FileHandle.standardOutput.write(try! JSONSerialization.data(withJSONObject: out))
