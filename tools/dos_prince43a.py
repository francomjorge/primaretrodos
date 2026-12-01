#!/usr/bin/env python3
"""4.3A Prince-only cheat panel and independent multi-touch keyboard make/break."""
from pathlib import Path
import sys,hashlib
src=Path(sys.argv[1])/"src";p=src/"dos_runtime.cpp";s=p.read_text();original=s
m=src/"main.cpp";main=m.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a))
 s=s.replace(a,b,1)
def mr(a,b):
 global main
 assert main.count(a)==1,(a[:120],main.count(a))
 main=main.replace(a,b,1)
rep('{"carmen","prince","street","wolf"}','{"carmen","prince megahit","street","wolf"}')
# DOS BIOS buffer has 15 usable words, command 14 chars + Enter fits exactly.
rep(" if(c=='\\r')return 0x1c;"," if(c=='\\r')return 0x1c;\n if(c==' ')return 57;")
rep('p==1||p==4||p==10?280:', 'p==1||p==4||p==10||p==11?280:')
rep('mode>10||!vm||(mode>=7&&mode<=9&&activeGame!=1)||(mode==10&&activeGame!=0)', 'mode>11||!vm||(mode>=7&&mode<=9&&activeGame!=1)||(mode==10&&activeGame!=0)||(mode==11&&activeGame!=2)')
rep('static void drawPanel(bool full){',r'''static const PanelKey princePad[]={
 {{"^",72},75,0,75,60},{{"<",75},0,60,75,60},{{"v",80},75,60,75,60},{{">",77},150,60,75,60},
 {{"SHIFT",42},235,0,115,120},{{"TRUCOS",232},350,0,130,60},{{"ESC",1},350,60,65,60},{{"ENTER",28},415,60,65,60}
};
struct PrinceCheat{const char *label;uint8_t scan,modifier;};
static const PrinceCheat princeCheats[]={
 {"SUBIR NIVEL",38,42},{"CURAR",31,42},{"MAS VIDA",20,42},{"MATAR ENEMIGO",37,0},
 {"CAIDA LENTA",17,42},{"REVIVIR",19,0},{"MAS TIEMPO",13,42},{"MENOS TIEMPO",12,0},
 {"REINICIAR NIVEL",30,29},{"INVERTIR",23,42}
};
static void drawPanel(bool full){''')
rep(' if(m==10&&activeGame==0)drawCarmenCodes(top);',r''' if(activeGame==2&&m==0){cell({"PAD",244},0,top,240,48);cell({"TRUCOS",232},240,top,240,48);}
 else if(activeGame==2&&m==2){for(const auto &k:princePad)cell(k.key,k.x,top+k.y,k.w,k.h);}
 else if(activeGame==2&&m==11){
   for(unsigned i=0;i<10;++i)cell({princeCheats[i].label,uint8_t(210+i)},(i%2)*240,top+(i/2)*32,240,32);
   cell({"VOLVER AL PAD",244},0,top+160,480,40);
 }
 else if(m==10&&activeGame==0)drawCarmenCodes(top);''')
rep(' y-=top;\n if(m==10',r''' y-=top;
 if(activeGame==2&&m==0)return x<240?244:232;
 if(activeGame==2&&m==2){for(const auto &k:princePad)if(x>=k.x&&x<k.x+k.w&&y>=k.y&&y<k.y+k.h)return k.key.scan;return 0;}
 if(activeGame==2&&m==11)return y>=160?244:210+(y/32)*2+x/240;
 if(m==10''')
