#!/usr/bin/env python3
"""SC036: vertical paginated lists with swipe and explicit game details.
UI-only: do not edit DOS runtime, SCUMM engine, config or disk adapters."""
from pathlib import Path
import sys,hashlib
src=Path(sys.argv[1])/"src"
p=src/"main.cpp";s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
rep('static void homeUI(){',r'''static bool libraryDetail=false;
static unsigned libraryPage=0;
static constexpr unsigned libraryRows=6;
static void homeUI(){''')
rep('    selected=false;dosProfile=-1;','    selected=false;dosProfile=-1;libraryDetail=false;libraryPage=0;')
# Retain entry dispatch, but no implicit boot merely for opening the DOS library.
# Keep the classic preboot helper available for its original diagnostic identity;
# classic disk is now launched by the JUGAR button like any other entry.
rep('else{drawDosPrepareUI(0);scanDosLibrary(0);if(!prebootClassicIfShared())drawDosCarousel();}',
    'else{drawDosPrepareUI(0);scanDosLibrary(0);drawDosCarousel();}')
# Common list renderer uses current catalog only; no fake game entries.
a=s.index("static void drawDosCarousel(){")
b=s.index("\n}",a)+2
s=s[:a]+r'''static unsigned libraryCount(){return dosProfile>=0?dosCount:sdCount+1;}
static void libraryName(unsigned idx,char* out,size_t cap){
    if(dosProfile>=0){snprintf(out,cap,"%s",dosEntries[idx].name);return;}
    const GameMeta* m=findGameMeta(idx?sdGames[idx-1].id:"monkey");
    if(m)snprintf(out,cap,"%s%s%s",m->title1,m->title2[0]?" ":"",m->title2);
    else snprintf(out,cap,"%s",idx?sdGames[idx-1].folder:"Monkey Island");
}
static void drawLibraryList(){
    selected=true;libraryDetail=false;
    auto& d=ui();const auto& t=RetroUI::themes[0];
    d.fillScreen(BG);
    RetroUI::button(d,12,10,90,44,"HOME",t);
    RetroUI::text(d,114,12,dosProfile>=0?"PRISMA DOS":"SCUMMVM",3,0xffff);
    unsigned count=libraryCount();
    unsigned pages=count?(count+libraryRows-1)/libraryRows:1;
    if(libraryPage>=pages)libraryPage=pages-1;
    char buf[128];snprintf(buf,sizeof(buf),"%u JUEGOS",count);
    RetroUI::text(d,114,42,buf,1,0x9cfa);
    for(unsigned j=0;j<libraryRows&&libraryPage*libraryRows+j<count;j++){
        unsigned i=libraryPage*libraryRows+j;
        int y=70+j*57;
        d.fillRoundRect(12,y,456,51,6,0x2124);
        d.drawRoundRect(12,y,456,51,6,0x366e);
        libraryName(i,buf,sizeof(buf));
        // Split long labels into two readable lines, never draw beyond the arrow.
        size_t len=strlen(buf);
        char line[34];
        unsigned first=len>33?33:len;
        if(len>33){while(first>19&&buf[first]!=' ')--first;if(first==19)first=33;}
        snprintf(line,sizeof(line),"%.*s",int(first),buf);
        RetroUI::text(d,24,y+(len>33?5:17),line,2,0xffff);
        if(len>33){const char* tail=buf+first;while(*tail==' ')++tail;
            snprintf(line,sizeof(line),"%.33s",tail);RetroUI::text(d,24,y+27,line,2,0xffff);}
        RetroUI::text(d,438,y+16,">",2,0x9cfa);
    }
    if(!count){
        RetroUI::center(d,240,220,!sdMounted?"SD NO DISPONIBLE":!dosDirectoryFound?"CARPETA /DOS NO EXISTE":dosArchives?"DESCOMPRIMIR ZIP":"SIN JUEGOS",2,0xfbe0);
    }
    RetroUI::button(d,12,426,100,44,"<",t);
    RetroUI::button(d,368,426,100,44,">",t);
    snprintf(buf,sizeof(buf),"%u/%u",libraryPage+1,pages);
    RetroUI::center(d,240,442,buf,2,0x9cfa);
    showUI();
}
static void drawDosCarousel(){
    drawLibraryList();
}
static void drawDosDetail(){
    if(!dosCount||dosIndex>=dosCount){drawLibraryList();return;}
    selected=true;libraryDetail=true;
    auto& d=ui();const auto& t=RetroUI::themes[0];
    d.fillScreen(BG);RetroUI::button(d,12,10,104,44,"VOLVER",t);
    RetroUI::text(d,132,15,"PRISMA DOS",3,0xffff);
    RetroUI::console(d,138,88,6,0);
    char name[128];libraryName(dosIndex,name,sizeof(name));
    size_t len=strlen(name);
    for(unsigned i=0;i<3&&i*33<len;i++){
      char line[34];snprintf(line,sizeof(line),"%.33s",name+i*33);
      RetroUI::center(d,240,235+i*25,line,2,0xffff);
    }
    RetroUI::center(d,240,325,dosEntries[dosIndex].kind==5?"DOS CLASICO": "DOS",2,0x9cfa);
    RetroUI::button(d,56,382,368,70,"JUGAR",t,true);
    showUI();
}'''+s[b:]
# Native detail: retain artwork/metadata but remove carousel controls and technical labels.
a=s.index("static void drawScummCarousel(){")
b=s.index("\n}",a)+2
old=s[a:b]
old=old.replace("static void drawScummCarousel(){","static void drawScummDetail(){\n    libraryDetail=true;")
old=old.replace('"HOME"','"VOLVER"').replace('12,10,90,44','12,10,104,44').replace('114,10','132,10').replace('114,39','132,39')
import re
old=re.sub(r'^\s*RetroUI::button\(d,(?:6|430),184,44,84,[^\n]+\n','\n',old,flags=re.M)
old=re.sub(r'^\s*RetroUI::center\(d,240,444,[^\n]+\n','\n',old,flags=re.M)
old=old.replace('318,436,150,32','56,436,368,38')
old=old.replace('VGA / 256 COLORES / FLASH','SCUMMVM').replace('SCUMM / DOS / MICROSD','SCUMMVM').replace('RECONOCIDO / NO VALIDADO','')
s=s[:a]+old+'\nstatic void drawScummCarousel(){drawLibraryList();}\n'+s[b:]
# Replace only main-menu gesture dispatch. All runtime input paths stay intact.
a=s.index('else if(selected&&dosProfile>=0)',s.index("void loop(){"))
b=s.index('\n    }',a)
old=s[a:b]
assert 'startDosImage();' in old and 'scumm_start(lcd)' in old,old
s=s[:a]+r'''else if(selected){
          if(hit(p,12,10,104,44)){
              if(libraryDetail)drawLibraryList();else homeUI();
          }else if(!libraryDetail){
              unsigned count=libraryCount();
              if(hit(p,12,426,100,44)&&libraryPage){--libraryPage;drawLibraryList();}
              else if(hit(p,368,426,100,44)&&(libraryPage+1)*libraryRows<count){++libraryPage;drawLibraryList();}
              else if(hit(p,12,70,456,libraryRows*57)){
                  unsigned slot=(p.y-70)/57,index=libraryPage*libraryRows+slot;
                  if(index<count&&(p.y-70)%57<51){
                      if(dosProfile>=0){dosIndex=index;drawDosDetail();}
                      else{catalogIndex=index;drawScummDetail();}
                  }
              }
          }else if(dosProfile>=0){
              if(hit(p,56,382,368,70))startDosImage();
          }else if(hit(p,56,436,368,38)){
              menuCanvas.release();scumm_start(lcd);
          }
      }'''+s[b:]
rep('    if(abs(dy)<36&&abs(dx)<36){',r'''    if(selected&&!libraryDetail&&abs(dy)>=36&&abs(dy)>abs(dx)){
      unsigned count=libraryCount();
      if(dy<0&&(libraryPage+1)*libraryRows<count){++libraryPage;drawLibraryList();}
      else if(dy>0&&libraryPage){--libraryPage;drawLibraryList();}
    }else if(abs(dy)<36&&abs(dx)<36){''')
p.write_text(s.replace("SC035","SC036"))
p=src/"retro_ui.h";p.write_text(p.read_text().replace("SC035","SC036"))
print("SC036: vertical lists, six games per page, swipe and arrows, game detail, explicit play")
