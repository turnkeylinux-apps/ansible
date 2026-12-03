#!/usr/bin/python3
import subprocess
import tempfile
from pathlib import Path

script = Path(__file__).resolve().parents[1] / 'overlay/usr/lib/turnkey-ansible/fix-locale.py'
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    default = root / 'default-locale'
    other = root / 'locale.conf'
    default.write_text('LANG=en_US.UTF-8\nLC_ALL=C\nLC_TIME=de_DE.UTF-8\n')
    other.write_text('LANG=fr_FR.UTF-8\nLC_ALL="C"\n')
    subprocess.run(['python3', str(script), str(default), str(other)], check=True)
    assert default.read_text() == 'LANG=en_US.UTF-8\nLC_TIME=de_DE.UTF-8\n'
    assert other.read_text() == 'LANG=fr_FR.UTF-8\n'
    other.unlink()
    other.symlink_to(default)
    default.write_text('LANG=en_US.UTF-8\nLC_ALL=C\n')
    subprocess.run(['python3', str(script), str(default), str(other)], check=True)
    assert other.is_symlink() and default.read_text() == 'LANG=en_US.UTF-8\n'
    default.write_text('LANG=en_US.UTF-8\nLC_ALL=fr_FR.UTF-8\n')
    subprocess.run(['python3', str(script), str(default), str(other)], check=True)
    assert 'LC_ALL=fr_FR.UTF-8' in default.read_text()
print('locale fixture passed')
