import UIKit
import MobileVLCKit

func clock(_ ms: Int) -> String {
    let s = max(0, ms) / 1000
    return String(format: "%d:%02d:%02d", s / 3600, s / 60 % 60, s % 60)
}

/// Video mit durchsichtiger Leiste, Pausezeichen, Ladekreis und automatischem Neuverbinden.
final class PlayerController: UIViewController {
    private let item: Item
    private let video = UIView()
    private let controls = UIView()
    private let pauseSign = UIImageView()
    private let spinner = UIActivityIndicatorView(style: .large)
    private let message = label("", 14, .white)
    private let elapsed = label("0:00:00", 13, .white)
    private let total = label("0:00:00", 13, .white)
    private let slider = UISlider()
    private let playButton = UIButton(type: .system)

    private var player: VLCMediaPlayer?
    private var timer: Timer?
    private var urls: [String] = []
    private var good = 0
    private var duration = 0
    private var last = 0
    private var retries = 0
    private var ever = false
    private var moved = false
    private var paused = false
    private var dragging = false
    private var broken: Date?
    private var lastMove = Date()
    private var connected = Date()
    private var shownAt = Date()
    private var saved = Date()
    private var live: Bool { item.kind == "live" }

    init(_ item: Item) { self.item = item; super.init(nibName: nil, bundle: nil) }
    required init?(coder: NSCoder) { fatalError() }

    override var prefersStatusBarHidden: Bool { true }
    override var prefersHomeIndicatorAutoHidden: Bool { true }

