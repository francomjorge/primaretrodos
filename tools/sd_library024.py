#!/usr/bin/env python3
"""SC024: read game folders from microSD SPI, retain flash game and internal saves.
Based on compiled SC023, intentionally excludes native hi-res SC018.
"""
from pathlib import Path
import sys
src=Path(sys.argv[1])/"src"
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
p=src/"main.cpp";s=p.read_text()
s=rep(s,'#include <Wire.h>','#include <Wire.h>\n#include <SPI.h>\n#include <SD.h>\n#include <dirent.h>\n#include <sys/stat.h>')
s=rep(s,'static void homeUI(){',r'''static constexpr int maxSDGames=64;
struct GameInfo {
    char folder[64],id[24];
};
static GameInfo sdGames[maxSDGames];
static unsigned sdSkipped=0;
extern "C" bool prisma_detect_sd(const char*,char*,unsigned);
struct GameMeta {
    const char* id;
    const char* title1;
    const char* title2;
    const char* year;
    const char* maker;
    const char* desc1;
    const char* desc2;
};
static constexpr GameMeta gameMeta[]={
    {"monkey","The Secret of","Monkey Island","1990","Lucasfilm Games","Guybrush busca convertirse","en pirata en Melee Island."},
    {"monkey2","Monkey Island 2","LeChuck's Revenge","1991","Lucasfilm Games","Una nueva aventura en busca","del legendario tesoro Big Whoop."},
    {"tentacle","Day of the Tentacle","","1993","LucasArts","Tres amigos viajan en el tiempo","para detener al Tentaculo Purpura."},
    {"atlantis","Indiana Jones","Fate of Atlantis","1992","LucasArts","Indy y Sophia investigan","el misterio de la Atlantida."},
    {"samnmax","Sam & Max","Hit the Road","1993","LucasArts","Dos detectives investigan","la fuga de un pie grande."},
    {"loom","Loom","","1990","Lucasfilm Games","Bobbin utiliza la musica","para transformar su mundo."},
    {"indy3","Indiana Jones","The Last Crusade","1989","Lucasfilm Games","Una aventura en busca","del Santo Grial."},
    {"zak","Zak McKracken","and the Alien Mindbenders","1988","Lucasfilm Games","Un periodista descubre","una conspiracion alienigena."},
    {"maniac","Maniac Mansion","","1987","Lucasfilm Games","Un grupo de amigos entra","en una mansion misteriosa."},
    {"ft","Full Throttle","","1995","LucasArts","Aventura SCUMM v7","Compatibilidad por validar."},
    {"dig","The Dig","","1995","LucasArts","Aventura SCUMM v7","Compatibilidad por validar."}
};
static const GameMeta* findGameMeta(const char* id){
    for(const auto& m:gameMeta)if(!strcmp(id,m.id))return &m;
    return nullptr;
}
static unsigned sdCount=0,catalogIndex=0;
static bool sdMounted=false,sdTruncated=false;
static void scanSD(){
    sdCount=0;sdSkipped=0;sdTruncated=false;catalogIndex=0;
    // ST7701 initialization has finished; its command CS must stay inactive.
    pinMode(39,OUTPUT);digitalWrite(39,HIGH);
    pinMode(42,OUTPUT);digitalWrite(42,HIGH);
    if(!sdMounted){
        SPI.begin(48,41,47,42);
        sdMounted=SD.begin(42,SPI,10000000,"/sd",10,false);
    }
    if(!sdMounted)return;
    DIR* dir=opendir("/sd/roms/scummvm");
    if(!dir)return;
    while(auto* entry=readdir(dir)){
        const char* n=entry->d_name;
        if(n[0]=='.'||!n[0]||strlen(n)>=sizeof(sdGames[0].folder))continue;
        char path[160];snprintf(path,sizeof(path),"/sd/roms/scummvm/%s",n);
        struct stat st;
        if(stat(path,&st)!=0||!S_ISDIR(st.st_mode))continue;
        if(sdCount==maxSDGames){sdTruncated=true;break;}
        char id[24]={};
        if(!prisma_detect_sd(path,id,sizeof(id))||!findGameMeta(id)){sdSkipped++;continue;}
        snprintf(sdGames[sdCount].folder,sizeof(sdGames[0].folder),"%s",n);
        snprintf(sdGames[sdCount].id,sizeof(sdGames[0].id),"%s",id);
        sdCount++;
    }
    closedir(dir);
    for(unsigned i=1;i<sdCount;i++){
        for(unsigned j=i;j>0&&strcasecmp(findGameMeta(sdGames[j].id)->title1,findGameMeta(sdGames[j-1].id)->title1)<0;j--){
            GameInfo tmp=sdGames[j];sdGames[j]=sdGames[j-1];sdGames[j-1]=tmp;
        }
    }
}
extern "C" void prisma_diag_line(int,const char*,...);
// Select storage once per launch; never switch mid-game.
static bool sdSaveReady=false;
extern "C" bool prisma_sd_save_ready(){return sdSaveReady;}
extern "C" const char* prisma_save_path(){
    sdSaveReady=false;
    // Flash Monkey1 always retains its internal save volume, even with SD mounted.
    if(catalogIndex==0){
        prisma_diag_line(2,"SAVE STORAGE FLASH target=monkey1 path=/saves");
        return "/saves";
    }
    if(sdMounted){
        mkdir("/sd/PRISMA",0775);
        mkdir("/sd/PRISMA/saves",0775);
        struct stat st;
        if(stat("/sd/PRISMA/saves",&st)==0&&S_ISDIR(st.st_mode)){
            char probe[96];
            snprintf(probe,sizeof(probe),"/sd/PRISMA/saves/.prisma-write-test-%08lx",(unsigned long)esp_random());
            FILE* f=fopen(probe,"wx");
            if(f){
                bool ok=fwrite("PRISMA",1,6,f)==6;
                if(fflush(f)!=0)ok=false;
                if(fclose(f)!=0)ok=false;
                if(ok){
                    char b[6];f=fopen(probe,"rb");
                    if(f){ok=fread(b,1,6,f)==6&&!memcmp(b,"PRISMA",6);fclose(f);}
                    else ok=false;
                }
                remove(probe);sdSaveReady=ok;
            }
        }
    }
    prisma_diag_line(2,"SAVE STORAGE SD probe=%d path=%s",sdSaveReady,sdSaveReady?"/sd/PRISMA/saves":"/saves");
    return sdSaveReady?"/sd/PRISMA/saves":"/saves";
}
extern "C" bool prisma_game_from_sd(){return catalogIndex>0&&catalogIndex<=sdCount;}
extern "C" const char* prisma_selected_id(){return prisma_game_from_sd()?sdGames[catalogIndex-1].id:"monkey";}
extern "C" void prisma_game_choice(char* target,char* path){
    if(!prisma_game_from_sd()){
        snprintf(target,256,"monkey1");
        snprintf(path,256,"/flash/roms/scummvm/monkey1");
        return;
    }
    const char* name=sdGames[catalogIndex-1].folder;
    // Stable FAT-safe target name, distinct from the existing flash save prefix.
    uint32_t hash=2166136261u;
    for(const unsigned char* q=(const unsigned char*)name;*q;q++){
        unsigned c=*q;if(c>='A'&&c<='Z')c+=32;
        hash=(hash^c)*16777619u;
    }
    snprintf(target,256,"sd%08lx",(unsigned long)hash);
    snprintf(path,256,"/sd/roms/scummvm/%s",name);
}
static void homeUI(){''')
# Catalog index and count reflect directories; detection of actual game is native.
a=s.index('static void drawScummCarousel(){')
b=s.index('static void scummTask(',a)
t=s[a:b]
t=rep(t,'RetroUI::text(d,114,39,"1 JUEGO / FLASH INTERNA",1,0x9cfa);',r'''char summary[48];
    snprintf(summary,sizeof(summary),"1 FLASH / %u SD%s",sdCount,sdTruncated?"+":"");
    RetroUI::text(d,114,39,summary,1,0x9cfa);''')
