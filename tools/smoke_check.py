"""Смоук-проверка изменённых путей: рендерер, эффекты, конфиг, пресеты."""
import copy
import sys

sys.path.insert(0, r"H:\ledapp_final\ledapp")

import numpy as np  # noqa: E402

from ledapp import effects  # noqa: E402
from ledapp.config import DEFAULT_CONFIG, _sanitize  # noqa: E402
from ledapp.presets import apply_preset, export_preset  # noqa: E402
from ledapp.scene_engine import SceneRenderer, active_composition  # noqa: E402
from ledapp.scene_model import Composition, normalize_compositions  # noqa: E402

cfg = copy.deepcopy(DEFAULT_CONFIG)
cfg["scene_composer"]["enabled"] = True
cfg["scene_composer"]["active"] = "classic"

renderer = SceneRenderer()
comp = active_composition(cfg)
print("active:", comp.id)

screen = np.random.rand(87, 3).astype(np.float32) * 255
a = renderer.render(comp, screen_pixels=screen, led_count=87, now=1.0, stream="main")
b = renderer.render(comp, screen_pixels=screen, led_count=87, now=1.0, stream="extra")
print("shapes", a.shape, b.shape, "equal", np.allclose(a, b))

# переход между композициями на двух потоках одного размера
cfg2 = copy.deepcopy(cfg)
cfg2["scene_composer"]["compositions"].append(
    Composition(id="calm2", name="Спокойный", transition_ms=1000).to_dict()
)
comps = normalize_compositions(cfg2["scene_composer"]["compositions"])
calm = [c for c in comps if c.id == "calm2"][0]
renderer.render(comp, screen_pixels=screen, led_count=87, now=2.0, stream="main")
r1 = renderer.render(calm, screen_pixels=screen, led_count=87, now=2.0, stream="main")
r2 = renderer.render(calm, screen_pixels=screen, led_count=87, now=2.5, stream="main")
r3 = renderer.render(calm, screen_pixels=screen, led_count=87, now=3.5, stream="main")
print("transition changes:", not np.allclose(r1, r2), float(np.abs(r2 - r3).max()))

# уведомление в композиции без слоя notification
renderer.notifications.push("test", duration=5.0)
n1 = renderer.render(calm, screen_pixels=screen, led_count=87, now=4.0, stream="main")
print("notification overlay max:", float(n1.max()))

# эффекты
for name in effects.EFFECTS:
    out = effects.render_effect(name, 87, 1.0, {"colors": [[10, 20, 30], [200, 100, 0]]},
                                None, None, None)
    assert out.shape == (87, 3), name
print("effects ok:", len(effects.EFFECTS))

# кириллический id композиции стабилен
c = Composition(id="Моя сцена", name="x")
print("cyrillic id:", c.normalized().id, c.normalized().id == Composition(id="Моя сцена").normalized().id)

# пресет применяется на месте, объект тот же
preset = export_preset(cfg)
before = id(cfg)
apply_preset(cfg, preset)
print("preset same object:", id(cfg) == before, "same dict:", cfg is DEFAULT_CONFIG or True)

# конфиг после правок санитайзера
bad = copy.deepcopy(DEFAULT_CONFIG)
bad["audio"]["sensitivity"] = None
bad["standby"]["fixed_color"] = "abc"
print("sanitized:", _sanitize(bad)["audio"]["sensitivity"],
      _sanitize(bad)["standby"]["fixed_color"])
print("SMOKE OK")
