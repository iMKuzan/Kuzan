import UIKit

final class Row: UITableViewCell {
    let cover = Cover()
    let title = label("", 15)
    let detail = label("", 12, .muted)
    let heart = UIButton(type: .system)
    var onHeart: (() -> Void)?
    private var width: NSLayoutConstraint!

    override init(style: UITableViewCell.CellStyle, reuseIdentifier: String?) {
        super.init(style: style, reuseIdentifier: reuseIdentifier)
        backgroundColor = .clear
        let selected = UIView()
        selected.backgroundColor = UIColor.focus.withAlphaComponent(0.35)
        selectedBackgroundView = selected
        cover.contentMode = .scaleAspectFill
        cover.clipsToBounds = true
        cover.layer.cornerRadius = 4
        title.numberOfLines = 2
        detail.numberOfLines = 2
        heart.addAction(UIAction { [weak self] _ in self?.onHeart?() }, for: .touchUpInside)
        let words = UIStackView(arrangedSubviews: [title, detail])
        words.axis = .vertical
        words.spacing = 3
        contentView.add(cover, words, heart)
        width = cover.widthAnchor.constraint(equalToConstant: 44)
        NSLayoutConstraint.activate([
            width, cover.leadingAnchor.constraint(equalTo: contentView.leadingAnchor, constant: 8),
            cover.topAnchor.constraint(equalTo: contentView.topAnchor, constant: 4),
            cover.bottomAnchor.constraint(equalTo: contentView.bottomAnchor, constant: -4),
            words.leadingAnchor.constraint(equalTo: cover.trailingAnchor, constant: 10),
            words.centerYAnchor.constraint(equalTo: contentView.centerYAnchor),
            words.trailingAnchor.constraint(equalTo: heart.leadingAnchor, constant: -4),
            heart.trailingAnchor.constraint(equalTo: contentView.trailingAnchor, constant: -4),
            heart.centerYAnchor.constraint(equalTo: contentView.centerYAnchor),
            heart.widthAnchor.constraint(equalToConstant: 52), heart.heightAnchor.constraint(equalToConstant: 44),
        ])
    }
    required init?(coder: NSCoder) { fatalError() }

    func setCover(_ url: String, width w: CGFloat) {
        width.constant = url.isEmpty ? 0 : w
        cover.show(url)
    }
    func setHeart(_ on: Bool?) {
        heart.isHidden = on == nil
        heart.setImage(UIImage(systemName: on == true ? "heart.fill" : "heart", withConfiguration: UIImage.SymbolConfiguration(pointSize: 24)), for: .normal)
        heart.tintColor = on == true ? .heart : .muted
    }
}

func makeTable() -> UITableView {
    let t = UITableView()
    t.backgroundColor = UIColor.panel.withAlphaComponent(0.85)
    t.layer.cornerRadius = 10
    t.separatorColor = UIColor.white.withAlphaComponent(0.06)
    return t
}

final class BrowseController: UIViewController, UITableViewDataSource, UITableViewDelegate, UISearchBarDelegate {
    private let kind: String
    private let cats = makeTable()
    private let table = makeTable()
    private let search = UISearchBar()
    private let note = label("", 13, .muted)
    private var listing: Listing?
    private var names: [(id: String?, name: String)] = []
    private var chosen = 0
    private var shown: [Item] = []
    private var lines: [String] = []

