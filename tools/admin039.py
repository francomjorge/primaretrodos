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

# One authoritative catalog for the appliance and the web, using the same
# scanner arrays. Keep the raw directory browser independent.
rep('char folder[64],id[24],path[160];','char folder[200],id[24],path[224];')
rep('char path[160];snprintf(path,sizeof(path),"%s/%s",root,n);','char path[224];int len=snprintf(path,sizeof(path),"%s/%s",root,n);if(len<0||len>=int(sizeof(path))){sdSkipped++;prisma_diag_line(2,"SCUMM REJECT path too long %.80s",n);continue;}')
rep('static void scanSCUMMRoot(const char* root){\n    DIR* dir=opendir(root);\n    if(!dir)return;',r'''extern "C" void prisma_diag_line(int,const char*,...);
static void scanSCUMMRoot(const char* root){
    DIR* dir=opendir(root);
    if(!dir){prisma_diag_line(2,"SCUMM SCAN unavailable %s",root);return;}
    prisma_diag_line(2,"SCUMM SCAN root=%s",root);''')
rep("if(n[0]=='.'||!n[0]||strlen(n)>=sizeof(sdGames[0].folder))continue;",r'''if(n[0]=='.'||!n[0])continue;
        if(strlen(n)>=sizeof(sdGames[0].folder)){sdSkipped++;prisma_diag_line(2,"SCUMM REJECT long name %.100s",n);continue;}''')
rep('if(!prisma_detect_sd(path,id,sizeof(id))||!findGameMeta(id)){sdSkipped++;continue;}',
r'''if(!prisma_detect_sd(path,id,sizeof(id))||!findGameMeta(id)){sdSkipped++;prisma_diag_line(2,"SCUMM REJECT unsupported or unrecognized %s",path);continue;}
        prisma_diag_line(2,"SCUMM DETECT id=%s path=%s",id,path);''')
rep('    scanSCUMMRoot("/sd/roms/scummvm");','    scanSCUMMRoot("/sd/roms/scummvm");\n    prisma_diag_line(2,"SCUMM SCAN complete count=%u skipped=%u truncated=%d",sdCount,sdSkipped,sdTruncated);')
# Extend the generated header, not the source template, so the endpoint and
# its scanner changes are shipped atomically by this patch.
header=src/"admin039.h"
h=header.read_text()
anchor='static void adminNetworkStart(){'
assert h.count(anchor)==1
h=h.replace(anchor,r'''static void drawScummCarousel();
static void drawDosCarousel();
static bool adminCatalogDirty=false;
static uint32_t adminCatalogChangedAt=0;
static void adminRefreshCatalogs(){
    int profile=dosProfile;
    char scummPath[224]={},dosName[sizeof(dosEntries[0].name)]={};
    if(catalogIndex>0&&catalogIndex<=sdCount)snprintf(scummPath,sizeof(scummPath),"%s",sdGames[catalogIndex-1].path);
    if(dosCount&&dosIndex<dosCount)snprintf(dosName,sizeof(dosName),"%s",dosEntries[dosIndex].name);
    scanSD();
    if(scummPath[0])for(unsigned i=0;i<sdCount;i++)if(!strcmp(scummPath,sdGames[i].path)){catalogIndex=i+1;break;}
    scanDosLibrary(0);
    if(dosName[0])for(unsigned i=0;i<dosCount;i++)if(!strcmp(dosName,dosEntries[i].name)){dosIndex=i;break;}
    dosProfile=profile;
    adminCatalogDirty=false;
    if(selected&&!adminMode){
        if(profile<0)drawScummCarousel();else drawDosCarousel();
    }
}
static void adminCatalogList(){
    adminRefreshCatalogs();
    adminHttp->sendHeader("Cache-Control","no-store");
    adminHttp->setContentLength(CONTENT_LENGTH_UNKNOWN);
    adminHttp->send(200,"application/json","");
    adminHttp->sendContent("{\"mounted\":"+String(sdMounted?"true":"false")+",\"scummSkipped\":"+String(sdSkipped)+",\"items\":[{\"system\":\"SCUMMVM\",\"name\":\"The Secret of Monkey Island\",\"path\":\"@flash/monkey1\",\"editable\":false}");
    for(unsigned i=0;i<sdCount;i++){
        const auto& g=sdGames[i];
        String item=String(",{\"system\":\"SCUMMVM\",\"name\":")+adminJson(g.folder)+",\"path\":"+adminJson(g.path+3)+",\"id\":"+adminJson(g.id)+",\"editable\":true}";
        adminHttp->sendContent(item);delay(0);
    }
    for(unsigned i=0;i<dosCount;i++){
        const auto& g=dosEntries[i];
        String rel=String(dosRoots[0]+3)+"/"+g.name;
        String item=String(",{\"system\":\"DOS\",\"name\":")+adminJson(g.name)+",\"path\":"+adminJson(rel.c_str())+",\"editable\":"+(g.kind==1?"true":"false")+"}";
        adminHttp->sendContent(item);delay(0);
    }
    adminHttp->sendContent("]}");adminHttp->sendContent("");
}
'''+anchor)
h=h.replace('adminHttp->on("/api/list",HTTP_GET,adminList);','adminHttp->on("/api/list",HTTP_GET,adminList);\n        adminHttp->on("/api/catalog",HTTP_GET,adminCatalogList);',1)
# Rescan after web requests that can change the SD, only when a carousel
# is visible; avoid repeated rescans between files of a batch.
h=h.replace('    if(adminHttp)adminHttp->handleClient();',r'''    if(adminHttp){
      adminHttp->handleClient();
      // The WebServer retains the most recent request. Mark changes in
      // successful write handlers, not in this polling loop.
      if(adminCatalogDirty&&selected&&!adminMode&&!adminUpload&&millis()-adminCatalogChangedAt>2000)adminRefreshCatalogs();
    }''',1)
