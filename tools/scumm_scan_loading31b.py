#!/usr/bin/env python3
"""3.1B: visible progress for the 486 catalog only, based on stable 3.0."""
from pathlib import Path
import hashlib,sys
src=Path(sys.argv[1])/"src"
p=src/"scumm_clean.cpp";s=p.read_text()
protected=[src/n for n in ("main.cpp","nes_core.c","nes_core.h","dos_runtime.cpp","game_video.h","async_video.h")]
protected+=list((src/"native").rglob("*.cpp"))
hashes={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in protected}
renderer=s[s.index('extern "C" void prisma_present_indexed('):s.index('extern "C" void prisma_lcd_flush(){')]
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:100],s.count(a))
    s=s.replace(a,b,1)
rep('static void scanSCUMMRoot(const char* root){',r'''
// Catalog UI only: no new tasks, buffers, timers or engine changes.
// The launcher has already drained the NES LCD worker.
static unsigned scanTotal=0,scanDone=0;
static uint32_t scanPaintAt=0;
static constexpr const char* scanRoots486[]={"/sd/SCUMMVM","/sd/roms/scummvm","/sd/486"};
static void scanLoading486(){
    auto& d=lcd;
    d.fillScreen(BG);
    RetroUI::center(d,240,100,"PRISMA RETRO",3,0xffff);
    RetroUI::center(d,240,152,"486 / SCUMMVM",3,0x5e9e);
    RetroUI::center(d,240,220,"CARGANDO BIBLIOTECA",2,0xffff);
    d.drawRoundRect(40,292,400,22,5,0x5e9e);
    RetroUI::center(d,240,328,"MONTANDO SD...",2,0x9cfa);
    d.flush(true);
    scanPaintAt=millis();
}
static void scanProgress486(const char* stage,const char* name,bool force=false,bool finished=false){
    uint32_t now=millis();
    if(!force&&uint32_t(now-scanPaintAt)<120)return;
    scanPaintAt=now;
    unsigned pct=finished?100:scanTotal?(unsigned)((uint64_t)scanDone*100/scanTotal):0;
    if(!finished&&pct>99)pct=99;
    auto& d=lcd;
    d.fillRect(12,258,456,28,BG);
    char label[48];snprintf(label,sizeof(label),"%u%%",pct);
    RetroUI::center(d,240,262,label,3,0xffff);
    d.fillRect(44,296,392,14,BG);
    unsigned fill=392*pct/100;
    if(fill)d.fillRect(44,296,fill,14,0x5e9e);
    d.fillRect(8,325,464,91,BG);
    RetroUI::center(d,240,328,stage,2,0x9cfa);
    if(scanTotal){
        snprintf(label,sizeof(label),"%u/%u ENTRADAS",scanDone,scanTotal);
        RetroUI::center(d,240,354,label,2,0xffff);
    }
    if(name&&*name){
        char shortName[37];snprintf(shortName,sizeof(shortName),"%.36s",name);
        RetroUI::center(d,240,382,shortName,1,0x9cfa);
    }
    d.flush(true);
}
static unsigned scanCount486(){
    unsigned total=0;
    for(const char* root:scanRoots486){
        DIR* d=opendir(root);if(!d)continue;
        while(auto* e=readdir(d)){
            if(e->d_name[0]&&e->d_name[0]!='.')total++;
        }
        closedir(d);
    }
    return total;
}
static void scanSCUMMRoot(const char* root){''')
# Count completed entries at the next iteration, independent of continue/break.
# Show current entry before the potentially slow detector; don't claim it finished.
rep("        if(n[0]=='.'||!n[0])continue;\n        if(strlen(n)>=sizeof(sdGames[0].folder))",r'''        if(n[0]=='.'||!n[0])continue;
        scanProgress486("ANALIZANDO JUEGOS",n);
        ++scanDone;
        if(strlen(n)>=sizeof(sdGames[0].folder))''')
rep('static void scanSD(){\n    sdCount=0;sdSkipped=0;sdTruncated=false;catalogIndex=0;\n    if(!mountLibrarySD())return;',r'''static void scanSD(){
    sdCount=0;sdSkipped=0;sdTruncated=false;catalogIndex=0;
    scanTotal=scanDone=0;
    scanLoading486();
    if(!mountLibrarySD())return;
    scanProgress486("LEYENDO CARPETAS","",true);
    scanTotal=scanCount486();''')
rep('    scanSCUMMRoot("/sd/SCUMMVM");\n    scanSCUMMRoot("/sd/roms/scummvm");\n    scanSCUMMRoot("/sd/486");',r'''    scanProgress486("ANALIZANDO JUEGOS","",true);
    for(const char* root:scanRoots486)scanSCUMMRoot(root);
    scanProgress486("ORDENANDO BIBLIOTECA","",true);''')
rep('    prisma_diag_line(2,"SCUMM SCAN complete count=%u skipped=%u truncated=%d",sdCount,sdSkipped,sdTruncated);',r'''    scanProgress486(sdTruncated?"LIMITE DE BIBLIOTECA":"BIBLIOTECA LISTA","",true,true);
    prisma_diag_line(2,"SCUMM SCAN complete count=%u skipped=%u truncated=%d",sdCount,sdSkipped,sdTruncated);''')
# Explicit rescan also paints before remounting; normal entry starts in scanSD.
rep('if(hit(p,166,436,148,32)){SD.end();sdMounted=false;scanSD();firstRow=0;scumm_list();}',
    'if(hit(p,166,436,148,32)){scanLoading486();SD.end();sdMounted=false;scanSD();firstRow=0;scumm_list();}')
assert s[s.index('extern "C" void prisma_present_indexed('):s.index('extern "C" void prisma_lcd_flush(){')]==renderer
p.write_text(s)
for f,digest in hashes.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==digest,f
print("PRISMA 3.1B: 486 catalog loading UI, real entry count, bounded redraw, unchanged engine/backend/NES/DOS")
