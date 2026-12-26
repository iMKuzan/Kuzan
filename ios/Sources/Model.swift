import UIKit

let appVersion = 1
let agent = "IPTVSmartersPro"

extension UIColor {
    convenience init(hex: Int) {
        self.init(red: CGFloat(hex >> 16 & 255) / 255, green: CGFloat(hex >> 8 & 255) / 255,
                  blue: CGFloat(hex & 255) / 255, alpha: 1)
    }
    static let night = UIColor(hex: 0x0a1422)
    static let panel = UIColor(hex: 0x101f33)
    static let ice = UIColor(hex: 0x9fe3ff)
    static let accent = UIColor(hex: 0x2d6f9e)
    static let focus = UIColor(hex: 0x1ea4e4)
    static let soft = UIColor(hex: 0xe6f4ff)
    static let muted = UIColor(hex: 0x7f93ab)
    static let heart = UIColor(hex: 0xff3355)
}

struct Item: Codable {
    var kind: String          // live, vod, series, episode
    var id: String
    var name: String
    var ext = "mp4"
    var img = ""
    var plot = ""
    var showId: String?
    var showName: String?
    var showImg: String?
    var season: Int?
    var key: String { kind == "episode" ? "S" + (showId ?? id) : kind + id }
}

struct Recent: Codable {
    var item: Item
    var pos: Int
    var dur: Int
    var finished: Bool { dur > 0 && Double(pos) > Double(dur) * 0.92 }
}

/// Alles, was auf dem iPhone gespeichert wird.
final class Store {
    static let shared = Store()
    private let d = UserDefaults.standard

    var server: String { get { d.string(forKey: "server") ?? "" } set { d.set(newValue, forKey: "server") } }
    var user: String { get { d.string(forKey: "user") ?? "" } set { d.set(newValue, forKey: "user") } }
    var pw: String { get { d.string(forKey: "pw") ?? "" } set { d.set(newValue, forKey: "pw") } }

    private func read<T: Decodable>(_ key: String, _ empty: T) -> T {
        guard let data = d.data(forKey: key), let value = try? JSONDecoder().decode(T.self, from: data) else { return empty }
        return value
    }
    private func write<T: Encodable>(_ key: String, _ value: T) { d.set(try? JSONEncoder().encode(value), forKey: key) }

    var favs: [Item] { get { read("favs", []) } set { write("favs", newValue) } }
    var recent: [Recent] { get { read("recent", []) } set { write("recent", newValue) } }
    var seen: [String] { get { read("seen", []) } set { write("seen", newValue) } }

    func isFav(_ i: Item) -> Bool { favs.contains { $0.kind == i.kind && $0.id == i.id } }
    func toggleFav(_ i: Item) {
        var list = favs
        if isFav(i) { list.removeAll { $0.kind == i.kind && $0.id == i.id } } else { list.append(i) }
        favs = list
    }
    func entry(_ i: Item) -> Recent? { recent.first { $0.item.key == i.key && $0.item.id == i.id } }
    func remember(_ i: Item, pos: Int, dur: Int) {
        if i.kind == "live" { return }
        let duration = dur > 0 ? dur : (entry(i)?.dur ?? 0)
        var list = recent.filter { $0.item.key != i.key }
        list.insert(Recent(item: i, pos: pos, dur: duration), at: 0)
        recent = Array(list.prefix(40))
    }
    func resumeAt(_ i: Item) -> Int {
        guard let r = entry(i), r.pos > 30000, !r.finished else { return 0 }
        return r.pos
    }
    func markSeen(_ id: String) { if !seen.contains(id) { seen = seen + [id] } }
    func logout() {
        server = ""; user = ""; pw = ""
        favs = []; recent = []; seen = []
        API.shared.clear()
    }
}

struct Category {
    var id: String
    var name: String
}

struct Listing {
    var categories: [Category]
    var items: [(category: String, item: Item)]
}

struct Failure: LocalizedError {
    let errorDescription: String?
}

// Nur Deutsch: der Kategoriename muss so beginnen (wie auf dem Fire TV Stick)
private let german = try! NSRegularExpression(
    pattern: "^(?!.*\\(TR\\))\\W*(?:GERMANY|GERMAN|DEUTSCHLAND|DEUTSCH|DE)(?![A-Za-z])", options: .caseInsensitive)