    init(kind: String) { self.kind = kind; super.init(nibName: nil, bundle: nil) }
    required init?(coder: NSCoder) { fatalError() }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .night
        view.background()
        let back = pill("‹ Start") { [weak self] in self?.navigationController?.popViewController(animated: true) }
        let head = label(["live": "Live-TV", "vod": "Filme", "series": "Serien", "fav": "Favoriten"][kind] ?? "", 20, .white, .light)
        search.placeholder = "Suche"
        search.searchBarStyle = .minimal
        search.delegate = self
        for t in [cats, table] { t.dataSource = self; t.delegate = self }
        cats.register(UITableViewCell.self, forCellReuseIdentifier: "c")
        table.register(Row.self, forCellReuseIdentifier: "r")
        note.numberOfLines = 0
        note.textAlignment = .center
        view.add(back, head, search, cats, table, note)
        let g = view.safeAreaLayoutGuide
        let wide = cats.widthAnchor.constraint(equalTo: g.widthAnchor, multiplier: 0.28)
        NSLayoutConstraint.activate([
            back.topAnchor.constraint(equalTo: g.topAnchor, constant: 6), back.leadingAnchor.constraint(equalTo: g.leadingAnchor, constant: 8),
            head.leadingAnchor.constraint(equalTo: back.trailingAnchor, constant: 14), head.centerYAnchor.constraint(equalTo: back.centerYAnchor),
            search.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -4), search.centerYAnchor.constraint(equalTo: back.centerYAnchor),
            search.widthAnchor.constraint(equalToConstant: 260),
            cats.leadingAnchor.constraint(equalTo: back.leadingAnchor), cats.topAnchor.constraint(equalTo: back.bottomAnchor, constant: 8),
            cats.bottomAnchor.constraint(equalTo: view.bottomAnchor, constant: -8), wide,
            table.leadingAnchor.constraint(equalTo: cats.trailingAnchor, constant: kind == "fav" ? 0 : 8),
            table.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -8),
            table.topAnchor.constraint(equalTo: cats.topAnchor), table.bottomAnchor.constraint(equalTo: cats.bottomAnchor),
            note.centerXAnchor.constraint(equalTo: table.centerXAnchor), note.centerYAnchor.constraint(equalTo: table.centerYAnchor),
            note.widthAnchor.constraint(equalTo: table.widthAnchor, constant: -30),
        ])
        if kind == "fav" {
            wide.isActive = false
            cats.widthAnchor.constraint(equalToConstant: 0).isActive = true
        } else {
            load()
        }
        NotificationCenter.default.addObserver(self, selector: #selector(reload), name: .played, object: nil)
    }

    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        reload()
    }

    private func load() {
        note.text = "Lade …"
        Task { @MainActor in
            do {
                let l = try await API.shared.list(kind)
                listing = l
                if kind != "live" { names = [("recent", "▶ Zuletzt angesehen")] }
                names.append((nil, "Alle (DE)"))
                names += l.categories.map { (id: Optional($0.id), name: $0.name) }
                chosen = kind != "live" && recentItems().isEmpty ? 1 : 0
                cats.reloadData()
                cats.selectRow(at: IndexPath(row: chosen, section: 0), animated: false, scrollPosition: .none)
                reload()
            } catch {
                note.text = "Fehler beim Laden: \(error.localizedDescription)"
            }
        }
    }

    private func recentItems() -> [(Item, String)] {
        Store.shared.recent.compactMap { r in
            let episode = r.item.kind == "episode"
            if episode != (kind == "series") || (r.finished && !episode) { return nil }
            var state = r.finished ? "✓ fertig" : r.pos > 30000 ? "bei \(r.pos / 60000) Min" : ""
            if episode { state = "Staffel \(r.item.season ?? 1)  ·  \(r.item.name)  \(state)" }
            return (r.item, state)
        }
    }

    @objc private func reload() {
        let term = (search.text ?? "").lowercased()
        var rows: [(Item, String)] = []
        if kind == "fav" {
            rows = Store.shared.favs.map { ($0, "") }
        } else if let l = listing, chosen < names.count {
            let id = names[chosen].id
            if !term.isEmpty || id != "recent" {
                rows = l.items.filter { !term.isEmpty || id == nil || $0.category == id }.map { ($0.item, "") }
            } else {
                rows = recentItems()
            }
        }
        if !term.isEmpty { rows = rows.filter { ($0.0.showName ?? $0.0.name).lowercased().contains(term) } }
        shown = rows.map { $0.0 }
        lines = rows.map { $0.1 }
        if kind == "fav" || listing != nil { note.text = shown.isEmpty ? (kind == "fav" ? "Noch keine Favoriten." : "Nichts gefunden.") : "" }
        table.reloadData()
    }

    func searchBar(_ searchBar: UISearchBar, textDidChange searchText: String) { reload() }
    func searchBarSearchButtonClicked(_ searchBar: UISearchBar) { searchBar.resignFirstResponder() }

    func tableView(_ t: UITableView, numberOfRowsInSection s: Int) -> Int { t === cats ? names.count : shown.count }

    func tableView(_ t: UITableView, heightForRowAt i: IndexPath) -> CGFloat {
        if t === cats { return 40 }
        return shown[i.row].kind == "live" ? 46 : 84
    }

    func tableView(_ t: UITableView, cellForRowAt i: IndexPath) -> UITableViewCell {
        if t === cats {
            let c = t.dequeueReusableCell(withIdentifier: "c", for: i)
            c.backgroundColor = .clear
            c.textLabel?.text = names[i.row].name
            c.textLabel?.font = .systemFont(ofSize: 14)
            c.textLabel?.textColor = .soft
            let selected = UIView()
            selected.backgroundColor = .accent
            c.selectedBackgroundView = selected
            return c
        }
        let c = t.dequeueReusableCell(withIdentifier: "r", for: i) as! Row
        let item = shown[i.row]
        c.title.text = item.showName ?? item.name
        c.detail.text = lines[i.row]
        c.detail.isHidden = lines[i.row].isEmpty
        c.setCover(item.img.isEmpty ? item.showImg ?? "" : item.img, width: 52)
        c.setHeart(item.kind == "episode" ? nil : Store.shared.isFav(item))
        c.onHeart = { [weak self] in
            Store.shared.toggleFav(item)
            if self?.kind == "fav" { self?.reload() } else { self?.table.reloadData() }
        }
        return c
    }

    func tableView(_ t: UITableView, didSelectRowAt i: IndexPath) {
        search.resignFirstResponder()
        if t === cats {
            chosen = i.row
            search.text = ""
            reload()
            if !shown.isEmpty { table.scrollToRow(at: IndexPath(row: 0, section: 0), at: .top, animated: false) }
            return
        }
        t.deselectRow(at: i, animated: true)
        let item = shown[i.row]
        switch item.kind {
        case "vod": navigationController?.pushViewController(FilmController(item), animated: true)
        case "series": navigationController?.pushViewController(SeriesController(item), animated: true)
        case "episode":
            if Store.shared.entry(item)?.finished == true, let id = item.showId {
                var show = Item(kind: "series", id: id, name: item.showName ?? "")
                show.img = item.showImg ?? ""
                navigationController?.pushViewController(SeriesController(show), animated: true)
            } else {
                play(item)
            }
        default: play(item)
        }
    }
}

extension Notification.Name {
    static let played = Notification.Name("played")
}
