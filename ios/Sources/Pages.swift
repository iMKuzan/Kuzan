import UIKit

func openTrailer(_ source: String, _ title: String) {
    var id = ""
    let s = source.trimmingCharacters(in: .whitespaces)
    if let re = try? NSRegularExpression(pattern: "(?:v=|youtu\\.be/|embed/|^)([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])"),
       let m = re.firstMatch(in: s, range: NSRange(s.startIndex..., in: s)), let r = Range(m.range(at: 1), in: s) {
        id = String(s[r])
    }
    var parts = URLComponents(string: "https://www.youtube.com/" + (id.isEmpty ? "results" : "watch"))!
    parts.queryItems = [id.isEmpty ? URLQueryItem(name: "search_query", value: title + " Trailer deutsch") : URLQueryItem(name: "v", value: id)]
    if let url = parts.url { UIApplication.shared.open(url) }
}

class PageController: UIViewController {
    let item: Item
    let cover = Cover()
    let back = UIButton(type: .system)

    init(_ item: Item) { self.item = item; super.init(nibName: nil, bundle: nil) }
    required init?(coder: NSCoder) { fatalError() }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .night
        view.background()
        cover.contentMode = .scaleAspectFill
        cover.clipsToBounds = true
        cover.layer.cornerRadius = 10
        cover.backgroundColor = .panel
        cover.show(item.img)
    }

    func backButton() -> UIButton {
        pill("‹ Zurück") { [weak self] in self?.navigationController?.popViewController(animated: true) }
    }
}

final class FilmController: PageController {
    private let facts = label("", 13, .ice)
    private let about = UITextView()
    private let buttons = UIStackView()
    private var trailer = ""

    override func viewDidLoad() {
        super.viewDidLoad()
        let back = backButton()
        let title = label(item.name, 24, .white, .light)
        title.numberOfLines = 2
        about.text = item.plot.isEmpty ? "Lade Beschreibung …" : item.plot
        about.font = .systemFont(ofSize: 15)
        about.textColor = .soft
        about.backgroundColor = .clear
        about.isEditable = false
        buttons.spacing = 10
        view.add(cover, back, title, facts, about, buttons)
        let g = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            cover.leadingAnchor.constraint(equalTo: g.leadingAnchor, constant: 16), cover.topAnchor.constraint(equalTo: g.topAnchor, constant: 16),
            cover.bottomAnchor.constraint(equalTo: g.bottomAnchor, constant: -10), cover.widthAnchor.constraint(equalTo: cover.heightAnchor, multiplier: 0.68),
            back.leadingAnchor.constraint(equalTo: cover.trailingAnchor, constant: 20), back.topAnchor.constraint(equalTo: cover.topAnchor),
            title.leadingAnchor.constraint(equalTo: back.leadingAnchor), title.topAnchor.constraint(equalTo: back.bottomAnchor, constant: 10),
            title.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -16),
            facts.leadingAnchor.constraint(equalTo: back.leadingAnchor), facts.topAnchor.constraint(equalTo: title.bottomAnchor, constant: 4),
            facts.trailingAnchor.constraint(equalTo: title.trailingAnchor),
            about.leadingAnchor.constraint(equalTo: back.leadingAnchor, constant: -5), about.trailingAnchor.constraint(equalTo: title.trailingAnchor),
            about.topAnchor.constraint(equalTo: facts.bottomAnchor, constant: 4), about.bottomAnchor.constraint(equalTo: buttons.topAnchor, constant: -8),
            buttons.leadingAnchor.constraint(equalTo: back.leadingAnchor), buttons.bottomAnchor.constraint(equalTo: cover.bottomAnchor),
        ])
        Task { @MainActor in
            let result = try? await API.shared.get("get_vod_info", ["vod_id": item.id]) as? [String: Any]
            let info = result?["info"] as? [String: Any] ?? [:]
            trailer = text(info["youtube_trailer"])
            facts.text = ["genre", "releasedate", "duration"].map { text(info[$0]) }.filter { !$0.isEmpty }.joined(separator: "   ·   ")
            let plot = text(info["plot"]).isEmpty ? text(info["description"]) : text(info["plot"])
            about.text = !plot.isEmpty ? plot : !item.plot.isEmpty ? item.plot : "Keine Beschreibung vorhanden."
        }
        NotificationCenter.default.addObserver(self, selector: #selector(showButtons), name: .played, object: nil)
        showButtons()
    }

    @objc private func showButtons() {
        buttons.arrangedSubviews.forEach { $0.removeFromSuperview() }
        let resume = Store.shared.resumeAt(item)
        buttons.addArrangedSubview(pill(resume > 0 ? "▶ Weiter ab \(resume / 60000) Min" : "▶ Abspielen", accent: true) { [weak self] in
            guard let self = self else { return }
            self.play(self.item)
        })
        if resume > 0 {
            buttons.addArrangedSubview(pill("↺ Von vorne") { [weak self] in
                guard let self = self else { return }
                Store.shared.remember(self.item, pos: 0, dur: 0)
                self.play(self.item)
            })
        }
        buttons.addArrangedSubview(pill("Trailer ansehen") { [weak self] in
            guard let self = self else { return }
            openTrailer(self.trailer, self.item.name)
        })
    }
}

final class SeriesController: PageController, UITableViewDataSource, UITableViewDelegate {
    private let table = makeTable()
    private let season = UIButton(type: .system)
    private let note = label("Lade Folgen …", 13, .muted)
    private let about = label("", 12, .soft)
    private var seasons: [Int: [Item]] = [:]
    private var current = 0
    private var trailer = ""
    private var episodes: [Item] { seasons[current] ?? [] }

