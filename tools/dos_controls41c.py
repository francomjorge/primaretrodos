#!/usr/bin/env python3
"""4.1C: shared DOS keyboard and directional pad; preserve 4.1B raster and CPU."""
from pathlib import Path
import hashlib,re,sys
src=Path(sys.argv[1])/"src"
p=src/"dos_runtime.cpp";s=p.read_text();original=s
protected=[src/n for n in ("main.cpp","nes_core.c","nes_core.h","scumm_clean.cpp","game_video.h","async_video.h")]
protected+=list((src/"native").rglob("*.cpp"))
protected+=list((src.parent/".pio/libdeps/esp32-4848s040-combined").rglob("Video.cpp"))
protected+=list((src.parent/".pio/libdeps/esp32-4848s040-combined").rglob("CPU.cpp"))
hashes={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in protected}
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:120],s.count(a))
    s=s.replace(a,b,1)
def table(name,body):
    global s
    a=s.index("static const PanelKey "+name+"[]={")
    b=s.index("\n};",a)+3
    s=s[:a]+"static const PanelKey "+name+"[]={\n"+body+"\n};"+s[b:]
table("keyboard",r''' PK("1",2,0,0,36,40),PK("2",3,36,0,36,40),PK("3",4,72,0,36,40),PK("4",5,108,0,36,40),PK("5",6,144,0,36,40),PK("6",7,180,0,36,40),PK("7",8,216,0,36,40),PK("8",9,252,0,36,40),PK("9",10,288,0,36,40),PK("0",11,324,0,36,40),PK("BORRAR",14,360,0,120,40),
 PK("Q",16,0,40,36,40),PK("W",17,36,40,36,40),PK("E",18,72,40,36,40),PK("R",19,108,40,36,40),PK("T",20,144,40,36,40),PK("Y",21,180,40,36,40),PK("U",22,216,40,36,40),PK("I",23,252,40,36,40),PK("O",24,288,40,36,40),PK("P",25,324,40,36,40),
 PK("A",30,0,80,40,40),PK("S",31,40,80,40,40),PK("D",32,80,80,40,40),PK("F",33,120,80,40,40),PK("G",34,160,80,40,40),PK("H",35,200,80,40,40),PK("J",36,240,80,40,40),PK("K",37,280,80,40,40),PK("L",38,320,80,40,40),PK("ENTER",28,360,40,120,80),
 PK("SHIFT",240,0,120,76,40),PK("Z",44,76,120,44,40),PK("X",45,120,120,44,40),PK("C",46,164,120,44,40),PK("V",47,208,120,44,40),PK("B",48,252,120,44,40),PK("N",49,296,120,44,40),PK("M",50,340,120,44,40),PK(",",51,384,120,48,40),PK(".",52,432,120,48,40),
 PK("CTRL",241,0,160,60,40),PK("ALT",242,60,160,60,40),PK("ESPACIO",57,120,160,156,40),PK("ESC",1,276,160,60,40),PK("OCULTAR",243,336,160,72,40),PK("MENU",251,408,160,72,40)''')
table("pad",r''' PK("^",72,60,0,60,60),PK("<",75,0,60,60,60),PK("v",80,60,60,60,60),PK(">",77,120,60,60,60),
 PK("SHIFT",240,180,0,100,40),PK("CTRL",241,280,0,100,40),PK("ALT",242,380,0,100,40),
 PK("ENTER",28,180,40,100,40),PK("ESC",1,280,40,100,40),PK("ESPACIO",57,380,40,100,40),
 PK("TEXTO",248,180,80,100,40),PK("OCULTAR",243,280,80,100,40),PK("MENU",251,380,80,100,40)''')
rep('static const OverlayKey gameMenu[4]={{"GRABAR",0},{"CARGAR",0},{"VOLVER",243},{"SALIR",252}};',
    'static const OverlayKey gameMenu[4]={{"TEXTO",248},{"PAD",244},{"VOLVER",243},{"SALIR",252}};\nstatic const OverlayKey carmenMenu[3]={{"TEXTO",250},{"VOLVER",243},{"SALIR",252}};\nstatic const OverlayKey carmenToolbar[5]={{"TEXTO",250},{"SHIFT",240},{"ESC",1},{"ENTER",28},{"MENU",251}};')