private let prefix = try! NSRegularExpression(
    pattern: "^\\W*(?:DE|NL|EN)(?![A-Za-z])\\s*[^\\w\\s]+\\s*|\\s*[\\[(|](?:DE|NL|EN)[\\])|]\\s*$")

func isGerman(_ s: String) -> Bool { german.firstMatch(in: s, range: NSRange(s.startIndex..., in: s)) != nil }

func clean(_ s: String) -> String {
    let out = prefix.stringByReplacingMatches(in: s, range: NSRange(s.startIndex..., in: s), withTemplate: "")
        .trimmingCharacters(in: .whitespaces)
    return out.isEmpty ? s : out
}

/// Werte vom Server kommen mal als Text, mal als Zahl.
func text(_ v: Any?) -> String {
    if let s = v as? String { return s }
    if let n = v as? NSNumber { return n.stringValue }
    return ""
}

final class API {
    static let shared = API()
    private var lists: [String: Listing] = [:]
    func clear() { lists = [:] }

    func get(_ action: String, _ extra: [String: String] = [:]) async throws -> Any {
        let s = Store.shared
        guard var parts = URLComponents(string: s.server + "/player_api.php") else { throw Failure(errorDescription: "Server-Adresse ist ungültig.") }
        var query = [URLQueryItem(name: "username", value: s.user), URLQueryItem(name: "password", value: s.pw)]
        if !action.isEmpty { query.append(URLQueryItem(name: "action", value: action)) }
        query += extra.map { URLQueryItem(name: $0.key, value: $0.value) }
        parts.queryItems = query
        parts.percentEncodedQuery = parts.percentEncodedQuery?.replacingOccurrences(of: "+", with: "%2B")
        guard let url = parts.url else { throw Failure(errorDescription: "Server-Adresse ist ungültig.") }
        var request = URLRequest(url: url, timeoutInterval: 90)
        request.setValue(agent, forHTTPHeaderField: "User-Agent")
        let (data, _) = try await URLSession.shared.data(for: request)
        return try JSONSerialization.jsonObject(with: data)
    }

    @MainActor
    func list(_ kind: String) async throws -> Listing {
        if let l = lists[kind] { return l }
        let found = try await get("get_\(kind)_categories") as? [[String: Any]] ?? []
        let categories = found.filter { isGerman(text($0["category_name"])) }
            .map { Category(id: text($0["category_id"]), name: clean(text($0["category_name"]))) }
        if categories.isEmpty {
            let examples = found.prefix(6).map { text($0["category_name"]) }.joined(separator: " | ")
            throw Failure(errorDescription: "Keine deutsche Kategorie gefunden. Beim Anbieter heißen sie z. B.: \(examples)")
        }
        let ids = Set(categories.map { $0.id })
        let raw = try await get(kind == "series" ? "get_series" : "get_\(kind)_streams") as? [[String: Any]] ?? []
        var items: [(String, Item)] = []
        for r in raw {
            let category = text(r["category_id"])
            if !ids.contains(category) { continue }
            var item = Item(kind: kind, id: text(r[kind == "series" ? "series_id" : "stream_id"]), name: clean(text(r["name"])))
            let ext = text(r["container_extension"])
            if !ext.isEmpty { item.ext = ext }
            if kind != "live" { item.img = text(r[kind == "series" ? "cover" : "stream_icon"]) }
            item.plot = String(text(r["plot"]).prefix(600))
            items.append((category, item))
        }
        let listing = Listing(categories: categories, items: items.map { (category: $0.0, item: $0.1) })
        if !items.isEmpty { lists[kind] = listing }
        return listing
    }
}

final class Images {
    static let cache = NSCache<NSString, UIImage>()
}

/// Bild, das sein Cover selbst nachlädt.
final class Cover: UIImageView {
    private var url = ""
    func show(_ address: String) {
        url = address
        image = Images.cache.object(forKey: address as NSString)
        if image != nil || address.isEmpty { return }
        guard let u = URL(string: address) else { return }
        URLSession.shared.dataTask(with: u) { [weak self] data, _, _ in
            guard let data = data, let picture = UIImage(data: data) else { return }
            let scale = min(1, 600 / max(picture.size.width, picture.size.height))
            let size = CGSize(width: picture.size.width * scale, height: picture.size.height * scale)
            let small = picture.preparingThumbnail(of: size) ?? picture
            Images.cache.setObject(small, forKey: address as NSString)
            DispatchQueue.main.async { if self?.url == address { self?.image = small } }
        }.resume()
    }
}
