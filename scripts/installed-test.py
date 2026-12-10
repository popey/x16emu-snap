#!/usr/bin/env python3
"""Exercise the installed pinned ROM/emulator pair in a disposable X11 account."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

from PIL import ImageGrab, ImageStat
import yaml

assert os.environ.get('X16_DISPOSABLE_TEST') == '1', 'Use a disposable test account'
assert not (Path.home() / 'snap/x16emu/current/.config').exists(), 'Refusing an existing profile'
results = Path('test-results').resolve()
results.mkdir(exist_ok=True)
recipe = yaml.safe_load(Path('snap/snapcraft.yaml').read_text())
root = Path('/snap/x16emu/current')
result = {'passed': False, 'checks': [], 'scope': 'BASIC execution, rendered startup, clean close and reopen; audio disabled'}


def xdo(*args, check=True):
    return subprocess.run(['xdotool', *args], text=True, capture_output=True, check=check).stdout.strip()


try:
    for part in ('x16-emulator', 'x16-roms'):
        receipt = 'x16-rom.commit' if part == 'x16-roms' else part + '.commit'
        actual = (root / receipt).read_text().strip()
        assert actual == recipe['parts'][part]['source-commit'], (part, actual)
    rom_hash = hashlib.sha256((root / 'rom.bin').read_bytes()).hexdigest()
    assert rom_hash == (root / 'rom.sha256').read_text().strip(), 'Installed ROM differs from build receipt'
    result['rom_sha256'] = rom_hash
    version = subprocess.check_output(['snap', 'run', 'x16emu', '-version'], text=True, stderr=subprocess.STDOUT, timeout=30)
    (results / 'version.txt').write_text(version)
    expected_version = str(recipe['version']).removeprefix('r')
    expected_commit = recipe['parts']['x16-emulator']['source-commit'][:8]
    assert re.search(r'Release\s+' + re.escape(expected_version) + r'\b', version), version
    assert re.search(r'\b' + expected_commit + r'\b', version), version
    result['checks'].append('installed source receipts, ROM hash and emulator version match pinned pair')
    deadline = time.monotonic() + 15
    while '_NET_ACTIVE_WINDOW' not in subprocess.check_output(['xprop', '-root', '_NET_SUPPORTED'], text=True):
        assert time.monotonic() < deadline, 'Window manager not ready'
        time.sleep(0.2)
    with tempfile.TemporaryDirectory(prefix='x16-installed-test-', dir=Path.home()) as temporary:
        fixture = Path(temporary) / 'arithmetic.bas'
        fixture.write_text('10 A=6*7\n20 IF A<>42 THEN END\n30 PRINT "SNAPSTEAD-";"RESULT=";A\n40 END\n')
        fixture_hash = hashlib.sha256(fixture.read_bytes()).hexdigest()
        (results / 'arithmetic.bas').write_bytes(fixture.read_bytes())
        for attempt in (1, 2):
            log_path = results / f'launch-{attempt}.log'
            with log_path.open('w') as log:
                process = subprocess.Popen(['snap', 'run', 'x16emu', '-bas', str(fixture), '-run', '-echo', 'iso', '-sound', 'none', '-scale', '1'], cwd=temporary, env=dict(os.environ, SDL_VIDEODRIVER='x11'), stdout=log, stderr=subprocess.STDOUT)
                try:
                    deadline = time.monotonic() + 90
                    while True:
                        assert process.poll() is None, f'Emulator exited early: {process.returncode}'
                        output = log_path.read_text(errors='replace')
                        # ISO echo renders BASIC's trailing cursor-right control
                        # as literal \X1D. It is not part of the numeric result.
                        plain_output = output.replace(r'\X1D', '')
                        # The echoed source contains separate quoted fragments and
                        # A, never this computed output line. Require execution.
                        if re.search(r'^SNAPSTEAD-RESULT=\s*42\s*$', plain_output, re.M):
                            assert 'ROM VER R' + expected_version in output, 'Wrong ROM boot version'
                            break
                        assert time.monotonic() < deadline, 'BASIC arithmetic did not execute'
                        time.sleep(0.25)
                    result['checks'].append(f'launch {attempt}: ROM boot and computed BASIC result 42')
                    matches = xdo('search', '--onlyvisible', '--name', 'Commander X16', check=False).splitlines()
                    assert len(matches) == 1, matches
                    window = matches[0]
                    xdo('windowactivate', '--sync', window)
                    time.sleep(5)
                    assert process.poll() is None, 'Emulator died after BASIC execution'
                    info = subprocess.check_output(['xwininfo', '-id', window], text=True)
                    (results / f'window-{attempt}.txt').write_text(info)
                    keys = ('Absolute upper-left X', 'Absolute upper-left Y', 'Width', 'Height')
                    x, y, w, h = [int(re.search(re.escape(k) + r':\s*(-?\d+)', info).group(1)) for k in keys]
                    assert w >= 640 and h >= 480, (w, h)
                    shot = ImageGrab.grab(bbox=(x, y, x+w, y+h), xdisplay=os.environ['DISPLAY'])
                    shot.save(results / f'window-{attempt}.png')
                    assert max(ImageStat.Stat(shot.crop((20, 20, w-20, h-20)).convert('RGB')).stddev) > 5, 'Blank emulator content'
                    result['checks'].append(f'launch {attempt}: visible rendered window and survival')
                    subprocess.run(['wmctrl', '-ic', hex(int(window))], check=True)
                    assert process.wait(timeout=20) == 0, 'Unclean emulator close'
                    result['checks'].append(f'launch {attempt}: clean close')
                finally:
                    if process.poll() is None:
                        ImageGrab.grab(xdisplay=os.environ['DISPLAY']).save(results / f'failure-{attempt}.png')
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait()
        assert hashlib.sha256(fixture.read_bytes()).hexdigest() == fixture_hash, 'Owned fixture modified'
    result['passed'] = True
finally:
    (results / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
print('Installed X16 ROM/emulator execution and reopen checks passed')