t=rep(t,'    uint16_t coverRow[256];','    if(!prisma_game_from_sd()){\n    uint16_t coverRow[256];')
t=rep(t,'    RetroUI::center(d,240,382,"VGA / 256 COLORES",1,0x9cfa);',r'''    RetroUI::center(d,240,382,"VGA / 256 COLORES / FLASH",1,0x9cfa);
    }else{
        const GameMeta& m=*findGameMeta(sdGames[catalogIndex-1].id);
        RetroUI::console(d,138,116,6,0);
        RetroUI::center(d,240,246,m.title1,2,0xffff);
        RetroUI::center(d,240,268,m.title2,2,0xffff);
        char meta[64];snprintf(meta,sizeof(meta),"%s / %s",m.year,m.maker);
        RetroUI::center(d,240,294,meta,1,0x9cfa);
        RetroUI::center(d,240,320,m.desc1,1,0xffff);
        RetroUI::center(d,240,336,m.desc2,1,0xffff);
        RetroUI::center(d,240,364,"SCUMM / DOS / MICROSD",1,0x5e9e);
        RetroUI::center(d,240,382,"RECONOCIDO / NO VALIDADO",1,0x9cfa);
    }
    if(!sdMounted)RetroUI::center(d,240,421,"SD NO DISPONIBLE",1,0xfbe0);
    else{
        char state[64];snprintf(state,sizeof(state),"SD: %u JUEGOS / %u OMITIDOS",sdCount,sdSkipped);
        RetroUI::center(d,240,421,state,1,sdCount?0x07e0:0xbdf7);
    }''')