rep('static uint8_t mods=0;',r'''static uint8_t mods=0;
static uint8_t uiPhysicalMods=0;
static uint32_t uiReleaseAt=0,uiMakeAt=0;
static uint32_t uiMakes=0,uiBreaks=0,uiRejected=0;
static void uiSetPhysicalMods(uint8_t next){
 const uint8_t scans[]={42,29,56};
 for(unsigned i=0;i<3;i++)if((uiPhysicalMods&(1u<<i))&&!(next&(1u<<i)))vm->input.handleKeyUp(scans[i]);
 for(unsigned i=0;i<3;i++)if(!(uiPhysicalMods&(1u<<i))&&(next&(1u<<i)))vm->input.handleKeyDown(scans[i]);
 uiPhysicalMods=next;
}
static void uiRelease(bool clearModifiers){
 if(held){dos_key(0);++uiBreaks;}
 uiReleaseAt=0;
 if(clearModifiers){uiSetPhysicalMods(0);if(mods){mods=0;panelRepaint=true;}}
}
static void uiPress(uint8_t key,bool padMode){
 if(!key||key>=240)return;
 if(held)uiRelease(!padMode);
 if(vm->input.freeSlots()<16){++uiRejected;return;}
 uiSetPhysicalMods(mods);
 dos_key(key);uiMakeAt=millis();++uiMakes;
}
static void uiKeyTick(){
 if(uiReleaseAt&&int32_t(millis()-uiReleaseAt)>=0)
   uiRelease(__atomic_load_n(&panelMode,__ATOMIC_RELAXED)!=2);
}
''')
# Carmen uses text and never enters the directional pad.
rep(' if(mode>9||!vm||(mode>=7&&activeGame!=1))return;',
    ' if(mode>9||!vm||(mode>=7&&activeGame!=1))return;\n if(activeGame==0&&mode==2)mode=4;')
rep(' else if(m==5){for(int c=0;c<4;c++)cell(gameMenu[c],c*120,top,120,48);}',
    ' else if(m==5){if(activeGame==0){for(int c=0;c<3;c++)cell(carmenMenu[c],c*160,top,160,48);}else{for(int c=0;c<4;c++)cell(gameMenu[c],c*120,top,120,48);}}')
rep(' else for(int c=0;c<5;c++){OverlayKey k=toolbar[c];if(c==0&&activeGame==0)k.scan=250;cell(k,c*96,top,96,48);}',
    ' else for(int c=0;c<5;c++){OverlayKey k=activeGame==0?carmenToolbar[c]:toolbar[c];cell(k,c*96,top,96,48);}')
rep(' else if(m==0){if(x<96&&activeGame==0)return 250;return toolbar[x/96].scan;}',
    ' else if(m==0)return activeGame==0?carmenToolbar[x/96].scan:toolbar[x/96].scan;')
rep(' else if(m==5)return gameMenu[x/120].scan;',
    ' else if(m==5)return activeGame==0?carmenMenu[x/160].scan:gameMenu[x/120].scan;')
# Release latched modifiers when leaving PAD; keep Carmen Shift when opening text.
rep('   __atomic_store_n(&panelMode,mode,__ATOMIC_RELAXED);mouseMode=mode!=2;mods=0;',
    '''   const uint8_t prevMode=__atomic_load_n(&panelMode,__ATOMIC_RELAXED);
   const uint8_t keep=(activeGame==0&&prevMode==0&&mode==4)?mods:0;
   uiRelease(true);
   __atomic_store_n(&panelMode,mode,__ATOMIC_RELAXED);mouseMode=mode!=2;mods=keep;''')
# Keep BIOS input for ordinary Carmen text, but not Ctrl/Alt shortcuts.
rep(' if(activeGame==0||consoleMode){uint8_t c=0;',' if((activeGame==0||consoleMode)&&!(mods&6)){uint8_t c=0;')
a=s.index('static void overlayTap(uint8_t k){');b=s.index('\n}',a)
part=s[a:b]
old=r''' if(mods&1)vm->input.handleKeyDown(42);
 if(mods&2)vm->input.handleKeyDown(29);
 if(mods&4)vm->input.handleKeyDown(56);
 vm->input.handleKeyDown(k);vm->input.handleKeyUp(k);
 if(mods&4)vm->input.handleKeyUp(56);
 if(mods&2)vm->input.handleKeyUp(29);
 if(mods&1)vm->input.handleKeyUp(42);
 ++overlayKeys;
 if(mods){mods=0;panelRepaint=true;}'''
assert part.count(old)==1
part=part.replace(old,r''' uiPress(k,false);
 if(held==k){uiReleaseAt=millis()+120;++overlayKeys;}''')
