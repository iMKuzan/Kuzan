import UIKit

@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?

    func application(_ application: UIApplication, didFinishLaunchingWithOptions options: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        Images.cache.countLimit = 300
        #if targetEnvironment(simulator)
        let env = ProcessInfo.processInfo.environment
        if let server = env["KUZAN_SERVER"] {
            Store.shared.server = server; Store.shared.user = "test"; Store.shared.pw = "test"
        }
        #endif
        let window = UIWindow(frame: UIScreen.main.bounds)
        window.overrideUserInterfaceStyle = .dark
        window.tintColor = .ice
        let nav = UINavigationController(rootViewController: HomeController())
        nav.isNavigationBarHidden = true
        window.rootViewController = nav
        window.makeKeyAndVisible()
        self.window = window
        #if targetEnvironment(simulator)
        demo(nav, env["KUZAN_SCREEN"] ?? "")
        #endif
        return true
    }

    #if targetEnvironment(simulator)
    /// Nur für die Bildschirmfotos im Simulator.
    private func demo(_ nav: UINavigationController, _ screen: String) {
        var film = Item(kind: "vod", id: "1", name: "Testfilm", ext: "mp4")
        film.img = Store.shared.server + "/c.jpg"
        var show = Item(kind: "series", id: "1", name: "Testserie")
        show.img = film.img
        DispatchQueue.main.asyncAfter(deadline: .now() + 1) {
            switch screen {
            case "browse": nav.pushViewController(BrowseController(kind: "vod"), animated: false)
            case "live": nav.pushViewController(BrowseController(kind: "live"), animated: false)
            case "film": nav.pushViewController(FilmController(film), animated: false)
            case "series": nav.pushViewController(SeriesController(show), animated: false)
            case "player", "pause":
                let p = PlayerController(film)
                p.modalPresentationStyle = .fullScreen
                nav.present(p, animated: false) {
                    if screen == "pause" { DispatchQueue.main.asyncAfter(deadline: .now() + 6) { p.togglePause() } }
                }
            default: break
            }
        }
    }
    #endif
}

func pill(_ title: String, accent: Bool = false, _ action: @escaping () -> Void) -> UIButton {
    var c = UIButton.Configuration.filled()
    c.title = title
    c.baseBackgroundColor = accent ? .accent : .panel
    c.baseForegroundColor = .white
    c.contentInsets = NSDirectionalEdgeInsets(top: 8, leading: 14, bottom: 8, trailing: 14)
    return UIButton(configuration: c, primaryAction: UIAction { _ in action() })
}

func label(_ t: String, _ size: CGFloat, _ color: UIColor = .soft, _ weight: UIFont.Weight = .regular) -> UILabel {
    let l = UILabel()
    l.text = t
    l.font = .systemFont(ofSize: size, weight: weight)
    l.textColor = color
    return l
}

extension UIView {
    func add(_ views: UIView...) {
        for v in views { v.translatesAutoresizingMaskIntoConstraints = false; addSubview(v) }
    }
    func background() {
        let bg = UIImageView(image: UIImage(named: "bg"))
        bg.contentMode = .scaleAspectFill
        bg.clipsToBounds = true
        add(bg)
        NSLayoutConstraint.activate([bg.topAnchor.constraint(equalTo: topAnchor), bg.bottomAnchor.constraint(equalTo: bottomAnchor),
                                     bg.leadingAnchor.constraint(equalTo: leadingAnchor), bg.trailingAnchor.constraint(equalTo: trailingAnchor)])
    }
}

extension UIViewController {
    func alert(_ title: String, _ message: String) {
        let a = UIAlertController(title: title, message: message, preferredStyle: .alert)
        a.addAction(UIAlertAction(title: "OK", style: .default))
        present(a, animated: true)
    }
    func play(_ item: Item) {
        let p = PlayerController(item)
        p.modalPresentationStyle = .fullScreen
        present(p, animated: true)
    }
}
