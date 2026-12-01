#!/usr/bin/env python3
"""3.1E: minimal HOME -> 486 SD scan only. Apply after scumm_scan_loading31b."""
from pathlib import Path
import hashlib,sys
src=Path(sys.argv[1])/"src"
p=src/"scumm_clean.cpp";s=p.read_text()
protected=[src/n for n in ("main.cpp","nes_core.c","nes_core.h","dos_runtime.cpp","game_video.h","async_video.h")]
protected+=list((src/"native").rglob("*.cpp"))
hashes={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in protected}
a=s.index("static void scanLoading486(){")
b=s.index("static unsigned scanCount486(){",a)
s=s[:a]+r'''static void scanLoading486(){
    auto& d=lcd;
    d.fillScreen(BG);
    RetroUI::center(d,240,140,"ESCANEANDO SD...",2,0x9cfa);
    RetroUI::center(d,240,224,"PRISMA RETRO",4,0xffff);
    d.drawRoundRect(40,320,400,22,5,0x5e9e);
    RetroUI::center(d,240,354,"0%",2,0xffff);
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
    d.fillRect(8,108,464,85,BG);
    const char* label=(name&&*name)?name:stage;
    char line1[37]={},line2[37]={};
    size_t n=strlen(label),split=n>36?36:n;
    if(n>36){
        size_t cut=split;
        while(cut>18&&label[cut]!=' ')--cut;
        if(cut>18)split=cut;
    }
    memcpy(line1,label,split);
    const char* rest=label+split;
    while(*rest==' ')++rest;
    snprintf(line2,sizeof(line2),"%.36s",rest);
    RetroUI::center(d,240,line2[0]?120:140,line1,2,0x9cfa);
    if(line2[0])RetroUI::center(d,240,146,line2,2,0x9cfa);
    d.fillRect(44,324,392,14,BG);
    if(pct)d.fillRect(44,324,392*pct/100,14,0x5e9e);
    d.fillRect(12,350,456,28,BG);
    char percent[12];snprintf(percent,sizeof(percent),"%u%%",pct);
    RetroUI::center(d,240,354,percent,2,0xffff);
    d.flush(true);
}
'''+s[b:]
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:100],s.count(a))
    s=s.replace(a,b,1)
# Count all non-hidden entries as in 31B, but only force the display for a
# directory about to undergo slow native detection. Keep files throttled.
rep('        scanProgress486("ANALIZANDO JUEGOS",n);\n        ++scanDone;',
    '        ++scanDone;')
rep('        char id[24]={};\n        if(!detectExtracted039',
    '        --scanDone;\n        scanProgress486("ESCANEANDO",n,true);\n        ++scanDone;\n        char id[24]={};\n        if(!detectExtracted039')
# A confirmed title replaces the folder name after detection. No artificial wait.
rep('        sdCount++;prisma_diag_line(2,"SCUMM DETECT id=%s path=%s",id,path);',
    r'''        sdCount++;prisma_diag_line(2,"SCUMM DETECT id=%s path=%s",id,path);
        const GameMeta* meta=findGameMeta(id);
        if(meta){
            char title[96];
            snprintf(title,sizeof(title),"%s%s%s",meta->title1,meta->title2[0]?" ":"",meta->title2);
            scanProgress486("DETECTADO",title,true);
        }''')
# Avoid claiming 100% of entries were scanned if the existing limit stopped detection.
rep('scanProgress486(sdTruncated?"LIMITE DE BIBLIOTECA":"BIBLIOTECA LISTA","",true,true);',
    'scanProgress486(sdTruncated?"LIMITE DE BIBLIOTECA":"BIBLIOTECA LISTA","",true,!sdTruncated);')
# The game launch and renderer must remain completely unchanged from 3.1B.
original=p.read_text()
for a,b in [('static bool scumm_start(Arduino_RGB_Display& display)','\n}'),('extern "C" void prisma_present_indexed(','extern "C" void prisma_lcd_flush(){')]:
    def section(t):
        i=t.index(a);return t[i:t.index(b,i)]
    assert section(original)==section(s),a
p.write_text(s)
for f,d in hashes.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==d,f
print("3.1E: HOME -> 486 scan only; actual directory names and detected game titles; central logo and real entry percentage; game launch unchanged")
