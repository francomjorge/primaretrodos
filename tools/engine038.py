#!/usr/bin/env python3
"""Select original 071 CPU quantum while retaining corrected VGA rendering."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def find(name,marker):
    paths=[p for p in (root/".pio/libdeps").rglob(name) if marker in p.read_text(errors="ignore")]
    assert len(paths)==1,paths
    return paths[0]
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
p=find("CPU.cpp","prismaStart037")
s=p.read_text()
s=rep(s,"prismaStart037 + 16000","prismaStart037 + (::prismaClassic071?12000:16000)")
p.write_text("extern bool prismaClassic071;\n"+s)
# Both profiles use the corrected SC033/SC046 VGA renderer.
# Keep the original 071 CPU quantum independently of the video path.
print("PRISMA106: shared corrected VGA renderer; CLASSIC071 CPU quantum 12ms, CURRENT 16ms")