    private func symbol(_ name: String, _ size: CGFloat, _ action: @escaping () -> Void) -> UIButton {
        let b = UIButton(type: .system, primaryAction: UIAction { _ in action() })
        b.setImage(UIImage(systemName: name, withConfiguration: UIImage.SymbolConfiguration(pointSize: size)), for: .normal)
        b.tintColor = .white
        b.widthAnchor.constraint(equalToConstant: 60).isActive = true
        b.heightAnchor.constraint(equalToConstant: 48).isActive = true
        return b
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black
        video.isUserInteractionEnabled = false
        pauseSign.image = UIImage(systemName: "pause.circle.fill", withConfiguration: UIImage.SymbolConfiguration(pointSize: 96))
        pauseSign.tintColor = UIColor.white.withAlphaComponent(0.65)
        pauseSign.isHidden = true
        spinner.color = .ice
        message.textAlignment = .center
        view.add(video, pauseSign, spinner, message, controls)

        // Die Leiste hat keinen Hintergrund: man sieht nur Regler und Zeichen
        let close = symbol("xmark", 22) { [weak self] in self?.finish() }
        let back = symbol("gobackward.10", 26) { [weak self] in self?.jump(-10) }
        playButton.addAction(UIAction { [weak self] _ in self?.togglePause() }, for: .touchUpInside)
        playButton.tintColor = .white
        let ahead = symbol("goforward.30", 26) { [weak self] in self?.jump(30) }
        let buttons = UIStackView(arrangedSubviews: live ? [playButton] : [back, playButton, ahead])
        buttons.spacing = 18
        slider.minimumTrackTintColor = .focus
        slider.maximumTrackTintColor = UIColor(white: 0.6, alpha: 0.8)
        slider.addAction(UIAction { [weak self] _ in self?.dragging = true; self?.shownAt = Date() }, for: .touchDown)
        slider.addAction(UIAction { [weak self] _ in self?.released() }, for: [.touchUpInside, .touchUpOutside, .touchCancel])
        slider.isHidden = live
        total.text = live ? "Live" : total.text
        controls.add(close, buttons, elapsed, slider, total)
        for v in [elapsed, total, close, buttons] as [UIView] {
            v.layer.shadowOpacity = 0.9
            v.layer.shadowRadius = 3
            v.layer.shadowOffset = .zero
        }
        let g = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            video.topAnchor.constraint(equalTo: view.topAnchor), video.bottomAnchor.constraint(equalTo: view.bottomAnchor),
            video.leadingAnchor.constraint(equalTo: view.leadingAnchor), video.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            pauseSign.centerXAnchor.constraint(equalTo: view.centerXAnchor), pauseSign.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            spinner.centerXAnchor.constraint(equalTo: view.centerXAnchor), spinner.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            message.centerXAnchor.constraint(equalTo: view.centerXAnchor), message.topAnchor.constraint(equalTo: spinner.bottomAnchor, constant: 16),
            controls.topAnchor.constraint(equalTo: g.topAnchor), controls.bottomAnchor.constraint(equalTo: g.bottomAnchor),
            controls.leadingAnchor.constraint(equalTo: g.leadingAnchor, constant: 8), controls.trailingAnchor.constraint(equalTo: g.trailingAnchor, constant: -8),
            close.topAnchor.constraint(equalTo: controls.topAnchor, constant: 6), close.leadingAnchor.constraint(equalTo: controls.leadingAnchor),
            buttons.centerXAnchor.constraint(equalTo: controls.centerXAnchor), buttons.bottomAnchor.constraint(equalTo: controls.bottomAnchor, constant: -2),
            elapsed.leadingAnchor.constraint(equalTo: controls.leadingAnchor, constant: 8), elapsed.centerYAnchor.constraint(equalTo: slider.centerYAnchor),
            total.trailingAnchor.constraint(equalTo: controls.trailingAnchor, constant: -8), total.centerYAnchor.constraint(equalTo: slider.centerYAnchor),
            slider.leadingAnchor.constraint(equalTo: elapsed.trailingAnchor, constant: 10), slider.trailingAnchor.constraint(equalTo: total.leadingAnchor, constant: -10),
            slider.bottomAnchor.constraint(equalTo: buttons.topAnchor, constant: -2),
        ])
        view.addGestureRecognizer(UITapGestureRecognizer(target: self, action: #selector(tapped)))
        NotificationCenter.default.addObserver(self, selector: #selector(away), name: UIApplication.willResignActiveNotification, object: nil)
        showPlayIcon()

        let s = Store.shared
        var allowed = CharacterSet.alphanumerics
        allowed.insert(charactersIn: "-._~")
        let user = s.user.addingPercentEncoding(withAllowedCharacters: allowed) ?? s.user
        let pw = s.pw.addingPercentEncoding(withAllowedCharacters: allowed) ?? s.pw
        let folder = live ? "live" : item.kind == "vod" ? "movie" : "series"
        let base = "\(s.server)/\(folder)/\(user)/\(pw)/\(item.id)."
        urls = live ? [base + "ts", base + "m3u8"] : [base + item.ext]
        good = live ? 0 : s.resumeAt(item)
        s.remember(item, pos: good, dur: 0)
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        if player != nil { return }
        UIApplication.shared.isIdleTimerDisabled = true
        connect()
        timer = Timer.scheduledTimer(withTimeInterval: 0.25, repeats: true) { [weak self] _ in self?.watch() }
    }

    override func viewDidDisappear(_ animated: Bool) {
        super.viewDidDisappear(animated)
        timer?.invalidate()
        UIApplication.shared.isIdleTimerDisabled = false
        Store.shared.remember(item, pos: good, dur: duration)
        release()
        NotificationCenter.default.post(name: .played, object: nil)
    }

    private func release() {
        guard let old = player else { return }
        player = nil
        old.drawable = nil
        // im Hintergrund beenden: bei toter Verbindung kann das hängen
        DispatchQueue.global().async { old.stop() }
    }

    private func connect() {
        release()
        paused = false; moved = false; broken = nil; last = 0
        lastMove = Date(); connected = Date()
        guard let url = URL(string: urls[0]) else { return }
        let media = VLCMedia(url: url)
        media.addOption(":network-caching=6000")
        media.addOption(":http-user-agent=\(agent)")
        media.addOption(":http-reconnect")
        media.addOption(":audio-language=deu,ger,de")
        if good > 0 && !live { media.addOption(":start-time=\(good / 1000)") }
        let p = VLCMediaPlayer()
        p.drawable = video
        p.media = media
        p.play()
        player = p
        showPlayIcon()
    }

    private func showPlayIcon() {
        playButton.setImage(UIImage(systemName: paused ? "play.fill" : "pause.fill", withConfiguration: UIImage.SymbolConfiguration(pointSize: 30)), for: .normal)
        playButton.widthAnchor.constraint(greaterThanOrEqualToConstant: 60).isActive = true
    }

    func togglePause() {
        guard let p = player else { return }
        paused.toggle()
        if paused { p.pause() } else { p.play() }
        lastMove = Date(); shownAt = Date()
        pauseSign.isHidden = !paused
        showPlayIcon()
    }

    @objc private func away() { if !paused { togglePause() } }

    @objc private func tapped() {
        if controls.alpha > 0 { setControls(false) } else { shownAt = Date(); setControls(true) }
    }

    private func setControls(_ on: Bool) {
        UIView.animate(withDuration: 0.25) { self.controls.alpha = on ? 1 : 0 }
    }

    private func jump(_ seconds: Int) {
        if duration > 0, let p = player { seek(Int(p.time.intValue) + seconds * 1000) }
    }

    private func released() {
        dragging = false
        if duration > 0 { seek(Int(slider.value * Float(duration))) }
    }

    private func seek(_ ms: Int) {
        good = max(0, min(duration - 1000, ms))
        player?.time = VLCTime(int: Int32(good))
        lastMove = Date(); shownAt = Date()
    }

    private func finish() { dismiss(animated: true) }

    /// Zeit anzeigen, Stillstand erkennen und neu verbinden.
    private func watch() {
        guard let p = player else { return }
        let now = Date()
        let state = p.state
        let pos = Int(p.time.intValue)
        let length = Int(p.media?.length.intValue ?? 0)
        if length > 0 && !live { duration = length }
        if !paused && pos > 0 && pos != last {
            if last > 0 && pos > last { moved = true; ever = true; good = pos; lastMove = now; retries = 0 }
            last = pos
        }
        if paused { lastMove = now }
        if state == .ended && broken == nil {
            if !live && duration > 0 && good > duration - 60000 {
                good = duration
                Store.shared.markSeen(item.id)
                return finish()
            }
            broken = now
        }
        if state == .error && broken == nil {
            if urls.count > 1 && !ever { urls.removeFirst(); return connect() }
            if !ever && retries >= 3 {
                timer?.invalidate()
                let a = UIAlertController(title: "KuzansIPTV", message: "Dieses Video lässt sich nicht abspielen.", preferredStyle: .alert)
                a.addAction(UIAlertAction(title: "OK", style: .default) { [weak self] _ in self?.finish() })
                present(a, animated: true)
                return
            }
            broken = now
        }
        if !live && duration > 0 && Double(good) > Double(duration) * 0.92 { Store.shared.markSeen(item.id) }
        let quiet = now.timeIntervalSince(lastMove)
        let stalled = !paused && (broken != nil || (moved && quiet > 1.5) || (!moved && (state != .playing || now.timeIntervalSince(connected) < 3)))
        if stalled { spinner.startAnimating() } else { spinner.stopAnimating() }
        message.text = stalled && retries > 0 ? "Verbindung instabil, ich verbinde neu …" : ""
        let dead = !paused && (broken.map { now.timeIntervalSince($0) > 3 } ?? (stalled && quiet > (moved ? 12 : 25)))
        if dead { retries += 1; return connect() }
        let at = pos > 0 ? pos : good
        elapsed.text = clock(at)
        if !live {
            total.text = clock(duration)
            if !dragging && duration > 0 { slider.value = Float(at) / Float(duration) }
        }
        if controls.alpha == 1 && !paused && !dragging && now.timeIntervalSince(shownAt) > 4 { setControls(false) }
        if now.timeIntervalSince(saved) > 10 { saved = now; Store.shared.remember(item, pos: good, dur: duration) }
    }
}
