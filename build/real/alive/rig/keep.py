"""Slow work is done once: where a character keeps what it has worked out, in the folder for renders and never beside the code."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get('DRIFT_WORK') or os.path.normpath(os.path.join(HERE, *['..'] * 4, 'dist', 'alive'))


def folder(who):
    f = os.path.join(WORK, who, 'kept'); os.makedirs(f, exist_ok=True); return f
