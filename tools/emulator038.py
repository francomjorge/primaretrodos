#!/usr/bin/env python3
"""Select the original 071 CPU quantum and rendering route per DOS launch.
The engine remains the pinned Faux86 and the folder boot remains FreeDOS."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/"src/dos_runtime.cpp";s=p.read_text()
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
s=rep(s,"static FolderDisk* selectedFolder=nullptr;","bool prismaClassic071=false;\nstatic FolderDisk* selectedFolder=nullptr;")
s=rep(s,"  bool floppy=true,classic=false;","  prismaClassic071=false;\n  bool floppy=true,classic=false;")
s=rep(s,"    selectedFolder=folder;","    selectedFolder=folder;\n    prismaClassic071=folder->useClassic071();\n    Serial.printf(\"SC038 ACTIVE EMULATOR=%s slice_us=%u\\n\",prismaClassic071?\"CLASSIC071\":\"CURRENT\",prismaClassic071?12000:16000);")
s=rep(s,"cfg.diskDriveA=a;cfg.diskDriveC=c;classic=true;","cfg.diskDriveA=a;cfg.diskDriveC=c;classic=true;prismaClassic071=true;")
p.write_text(s)
for name in ("main.cpp","retro_ui.h"):
    p=root/"src"/name;p.write_text(p.read_text().replace("SC037","SC038"))
print("SC038 per-folder execution profile; retain original runtime and folder filesystem")
