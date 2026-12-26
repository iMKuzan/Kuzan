import UIKit

final class Tile: UIControl {
    private let gradient = CAGradientLayer()
    init(_ title: String, _ symbol: String, _ top: Int, _ bottom: Int, big: Bool, action: @escaping () -> Void) {
        super.init(frame: .zero)
        gradient.colors = [UIColor(hex: top).cgColor, UIColor(hex: bottom).cgColor]
        gradient.cornerRadius = 18
        gradient.borderWidth = 1
        gradient.borderColor = UIColor.ice.withAlphaComponent(0.4).cgColor
        layer.addSublayer(gradient)
        let icon = UIImageView(image: UIImage(systemName: symbol, withConfiguration: UIImage.SymbolConfiguration(pointSize: big ? 58 : 30, weight: .light)))
        icon.tintColor = .white
        let stack = UIStackView(arrangedSubviews: [icon, label(title, big ? 30 : 19, .white, .light)])
        stack.axis = .vertical
        stack.alignment = .center
        stack.spacing = big ? 16 : 6
        stack.isUserInteractionEnabled = false
        add(stack)
        NSLayoutConstraint.activate([stack.centerXAnchor.constraint(equalTo: centerXAnchor), stack.centerYAnchor.constraint(equalTo: centerYAnchor)])
        addAction(UIAction { _ in action() }, for: .touchUpInside)
    }
    required init?(coder: NSCoder) { fatalError() }
    override func layoutSubviews() { super.layoutSubviews(); gradient.frame = bounds }
    override var isHighlighted: Bool { didSet { alpha = isHighlighted ? 0.7 : 1 } }
}