t=rep(t,'    RetroUI::center(d,240,444,"1/1",2,0x9cfa);','    snprintf(summary,sizeof(summary),"%u/%u",catalogIndex+1,sdCount+1);\n    RetroUI::center(d,240,444,summary,2,0x9cfa);')
s=s[:a]+t+s[b:]
s=rep(s,'if(!selected&&hit(p,16,90,448,148)){drawScummCarousel();}',r'''if(!selected&&hit(p,16,90,448,148)){scanSD();drawScummCarousel();}''')
s=rep(s,'else if(selected&&hit(p,12,10,90,44))homeUI();',r'''else if(selected&&hit(p,12,10,90,44))homeUI();
      else if(selected&&hit(p,6,184,44,84)){catalogIndex=(catalogIndex+sdCount)%(sdCount+1);drawScummCarousel();}
      else if(selected&&hit(p,430,184,44,84)){catalogIndex=(catalogIndex+1)%(sdCount+1);drawScummCarousel();}''')
# Show title image only for the internal Monkey Island; other games use a neutral transition.
s=rep(s,'    uint16_t row[384];\n    for(int y=0;y<294;y++){','    uint16_t row[384];\n    if(!prisma_game_from_sd())for(int y=0;y<294;y++){')
s=rep(s,'    RetroUI::center(lcd,240,350,action==1?"GUARDANDO PARTIDA":"CARGANDO PARTIDA",2,0xffff);',
'''    if(prisma_game_from_sd())RetroUI::center(lcd,240,180,"PRISMA / SCUMMVM",3,0xffff);
    RetroUI::center(lcd,240,350,action==1?"GUARDANDO PARTIDA":"CARGANDO PARTIDA",2,0xffff);''')
