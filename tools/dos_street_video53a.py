#!/usr/bin/env python3
"""5.3A Street Rod only: resync VRAM on mode transitions and trace actual raster path."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);src=root/"src"
protected=list(src.rglob("*.cpp"))+list(src.rglob("*.c"))+list(src.rglob("*.h"))
hashes={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in protected}
matches=[p for p in (root/".pio/libdeps/esp32-4848s040-combined").rglob("Video.cpp") if "void Video::prismaRenderSnapshot()" in p.read_text(errors="ignore")]
assert len(matches)==1,matches
p=matches[0];s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:130],s.count(a))
 s=s.replace(a,b,1)
s='#include <esp_timer.h>\n'+s
# The existing forced redraw updates pixels but only copies dirty blocks.
# On actual layout transitions resynchronize all four planes, so stale
# snapshot bytes cannot leak through a change of addressing/renderer.
rep('prismaFullRender=prismaForceNext||prismaFirstCapture;',r'''const bool street=::prismaDosGameId()==3;
            const bool streetResync=street&&(prismaFirstCapture||s.gameId!=3||
              s.bios!=bios||s.w!=vga_w||s.h!=vga_h||s.dots!=vga_dots||
              s.shift!=vga_shiftmode||s.dbl!=vga_dbl||
              s.crt[0x09]!=vga_crtcd[0x09]||s.crt[0x13]!=vga_crtcd[0x13]||
              s.crt[0x14]!=vga_crtcd[0x14]||s.crt[0x17]!=vga_crtcd[0x17]||
              ((s.seq[1]^vga_seqd[1])&8)||((s.seq[4]^vga_seqd[4])&12)||
              ((s.gfx[6]^vga_gfxd[6])&13));
            prismaFullRender=prismaForceNext||prismaFirstCapture||streetResync;''')
rep('if(prismaFirstCapture){memcpy(s.planes[i],vga_RAM[i],65536);prismaBytes+=65536;}',
    'if(prismaFirstCapture||streetResync){memcpy(s.planes[i],vga_RAM[i],65536);prismaBytes+=65536;}')
rep('memcpy(prismaRenderDirty,prismaDirty,sizeof(prismaRenderDirty));',r'''memcpy(prismaRenderDirty,prismaDirty,sizeof(prismaRenderDirty));
            if(streetResync){
              memset(prismaRenderDirty,0xff,sizeof(prismaRenderDirty));
              printf("DOS STREET RESYNC bios=%02x size=%ux%u shift=%u start=%04x pitch=%02x sr01=%02x sr04=%02x crt09=%02x crt14=%02x crt17=%02x gfx06=%02x\n",
                bios,s.w,s.h,s.shift,(unsigned(s.crt[12])<<8)|s.crt[13],s.crt[0x13],s.seq[1],s.seq[4],s.crt[9],s.crt[0x14],s.crt[0x17],s.gfx[6]);
            }''')
# The trace is emitted on path/signature change, plus a periodic page-start
# summary. Never log per pixel, row, or guest port access.
a=s.index("void Video::prismaRenderSnapshot()")
prefix=s[:a];t=s[a:]
anchor='static bool wasFused=false,wasStreetPlanar=false;'
assert t.count(anchor)==1
t=t.replace(anchor,anchor+r'''
            auto streetTrace=[&](unsigned path){
              if(s.gameId!=3)return;
              static unsigned oldPath=99,oldPage=0,flips=0,frames=0,forced=0;
              static uint32_t oldLayout=0xffffffffu;
              static int64_t at=0;
              unsigned page=(unsigned(s.crt[12])<<8)|s.crt[13];
              uint32_t layout=(unsigned(s.bios)<<24)|(unsigned(s.shift)<<20)|(unsigned(s.crt[0x13])<<8)|s.crt[9];
              ++frames;forced+=prismaFullRender;
              if(page!=oldPage){++flips;oldPage=page;}
              int64_t now=esp_timer_get_time();
              if(oldPath!=path||oldLayout!=layout||!at||now-at>=3000000){
                printf("DOS STREET PATH=%u bios=%02x size=%ux%u start=%04x pitch=%02x sr01=%02x sr04=%02x crt09=%02x crt14=%02x crt17=%02x linecmp=%02x pan=%02x gfx06=%02x frames=%u full=%u flips=%u\n",
                  path,s.bios,s.w,s.h,page,s.crt[0x13],s.seq[1],s.seq[4],s.crt[9],s.crt[0x14],s.crt[0x17],s.crt[0x18],s.attr[0x13],s.gfx[6],frames,forced,flips);
                oldPath=path;oldLayout=layout;frames=forced=flips=0;at=now;
              }
            };''',1)
# Trace the successful native paths, and generic path immediately before
# its existing CGA/planar/text dispatch.
anchor='wasStreetPlanar=true;wasFused=false;'
assert t.count(anchor)==1
t=t.replace(anchor,anchor+'\n              streetTrace(1);',1)
anchor='wasFused=true;'
assert t.count(anchor)==1
t=t.replace(anchor,anchor+'\n                streetTrace(2);',1)
anchor='if(wasFused){prismaFullRender=true;wasFused=false;}'
assert t.count(anchor)==1
t=t.replace(anchor,anchor+'\n            streetTrace(0);',1)
s=prefix+t
p.write_text(s)
for f,h in hashes.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==h,f
print("5.3A: Street-only mode transition resync and renderer trace; CPU, input, saves and app source unchanged")
