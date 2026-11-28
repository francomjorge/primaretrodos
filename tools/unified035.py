#!/usr/bin/env python3
"""SC035: one DOS catalog, optional explicit per-game profile, no imports.
Preserve SCUMMVM and original 071 runtime, keep existing SD files read-only."""
from pathlib import Path
import sys
src=Path(sys.argv[1])/"src"
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
p=src/"main.cpp";s=p.read_text()
s=rep(s,'{"/sd/XT","/sd/386DX","/sd/486DX4"}','{"/sd/DOS"}')
s=rep(s,'{"PRISMA XT","PRISMA 386DX","PRISMA 486DX4"}','{"PRISMA DOS"}')
s=rep(s,'{"XT","386DX","486DX4"}','{"DOS"}')
s=rep(s,'if(profile<0||profile>=3)return;','if(profile!=0)return;')
a=s.index("static void homeUI(){")
b=s.index("\n}",a)+2
old=s[a:b]
assert "SC033-DOS / " in old
stamp=old.split('"SC033-DOS / ')[1].split('"')[0]
s=s[:a]+r'''static void homeUI(){
    selected=false;dosProfile=-1;
    auto& d=ui();d.fillScreen(BG);
    RetroUI::center(d,240,24,"PRISMA RETRO",3,0xffff);
    RetroUI::center(d,240,55,"SC035-DOS / BUILD_ID",1,0x9cfa);
    const char* names[]={"SCUMMVM","DOS"};
    const char* subtitle[]={"MOTOR NATIVO / FLASH + SD","BIBLIOTECA DOS / SD"};
    for(int i=0;i<2;i++){
        int x=12+i*234,y=98;
        d.fillRoundRect(x,y,222,300,8,0x2124);
        d.drawRoundRect(x,y,222,300,8,0x5e9e);
        RetroUI::console(d,x+59,y+50,3,0);
        RetroUI::center(d,x+111,y+175,names[i],3,0xffff);
        RetroUI::center(d,x+111,y+220,subtitle[i],1,0x9cfa);
    }
    showUI();
}'''.replace("BUILD_ID",stamp)+s[b:]
s=rep(s,'for(int i=0;i<4;i++){\n              int x=12+(i%2)*234,y=78+(i/2)*194;\n              if(!hit(p,x,y,222,182))continue;',
      'for(int i=0;i<2;i++){\n              int x=12+i*234,y=98;\n              if(!hit(p,x,y,222,300))continue;')
s=rep(s,'else{drawDosPrepareUI(i-1);scanDosLibrary(i-1);if(!prebootClassicIfShared())drawDosCarousel();}',
      'else{drawDosPrepareUI(0);scanDosLibrary(0);if(!prebootClassicIfShared())drawDosCarousel();}')
s=s.replace("SC033","SC035")
p.write_text(s)
p=src/"dos_runtime.cpp";s=p.read_text()
s=rep(s,'setPanel(graphics?0:1);','setPanel(graphics?(selectedFolder&&selectedFolder->usePad()?2:0):1);')
s=rep(s,'fail("Unsupported DOS folder")','fail("Revisar carpeta / PRISMA.TXT")')
p.write_text(s.replace("SC033","SC035"))
p=src/"retro_ui.h";p.write_text(p.read_text().replace("SC033","SC035"))
print("SC035: single /DOS library, two platform cards, explicit game profile override")