# Same boot partition and renderer. Do not ever format an SD automatically.
p.write_text(s.replace("SC023","SC024"))
p=src/"retro_ui.h";p.write_text(p.read_text().replace("SC023","SC024"))
p=src/"native/main/main.cpp";s=p.read_text()
s='extern "C" void prisma_game_choice(char*,char*);\nextern "C" bool prisma_game_from_sd();\nextern "C" const char* prisma_selected_id();\nextern "C" const char* prisma_save_path();\n#include "backends/fs/posix/posix-fs.h"\n'+s
s=rep(s,'    snprintf(base,sizeof(base),"monkey1");\n    snprintf(dir,sizeof(dir),"/flash/roms/scummvm/monkey1");','    prisma_game_choice(base,dir);')
# Expose construction from a POSIX node without initializing g_system or the engine.
# The detector uses FSNode streams, and its warning path tolerates g_system==nullptr.
s=rep(s,'void select_game() {',r'''extern "C" void prisma_diag_line(int,const char*,...);
static bool prismaSupportedGame(const DetectedGame& g){
    const Common::String& id=g.gameId;
    if(g.platform!=Common::kPlatformDOS&&g.platform!=Common::kPlatformUnknown)return false;
    return id=="monkey"||id=="monkey2"||id=="tentacle"||id=="atlantis"||id=="samnmax"
        ||id=="loom"||id=="indy3"||id=="zak"||id=="maniac"||id=="ft"||id=="dig";
}
extern "C" bool prisma_detect_sd(const char* path,char* out,unsigned cap){
    if(!path||!out||!cap)return false;
    out[0]=0;
    Common::FSNode folder=Common::FSNode::prismaFromBackend(new POSIXFilesystemNode(path));
    Common::FSList files;
    if(!folder.isDirectory()||!folder.getChildren(files,Common::FSNode::kListAll)){prisma_diag_line(2,"SCUMM DETECT directory unreadable %s",path);return false;}
    Scumm::ScummMetaEngine detector;
    DetectedGames games=detector.detectGames(files);
    prisma_diag_line(2,"SCUMM NATIVE DETECT path=%s matches=%u files=%u",path,(unsigned)games.size(),(unsigned)files.size());
    if(games.empty()){
        unsigned shown=0;
        for(Common::FSList::const_iterator i=files.begin();i!=files.end()&&shown<32;++i,++shown)
            prisma_diag_line(2,"SCUMM DATA %s %s",i->isDirectory()?"DIR":"FILE",i->getName().c_str());
    }
    for(unsigned i=0;i<games.size();i++){
        prisma_diag_line(2,"SCUMM MATCH id=%s platform=%d allowed=%d",games[i].gameId.c_str(),(int)games[i].platform,prismaSupportedGame(games[i]));
        if(!prismaSupportedGame(games[i]))continue;
        snprintf(out,cap,"%s",games[i].gameId.c_str());
        return true;
    }
    return false;
}
void select_game() {''')
s=rep(s,'  ConfMan.set("gameid", games[0].gameId, base);',r'''  unsigned chosen=0;
  if(prisma_game_from_sd()){
    bool found=false;
    for(unsigned i=0;i<games.size();i++){
      if(prismaSupportedGame(games[i])&&games[i].gameId==prisma_selected_id()){chosen=i;found=true;break;}
    }
    if(!found){printf("SC024 SD GAME NO LONGER AVAILABLE\n");return 7;}
  }
  ConfMan.set("gameid", games[chosen].gameId, base);''')
# Bind the writable save path explicitly to the active target: a persisted
# configuration can otherwise override DefaultSaveFileManager's default.
s=rep(s,'  ConfMan.setActiveDomain(base);', '''  ConfMan.setActiveDomain(base);
  const char* savePath=prisma_save_path();
  ConfMan.set("savepath", savePath, base);
  printf("PRISMA SAVE TARGET %s path=%s\\\\n",base,savePath);''')

# Preserve the detected platform/language instead of forcing Unknown into
# createInstance. This is essential for DOS resource variants and CD games.
s=rep(s,'  ConfMan.set("language", Common::getLanguageCode(language), base);',
      '  ConfMan.removeKey("language", base);')
