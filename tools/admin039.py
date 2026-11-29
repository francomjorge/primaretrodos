#!/usr/bin/env python3
"""SC039: independent SD administration mode. No emulator changes."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]);src=root/"src";tools=Path(__file__).parent
shutil.copyfile(tools/"admin039.h",src/"admin039.h")
shutil.copyfile(tools/"zip044a.h",src/"zip044a.h")
page=(tools/"admin039.html").read_text()
assert ')PRISMADMIN"' not in page
(src/"admin_page039.h").write_text('#pragma once\nstatic const char adminPage039[] PROGMEM = R"PRISMADMIN('+page+')PRISMADMIN";\n')
p=src/"main.cpp";s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
rep("static void homeUI(){",'#include "admin039.h"\nstatic void homeUI(){')
rep('        RetroUI::center(d,x+111,y+220,subtitle[i],1,0x9cfa);\n    }\n    showUI();','        RetroUI::center(d,x+111,y+220,subtitle[i],1,0x9cfa);\n    }\n    RetroUI::button(d,56,418,368,48,"ADMIN SD",RetroUI::themes[0]);\n    showUI();')
rep('if(!selected){\n          for(int i=0;i<2;i++){','if(!selected){\n          if(hit(p,56,418,368,48))adminStart();\n          else for(int i=0;i<2;i++){')
rep("void loop(){\n  if(dosActive){","void loop(){\n  if(adminMode){adminTick();return;}\n  if(dosActive){")
p.write_text(s.replace("SC038-DOS","SC039-DOS"))
p=src/"retro_ui.h";p.write_text(p.read_text().replace("SC038","SC039"))
print("SC039: Wi-Fi AP and SD web administration only from Home; restart to release resources")