# Dedicated input path, never uses global one-key held variable.
rep('void dos_touch_game(unsigned n,int x,int y){',r'''static uint16_t princeHeld=0;
static uint32_t princeCheatUntil=0;
static uint8_t princeCheatScan=0,princeCheatMod=0;
static constexpr uint8_t princeScans[]={72,75,80,77,42,1,28};
static void princeKeys(uint16_t next){
 if(next==princeHeld||vm->input.freeSlots()<16)return;
 for(unsigned i=0;i<7;++i)if((princeHeld&(1<<i))&&!(next&(1<<i)))vm->input.handleKeyUp(princeScans[i]);
 // Modifier make before direction make.
 if((next&16)&&!(princeHeld&16))vm->input.handleKeyDown(42);
 for(unsigned i=0;i<7;++i)if(i!=4&&(next&(1<<i))&&!(princeHeld&(1<<i)))vm->input.handleKeyDown(princeScans[i]);
 princeHeld=next;vm->input.tick();
}
static void princeCheatTick(){
 if(princeCheatUntil&&int32_t(millis()-princeCheatUntil)>=0&&vm->input.freeSlots()>=4){
   vm->input.handleKeyUp(princeCheatScan);if(princeCheatMod)vm->input.handleKeyUp(princeCheatMod);
   princeCheatUntil=0;vm->input.tick();
 }
}
bool dos_prince_touch(unsigned n,int x,int y,int x2,int y2){
 static uint8_t tap=0;static bool blocked=false;
 if(!vm||activeGame!=2||launcher||bootPhase||loadingGame){tap=0;blocked=false;return false;}
 if(n>=3){princeKeys(0);blocked=true;tap=0;return false;}
 if(blocked){if(!n)blocked=false;return true;}
 if(pendingPanel!=255||princeCheatUntil){princeKeys(0);tap=0;return true;}
 uint8_t mode=__atomic_load_n(&panelMode,__ATOMIC_RELAXED);
 if(mode!=0&&mode!=2&&mode!=11){setPanel(2);return true;}
 if(n){
   uint8_t a=hitPanel(x,y),b=n>=2?hitPanel(x2,y2):0;
   uint16_t next=0;
   if(mode==2){for(unsigned i=0;i<7;++i)if(a==princeScans[i]||b==princeScans[i])next|=1<<i;}
   // Opposite directions neutral; diagonal and Shift combinations retained.
   if((next&10)==10)next&=~10;
   if((next&5)==5)next&=~5;
   princeKeys(next);
   if(n==1&&!next&&a>=210)tap=a;else if(n>=2||next)tap=0;
 }else{
   princeKeys(0);uint8_t k=tap;tap=0;
   if(k==244)setPanel(2);
   else if(k==232)setPanel(11);
   else if(mode==11&&k>=210&&k<220&&vm->input.freeSlots()>=16){
     auto c=princeCheats[k-210];princeCheatScan=c.scan;princeCheatMod=c.modifier;
     if(c.modifier)vm->input.handleKeyDown(c.modifier);
     vm->input.handleKeyDown(c.scan);vm->input.tick();princeCheatUntil=millis()+180;
     Serial.printf("DOS PRINCE CHEAT scan=%u modifier=%u\n",c.scan,c.modifier);
   }
 }
 return true;
}
void dos_touch_game(unsigned n,int x,int y){''')
rep('  uiKeyTick();streetVgaTick();','  uiKeyTick();streetVgaTick();princeCheatTick();')
# Multi-touch samples preserve second contact in both async and sync paths.
mr('struct DosTouchSample {uint8_t n;Point p;bool rightPair;uint32_t at;};','struct DosTouchSample {uint8_t n;Point p;bool rightPair;uint32_t at;Point second;};\nbool dos_prince_touch(unsigned,int,int,int,int);')
mr('DosTouchSample sample{npoints,npoints?points[0]:Point{},npoints>=2&&points[0].x>=240&&points[1].x>=240,millis()};','DosTouchSample sample{npoints,npoints?points[0]:Point{},npoints>=2&&points[0].x>=240&&points[1].x>=240,millis(),npoints>=2?points[1]:Point{}};')
mr('sample.rightPair!=previous.rightPair||millis()-sentAt>=40','sample.rightPair!=previous.rightPair||sample.second.x!=previous.second.x||sample.second.y!=previous.second.y||millis()-sentAt>=40')
mr('dosTouchCurrent={npoints,npoints?points[0]:Point{},npoints>=2&&points[0].x>=240&&points[1].x>=240,millis()};','dosTouchCurrent={npoints,npoints?points[0]:Point{},npoints>=2&&points[0].x>=240&&points[1].x>=240,millis(),npoints>=2?points[1]:Point{}};')
# Keep three-finger or existing exit gesture handling separate; two fingers are
# exclusively gameplay in Prince.
mr('    if(npoints>=2){\n      if(!gesture)', '    if(!gesture&&dos_prince_touch(npoints,dosTouchCurrent.p.x,dosTouchCurrent.p.y,dosTouchCurrent.second.x,dosTouchCurrent.second.y)){dos_tick();return;}\n    if(npoints>=2){\n      if(!gesture)')
# BIOS command capacity: 14 chars + CR, no wrap overwrite.
assert len("prince megahit")==14
a=original.index("class PrismaVideo final");b=original.index("class FlashROM final",a)
assert original[a:b]==s[s.index("class PrismaVideo final"):s.index("class FlashROM final")]
p.write_text(s);m.write_text(main)
print("4.3A Prince MEGAHIT, dedicated cheats and two-contact PAD, renderer unchanged")
