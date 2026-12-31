"""Run installer development checks without an ISO, VM, or network."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'iso'))
import image
import install_replay
import vm_test


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    replay = parser.add_mutually_exclusive_group()
    replay.add_argument('--replay', nargs=2, type=Path, metavar=('WORK', 'PACKAGES.TXT'),
                        help='check a saved serial review and every numbered package record')
    replay.add_argument('--replay-complete', nargs=2, type=Path, metavar=('WORK', 'PACKAGES.TXT'),
                        help='also require ordered setup, inventory verification, completion and poweroff')
    parser.add_argument('--windows', action='store_true', help='also test PySide6 callbacks and file notifications')
    args = parser.parse_args()
    start = time.monotonic()
    print('Installer development checks · no VM or disk images', flush=True)
    if args.replay or args.replay_complete:
        result = (install_replay.replay_complete(*args.replay_complete) if args.replay_complete
                  else vm_test.replay_packages(*args.replay))
        print(f"Replay: review and {result['package_records']} package records matched; "
              f"packages.txt SHA-256 {result['inventory_sha256']}", flush=True)
        if args.replay_complete:
            print('Replay: ordered tasks, inventory message, completion prompt and poweroff matched. '
                  'Disk contents were not checked.', flush=True)
    checker = shutil.which('grub2-script-check') or shutil.which('grub-script-check')
    if checker:
        for planner in (False, True):
            sp.run([checker], input=image.menu_config(planner), check=True)
        print('Both GRUB menus passed syntax checks.', flush=True)
    else:
        print('Optional GRUB syntax check skipped: no GRUB script checker installed.', flush=True)
    sp.run([sys.executable, '-IB', 'tests/installer.py'], cwd=ROOT, check=True)
    python = ROOT / '.venv/bin/python'
    if not python.is_file():
        python = sys.executable
    qt = ['qmltestrunner'] if shutil.which('qmltestrunner') else [
        python, '-IBc', 'import sys; from PySide6.QtQuickTest import QUICK_TEST_MAIN; '
        'sys.exit(QUICK_TEST_MAIN("korsi", sys.argv, "tests"))']
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='software')
    for name in ('installreview', 'installplan', 'installprogress'):
        sp.run([*qt, '-silent', '-input', f'tests/tst_{name}.qml'], cwd=ROOT, env=env, check=True)
    if args.windows:
        sp.run([python, '-IB', 'tests/installation_window.py'], cwd=ROOT, env=env, check=True)
    print(f'Installer checks passed in {time.monotonic() - start:.1f}s. Installation and boot were not run.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, sp.SubprocessError) as error:
        sys.exit(f'Installer checks failed: {error}')
