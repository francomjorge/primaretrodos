#!/usr/bin/env python3
"""CLEAN003: SD-only ScummVM saves, no internal save volume."""
from pathlib import Path
import sys,csv,io
root=Path(sys.argv[1])
src=root/"src"
def rep(s,a,b):
    assert s.count(a)==1,(a[:140],s.count(a))
    return s.replace(a,b,1)
def cut(s,a,b,new):
    i=s.index(a);j=s.index(b,i)
    return s[:i]+new+s[j:]
p=src/"scumm_clean.cpp";s=p.read_text()
s=rep(s,"#include <sys/stat.h>","#include <sys/stat.h>\n#include <fcntl.h>\n#include <unistd.h>")
s=cut(s,"static bool sdSaveReady=false;",'extern "C" bool prisma_game_from_sd()',r'''static bool sdSaveReady=false;
static constexpr char scSaveDir[]="/sd/PRISMA/saves/scummvm";
static bool clean_probe_save_sd(){
    sdSaveReady=false;
    if(sdMounted){
        mkdir("/sd/PRISMA",0775);
        mkdir("/sd/PRISMA/saves",0775);
        mkdir(scSaveDir,0775);
        struct stat st;
        if(stat(scSaveDir,&st)==0&&S_ISDIR(st.st_mode)){
            char probe[112];
            snprintf(probe,sizeof(probe),"%s/.prisma-write-test-%08lx",scSaveDir,(unsigned long)esp_random());
            int fd=open(probe,O_WRONLY|O_CREAT|O_EXCL,0600);
            if(fd>=0){
                FILE* f=fdopen(fd,"wb");
                bool ok=false;
                if(f){
                    ok=fwrite("PRISMA",1,6,f)==6;
                    if(fflush(f)!=0)ok=false;
                    if(fclose(f)!=0)ok=false;
                    if(ok){
                        char b[6];f=fopen(probe,"rb");
                        if(f){ok=fread(b,1,6,f)==6&&!memcmp(b,"PRISMA",6);fclose(f);}
                        else ok=false;
                    }
                }else close(fd);
                remove(probe);sdSaveReady=ok;
            }
        }
    }
    prisma_diag_line(2,"SAVE STORAGE SD ONLY ready=%d path=%s",sdSaveReady,scSaveDir);
    return sdSaveReady;
}
// Recheck on opening the native save menu, not in the rendering hot path.
extern "C" bool prisma_sd_save_ready(){return clean_probe_save_sd();}
extern "C" const char* prisma_save_path(){return scSaveDir;}
''')
s=rep(s,'    if(!prisma_game_from_sd()){\n        snprintf(target,256,"monkey1");\n        snprintf(path,256,"/flash/roms/scummvm/monkey1");\n        return;\n    }','    if(!prisma_game_from_sd()){target[0]=path[0]=0;return;}')
s=s.replace("FLASH PARTIDAS NO DISPONIBLE","SD PARTIDAS NO DISPONIBLE")
s=rep(s,"                clean_drain();menuCanvas.release();scumm_start(lcd);",r'''                if(!clean_probe_save_sd()){
                    auto& d=ui();d.fillRect(12,416,456,16,BG);
                    RetroUI::center(d,240,421,"SD NO ESCRIBIBLE / REINTENTAR",1,0xfbe0);
                    showUI();
                }else{
                    clean_drain();menuCanvas.release();scumm_start(lcd);
                }''')
assert 'return "/saves"' not in s and '"/flash/roms/scummvm/monkey1"' not in s
p.write_text(s)
p=src/"native/components/backends/platform/esp32/osystem-sdcard.cpp"
s=p.read_text()
assert "mountSaves()" in s and "prisma_game_from_sd" in s
p.write_text(r'''#include "osystem.h"
extern "C" bool prisma_game_from_sd();
extern "C" bool prisma_sd_save_ready();
extern "C" bool prisma_save_ready(){return prisma_sd_save_ready();}
extern "C" bool prisma_mount_games(){return prisma_game_from_sd();}
namespace _Esp32 {
bool OSystem_Esp32::initSDcard(){return prisma_mount_games();}
void OSystem_Esp32::destroySDcard(){}
}
''')
p=src/"native/main/main.cpp";s=p.read_text()
s=rep(s,'snprintf(savedir,sizeof(savedir),"/saves");','snprintf(savedir,sizeof(savedir),"%s",prisma_save_path());')
assert 'ConfMan.set("savepath", savePath, base);' in s
assert 'setSaveDir(savedir)' in s
p.write_text(s)
# Preserve all existing offsets except dosdata, which consumes the released 512 KiB.
p=root/"partitions_combined.csv";s=p.read_text()
s=rep(s,"saves,data,fat,0x850000,0x80000\n","")
s=rep(s,"dosdata,data,0x40,0x8d0000,0x730000","dosdata,data,0x40,0x850000,0x7b0000")
p.write_text(s)
parts=[r for r in csv.reader(io.StringIO(s)) if r and not r[0].startswith("#")]
ranges=[(r[0],int(r[3],0),int(r[4],0)) for r in parts]
assert not any(n=="saves" for n,_,_ in ranges)
for (n,a,b),(m,c,d) in zip(ranges,ranges[1:]):assert a+b<=c,(n,m)
assert ranges[-1][1]+ranges[-1][2]==0x1000000
print("CLEAN003 SD-only saves; no flash mount, no fallback, 512 KiB reclaimed for dosdata")
print("CLEAN003 partition map:",ranges)
