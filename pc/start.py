"""Startet KuzansIPTV: die eingebaute Version oder ein neueres, geladenes Update."""
import re
from pathlib import Path

import iptv_player

update = Path.home() / ".kuzan_update" / "iptv_player.py"


def run():
    try:
        if update.exists():
            code = update.read_text(encoding="utf-8")
            found = re.search(r"^VERSION = (\d+)", code, re.M)
            if found and int(found[1]) > iptv_player.VERSION:
                space = {"__name__": "kuzan_update", "__file__": iptv_player.__file__}
                exec(compile(code, str(update), "exec"), space)
                space["main"]()
                return
    except Exception:
        update.unlink(missing_ok=True)  # kaputtes Update verwerfen
    iptv_player.main()


run()