    override func viewDidLoad() {
        super.viewDidLoad()
        let back = backButton()
        let title = label(item.name, 20, .white, .light)
        about.text = item.plot
        about.numberOfLines = 3
        season.showsMenuAsPrimaryAction = true
        season.configuration = .filled()
        season.configuration?.baseBackgroundColor = .panel
        season.configuration?.baseForegroundColor = .white
        season.configuration?.title = "Staffel"
        let trailerButton = pill("Trailer ansehen") { [weak self] in
            guard let self = self else { return }
            openTrailer(self.trailer, self.item.name)
        }
        table.register(Row.self, forCellReuseIdentifier: "r")
        table.dataSource = self
        table.delegate = self
        view.add(cover, back, title, about, season, trailerButton, table, note)
        let g = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            cover.leadingAnchor.constraint(equalTo: g.leadingAnchor, constant: 16), cover.topAnchor.constraint(equalTo: g.topAnchor, constant: 8),
            cover.widthAnchor.constraint(equalToConstant: 74), cover.heightAnchor.constraint(equalToConstant: 108),
            back.leadingAnchor.constraint(equalTo: cover.trailingAnchor, constant: 14), back.topAnchor.constraint(equalTo: cover.topAnchor),
            title.leadingAnchor.constraint(equalTo: back.trailingAnchor, constant: 12), title.centerYAnchor.constraint(equalTo: back.centerYAnchor),
            title.trailingAnchor.constraint(lessThanOrEqualTo: season.leadingAnchor, constant: -8),
            trailerButton.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -16), trailerButton.centerYAnchor.constraint(equalTo: back.centerYAnchor),
            season.trailingAnchor.constraint(equalTo: trailerButton.leadingAnchor, constant: -8), season.centerYAnchor.constraint(equalTo: back.centerYAnchor),
            about.leadingAnchor.constraint(equalTo: back.leadingAnchor), about.topAnchor.constraint(equalTo: back.bottomAnchor, constant: 6),
            about.trailingAnchor.constraint(equalTo: trailerButton.trailingAnchor),
            table.leadingAnchor.constraint(equalTo: cover.leadingAnchor), table.trailingAnchor.constraint(equalTo: trailerButton.trailingAnchor),
            table.topAnchor.constraint(equalTo: cover.bottomAnchor, constant: 8), table.bottomAnchor.constraint(equalTo: view.bottomAnchor, constant: -8),
            note.centerXAnchor.constraint(equalTo: table.centerXAnchor), note.centerYAnchor.constraint(equalTo: table.centerYAnchor),
        ])
        title.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)
        NotificationCenter.default.addObserver(self, selector: #selector(reload), name: .played, object: nil)
        load()
    }

    @objc private func reload() { table.reloadData() }

    private func load() {
        Task { @MainActor in
            let result = try? await API.shared.get("get_series_info", ["series_id": item.id]) as? [String: Any]
            let info = result?["info"] as? [String: Any] ?? [:]
            trailer = text(info["youtube_trailer"])
            if item.plot.isEmpty { about.text = text(info["plot"]) }
            var groups: [Any] = []
            if let d = result?["episodes"] as? [String: Any] { groups = Array(d.values) }
            if let a = result?["episodes"] as? [Any] { groups = a }
            for group in groups {
                for ep in group as? [[String: Any]] ?? [] {
                    let extra = ep["info"] as? [String: Any] ?? [:]
                    let number = Int(text(ep["season"])) ?? 1
                    var e = Item(kind: "episode", id: text(ep["id"]), name: "Folge \(text(ep["episode_num"]))  ·  \(clean(text(ep["title"])))")
                    let ext = text(ep["container_extension"])
                    if !ext.isEmpty { e.ext = ext }
                    e.img = text(extra["movie_image"])
                    e.plot = String(text(extra["plot"]).prefix(400))
                    e.showId = item.id
                    e.showName = item.name
                    e.showImg = item.img
                    e.season = number
                    seasons[number, default: []].append(e)
                }
            }
            if seasons.isEmpty {
                note.text = "Keine Folgen gefunden oder keine Verbindung."
                return
            }
            note.text = ""
            choose(seasons.keys.min()!)
        }
    }

    private func choose(_ number: Int) {
        current = number
        season.configuration?.title = "Staffel \(number) ▾"
        season.menu = UIMenu(children: seasons.keys.sorted().map { n in
            UIAction(title: "Staffel \(n)", state: n == number ? .on : .off) { [weak self] _ in self?.choose(n) }
        })
        table.reloadData()
    }

    func tableView(_ t: UITableView, numberOfRowsInSection s: Int) -> Int { episodes.count }
    func tableView(_ t: UITableView, heightForRowAt i: IndexPath) -> CGFloat { 76 }
    func tableView(_ t: UITableView, cellForRowAt i: IndexPath) -> UITableViewCell {
        let c = t.dequeueReusableCell(withIdentifier: "r", for: i) as! Row
        let e = episodes[i.row]
        c.title.text = e.name + (Store.shared.seen.contains(e.id) ? "   ✓ Gesehen" : "")
        c.title.numberOfLines = 1
        c.detail.text = e.plot.isEmpty ? "Keine Beschreibung vorhanden." : e.plot
        c.setCover(e.img.isEmpty ? item.img : e.img, width: 108)
        c.setHeart(nil)
        return c
    }
    func tableView(_ t: UITableView, didSelectRowAt i: IndexPath) {
        t.deselectRow(at: i, animated: true)
        play(episodes[i.row])
    }
}
