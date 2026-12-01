#!/usr/bin/env python3
"""4.1E: revert Street Rod absolute regression; exact Carmen World V2.0 reference and DOS write audit."""
from pathlib import Path
import hashlib,sys
src=Path(sys.argv[1])/"src";p=src/"dos_runtime.cpp";s=p.read_text();original=s
protected=[src/n for n in ("main.cpp","nes_core.c","nes_core.h","scumm_clean.cpp","game_video.h","async_video.h")]
protected+=list((src/"native").rglob("*.cpp"))
protected+=list((src.parent/".pio/libdeps/esp32-4848s040-combined").rglob("Video.cpp"))
protected+=list((src.parent/".pio/libdeps/esp32-4848s040-combined").rglob("CPU.cpp"))
hashes={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in protected}
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:120],s.count(a))
    s=s.replace(a,b,1)
# Restore precisely the pre-41D relative touch behavior for Street Rod.
rep('const bool street=activeGame==3;\n const bool absolute=(activeGame>=0&&activeGame<2)||street;',
    'const bool absolute=activeGame>=0&&activeGame<2;')
rep('n==0&&(street||millis()-started<350)', 'n==0&&millis()-started<350')
rep(''' if(street){
   // Position in the current game viewport, never use raw screen deltas.
   // A stationary tap is clicked only after the guest position call returns.
   if(abs(x-px)+abs(y-py)>=3&&queueDirect(x,y,false)){px=x;py=y;}
   return;
 }
''','')
# New reference panel occupies the existing keyboard viewport. No new buffer,
# no automated guest input. Data from CARMEN.EXE supplied by the user:
# World V2.0 Spanish, sha256 ce4386087de32720a3f0d35a83a389a7b8d4cfcf53eec535c5aa88df014298ac.
# Questions at byte 118354; answer strings at byte 119375 (NUL-separated).
rep('p==1||p==4?280:', 'p==1||p==4||p==10?280:')
rep('static const OverlayKey carmenMenu[4]={{"TEXTO",250},{"PAD",244},{"VOLVER",243},{"SALIR",252}};',
    'static const OverlayKey carmenMenu[5]={{"TEXTO",250},{"PAD",244},{"CLAVES",233},{"VOLVER",243},{"SALIR",252}};')
rep('for(int c=0;c<4;c++)cell(carmenMenu[c],c*120,top,120,48);','for(int c=0;c<5;c++)cell(carmenMenu[c],c*96,top,96,48);')
rep('activeGame==0?carmenMenu[x/120].scan:gameMenu[x/120].scan',
    'activeGame==0?carmenMenu[x/96].scan:gameMenu[x/120].scan')
rep('static void drawPanel(bool full){',r'''struct CarmenCode {const char *label;uint8_t ones;};
static const CarmenCode carmenCodes[]={
 {"Antigua y Barbuda: independencia",4},
 {"Ciudad principal mapa p.270",13},
 {"Mauricio: cana de azucar",2},
 {"Indonesia: recursos principales",1},
 {"Pais paginas 110 y 111",14},
 {"Yibuti: mandato presidente",1},
 {"Nicaragua: natalidad",2},
 {"Mar en mapa p.155",6},
 {"Primera ciudad de la tabla",10},
 {"Paises Bajos: rebelion",4},
 {"Qatar: Consejo consultivo",4},
 {"Ciudad principal en mapa",10},
 {"Ecuador: porcentaje indios",2},
 {"Toneladas de trigo",6},
 {"Isla en mapa",6},
 {"Guinea: millones de kWh",3}
};
static unsigned carmenCodePage=0;
static void drawCarmenCodes(int top){
 cell({"<",234},0,top,54,40);
 cell({"VOLVER",251},356,top,124,40);
 cell({">",235},302,top,54,40);
 char title[32];snprintf(title,sizeof(title),"CLAVES %u/4",carmenCodePage+1);
 cell({title,0},54,top,248,40);
 for(unsigned i=0;i<4;++i){
   const auto &c=carmenCodes[carmenCodePage*4+i];
   const int y=top+40+i*40;
   dosLcd->setTextColor(0xffff);dosLcd->setTextSize(1);dosLcd->setCursor(8,y+3);dosLcd->print(c.label);
   char code[16];memset(code,'1',c.ones);code[c.ones]=0;
   dosLcd->setTextSize(2);dosLcd->setTextColor(0x5e9e);dosLcd->setCursor(8,y+15);dosLcd->print(code);
   char n[20];snprintf(n,sizeof(n),"%u UNOS",c.ones);dosLcd->setCursor(344,y+15);dosLcd->print(n);
 }
}
static void drawPanel(bool full){''')
rep(' if(m==1||m==4){unsigned n=0;', ' if(m==10&&activeGame==0)drawCarmenCodes(top);\n else if(m==1||m==4){unsigned n=0;')
rep(' if(mode>9||!vm||(mode>=7&&activeGame!=1))return;',
    ' if(mode>10||!vm||(mode>=7&&mode<=9&&activeGame!=1)||(mode==10&&activeGame!=0))return;')
rep(' y-=top;\n if(m==1||m==4)', ' y-=top;\n if(m==10&&activeGame==0){if(y>=40)return 0;return x<54?234:x>=356?251:x>=302?235:0;}\n if(m==1||m==4)')
rep('     else if(k==250)setPanel(4);', '     else if(k==233&&activeGame==0){carmenCodePage=0;setPanel(10);}\n     else if((k==234||k==235)&&activeGame==0&&__atomic_load_n(&panelMode,__ATOMIC_RELAXED)==10){carmenCodePage=(carmenCodePage+(k==234?3:1))%4;panelRepaint=true;}\n     else if(k==250)setPanel(4);')
# A guest disk write still returns failure, exactly as before, but is
# counted and logged. Avoid log spam: first 8 requests, then powers of two.
rep(' int write(const uint8_t *,unsigned) override {return 0;}',
    r''' int write(const uint8_t *,unsigned count) override {
   static uint32_t attempts=0;
   ++attempts;
   if(attempts<=8||(attempts&(attempts-1))==0)
     Serial.printf("DOS WRITE BLOCKED base=%lu offset=%lu bytes=%u attempts=%lu\n",(unsigned long)base,(unsigned long)pos,count,(unsigned long)attempts);
   return 0;
 }''')
# No changes to renderer or CPU. Exact lookup codes are reference only.
a=original.index("class PrismaVideo final");b=original.index("bool prismaFusedVga(",a)
# FlashDisk lives in that range: compare video class alone.
b=original.index("class FlashROM final",a)
assert original[a:b]==s[s.index("class PrismaVideo final"):s.index("class FlashROM final")]
p.write_text(s)
for f,d in hashes.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==d,f
print("4.1E: Street relative restored, Carmen exact offline code lookup and read-only disk write audit; renderer unchanged")
