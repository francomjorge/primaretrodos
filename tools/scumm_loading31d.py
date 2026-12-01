#!/usr/bin/env python3
"""3.1D: minimal shared loading appearance, actual catalog progress and game preparation milestones."""
from pathlib import Path
import hashlib,sys
src=Path(sys.argv[1])/"src"
p=src/"scumm_clean.cpp";s=p.read_text()
protected=[src/n for n in ("main.cpp","nes_core.c","nes_core.h","dos_runtime.cpp","game_video.h","async_video.h")]
hashes={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in protected}
def rep(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
# Replace only the existing catalog progress painter, not its actual entry counter.
a=s.index('static void scanLoading486(){')
b=s.index('static unsigned scanCount486(){',a)
s=s[:a]+r'''static void loadingBase486(Arduino_RGB_Display& d){
    d.fillScreen(BG);
    RetroUI::center(d,240,225,"PRISMA RETRO",4,0xffff);
    d.drawRoundRect(40,320,400,22,5,0x5e9e);
}
static void loadingPct486(Arduino_RGB_Display& d,unsigned pct){
    if(pct>100)pct=100;
    d.fillRect(44,324,392,14,BG);
    if(pct)d.fillRect(44,324,392*pct/100,14,0x5e9e);
    d.fillRect(12,350,456,28,BG);
    char label[12];snprintf(label,sizeof(label),"%u%%",pct);
    RetroUI::center(d,240,354,label,2,0xffff);
}
static void scanLoading486(){
    auto& d=lcd;
    loadingBase486(d);
    RetroUI::center(d,240,126,"CARGANDO BIBLIOTECA",2,0x9cfa);
    loadingPct486(d,0);
    d.flush(true);scanPaintAt=millis();
}
static void scanProgress486(const char* stage,const char* name,bool force=false,bool finished=false){
    uint32_t now=millis();
    if(!force&&uint32_t(now-scanPaintAt)<120)return;
    scanPaintAt=now;
    unsigned pct=finished?100:scanTotal?(unsigned)((uint64_t)scanDone*100/scanTotal):0;
    if(!finished&&pct>99)pct=99;
    auto& d=lcd;
    d.fillRect(8,116,464,70,BG);
    if(name&&*name){
        char shortName[37];snprintf(shortName,sizeof(shortName),"%.36s",name);
        RetroUI::center(d,240,140,shortName,2,0x9cfa);
    }else RetroUI::center(d,240,140,stage,2,0x9cfa);
    loadingPct486(d,pct);d.flush(true);
}
'''+s[b:]
# The game launch function precedes the catalog progress helpers: forward-declare.
a=s.index('static bool scumm_start(Arduino_RGB_Display& display)')
b=s.index('\n}',a)+2
old=s[a:b]
start=old.index('display.fillScreen(BG);')
end=old.index('display.flush(true);',start)+len('display.flush(true);')
assert 'CARGANDO' in old[start:end] and 'MONKEY ISLAND' in old[start:end],old[start:end]
card=r'''loadingBase486(display);
    const GameMeta* m=findGameMeta(prisma_selected_id());
    if(m){
        RetroUI::center(display,240,m->title2[0]?120:140,m->title1,strlen(m->title1)<=23?3:2,0x9cfa);
        if(m->title2[0])RetroUI::center(display,240,154,m->title2,strlen(m->title2)<=23?3:2,0x9cfa);
    }else RetroUI::center(display,240,140,prisma_selected_id(),2,0x9cfa);
    loadingPct486(display,0);
    display.flush(true);'''
new=old[:start]+card+old[end:]
s=rep(s,old,'static void loadingBase486(Arduino_RGB_Display&);\nstatic void loadingPct486(Arduino_RGB_Display&,unsigned);\n'+new)
# Only paint the progress rectangle during startup, on the same game task.
# 100% means preparation/engine handoff, not completion of all game data loading.
s+=r'''
extern "C" void prisma_loading_stage(unsigned pct){
    loadingPct486(lcd,pct);
    lcd.flush(true);
}
'''
p.write_text(s)
p=src/"native/main/main.cpp";s=p.read_text()
s='extern "C" void prisma_loading_stage(unsigned);\n'+s
s=rep(s,'  g_system->initBackend();','  g_system->initBackend();\n  prisma_loading_stage(25);')
s=rep(s,'  Common::Error created=mEngine->createInstance(g_system, &engine);','  prisma_loading_stage(50);\n  Common::Error created=mEngine->createInstance(g_system, &engine);')
s=rep(s,'  g_system->engineInit();','  prisma_loading_stage(75);\n  g_system->engineInit();\n  prisma_loading_stage(100);')
p.write_text(s)
for f,d in hashes.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==d,f
print("3.1D minimal loader: selected name, central PRISMA RETRO, measured catalog entry percentage and four preparation checkpoints; no fake timer")
