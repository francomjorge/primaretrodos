#!/usr/bin/env python3
"""4.1D: Carmen shared PAD, Street Rod absolute touch and bounded VGA auto-selection."""
from pathlib import Path
import hashlib,sys
src=Path(sys.argv[1])/"src";p=src/"dos_runtime.cpp"
s=p.read_text();original=s
protected=[src/n for n in ("main.cpp","nes_core.c","nes_core.h","scumm_clean.cpp","game_video.h","async_video.h")]
protected+=list((src/"native").rglob("*.cpp"))
protected+=list((src.parent/".pio/libdeps/esp32-4848s040-combined").rglob("Video.cpp"))
protected+=list((src.parent/".pio/libdeps/esp32-4848s040-combined").rglob("CPU.cpp"))
hashes={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in protected}
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:120],s.count(a))
    s=s.replace(a,b,1)
rep('static const OverlayKey carmenToolbar[5]={{"TEXTO",250},{"SHIFT",240},{"ESC",1},{"ENTER",28},{"MENU",251}};',
    'static const OverlayKey carmenToolbar[5]={{"TEXTO",250},{"PAD",244},{"ESC",1},{"ENTER",28},{"MENU",251}};')
rep('static const OverlayKey carmenMenu[3]={{"TEXTO",250},{"VOLVER",243},{"SALIR",252}};',
    'static const OverlayKey carmenMenu[4]={{"TEXTO",250},{"PAD",244},{"VOLVER",243},{"SALIR",252}};')
rep(' if(activeGame==0&&mode==2)mode=4;','')
rep('for(int c=0;c<3;c++)cell(carmenMenu[c],c*160,top,160,48);','for(int c=0;c<4;c++)cell(carmenMenu[c],c*120,top,120,48);')
rep('activeGame==0?carmenMenu[x/160].scan:gameMenu[x/120].scan','activeGame==0?carmenMenu[x/120].scan:gameMenu[x/120].scan')
# The original absolute adapter uses the current viewport and INT33 ranges.
# Street Rod previously followed the relative mouse branch for every gesture.
rep('const bool absolute=activeGame>=0&&activeGame<2;',
    'const bool street=activeGame==3;\n const bool absolute=(activeGame>=0&&activeGame<2)||street;')
rep('}else if(finger&&!panelTouch&&!moved&&!drag&&n==0&&millis()-started<350){',
    '}else if(finger&&!panelTouch&&!moved&&!drag&&n==0&&(street||millis()-started<350)){')
rep(' if(absolute){\n   // Follow touch using the existing absolute-position request.',
    ''' if(street){
   // Position in the current game viewport, never use raw screen deltas.
   // A stationary tap is clicked only after the guest position call returns.
   if(abs(x-px)+abs(y-py)>=3&&queueDirect(x,y,false)){px=x;py=y;}
   return;
 }
 if(absolute){
   // Follow touch using the existing absolute-position request.''')
# Track the requested coordinates for the in-flight click (later touches can
# update directX/Y). Log only clicks, and do not synthesize a click on timeout.
rep('static uint16_t directX=0,directY=0;',
    'static uint16_t directX=0,directY=0,streetFlightX=0,streetFlightY=0;')
rep('if(directFlightClick){dos_mouse(0,0,true);directRelease=millis()+150;',
    'if(directFlightClick){if(activeGame==3)Serial.printf("DOS STREET TOUCH positioned nx=%u ny=%u applied=%u\\n",streetFlightX,streetFlightY,vm->cpu.prismaMouseApplied);dos_mouse(0,0,true);directRelease=millis()+150;')
rep('    directAt=0;directFlightClick=false;vm->cpu.prismaMousePending=false;++directTimeouts;',
    '    if(activeGame==3&&directFlightClick)Serial.println("DOS STREET TOUCH timeout: click suppressed");\n    directAt=0;directFlightClick=false;vm->cpu.prismaMousePending=false;++directTimeouts;')
