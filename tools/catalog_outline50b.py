#!/usr/bin/env python3
"""5.0B: shared outline catalog chrome; preserve 5.0A loader and game runtimes."""
from pathlib import Path
import sys
src=Path(sys.argv[1])/"src"
def rep(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
def replace_fn(s,signature,new):
    a=s.index(signature);start=s.index("{",a);depth=1;j=start+1
    while depth:
        if s[j]=="{":depth+=1
        if s[j]=="}":depth-=1
        j+=1
    return s[:a]+new+s[j:]
p=src/"prisma_catalog.h";s=p.read_text()
s=rep(s,"struct Decode {",r'''static constexpr uint16_t DOS_ACCENT=0x5e9e,SCUMM_ACCENT=0x87e9,NES_ACCENT=0xfd06;
static constexpr uint16_t BG=0x0842;
static void button(Arduino_GFX& d,int x,int y,int w,int h,const String& text,uint16_t accent,bool enabled=true){
 uint16_t color=enabled?accent:0x4208;
 d.drawRoundRect(x,y,w,h,6,color);
 d.setTextColor(color);d.setTextSize(2);
 d.setCursor(x+(w-int(text.length())*12)/2,y+(h-16)/2);d.print(text);
}
static void frame(Arduino_GFX& d,uint16_t accent){
 d.fillRoundRect(56,70,368,354,8,0x2124);
 d.drawRoundRect(56,70,368,354,8,accent);
}
static void header(Arduino_GFX& d,const char* title,const String& subtitle,uint16_t accent,bool detail){
 d.fillScreen(BG);button(d,12,10,90,44,detail?"LISTA":"HOME",accent);
 d.setTextColor(0xffff);d.setTextSize(3);d.setCursor(114,10);d.print(title);
 d.setTextColor(0x9cfa);d.setTextSize(1);d.setCursor(114,39);d.print(subtitle);
}
struct Decode {''')
a=s.index(' title=ascii(title);description=ascii(description);')
b=s.index(' Serial.printf("CATALOG',a)
s=s[:a]+r''' // ScummVM detail is deliberately metadata-only, including when a JSON
 // file supplies a description. Retain the actual title and release year.
 const bool scumm=!strcmp(category,"SCUMMVM");
 if(scumm){genre="Aventura grafica";description="";}
 title=ascii(title);title.trim();description=ascii(description);description.trim();
 String first=take(title,29);
 center(d,first,title.length()?330:340,2,0xffff);
 if(title.length())center(d,take(title,29),352,2,0xffff);
 String meta=year+(year.length()&&genre.length()?" / ":"")+genre;
 center(d,meta,description.length()?376:382,2,0xc618);
 if(description.length()){
   center(d,take(description,58),399,1,0xffff);
   center(d,take(description,58),411,1,0xffff);
 }
'''+s[b:]
p.write_text(s)
# DOS reference layout. Same positions and hitboxes; no gameplay controls touched.
p=src/"dos_runtime.cpp";s=p.read_text()
s=replace_fn(s,"static void dosButton(",r'''static void dosButton(int x,int y,int w,int h,const char* name){
 PrismaCatalog::button(*dosLcd,x,y,w,h,name,PrismaCatalog::DOS_ACCENT);
}''')
a=s.index("static void drawDosCarousel(){");b=s.index("static void openLauncher(){",a);part=s[a:b]
part=rep(part,''' int i=menuGame;dosLcd->fillScreen(0x0842);
 dosButton(12,10,90,44,dosDetail?"LISTA":"HOME");
 dosLcd->setTextColor(0xffff);dosLcd->setTextSize(3);dosLcd->setCursor(114,10);dosLcd->print("XT / 286");
 dosLcd->setTextSize(1);dosLcd->setCursor(114,39);dosLcd->print("4 JUEGOS / FLASH");''',''' int i=menuGame;PrismaCatalog::header(*dosLcd,"XT / 286","4 JUEGOS / FLASH",PrismaCatalog::DOS_ACCENT,dosDetail);''')
part=rep(part,'  dosLcd->fillRoundRect(56,70,368,344,8,0x2124);dosLcd->drawRoundRect(56,70,368,344,8,0x5e9e);','  PrismaCatalog::frame(*dosLcd,PrismaCatalog::DOS_ACCENT);')
s=s[:a]+part+s[b:];p.write_text(s)
# NES: same header/frame/footer outline, preserve FULL and selection hitboxes.
p=src/"main.cpp";s=p.read_text()
a=s.index("static void nesList(");b=s.index("#endif",s.index("static void nesCards(",a));part=s[a:b]
part=rep(part,''' d.fillScreen(0x0842);RetroUI::button(d,12,10,90,44,"HOME",t);
 RetroUI::text(d,114,10,"PRISMA NES",3,0xffff);
 RetroUI::text(d,114,39,String(paths.size())+" CARTUCHOS",1,t.muted);''',''' PrismaCatalog::header(d,"PRISMA NES",String(paths.size())+" CARTUCHOS",PrismaCatalog::NES_ACCENT,false);''')
part=rep(part,''' d.fillScreen(0x0842);RetroUI::button(d,12,10,90,44,"VOLVER",t);
 RetroUI::text(d,114,10,"PRISMA NES",3,0xffff);
 RetroUI::text(d,114,39,String(paths.size())+" JUEGOS",1,t.muted);''',''' PrismaCatalog::header(d,"PRISMA NES",String(paths.size())+" JUEGOS",PrismaCatalog::NES_ACCENT,true);''')
part=rep(part,' d.fillRoundRect(56,70,368,344,8,0x2124);d.drawRoundRect(56,70,368,344,8,0x5e9e);\n PrismaCatalog::card(d,"NES",id.c_str(),n,"","NES");',r''' PrismaCatalog::frame(d,PrismaCatalog::NES_ACCENT);
 String year="",genre="NES";
 if(id=="mario"){year="1985";genre="Plataformas";}
 else if(id=="mario3"){year="1988";genre="Plataformas";}
 else if(id=="tetris"){year="1989";genre="Puzle";}
 else if(id=="64in1")genre="Multicartucho";
 PrismaCatalog::card(d,"NES",id.c_str(),n,year,genre);''')
part=rep(part,''' for(int side=0;side<2;side++){int x=side?430:6;bool enabled=side?page+1<paths.size():page>0;uint16_t ink=enabled?0xffff:0x4208;
 d.fillRoundRect(x,184,44,84,6,enabled?0x39a7:0x18c3);d.drawRoundRect(x,184,44,84,6,ink);RetroUI::text(d,x+10,211,side?">":"<",4,ink);}''',''' for(int side=0;side<2;side++)PrismaCatalog::button(d,side?430:6,184,44,84,side?">":"<",PrismaCatalog::NES_ACCENT,side?page+1<paths.size():page>0);''')
for old,new in [
('RetroUI::button(d,12,436,100,32,"<",t);','PrismaCatalog::button(d,12,436,100,32,"<",PrismaCatalog::NES_ACCENT,page>0);'),
('RetroUI::button(d,368,436,100,32,">",t);','PrismaCatalog::button(d,368,436,100,32,">",PrismaCatalog::NES_ACCENT,(page+1)*nesRows<paths.size());'),
('RetroUI::button(d,12,436,150,32,layoutNames[layoutMode],t);','PrismaCatalog::button(d,12,436,150,32,layoutNames[layoutMode],PrismaCatalog::NES_ACCENT);'),
('RetroUI::button(d,318,436,150,32,"JUGAR",t,true);','PrismaCatalog::button(d,318,436,150,32,"JUGAR",PrismaCatalog::NES_ACCENT);')]:
 part=rep(part,old,new)
part=rep(part,'d.drawRoundRect(16,y,448,58,7,t.edge);','d.drawRoundRect(16,y,448,58,7,PrismaCatalog::NES_ACCENT);')
# Keep error feedback clear of the metadata. It belongs above footer.
part=rep(part,'RetroUI::center(d,240,402,status.substring(0,45),1,0xfbe0);','RetroUI::center(d,240,425,status.substring(0,45),1,0xfbe0);')
s=s[:a]+part+s[b:];p.write_text(s)
# SCUMM: common outline detail; leave list, scan and launch code intact except
# matching outline buttons and restoring actual navigation for existing arrows.
p=src/"scumm_clean.cpp";s=p.read_text()
s=replace_fn(s,"static void drawScummCarousel(){",r'''static void drawScummCarousel(){
 selected=true;
 auto& d=ui();
 PrismaCatalog::header(d,"486",String(sdCount)+" JUEGOS / SD",PrismaCatalog::SCUMM_ACCENT,true);
 PrismaCatalog::frame(d,PrismaCatalog::SCUMM_ACCENT);
 if(catalogIndex&&catalogIndex<=sdCount){
   const GameMeta& m=*findGameMeta(sdGames[catalogIndex-1].id);
   PrismaCatalog::card(d,"SCUMMVM",sdGames[catalogIndex-1].id,String(m.title1)+" "+m.title2,m.year,"Aventura grafica");
 }
 PrismaCatalog::button(d,6,184,44,84,"<",PrismaCatalog::SCUMM_ACCENT,catalogIndex>1);
 PrismaCatalog::button(d,430,184,44,84,">",PrismaCatalog::SCUMM_ACCENT,catalogIndex<sdCount);
 PrismaCatalog::button(d,318,436,150,32,"JUGAR",PrismaCatalog::SCUMM_ACCENT,catalogIndex>0&&catalogIndex<=sdCount);
 RetroUI::center(d,240,444,String(catalogIndex)+"/"+String(sdCount),2,0x9cfa);
 showUI();
}''')
a=s.index("static void scumm_list(){");b=s.index("void clean_scumm_open()",a);part=s[a:b]
start=part.index("    d.fillScreen(BG);");end=part.index("    if(!sdCount)",start)
part=part[:start]+'''    PrismaCatalog::header(d,"486",String(sdCount)+" JUEGOS / SD",PrismaCatalog::SCUMM_ACCENT,false);\n'''+part[end:]
for old,new in [
('d.drawRoundRect(16,y,448,58,7,0x5e9e);','d.drawRoundRect(16,y,448,58,7,PrismaCatalog::SCUMM_ACCENT);'),
('RetroUI::button(d,12,436,100,32,"<",t);','PrismaCatalog::button(d,12,436,100,32,"<",PrismaCatalog::SCUMM_ACCENT,firstRow>0);'),
('RetroUI::button(d,368,436,100,32,">",t);','PrismaCatalog::button(d,368,436,100,32,">",PrismaCatalog::SCUMM_ACCENT,firstRow+5<sdCount);'),
('RetroUI::button(d,166,436,148,32,"ESCANEAR",t);','PrismaCatalog::button(d,166,436,148,32,"ESCANEAR",PrismaCatalog::SCUMM_ACCENT);')]:
 part=rep(part,old,new)
s=s[:a]+part+s[b:]
s=rep(s,'            }else if(catalogIndex&&catalogIndex<=sdCount&&hit(p,318,436,150,32)){', '''            }else if(catalogIndex>1&&hit(p,6,184,44,84)){
                --catalogIndex;firstRow=((catalogIndex-1)/5)*5;drawScummCarousel();
            }else if(catalogIndex<sdCount&&hit(p,430,184,44,84)){
                ++catalogIndex;firstRow=((catalogIndex-1)/5)*5;drawScummCarousel();
            }else if(catalogIndex&&catalogIndex<=sdCount&&hit(p,318,436,150,32)){''')
p.write_text(s)
print("5.0B common outline catalog; SCUMM title/year/genre only; 320x240 capture unchanged; gameplay unchanged")
