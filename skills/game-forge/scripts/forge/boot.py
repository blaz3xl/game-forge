"""What Blender runs first: it puts the forge within reach, then the script that was asked for, which sees its own words as in any other program."""
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
words = sys.argv[sys.argv.index('--') + 1:]
sys.argv = words
sys.path.insert(0, str(Path(words[0]).resolve().parent))
runpy.run_path(words[0], run_name='__main__')
