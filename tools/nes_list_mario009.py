#!/usr/bin/env python3
"""NES009: list/detail navigation and exact NES2 compatibility for two supplied Mario carts.
Apply after MOJO008. No Nofrendo, DMA, NES frame loop or SCUMM changes.
"""
from pathlib import Path
import sys
src=Path(sys.argv[1])/"src"
def rep(s,a,b):
    assert s.count(a)==1,(a[:140],s.count(a))
    return s.replace(a,b,1)
p=src/"nes_core.c";s=p.read_text()
a='int nes_core_start(uint8_t *rom,size_t bytes,uint16_t *frame){'
s=rep(s,a,r'''
// Only these verified, simple NES2 headers are representable in legacy iNES.
// Do not touch flash storage: rom points to a writable PSRAM copy.
static int nes_legacy_header(uint8_t *rom,size_t bytes){
    static const uint8_t smb[]={0x4e,0x45,0x53,0x1a,0x02,0x01,0x01,0x08,0,0,0,0,2,0,0,1};
    static const uint8_t smb3[]={0x4e,0x45,0x53,0x1a,0x10,0x10,0x40,0x08,0,0,7,0,1,0,0,1};
    if(bytes<16||memcmp(rom,"NES\x1a",4))return -10;
    if((rom[7]&12)!=8)return 0;
    const bool mario=bytes==40976&&!memcmp(rom,smb,16);
    const bool mario3=bytes==393232&&!memcmp(rom,smb3,16);
    if(!mario&&!mario3)return -10;
    rom[7]&=0xf3;
    memset(rom+8,0,8);
    rom[8]=mario3?1:0;
    rom[9]=mario3?1:0;
    return mario3?3:1;
}
'''+a)
s=rep(s,'  if(bytes<16 || memcmp(rom,"NES\\x1a",4) || (rom[7]&12)==8) return -10;',r'''  const int header=nes_legacy_header(rom,bytes);
  if(header<0)return header;
  if(header)printf("NES NES2 COMPAT mario=%d mapper=%d bytes=%u\n",header,(rom[6]>>4)|(rom[7]&0xf0),(unsigned)bytes);''')
p.write_text(s)
p=src/"main.cpp";s=p.read_text()
# Keep the current cartridge detail art and original load function.
a='static void nesCards(Arduino_GFX& d){'
s=rep(s,a,r'''
static constexpr unsigned nesRows=5;
static void nesList(Arduino_GFX& d){
 const auto&t=RetroUI::themes[1];
 d.fillScreen(0x0842);RetroUI::button(d,12,10,90,44,"HOME",t);
 RetroUI::text(d,114,10,"PRISMA NES",3,0xffff);
 RetroUI::text(d,114,39,String(paths.size())+" CARTUCHOS",1,t.muted);
 if(paths.empty())RetroUI::center(d,240,220,"SIN CARTUCHOS",2,t.muted);
 for(unsigned row=0;row<nesRows;row++){
   size_t i=page*nesRows+row;if(i>=paths.size())break;
   int y=70+row*66;String n=displayName(paths[i]);
   d.fillRoundRect(16,y,448,58,7,t.card);d.drawRoundRect(16,y,448,58,7,t.edge);
   RetroUI::text(d,28,y+7,n.substring(0,30),2,t.ink);
   RetroUI::text(d,28,y+34,String((unsigned)(romSize(paths[i])/1024))+" KiB / NES",1,t.muted);
   RetroUI::text(d,432,y+15,">",2,t.ink);
 }
 RetroUI::button(d,12,436,100,32,"<",t);
 RetroUI::button(d,368,436,100,32,">",t);
 RetroUI::center(d,240,444,String(page+1)+"/"+String((paths.size()+nesRows-1)/nesRows),2,t.muted);
}
'''+a)
# Detail retains original card/preview, arrows, layout and PLAY, but BACK goes to list.
a=s.index('static void nesCards(');b=s.index('#endif',a)
part=s[a:b]
part=rep(part,'RetroUI::button(d,12,10,90,44,"HOME",t);','RetroUI::button(d,12,10,90,44,"VOLVER",t);')
# Preserve a visible launch error rather than returning silently.
part=rep(part,'RetroUI::center(d,240,382,String((unsigned)(romSize(paths[page])/1024))+" KiB / NES",1,t.muted);','''RetroUI::center(d,240,382,String((unsigned)(romSize(paths[page])/1024))+" KiB / NES",1,t.muted);
 if(status.startsWith("Error")||status.startsWith("ROM")||status.startsWith("Sin memoria"))
   RetroUI::center(d,240,402,status.substring(0,45),1,0xfbe0);''')
s=s[:a]+part+s[b:]
s=rep(s,' home=false;detail=false;int sys=systemId();',' home=false;if(!nesMode)detail=false;int sys=systemId();')
s=rep(s,' if(nesMode){nesCards(d);showUI();return;}',' if(nesMode){if(detail)nesCards(d);else nesList(d);showUI();return;}')
# Generic fixSelection uses one item/page in original NES; do not run it for list.
s=rep(s,' fixSelection();\n#ifdef PRISMA_COMBINED\n if(nesMode){if(detail)nesCards(d);else nesList(d);showUI();return;}\n#endif','''#ifdef PRISMA_COMBINED
 if(nesMode){if(detail)nesCards(d);else nesList(d);showUI();return;}
#endif
 fixSelection();''')
s=rep(s,'else if(nesMode&&abs(dx)>55&&abs(dx)>abs(dy)){','else if(nesMode&&detail&&abs(dx)>55&&abs(dx)>abs(dy)){')
# Add list vertical swipes without modifying the GB branch.
a='      else if(abs(dy)>55&&abs(dy)>abs(dx)'
s=rep(s,a,r'''      else if(nesMode&&!detail&&abs(dy)>55&&abs(dy)>abs(dx)){
        size_t old=page;if(dy<0&&(page+1)*nesRows<paths.size())page++;else if(dy>0&&page)page--;
        if(old!=page)menu();
      }
'''+a)
a='''        if(nesMode){
          if(hit(p,12,10,90,44))homeUI();'''
s=rep(s,a,r'''        if(nesMode){
          if(!detail){
            if(hit(p,12,10,90,44))homeUI();
            else if(hit(p,12,436,100,32)){if(page){page--;menu();}}
            else if(hit(p,368,436,100,32)){if((page+1)*nesRows<paths.size()){page++;menu();}}
            else if(p.x>=16&&p.x<464&&p.y>=70&&p.y<400&&(p.y-70)%66<58){
              size_t i=page*nesRows+(p.y-70)/66;
              if(i<paths.size()){page=selected=i;detail=true;status="";menu();}
            }
          }
          else if(hit(p,12,10,90,44)){page/=nesRows;detail=false;status="";menu();}''')
# Leave intentional reboot-on-exit path intact; scan resets page and selected.
s=rep(s,' paths.clear();page=0;selected=0;',' paths.clear();page=0;selected=0;detail=false;')
s=rep(s,' if(err){releaseGame();status="Error core: "+String(err);return false;}',''' if(err){Serial.printf("NES LOAD ERROR title=%s rc=%d bytes=%u\\n",p.c_str(),err,(unsigned)bytes);releaseGame();status="Error core: "+String(err);return false;}''')
p.write_text(s)
print("NES009: five-row selector -> original detail -> play; exact two NES2 headers accepted in RAM only")