# Move the dirty marker before the write handlers and instrument success.
h=h.replace('static bool adminCatalogDirty=false;\nstatic uint32_t adminCatalogChangedAt=0;\n','',1)
h=h.replace('static FILE* adminUpload=nullptr;','static bool adminCatalogDirty=false;\nstatic uint32_t adminCatalogChangedAt=0;\nstatic void adminCatalogChanged(){adminCatalogDirty=true;adminCatalogChangedAt=millis();}\nstatic FILE* adminUpload=nullptr;',1)
h=h.replace('adminHttp->send(200,"text/plain","OK");','{adminCatalogChanged();adminHttp->send(200,"text/plain","OK");}')
header.write_text(h)
# Web game picker no longer enumerates raw directories.
a=page.index('async function scan040(){')
b=page.index('async function loadGame040(',a)
page=page[:a]+r'''async function scan040(){
let r=await req('catalog'),data=await r.json(),sel=$('games040'),previous=sel.value;
sel.replaceChildren(new Option('Seleccionar juego...',''));
for(let row of data.items){let o=new Option(row.system+' | '+row.name+(row.path.startsWith('@flash/')?' [FLASH]':''),row.path);o.disabled=!row.editable;sel.add(o)}
if(previous&&Array.from(sel.options).some(o=>o.value===previous&&!o.disabled)){sel.value=previous;}else{$('gameForm040').hidden=true;game040=''}
msg('Catalogo compartido: '+data.items.length+' entradas | SCUMM omitidos: '+data.scummSkipped+(data.mounted?'':' | SD NO MONTADA'));
}
'''+page[b:]
(src/"admin_page039.h").write_text('#pragma once\nstatic const char adminPage039[] PROGMEM = R"PRISMADMIN('+page+')PRISMADMIN";\n')


# Keep only extracted folders in the pending game inventory. Raw ZIP files
# remain available in the file browser; never extract or delete implicitly.
rep('static void scanSCUMMRoot(const char* root){',r'''struct PendingZip039 {char path[224];bool archive;};
static PendingZip039* pendingZip039[2]={};
static unsigned pendingCount039[2]={};
static void pendingRoot039(unsigned system,const char* root){
    if(!pendingZip039[system])return;
    DIR* d=opendir(root);if(!d)return;
    while(auto* e=readdir(d)){
        const char* n=e->d_name;
        if(n[0]=='.'||!n[0])continue;
        const char* ext=strrchr(n,'.');
        bool archive=ext&&!strcasecmp(ext,".zip");
        char path[224];int len=snprintf(path,sizeof(path),"%s/%s",root,n);
        if(len<0||len>=int(sizeof(path))){prisma_diag_line(2,"ZIP REJECT long path %.80s",n);continue;}
        struct stat st;
        if(stat(path,&st)!=0)continue;
        if(system||!S_ISDIR(st.st_mode))continue;
        {
            archive=false;
            bool recognized=false;
            for(unsigned j=0;j<sdCount;j++)if(!strcasecmp(sdGames[j].path,path)||(!strncasecmp(sdGames[j].path,path,strlen(path))&&sdGames[j].path[strlen(path)]=='/')){recognized=true;break;}
            if(recognized)continue;
        }
        if(pendingCount039[system]>=64){prisma_diag_line(2,"CATALOG PENDING LIMIT %s",root);break;}
        auto& item=pendingZip039[system][pendingCount039[system]++];
        snprintf(item.path,sizeof(item.path),"%s",path);item.archive=archive;
        prisma_diag_line(2,"CATALOG PENDING reason=%s path=%s",archive?"NEEDS_EXTRACT":"NOT_RECOGNIZED",path);
        delay(1);
    }
    closedir(d);
}
static void scanPending039(unsigned system){
    pendingCount039[system]=0;
    if(!mountLibrarySD())return;
    if(!pendingZip039[system])pendingZip039[system]=(PendingZip039*)heap_caps_calloc(64,sizeof(PendingZip039),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
    if(!pendingZip039[system]){prisma_diag_line(2,"ZIP INVENTORY no PSRAM");return;}
    if(!system){pendingRoot039(system,"/sd/SCUMMVM");pendingRoot039(system,"/sd/roms/scummvm");}
}
static const char* pendingName039(unsigned system,unsigned i){
    const char* p=pendingZip039[system][i].path;
    const char* n=strrchr(p,'/');return n?n+1:p;
}
static void scanSCUMMRoot(const char* root){''')
rep('static void scanSD(){','static void scanSD(){\n    pendingCount039[0]=0;')
rep('    scanSCUMMRoot("/sd/roms/scummvm");','    scanSCUMMRoot("/sd/roms/scummvm");\n    scanPending039(0);')
rep('static void scanDosLibrary(int profile){','static void scanDosLibrary(int profile){\n    scanPending039(1);')
rep('static unsigned libraryCount(){return dosProfile>=0?dosCount:sdCount+1;}',
    'static unsigned libraryCount(){return dosProfile>=0?dosCount+pendingCount039[1]:sdCount+1+pendingCount039[0];}')
