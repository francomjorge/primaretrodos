#!/usr/bin/env python3
"""SC040: metadata on both menus, automatic AP until game launch or session disable."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]);src=root/"src";tools=Path(__file__).parent
shutil.copyfile(tools/"catalog040.h",src/"catalog040.h")
p=src/"main.cpp";s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
rep('    RetroUI::button(d,56,418,368,48,"ADMIN SD",RetroUI::themes[0]);','    RetroUI::button(d,12,418,220,48,"ADMIN SD",RetroUI::themes[0]);\n    RetroUI::button(d,248,418,220,48,adminSessionOff()?"WIFI OFF":"WIFI APAGAR",RetroUI::themes[0]);')
rep('          if(hit(p,56,418,368,48))adminStart();','          if(hit(p,12,418,220,48))adminStart();\n          else if(hit(p,248,418,220,48)){adminNetworkStop(true);homeUI();}')
rep('void loop(){\n  if(adminMode){adminTick();return;}','void loop(){\n  if(!dosActive&&!runtimeActive)adminNetworkTick();\n  if(adminMode){adminTick();return;}')
rep('    menuCanvas.release();\n    dosActive=dos_start_image(lcd,path);','    adminNetworkStop(false);\n    menuCanvas.release();\n    dosActive=dos_start_image(lcd,path);')
rep('              menuCanvas.release();scumm_start(lcd);','              adminNetworkStop(false);menuCanvas.release();scumm_start(lcd);')
rep('static unsigned libraryCount(){','#include "catalog040.h"\nstatic unsigned libraryCount(){')
rep('static void libraryName(unsigned idx,char* out,size_t cap){','static void libraryName(unsigned idx,char* out,size_t cap){\n    char folder[240];\n    if(catalogFolder040(idx,folder,sizeof(folder))){auto m=catalogMeta040(folder);if(m.title[0]){snprintf(out,cap,"%s",m.title);return;}}')
rep('    RetroUI::console(d,138,88,6,0);\n    char name[128];','    char folder[240]={};catalogFolder040(dosIndex,folder,sizeof(folder));\n    auto m=catalogMeta040(folder);\n    if(!catalogCover040(d,folder,m))RetroUI::console(d,138,88,6,0);\n    char name[128];')
rep('    RetroUI::center(d,240,325,dosEntries[dosIndex].kind==5?"DOS CLASICO": "DOS",2,0x9cfa);','    char label[80];snprintf(label,sizeof(label),"%.12s %.42s",m.year,m.company);\n    if(m.year[0]||m.company[0])RetroUI::center(d,240,312,label,1,0x9cfa);\n    else RetroUI::center(d,240,312,dosEntries[dosIndex].kind==5?"DOS CLASICO":"DOS",2,0x9cfa);\n    for(unsigned j=0;j<3&&j*60<strlen(m.description);j++){char line[61];snprintf(line,sizeof(line),"%.60s",m.description+j*60);RetroUI::center(d,240,330+j*14,line,1,0xffff);}')
rep('        RetroUI::console(d,138,116,6,0);','        char folder[240]={};catalogFolder040(catalogIndex,folder,sizeof(folder));\n        auto cm=catalogMeta040(folder);\n        if(!catalogCover040(d,folder,cm))RetroUI::console(d,138,116,6,0);')
rep('        RetroUI::center(d,240,246,m.title1,2,0xffff);\n        RetroUI::center(d,240,268,m.title2,2,0xffff);','        if(cm.title[0]){char line[34];snprintf(line,sizeof(line),"%.33s",cm.title);RetroUI::center(d,240,246,line,2,0xffff);if(strlen(cm.title)>33)RetroUI::center(d,240,268,cm.title+33,1,0xffff);}\n        else{RetroUI::center(d,240,246,m.title1,2,0xffff);RetroUI::center(d,240,268,m.title2,2,0xffff);}')
rep('snprintf(meta,sizeof(meta),"%s / %s",m.year,m.maker);','snprintf(meta,sizeof(meta),"%.12s / %.42s",cm.year[0]?cm.year:m.year,cm.company[0]?cm.company:m.maker);')
rep('        RetroUI::center(d,240,320,m.desc1,1,0xffff);\n        RetroUI::center(d,240,336,m.desc2,1,0xffff);','        if(cm.description[0]){for(unsigned j=0;j<3&&j*60<strlen(cm.description);j++){char line[61];snprintf(line,sizeof(line),"%.60s",cm.description+j*60);RetroUI::center(d,240,310+j*14,line,1,0xffff);}}\n        else{RetroUI::center(d,240,320,m.desc1,1,0xffff);RetroUI::center(d,240,336,m.desc2,1,0xffff);}')
p.write_text(s.replace("SC039-DOS","SC041-DOS"))
p=src/"retro_ui.h";p.write_text(p.read_text().replace("SC039","SC041"))
print("SC040: catalog metadata, cover, AP session lifecycle")