final class HomeController: UIViewController {
    private let clock = label("", 14)
    private let footer = label("", 12, .muted)
    private var account: [String: Any] = [:]
    private var timer: Timer?
    private var askedForUpdate = false

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .night
        view.background()
        let brand = UIStackView(arrangedSubviews: [label("KUZANS", 26, .white, .light), label("IPTV", 26, .ice, .semibold)])
        brand.spacing = 10
        let konto = pill("Konto") { [weak self] in self?.accountMenu() }
        let favs = pill("♥ Favoriten") { [weak self] in self?.open("fav") }
        let live = Tile("LIVE TV", "tv", 0x176b8c, 0x0d2440, big: true) { [weak self] in self?.open("live") }
        let films = Tile("FILME", "film", 0x245a8f, 0x101c3a, big: false) { [weak self] in self?.open("vod") }
        let series = Tile("SERIEN", "play.rectangle.on.rectangle", 0x3a4f9a, 0x141a3c, big: false) { [weak self] in self?.open("series") }
        view.add(brand, konto, favs, clock, live, films, series, footer)
        let g = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            brand.topAnchor.constraint(equalTo: g.topAnchor, constant: 12), brand.leadingAnchor.constraint(equalTo: g.leadingAnchor, constant: 16),
            konto.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -16), konto.centerYAnchor.constraint(equalTo: brand.centerYAnchor),
            favs.trailingAnchor.constraint(equalTo: konto.leadingAnchor, constant: -8), favs.centerYAnchor.constraint(equalTo: brand.centerYAnchor),
            clock.trailingAnchor.constraint(equalTo: favs.leadingAnchor, constant: -16), clock.centerYAnchor.constraint(equalTo: brand.centerYAnchor),
            live.leadingAnchor.constraint(equalTo: brand.leadingAnchor), live.topAnchor.constraint(equalTo: brand.bottomAnchor, constant: 18),
            live.bottomAnchor.constraint(equalTo: footer.topAnchor, constant: -12), live.widthAnchor.constraint(equalTo: g.widthAnchor, multiplier: 0.58),
            films.leadingAnchor.constraint(equalTo: live.trailingAnchor, constant: 14), films.trailingAnchor.constraint(equalTo: konto.trailingAnchor),
            films.topAnchor.constraint(equalTo: live.topAnchor),
            series.leadingAnchor.constraint(equalTo: films.leadingAnchor), series.trailingAnchor.constraint(equalTo: films.trailingAnchor),
            series.topAnchor.constraint(equalTo: films.bottomAnchor, constant: 14), series.bottomAnchor.constraint(equalTo: live.bottomAnchor),
            series.heightAnchor.constraint(equalTo: films.heightAnchor),
            footer.leadingAnchor.constraint(equalTo: brand.leadingAnchor), footer.bottomAnchor.constraint(equalTo: g.bottomAnchor, constant: -4),
        ])
    }

    override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        tick()
        timer = Timer.scheduledTimer(withTimeInterval: 10, repeats: true) { [weak self] _ in self?.tick() }
        refresh()
    }
    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        if Store.shared.server.isEmpty { login() } else { checkUpdate() }
    }
    override func viewWillDisappear(_ animated: Bool) {
        super.viewWillDisappear(animated)
        timer?.invalidate()
    }

    private func tick() {
        let f = DateFormatter()
        f.locale = Locale(identifier: "de_DE")
        f.dateFormat = "HH:mm   ·   EEEE, d. MMMM"
        clock.text = f.string(from: Date())
    }

    private var expiry: String {
        if account.isEmpty { return "–" }
        guard let t = Double(text(account["exp_date"])) else { return "unbegrenzt" }
        let f = DateFormatter()
        f.dateFormat = "dd.MM.yyyy"
        return f.string(from: Date(timeIntervalSince1970: t))
    }

    private func showFooter() {
        let user = Store.shared.user
        footer.text = "Abo gültig bis: \(expiry)      Angemeldet als: \(user.isEmpty ? "–" : user)"
    }

    private func refresh() {
        showFooter()
        if Store.shared.server.isEmpty { return }
        Task { @MainActor in
            let result = try? await API.shared.get("") as? [String: Any]
            account = result?["user_info"] as? [String: Any] ?? [:]
            showFooter()
        }
    }

    private func open(_ kind: String) {
        if Store.shared.server.isEmpty { return login() }
        navigationController?.pushViewController(BrowseController(kind: kind), animated: true)
    }

    private func login() {
        let a = UIAlertController(title: "Xtream-Zugang", message: nil, preferredStyle: .alert)
        let s = Store.shared
        a.addTextField { $0.placeholder = "Server (http://…:Port)"; $0.text = s.server; $0.keyboardType = .URL; $0.autocapitalizationType = .none; $0.autocorrectionType = .no }
        a.addTextField { $0.placeholder = "Benutzer"; $0.text = s.user; $0.autocapitalizationType = .none; $0.autocorrectionType = .no }
        a.addTextField { $0.placeholder = "Passwort"; $0.text = s.pw; $0.isSecureTextEntry = true }
        a.addAction(UIAlertAction(title: "Abbrechen", style: .cancel))
        a.addAction(UIAlertAction(title: "Speichern", style: .default) { [weak self, weak a] _ in
            guard let fields = a?.textFields else { return }
            var server = (fields[0].text ?? "").trimmingCharacters(in: .whitespaces)
            while server.hasSuffix("/") { server.removeLast() }
            if !server.isEmpty && !server.contains("://") { server = "http://" + server }
            s.server = server
            s.user = (fields[1].text ?? "").trimmingCharacters(in: .whitespaces)
            s.pw = (fields[2].text ?? "").trimmingCharacters(in: .whitespaces)
            API.shared.clear()
            self?.refresh()
        })
        present(a, animated: true)
    }

    private func accountMenu() {
        let status = text(account["status"])
        let message = """
        Benutzer: \(Store.shared.user.isEmpty ? "–" : Store.shared.user)
        Status: \(status == "Active" ? "Aktiv" : status.isEmpty ? "–" : status)
        Gültig bis: \(expiry)
        Verbindungen: \(text(account["active_cons"])) von \(text(account["max_connections"]))
        """
        let a = UIAlertController(title: "Kontoverwaltung", message: message, preferredStyle: .alert)
        a.addAction(UIAlertAction(title: "Zugang ändern", style: .default) { [weak self] _ in self?.login() })
        a.addAction(UIAlertAction(title: "Listen neu laden", style: .default) { [weak self] _ in API.shared.clear(); self?.refresh() })
        a.addAction(UIAlertAction(title: "Abmelden", style: .destructive) { [weak self] _ in
            Store.shared.logout()
            self?.account = [:]
            self?.showFooter()
        })
        a.addAction(UIAlertAction(title: "Schließen", style: .cancel))
        present(a, animated: true)
    }

    private func checkUpdate() {
        if askedForUpdate { return }
        askedForUpdate = true
        guard let url = URL(string: "https://raw.githubusercontent.com/iMKuzan/Kuzan/HEAD/version_ios.json") else { return }
        Task { @MainActor in
            guard let (data, _) = try? await URLSession.shared.data(from: url),
                  let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let v = json["version"] as? Int, v > appVersion, presentedViewController == nil else { return }
            alert("Update verfügbar", "Ein Update ist verfügbar. Lade die neue KuzansIPTV.ipa und spiel sie mit Sideloadly auf.")
        }
    }
}