rep('static void libraryName(unsigned idx,char* out,size_t cap){','''static void libraryName(unsigned idx,char* out,size_t cap){
    unsigned system=dosProfile>=0?1:0,ready=system?dosCount:sdCount+1;
    if(idx>=ready&&idx-ready<pendingCount039[system]){snprintf(out,cap,"%s: %s",pendingZip039[system][idx-ready].archive?"ZIP":"NO DET",pendingName039(system,idx-ready));return;}''')
rep('if(dosProfile>=0){dosIndex=index;drawDosDetail();}\n                      else{catalogIndex=index;drawScummDetail();}',
r'''unsigned ready=dosProfile>=0?dosCount:sdCount+1;
                      if(index>=ready){prisma_diag_line(2,"CATALOG SELECT pending %s",pendingName039(dosProfile>=0?1:0,index-ready));}
                      else if(dosProfile>=0){dosIndex=index;drawDosDetail();}
                      else{catalogIndex=index;drawScummDetail();}''')
rep('RetroUI::text(d,438,y+16,">",2,0x9cfa);','RetroUI::text(d,438,y+16,i>=(dosProfile>=0?dosCount:sdCount+1)?"!":">",2,0x9cfa);')
rep('snprintf(buf,sizeof(buf),"%u JUEGOS",count);','snprintf(buf,sizeof(buf),"%u JUEGOS / %u PEND",dosProfile>=0?dosCount:sdCount+1,pendingCount039[dosProfile>=0?1:0]);')
# Use exactly the device title function for the web, with temporary profile
# selection restored before returning. Keep ZIP entries non-executable.
h=header.read_text()
h=h.replace('static void adminCatalogList(){','static void libraryName(unsigned,char*,size_t);\nstatic void adminCatalogList(){',1)
a=h.index('    for(unsigned i=0;i<sdCount;i++){',h.index('static void adminCatalogList(){'))
b=h.index('    adminHttp->sendContent("]}");',a)
h=h[:a]+r'''    int profile=dosProfile;
    for(unsigned system=0;system<2;system++){
        dosProfile=system?0:-1;
        unsigned ready=system?dosCount:sdCount;
        for(unsigned i=0;i<ready;i++){
            char name[128];libraryName(system?i:i+1,name,sizeof(name));
            String rel=system?String(dosRoots[0]+3)+"/"+dosEntries[i].name:String(sdGames[i].path+3);
            String item=String(",{\"system\":")+(system?"\"DOS\"":"\"SCUMMVM\"")+",\"name\":"+adminJson(name)+",\"path\":"+adminJson(rel.c_str())+",\"editable\":"+(!system||dosEntries[i].kind==1?"true":"false")+"}";
            adminHttp->sendContent(item);delay(0);
        }
        for(unsigned i=0;i<pendingCount039[system];i++){
            char name[128];libraryName((system?dosCount:sdCount+1)+i,name,sizeof(name));
            String item=String(",{\"system\":")+(system?"\"DOS\"":"\"SCUMMVM\"")+",\"name\":"+adminJson(name)+",\"path\":"+adminJson(pendingZip039[system][i].path+3)+",\"editable\":false,\"status\":"+(pendingZip039[system][i].archive?"\"NEEDS_EXTRACT\"":"\"NOT_RECOGNIZED\"")+"}";
            adminHttp->sendContent(item);delay(0);
        }
    }
    dosProfile=profile;
'''+h[b:]
header.write_text(h)
page=page.replace("row.path.startsWith('@flash/')?' [FLASH]':''","row.path.startsWith('@flash/')?' [FLASH]':row.status==='NEEDS_EXTRACT'?' [EXTRAER]':row.status==='NOT_RECOGNIZED'?' [REVISAR]':''")
(src/"admin_page039.h").write_text('#pragma once\nstatic const char adminPage039[] PROGMEM = R"PRISMADMIN('+page+')PRISMADMIN";\n')