s=rep(s,'  ConfMan.set("platform", Common::getPlatformCode(platform), base);',
      '  ConfMan.removeKey("platform", base);')
s=rep(s,'  ConfMan.set("gameid", games[chosen].gameId, base);',r'''  const DetectedGame& detected=games[chosen];
  ConfMan.set("gameid", detected.gameId, base);
  if(detected.language!=Common::UNK_LANG)ConfMan.set("language", Common::getLanguageCode(detected.language), base);
  if(detected.platform!=Common::kPlatformUnknown)ConfMan.set("platform", Common::getPlatformCode(detected.platform), base);
  prisma_diag_line(2,"SCUMM LAUNCH id=%s platform=%d lang=%d extra=%.60s",detected.gameId.c_str(),(int)detected.platform,(int)detected.language,detected.extra.c_str());''')
s=rep(s,'  mEngine->createInstance(g_system, &engine);',r'''  engine=nullptr;
  Common::Error created=mEngine->createInstance(g_system, &engine);
  prisma_diag_line(2,"SCUMM CREATE rc=%d instance=%d detail=%.96s",(int)created.getCode(),!!engine,created.getDesc().c_str());
  if(created.getCode()!=Common::kNoError||!engine)return 20+(int)created.getCode();''')
s=rep(s,'  Common::Error result = engine->run();',r'''  Common::Error result = engine->run();
  prisma_diag_line(2,"SCUMM RUN END rc=%d detail=%.96s",(int)result.getCode(),result.getDesc().c_str());''')
s=rep(s,r'    if(!found){printf("SC024 SD GAME NO LONGER AVAILABLE\n");return 7;}',
      '    if(!found){prisma_diag_line(2,"SCUMM REDETECT FAILED id=%s path=%.120s",prisma_selected_id(),dir);return 7;}')
p.write_text(s)
p=src/"native/components/common/fs.h";s=p.read_text()
s=rep(s,'\tFSNode(AbstractFSNode *realNode);\n\npublic:',r'''	FSNode(AbstractFSNode *realNode);

public:
    static FSNode prismaFromBackend(AbstractFSNode* node){return FSNode(node);}''')
p.write_text(s)
# SD games still use the internal save volume, isolated by target prefix.
# If the internal games volume is unavailable, SD remains usable.
p=src/"native/components/backends/platform/esp32/osystem-sdcard.cpp";s=p.read_text()
s=rep(s,'static bool mounted=false,savesMounted=false;','extern "C" bool prisma_game_from_sd();\nstatic bool mounted=false,savesMounted=false;')
s=rep(s,'    if(mounted)return true;','    if(mounted)return true;')
s=rep(s,'mounted=err==ESP_OK;if(mounted)mountSaves();return mounted;','mounted=err==ESP_OK;mountSaves();return mounted||prisma_game_from_sd();')
s=rep(s,'extern "C" bool prisma_save_ready(){return savesMounted;}','extern "C" bool prisma_sd_save_ready();\nextern "C" bool prisma_save_ready(){return prisma_sd_save_ready()||savesMounted;}')
p.write_text(s)
# Guard against any detector variant that requests more than our current buffer.
p=src/"native/components/backends/platform/esp32/osystem_gfx.cpp";s=p.read_text()
s=rep(s,'void OSystem_Esp32::initSize(uint width, uint height, const Graphics::PixelFormat *format) {',
'''extern "C" void prisma_diag_line(int,const char*,...);
void OSystem_Esp32::initSize(uint width, uint height, const Graphics::PixelFormat *format) {
    if(!width||!height||width>320||height>240||(format&&format->bytesPerPixel!=1)){
        prisma_diag_line(2,"SCUMM UNSUPPORTED RESOLUTION %u x %u bpp=%u",width,height,format?format->bytesPerPixel:1);abort();
    }''')
p.write_text(s)
print("SC024: SD SPI 42/47/41/48, FAT folder catalog, fixed flash entry, separate internal save targets, low-res guard; no formatting")
