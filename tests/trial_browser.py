"""
Not a test: it paints ONE neutral sheet (a clay jug, with a small drawing as its reference) with a REAL service, in your own browser
and with your own account. Only for somebody who has read the question of "forge.py browser --ask" and says yes to it:

    python3 tests/trial_browser.py --words "yes, by yourself" [--service gemini] [--browser brave] [--out FOLDER]

Without --service, only Gemini. ChatGPT does not paint in temporary chats: with --service chatgpt it is expected to say so and stop, unless
you also say yes, apart, to a normal chat that stays in your history (--normal-chats "your words"). It stops at the first limit. The folder keeps the sheets, the orders and what failed.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / 'skills' / 'game-forge' / 'scripts' / 'forge.py'
p = argparse.ArgumentParser(description='One neutral sheet with a real service'); p.add_argument('--words', required=True); p.add_argument('--service', action='append', choices=('chatgpt', 'gemini')); p.add_argument('--normal-chats', default=''); p.add_argument('--browser', default=''); p.add_argument('--out', default='browser-trial'); a = p.parse_args()
from PIL import Image, ImageDraw                                                    # noqa: E402

at, bad = Path(a.out).resolve(), 0
at.mkdir(parents=True, exist_ok=True)
def forge(*args): return subprocess.run([sys.executable, str(CLI), *args], cwd=at).returncode


if forge('init', '--lang', 'en', '--family', 'toon', '--game', 'Browser trial'): sys.exit(1)
services = a.service or ['gemini']
plan = json.loads((at / 'forge' / 'plan.json').read_text('utf-8')); plan['things'] = [{'id': f'jug-{s}', 'kind': 'object', 'sample': True} for s in services]; (at / 'forge' / 'plan.json').write_text(json.dumps(plan, indent=1), 'utf-8')
im = Image.new('RGB', (768, 768), (200, 200, 200)); d = ImageDraw.Draw(im)
d.arc((470, 250, 640, 500), -90, 90, (120, 70, 45), 26); d.ellipse((220, 230, 560, 640), fill=(170, 98, 62)); d.rectangle((320, 150, 460, 300), fill=(170, 98, 62)); d.ellipse((300, 130, 480, 180), fill=(120, 70, 45)); im.save(at / 'jug.png')
for s in services:
    t = at / 'forge' / 'things' / f'jug-{s}'; t.mkdir(parents=True, exist_ok=True)
    (t / 'thing.json').write_text(json.dumps({'name': 'Clay jug', 'height': .3, 'brief': 'a plain clay jug with one handle and a round belly, as in the attached drawing', 'parts': ['belly', 'neck', 'handle']}), 'utf-8')
    if forge('painter', 'browser', '--service', s, '--mode', 'debug', '--words', a.words, *(['--browser', a.browser] if a.browser else []), *(['--normal-chats', a.normal_chats] if a.normal_chats and s == 'chatgpt' else [])) or forge('paint', f'jug-{s}', 'object', '--ref', str(at / 'jug.png')): bad = 1
print(f'see {at / "forge" / "things"}'); sys.exit(bad)
