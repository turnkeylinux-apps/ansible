#!/usr/bin/python3
"""Remove the inherited C character-encoding overrides while keeping configured locale choices."""
import re
import sys
from pathlib import Path

for name in sys.argv[1:]:
    path = Path(name)
    if not path.exists():
        continue
    text = path.read_text()
    revised = re.sub(r'''(?m)^[ \t]*(?:export[ \t]+)?LC_(?:ALL|CTYPE)=["']?(?:C|POSIX)["']?[ \t]*(?:\#.*)?\n?''', '', text)
    if revised != text:
        path.write_text(revised)