# A common extraction layout has one additional wrapper directory. Only
# accept a unique native match, and use its actual data directory at launch.
rep('static void scanSCUMMRoot(const char* root){',r'''static bool detectExtracted039(char* path,size_t cap,char* id,unsigned idCap){
    if(prisma_detect_sd(path,id,idCap))return true;
    DIR* d=opendir(path);
    if(!d){prisma_diag_line(2,"SCUMM DETECT opendir failed %s errno=%d",path,errno);return false;}
    char winner[224]={},winnerId[24]={};unsigned matches=0,visited=0;
    bool incomplete=false;
    while(auto* e=readdir(d)){
        if(e->d_name[0]=='.')continue;
        char child[224];int n=snprintf(child,sizeof(child),"%s/%s",path,e->d_name);
        if(n<0||n>=int(sizeof(child)))continue;
        struct stat st;if(stat(child,&st)!=0||!S_ISDIR(st.st_mode))continue;
        if(++visited>32){incomplete=true;break;}
        char detected[24]={};
        if(prisma_detect_sd(child,detected,sizeof(detected))){
            if(++matches==1){snprintf(winner,sizeof(winner),"%s",child);snprintf(winnerId,sizeof(winnerId),"%s",detected);}
            else break;
        }
        delay(1);
    }
    closedir(d);
    if(matches!=1||incomplete){
        prisma_diag_line(2,"SCUMM WRAPPER rejected path=%s matches=%u limit=%d",path,matches,incomplete);return false;
    }
    if(strlen(winner)>=cap||strlen(winnerId)>=idCap)return false;
    prisma_diag_line(2,"SCUMM WRAPPER resolved %s -> %s id=%s",path,winner,winnerId);
    snprintf(path,cap,"%s",winner);snprintf(id,idCap,"%s",winnerId);return true;
}
static void scanSCUMMRoot(const char* root){''')
rep('if(!prisma_detect_sd(path,id,sizeof(id))||!findGameMeta(id))','if(!detectExtracted039(path,sizeof(path),id,sizeof(id))||!findGameMeta(id))')
# Keep full launch path and return code in the existing persistent diagnostic.
rep('    int rc=prisma_scumm_run();',r'''    char launchTarget[256]={},launchPath[256]={};
    prisma_game_choice(launchTarget,launchPath);
    prisma_diag_line(2,"SCUMM START target=%s path=%s id=%s",launchTarget,launchPath,prisma_selected_id());
    int rc=prisma_scumm_run();
    prisma_diag_line(2,"SCUMM RETURN rc=%d target=%s path=%s",rc,launchTarget,launchPath);''')
# Revision polling: refresh web picker only after successful writes, never
# run a detector continuously while the browser is idle.
h=header.read_text()
h=h.replace('static void adminCatalogChanged(){adminCatalogDirty=true;adminCatalogChangedAt=millis();}',
            'static uint32_t adminCatalogRevision=0;\nstatic void adminCatalogChanged(){adminCatalogDirty=true;adminCatalogChangedAt=millis();++adminCatalogRevision;}',1)
h=h.replace('adminHttp->on("/api/catalog",HTTP_GET,adminCatalogList);',
            'adminHttp->on("/api/catalog",HTTP_GET,adminCatalogList);\n        adminHttp->on("/api/catalog/revision",HTTP_GET,[]{adminHttp->sendHeader("Cache-Control","no-store");adminHttp->send(200,"text/plain",String(adminCatalogRevision));});',1)
header.write_text(h)
page=page.replace("async function scan040(){","let catalogRevision039=null;\nasync function scan040(){\ncatalogRevision039=await(await req('catalog/revision')).text();",1)
page=page.replace("async function loadGame040(","setInterval(async()=>{if(busy||$('catalogPanel040').hidden)return;try{let v=await(await req('catalog/revision')).text();if(v!==catalogRevision039)await run(scan040)}catch(e){}},3000);\nasync function loadGame040(",1)
(src/"admin_page039.h").write_text('#pragma once\nstatic const char adminPage039[] PROGMEM = R"PRISMADMIN('+page+')PRISMADMIN";\n')

p.write_text(s.replace("SC038-DOS","SC039-DOS"))
p=src/"retro_ui.h";p.write_text(p.read_text().replace("SC038","SC039"))
print("SC039: Wi-Fi AP and SD web administration only from Home; restart to release resources")
