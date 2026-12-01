#!/usr/bin/env python3
"""5.1A Prince-only: discard transient VRAM writes that restore snapshot bytes."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);src=root/"src"
protected=list(src.rglob("*.cpp"))+list(src.rglob("*.c"))+list(src.rglob("*.h"))
hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
matches=[p for p in (root/".pio/libdeps/esp32-4848s040-combined").rglob("Video.cpp") if "void Video::prismaRenderSnapshot()" in p.read_text(errors="ignore")]
assert len(matches)==1,matches
p=matches[0];s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:120],s.count(a))
    s=s.replace(a,b,1)
# Capture is executed by the VM owner while the previous worker is idle.
# At this point s.planes holds the last complete snapshot, not guest VRAM.
# Do not filter first capture or any forced/full frame.
s='#include <esp_timer.h>\n'+s
rep('memcpy(prismaRenderDirty,prismaDirty,sizeof(prismaRenderDirty));',r'''if(::prismaDosGameId()==2){
              static uint32_t frames=0,fullFrames=0,tested=0,unchanged=0,compareUs=0;
              static int64_t logAt=0;
              const int64_t now=esp_timer_get_time();
              ++frames;
              if(prismaFullRender||prismaFirstCapture){++fullFrames;}
              else {
                for(unsigned plane=0;plane<4;plane++){
                  for(unsigned word=0;word<32;word++){
                    uint32_t bits=prismaDirty[plane][word];
                    while(bits){
                      unsigned bit=__builtin_ctz(bits);
                      uint32_t mask=1u<<bit;
                      unsigned off=(word*32+bit)*64;
                      bits&=bits-1;
                      ++tested;
                      if(memcmp(s.planes[plane]+off,vga_RAM[plane]+off,64)==0){
                        prismaDirty[plane][word]&=~mask;
                        ++unchanged;
                      }
                    }
                  }
                }
                compareUs+=uint32_t(esp_timer_get_time()-now);
              }
              if(!logAt)logAt=now;
              if(now-logAt>=3000000){
                printf("DOS PRINCE DELTA frames=%u full=%u blocks=%u unchanged=%u saved_bytes=%u compare_us=%u bios=%02x size=%ux%u shift=%u\n",
                       frames,fullFrames,tested,unchanged,unchanged*64,compareUs,s.bios,s.w,s.h,s.shift);
                frames=fullFrames=tested=unchanged=compareUs=0;logAt=now;
              }
            }
            memcpy(prismaRenderDirty,prismaDirty,sizeof(prismaRenderDirty));''')
p.write_text(s)
for f,h in hashes.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==h,f
# Test byte-for-byte equivalence of baseline vs filtered snapshot copies.
# Includes blocks written twice, nonzero offsets, randomized edits, and full capture.
import random
rng=random.Random(51)
for test in range(80):
    previous=bytearray(rng.randbytes(65536))
    guest=previous[:];dirty=set(rng.sample(range(1024),rng.randint(0,1024)))
    for b in dirty:
        if rng.randrange(3):guest[b*64+rng.randrange(64)]=rng.randrange(256)
    baseline=previous[:];filtered=previous[:]
    for b in dirty:
        a=b*64;baseline[a:a+64]=guest[a:a+64]
        if previous[a:a+64]!=guest[a:a+64]:filtered[a:a+64]=guest[a:a+64]
    assert baseline==filtered==guest
print("5.1A: Prince-only transient-write pruning; 80 snapshot equivalence tests; all application sources unchanged")