rep('    vm->cpu.prismaMouseX=directX;vm->cpu.prismaMouseY=directY;directBefore=vm->cpu.prismaMouseApplied;',
    '    vm->cpu.prismaMouseX=directX;vm->cpu.prismaMouseY=directY;directBefore=vm->cpu.prismaMouseApplied;\n    if(activeGame==3){streetFlightX=directX;streetFlightY=directY;}')
# Replace the previous BIOS-only injection with a physical key first.
# Recognition remains restricted to the actual Street Rod video menu.
rep('static bool streetVgaSelected=false;',r'''static bool streetVgaSelected=false,streetVgaKeyDown=false;
static uint8_t streetVgaAttempts=0;
static uint32_t streetVgaAt=0;
static void streetNormalize(const char* input,char* out){
 while(*input){
   unsigned char c=*input++;
   if(c>='a'&&c<='z')c-=32;
   if((c>='A'&&c<='Z')||(c>='0'&&c<='9'))*out++=char(c);
 }
 *out=0;
}
static void streetVgaTick(){
 if(streetVgaKeyDown&&uint32_t(millis()-streetVgaAt)>=150){
   vm->input.handleKeyUp(4);vm->input.tick();streetVgaKeyDown=false;
 }
 if(activeGame==3&&streetVgaAttempts){
   unsigned mode=vm->memory.readByte(0x449)&0x7f;
   if(mode>3&&mode!=7&&!streetVgaSelected){
     streetVgaSelected=true;Serial.printf("DOS STREET VGA selected bios=%02x attempts=%u\n",mode,streetVgaAttempts);
   }
 }
}''')
rep('if(activeGame==3){streetTitle|=strstr(line,"STREET ROD II: Video Options")!=nullptr;streetVga|=strstr(line,"Recommended mode: #3 - VGA")!=nullptr;}',
    'if(activeGame==3){char normalized[81];streetNormalize(line,normalized);streetTitle|=strstr(normalized,"STREETRODIIVIDEOOPTIONS")!=nullptr;streetVga|=strstr(normalized,"RECOMMENDEDMODE3VGA")!=nullptr||!strncmp(normalized,"3VGA",4);}')
rep(''' if(activeGame==3&&!streetVgaSelected&&streetTitle&&streetVga&&textCount==0){
   if(textChar('3')){streetVgaSelected=true;Serial.println("DOS STREET VGA auto: confirmed menu -> key 3");}
 }''',r''' if(activeGame==3&&!streetVgaSelected&&streetTitle&&streetVga&&textCount==0&&!held&&vm->input.freeSlots()>=16){
   const uint32_t now=millis();
   if(!streetVgaAttempts){
     // Physical make/break works for programs that do not consume BIOS keys.
     streetVgaAttempts=1;streetVgaAt=now;streetVgaKeyDown=true;
     vm->input.handleKeyDown(4);vm->input.tick();
     Serial.println("DOS STREET VGA auto: confirmed menu -> physical key 3");
   }else if(streetVgaAttempts==1&&!streetVgaKeyDown&&now-streetVgaAt>=2500){
     // Only retry if this exact menu is still visible; never type in gameplay.
     if(textChar('3')){streetVgaAttempts=2;Serial.println("DOS STREET VGA auto: menu still visible -> BIOS key 3");}
   }
 }''')
rep('activeGame=choice==0?0:choice+1;streetVgaSelected=false;clearText();',
    'activeGame=choice==0?0:choice+1;streetVgaSelected=streetVgaKeyDown=false;streetVgaAttempts=0;streetVgaAt=0;clearText();')
rep('  uiKeyTick();\n  if(!launcher)', '  uiKeyTick();streetVgaTick();\n  if(!launcher)')
# Verify the original render path was not modified.
a=original.index("class PrismaVideo final");b=original.index("bool prismaFusedVga(",a)
assert original[a:b]==s[s.index("class PrismaVideo final"):s.index("bool prismaFusedVga(")]
p.write_text(s)
for f,d in hashes.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==d,f
print("4.1D Carmen PAD restored, Street Rod absolute touch and guarded physical VGA selection; renderer and CPU unchanged")
