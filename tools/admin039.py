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

p.write_text(s.replace("SC038-DOS","SC039-DOS"))
p=src/"retro_ui.h";p.write_text(p.read_text().replace("SC038","SC039"))
print("SC039: Wi-Fi AP and SD web administration only from Home; restart to release resources")
