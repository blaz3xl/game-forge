"""The tools of the workshop that are already in this computer. It only looks: installing anything is asked first."""
import os, re, shutil, subprocess, sys, threading
from pathlib import Path

# What gains by it, and what does not: so that nobody installs a large program for a low-poly barrel.
GAINS = {'realistic': True, 'dark fantasy': True, 'painted': True, 'toon': False, 'cel': False, 'lowpoly': False, 'pixel': False}


def places():
    """Where Blender usually is, the one of the user's own choice (BLENDER) first."""
    if os.environ.get('BLENDER'): yield Path(os.environ['BLENDER'])
    if shutil.which('blender'): yield Path(shutil.which('blender'))
    home = Path.home()
    for root, pattern in ((Path('/Applications'), 'Blender*.app/Contents/MacOS/Blender'), (home / 'Applications', 'Blender*.app/Contents/MacOS/Blender'), (Path('/opt'), 'blender*/blender'), (home, 'blender*/blender'),
                          (Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / 'Blender Foundation', '*/blender.exe'), (Path('/snap/bin'), 'blender')):
        try: yield from sorted(root.glob(pattern), reverse=True)
        except OSError: pass


def blender():
    """(path, version) of the first one that answers, or None."""
    for p in places():
        try: told = subprocess.run([str(p), '--version'], capture_output=True, text=True, timeout=40).stdout
        except (OSError, subprocess.SubprocessError): continue
        m = re.search(r'Blender (\d+\.\d+(?:\.\d+)?)', told)
        if m: return str(p), m[1]
    return None



def run(script, words=(), minutes=20):
    """Runs a script of ours inside Blender, without its window: what it says is shown as it comes, without what Blender says of itself. The number it ends with."""
    got = blender()
    if not got: print('\n'.join(say())); return 2
    if not Path(script).is_file(): print(f'  there is no {script}'); return 2
    p = subprocess.Popen([got[0], '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(Path(__file__).with_name('boot.py')), '--', str(script), *map(str, words)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    clock = threading.Timer(minutes * 60, p.kill); clock.start()
    try:
        for line in p.stdout:
            if not re.match(r'(Blender \d|Blender quit|Read prefs|Info: |Fra:|$)', line): print(line, end='', flush=True)
    except BaseException: p.kill(); raise
    finally: clock.cancel()
    if p.wait() == -9: print(f'  stopped after {minutes} minutes: fewer points, or fewer moments, and try again')
    return p.returncode


def say(family=None):
    got = blender(); gains = GAINS.get(family, True)
    if got: return [f'  Blender {got[1]}: {got[0]}', '  clothes, leather, boots, bags and the meshes of bodies are made with it (modelling.md, "With Blender"); what is hard, flat or faceted, with the forge alone']
    lines = ['  Blender is not here (or not where it usually is: set BLENDER to its program)']
    return lines + (['  this style gains much by it: cloth that falls, seams and creases in the relief, cleaner joints. It is free (blender.org, some 400 MB). Ask the user before installing it; without it the work goes on, with simpler clothes'] if gains
                    else ['  this style hardly needs it: go on without'])


if __name__ == '__main__': print('\n'.join(say(sys.argv[1] if len(sys.argv) > 1 else None)))
