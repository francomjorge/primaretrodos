#!/usr/bin/env python3
"""4.1A: Street Rod 2 VGA mode 0Dh native planar raster, Wolf no full viewport wipe."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);src=root/"src"
protected=[src/n for n in ("main.cpp","nes_core.c","nes_core.h","game_video.h","async_video.h","scumm_clean.cpp")]
protected+=list((src/"native").rglob("*.cpp"))
hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
def rep(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
p=src/"dos_runtime.cpp";s=p.read_text()
assert 'activeGame=choice==0?0:choice+1' in s
assert '"Carmen Sandiego","Prince of Persia","Street Rod 2","Wolfenstein 3D"' in s
s=rep(s,'static int activeGame=-1;','static int activeGame=-1;\nint prismaDosGameId(){return activeGame;}')
# Wolf direct route: a forced frame already overwrites every viewport pixel.
# Clear only letterbox margins, never erase the visible game before repaint.
s=rep(s,'      dosLcd->fillRect(0,0,480,top,0);\n      clearTime=micros()-begin;',r'''      if(activeGame==4){
        if(upper)dosLcd->fillRect(0,0,480,upper,0);
        if(top>upper+dh)dosLcd->fillRect(0,upper+dh,480,top-upper-dh,0);
        if(left)dosLcd->fillRect(0,upper,left,dh,0);
        if(480>left+dw)dosLcd->fillRect(left+dw,upper,480-left-dw,dh,0);
      }else dosLcd->fillRect(0,0,480,top,0);
      clearTime=micros()-begin;''')
# Exact menu recognition, no blind key injection. Reuse the existing BIOS queue.
s=rep(s,'static void logGuestText(){','static bool streetVgaSelected=false;\nstatic void logGuestText(){')
a=s.index('static void logGuestText(){');b=s.index('\n}',a)
part=s[a:b]
part=rep(part,' for(unsigned y=0;y<25;y++){',' bool streetTitle=false,streetVga=false;\n for(unsigned y=0;y<25;y++){')
part=rep(part,'line[n]=0;if(strcmp','line[n]=0;if(activeGame==3){streetTitle|=strstr(line,"STREET ROD II: Video Options")!=nullptr;streetVga|=strstr(line,"Recommended mode: #3 - VGA")!=nullptr;}if(strcmp')
part+=r'''
 if(activeGame==3&&!streetVgaSelected&&streetTitle&&streetVga&&textCount==0){
   if(textChar('3')){streetVgaSelected=true;Serial.println("DOS STREET VGA auto: confirmed menu -> key 3");}
 }'''
s=s[:a]+part+s[b:]
s=rep(s,'   if(bootPhase||loadingGame)logGuestText();','   if(bootPhase||loadingGame||(activeGame==3&&!streetVgaSelected&&millis()-launchTime<30000))logGuestText();')
# Gate the automatic choice to a single launch, even if the user returns.
s=rep(s,'   activeGame=choice==0?0:choice+1;clearText();','   activeGame=choice==0?0:choice+1;streetVgaSelected=false;clearText();')
p.write_text(s)
# The emulator library has already been patched by the unchanged 4.0 workflow.
matches=[p for p in (root/".pio/libdeps/esp32-4848s040-combined").rglob("Video.cpp") if "void Video::prismaRenderSnapshot()" in p.read_text(errors="ignore")]
assert len(matches)==1,matches
p=matches[0];s=p.read_text()
s='extern int prismaDosGameId();\n'+s
s=rep(s,'uint8_t shift,dbl,blink,bios;','uint8_t shift,dbl,blink,bios;\n            int gameId;')
s=rep(s,'s.bios=vm.memory.RAM[0x449]&0x7f;','s.bios=vm.memory.RAM[0x449]&0x7f;s.gameId=::prismaDosGameId();')
# Standard BIOS 0Dh: 320x200, 4 planes, 40 bytes/plane/row, CRTC offset 20.
# Decode native pixels instead of treating 640x400 timing as 640x400 memory.
# Only activate for Street Rod and standard 0Dh layout; other modes fallback.
a=s.index("void Video::prismaRenderSnapshot()")
tail=s[a:]
tail=rep(tail,'static bool wasFused=false;',r'''static bool wasFused=false,wasStreetPlanar=false;
            static unsigned lastStreetKey=0xffffffffu;
            if(s.gameId==3){
              unsigned key=(unsigned(biosMode)<<24)|(unsigned(s.shift)<<20)|(unsigned(s.crt[0x13])<<12)|(unsigned(s.crt[9])<<4)|(s.seq[1]&8);
              if(key!=lastStreetKey){
                lastStreetKey=key;
                printf("DOS STREET VGA bios=%02x shift=%u crt09=%02x offset=%02x seq01=%02x size=%ux%u\n",biosMode,s.shift,s.crt[9],s.crt[0x13],s.seq[1],s.w,s.h);
              }
            }
            if(s.gameId==3&&biosMode==0x0d&&(s.gfx[6]&1)&&s.shift==0&&(s.attr[0x12]&15)!=1&&
               s.crt[0x13]==20&&(s.w==320||s.w==640)&&(s.h==200||s.h==400)){
              const bool full=prismaFullRender||!wasStreetPlanar||wasFused;
              wasStreetPlanar=true;wasFused=false;
              const unsigned start=(unsigned(s.crt[12])<<8)|s.crt[13];
              uint16_t colors[16],row[320];
              for(unsigned i=0;i<16;++i){
                unsigned index=s.attr[i&(s.attr[0x12]&15)]|((s.attr[0x14]&12)<<4);
                if(s.attr[0x10]&128)index=(index&0xcf)|((s.attr[0x14]&3)<<4);
                colors[i]=s.palette[index];
              }
              unsigned rows=0;
              for(unsigned y=0;y<200;++y){
                const unsigned base=(start+y*40)&65535;
                bool changed=full;
                for(unsigned p=0;p<4&&!changed;++p)changed=prismaRangeDirty(p,base,40);
                if(!changed)continue;
                for(unsigned b=0;b<40;++b){
                  unsigned a=(base+b)&65535;
                  unsigned p0=s.planes[0][a],p1=s.planes[1][a],p2=s.planes[2][a],p3=s.planes[3][a];
                  for(unsigned bit=0;bit<8;++bit){
                    unsigned k=7-bit;
                    unsigned index=((p0>>k)&1)|(((p1>>k)&1)<<1)|(((p2>>k)&1)<<2)|(((p3>>k)&1)<<3);
                    row[b*8+bit]=colors[index];
                  }
                }
                memcpy(vga_framebuffer+y*VGA_FRAMEBUFFER_WIDTH,row,sizeof(row));
                prismaScaleDirtyRows[y]=1;++rows;
              }
              __atomic_fetch_add(&prismaRows,rows,__ATOMIC_RELAXED);
              __atomic_fetch_add(&prismaRowsPossible,200,__ATOMIC_RELAXED);
              prismaScaleDirtyValid=true;
              vm.renderer.draw(vga_framebuffer,320,200,VGA_FRAMEBUFFER_STRIDE);
              prismaScaleDirtyValid=false;
              return;
            }
            if(wasStreetPlanar){prismaFullRender=true;wasStreetPlanar=false;}
''')
s=s[:a]+tail
p.write_text(s)
for f,d in hashes.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==d,f
# Reference checks for planar addressing (including wrap) and Wolf margin coverage.
for start in (0,123,65520):
    for y in range(200):
        for x in (0,7,8,319):
            assert ((start+y*40+x//8)&65535)==((start+(y*320+x)//8)&65535)
for top in (280,360,432,480):
    dh=min(400,top);dw=480*dh//400
    left=(480-dw)//2;upper=(top-dh)//2
    assert 480*upper+480*(top-upper-dh)+left*dh+(480-left-dw)*dh+dw*dh==480*top
print("4.1A: Street standard 0Dh native planar path + exact menu guard; Wolf margin-only clear; NES/SCUMM protected; reference geometry checks passed")
