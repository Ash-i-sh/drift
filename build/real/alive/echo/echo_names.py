"""The names moves.py needs, taken from the running script, whether it was started as echo or as __main__."""
import sys
_m = sys.modules.get('echo') or sys.modules['__main__']; _m = _m if hasattr(_m, 'COAT') else sys.modules['__main__']
globals().update({k: v for k, v in vars(_m).items() if not k.startswith('__')})
CLIMB, PULL = .56, 4.0     # how long a foot holds the rope, and how much of it it draws in
REACH = (55, 150)          # degrees from straight down to straight up that the pictures of `aim` point to
