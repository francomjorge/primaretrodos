#!/usr/bin/env python3
"""Default PIXEL on cold boot; keep all optional LAB modes and original renderer."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"src/scumm_clean.cpp"
s=p.read_text()
for a,b in [("static VisualMode visualMode=SMOOTH;","static VisualMode visualMode=PIXEL;"),("static bool edgeScale=true;","static bool edgeScale=false;")]:
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
assert "static bool outlineMode=false;" in s
assert "static bool labActive=false,labBarDirty=false;" in s
p.write_text(s)
print("PIXEL012: PIXEL selected and edge smoothing disabled at boot; LAB effects remain selectable")
