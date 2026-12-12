#!/usr/bin/env python3
"""Headless smoke-render benchmark for Project: 54 Native C++20 + OpenGL Deferred SSGI Server."""
import pathlib
import sys

SERVER_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SERVER_DIR))

from PIL import Image
from game_engine import Project54CloudSession


def main():
    out_dir = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else (SERVER_DIR / "test_renders")
    out_dir.mkdir(parents=True, exist_ok=True)
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 1280
    h = int(sys.argv[3]) if len(sys.argv) > 3 else 720

    sess = Project54CloudSession(width=w, height=h, cloud_high_res=False)
    print(f"GPU: {sess.renderer.gpu_renderer} | GL: {sess.renderer.gl_version}")

    for name, theater, act in [
        ("shot1_hill_a1_act1_trench.png", "hill_a1", 1),
        ("shot2_hanoi_1946_cqb.png", "hanoi_1946", 1),
        ("shot3_hill_a1_act4_dawn.png", "hill_a1", 4),
    ]:
        sess.switch_theater(theater, act)
        img, tel = None, None
        for _ in range(20):
            img, tel = sess.step_and_render(0.033)
        p = out_dir / name
        Image.fromarray(img).save(p)
        print(
            f"SAVED {name} | render_ms={tel['render_ms']}ms | FPS={tel['server_fps']} "
            f"| EV100={tel['ev100']} | Ammo={tel['ammo']}/{tel['mag_cap']}"
        )


if __name__ == "__main__":
    main()
