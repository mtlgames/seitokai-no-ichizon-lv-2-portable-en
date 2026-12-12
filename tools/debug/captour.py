"""captour.py: every redrawn caption-layer sprite (tools/caption.py) in game, as zoomed visual-QA sheets.

    python -X utf8 tools/debug/captour.py [--iso build/seitokai2_en.iso] [--out work/qa/capqa] [--orig]

Warps to the cap_* scenes of tools/debug/scenes.tsv (one per sprite: the FF33 0000 n that shows it) on the ISO, then
writes OUT/sheets/<group>.png: the sprite's screen box of each scene, stacked, 2x. --orig also warps the original ISO
into OUT/orig_shots and writes OUT/orig/<group>.png, the same crops of the Japanese, for the reviewer. Feed
OUT/sheets to `qa_gate.py init OUT/manifest.tsv OUT/sheets --build ISO`.
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from skill import SKILL  # noqa: E402

INSET = '110,18,260,146'                 # x,y,w,h: the 242 x 136 insets (x 119-360, y 24-159) and margin
GROUPS = {   # group: (crop x,y,w,h, scenes)
    'stamps': ('380,172,100,100', ['cap_end', 'cap_cont', 'cap_fin']),
    'bars': ('110,60,260,56', ['cap_joke', 'cap_froze', 'cap_recover', 'cap_bone']),
    'web': (INSET, ['cap_shiritori', 'cap_web']),
    'show1': (INSET, ['cap_gotit', 'cap_igloo']),
    'show2': (INSET, ['cap_lol', 'cap_hmm']),
    'show3': (INSET, ['cap_showdown', 'cap_logo']),
    'dragon': ('156,12,168,152', ['cap_dragon']),
}


def run(cmd):
    print(' '.join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode:
        sys.exit(f'failed ({r.returncode}): {cmd[1:3]}')


def tour(iso, shots):
    scenes = [s for _, ss in GROUPS.values() for s in ss]
    cmd = [sys.executable, '-X', 'utf8', os.path.join(HERE, 'warp.py'), *scenes, '--out', shots, '--no-state']
    if iso:
        cmd += ['--iso', iso]
    run(cmd)


def sheets(shots, out):
    os.makedirs(out, exist_ok=True)
    for g, (crop, scenes) in GROUPS.items():
        run([sys.executable, '-X', 'utf8', os.path.join(SKILL, 'scripts', 'sheet.py'),
             *[os.path.join(shots, s + '.png') for s in scenes], '--cols', '1', '--crop', crop, '--zoom', '2',
             '--out', os.path.join(out, g + '.png')])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--iso', default=os.path.join('build', 'seitokai2_en.iso'))
    ap.add_argument('--out', default=os.path.join('work', 'qa', 'capqa'))
    ap.add_argument('--orig', action='store_true', help='also the original ISO, into OUT/orig')
    a = ap.parse_args(argv)
    tour(a.iso, os.path.join(a.out, 'shots'))
    sheets(os.path.join(a.out, 'shots'), os.path.join(a.out, 'sheets'))
    if a.orig:
        tour(None, os.path.join(a.out, 'orig_shots'))
        sheets(os.path.join(a.out, 'orig_shots'), os.path.join(a.out, 'orig'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
