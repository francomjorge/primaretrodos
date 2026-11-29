#!/usr/bin/env python3
from pathlib import Path
import sys,shutil
src=Path(sys.argv[1])/"src";tools=Path(__file__).parent
for name in ("auto044b.h","auto_upload044b.h"):
    shutil.copyfile(tools/name,src/name)
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
p=src/"dos_runtime.cpp";s=p.read_text()
s+="""
const char* dos_auto_state(){
    if(!vm)return "DOS_VM_ABSENT";
    if(folderChoosing)return "NEEDS_EXECUTABLE";
    if(folderBootPending||folderCdPending||folderGamePending)return "DOS_LOADING_TIMEOUT";
    unsigned mode=vm->memory.readByte(0x449)&0x7f;
    return mode>3&&mode!=7?"DOS_GRAPHICS_MODE":"DOS_TEXT_OR_CONSOLE";
}
"""
p.write_text(s)
p=src/"main.cpp";s=p.read_text()
s=rep(s,'void loop(){\n  debug042Flush();','const char* dos_auto_state();\n#include "auto044b.h"\nvoid loop(){\n  debug042Flush();\n  if(aTick())return;')
p.write_text(s)
print("SC044B automatic DOS/SCUMM launch validation and optional GitHub upload")