s=s[:a]+part+s[b:]
# Tick timed releases even when the screen is not touched.
rep('  if(!vm)return;\n  if(!launcher){serialInput();pumpText();}else diag_poll();',
    '  if(!vm)return;\n  uiKeyTick();\n  if(!launcher){serialInput();pumpText();}else diag_poll();')
rep('pending=0;dos_key(0);return;}\n const bool absolute=',
    'pending=0;uiRelease(true);return;}\n const bool absolute=')
rep('if(k==240||k==241||k==242){mods^=1u<<(k-240);panelRepaint=true;}',
    '''if(k==240||k==241||k==242){
       const bool padMode=__atomic_load_n(&panelMode,__ATOMIC_RELAXED)==2;
       if(vm->input.freeSlots()>=16){
         if(held)uiRelease(!padMode);
         mods^=1u<<(k-240);
         if(padMode)uiSetPhysicalMods(mods);
         panelRepaint=true;
       }
     }''')
rep('   finger=moved=drag=panelTouch=repeatStarted=false;pending=0;dos_key(0);return;',
    '''   const bool padMode=__atomic_load_n(&panelMode,__ATOMIC_RELAXED)==2;
   if(n!=0)uiRelease(true);
   else if(held&&finger&&panelTouch&&padMode){
     if(uint32_t(millis()-uiMakeAt)<120)uiReleaseAt=uiMakeAt+120;
     else uiRelease(false);
   }else if(!uiReleaseAt&&held)dos_key(0);
   finger=moved=drag=panelTouch=repeatStarted=false;pending=0;return;''')
rep('  finger=true;px=ox=x;py=oy=y;started=millis();moved=drag=repeatStarted=false;',
    '''  if(uiReleaseAt)uiRelease(__atomic_load_n(&panelMode,__ATOMIC_RELAXED)!=2);
  finger=true;px=ox=x;py=oy=y;started=millis();moved=drag=repeatStarted=false;''')
rep('if(monkey)cursorAutoBegin(pending);dos_key(pending);++overlayKeys;',
    'if(monkey)cursorAutoBegin(pending);uiPress(pending,true);++overlayKeys;')
# Slide off the PAD key: release immediately; never leave a direction stuck.
rep('   // Carmen only: keep the verified short tap path.',
    '''   if(currentMode==2&&pending&&pending<240&&hitPanel(x,y)!=pending){
     uiRelease(false);pending=0;return;
   }
   // Carmen only: keep the verified short tap path.''')
# Add low-volume delivery counters to the existing 3s diagnostics.
rep('     diag_logf(true,"DOS OVERLAY keys=%u mode=%u\\n",overlayKeys,__atomic_load_n(&panelMode,__ATOMIC_RELAXED));',
    '''     diag_logf(true,"DOS OVERLAY keys=%u mode=%u\\n",overlayKeys,__atomic_load_n(&panelMode,__ATOMIC_RELAXED));
     diag_logf(true,"DOS UI makes=%u breaks=%u rejected=%u held=%u mods=%u physical=%u\\n",uiMakes,uiBreaks,uiRejected,held,mods,uiPhysicalMods);
     uiMakes=uiBreaks=uiRejected=0;''')
# Actual source geometry checks. Preserve the entire render class, including 41B.
for name,height in (("keyboard",200),("pad",120)):
    block=s.split("static const PanelKey "+name+"[]={",1)[1].split("};",1)[0]
    keys=re.findall(r'PK\("([^"]+)",(\d+),(\d+),(\d+),(\d+),(\d+)\)',block)
    used=set()
    for label,scan,x,y,w,h in keys:
        x,y,w,h=map(int,(x,y,w,h))
        assert x>=0 and y>=0 and x+w<=480 and y+h<=height
        pixels={(i,j) for i in range(x,x+w) for j in range(y,y+h)}
        assert not used&pixels,label
        used.update(pixels)
    labels={k[0] for k in keys}
    assert labels>={"SHIFT","CTRL","ALT","ESC","ENTER","ESPACIO","OCULTAR","MENU"}
    if name=="keyboard":assert labels>=set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")|{"BORRAR"}
    else:assert labels>={"^","<","v",">","TEXTO"} and not labels&set("0123456789")
a=original.index("class PrismaVideo final");b=original.index("bool prismaFusedVga(",a)
assert original[a:b]==s[s.index("class PrismaVideo final"):s.index("bool prismaFusedVga(")]
p.write_text(s)
for f,d in hashes.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==d,f
print("4.1C: shared DOS input layouts verified, bounded physical key pulses and PAD modifier latches, renderer/CPU/NES/SCUMM byte-identical")
