#!/usr/bin/env python3
"""SC033: keep DOS startup gate and launcher; prime small game files only
when the VM has allocated its memory and a safe PSRAM reserve remains."""
from pathlib import Path
import sys
src=Path(sys.argv[1])/"src"
p=src/"dos_runtime.cpp";s=p.read_text()
old='  host.init(vm);\n  if(classic){'
assert s.count(old)==1
s=s.replace(old,r'''  host.init(vm);
  if(selectedFolder){
    const uint32_t free=ESP.getFreePsram();
    const uint32_t budget=free>1800000?min<uint32_t>(786432,free-1800000):0;
    if(budget){
      loadProgress(68,"Preparando datos juego");
      bool ready=selectedFolder->primeSmallGame(budget);
      Serial.printf("SC033 DISK preload=%d budget=%u free_psram=%u\n",ready,budget,ESP.getFreePsram());
    }
    // Boot timeout starts after the synchronous game-data preparation.
    folderBootAt=millis();
  }
  if(classic){''',1)
p.write_text(s.replace("SC032","SC033"))
for name in ("main.cpp","retro_ui.h"):
    p=src/name;p.write_text(p.read_text().replace("SC032","SC033"))
print("SC033: 128 KiB disk cache, bounded small-game PSRAM preload, preserved boot gate")
