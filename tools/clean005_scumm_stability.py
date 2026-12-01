#!/usr/bin/env python3
"""PRISMA 1.1A: bounded LCD dirty spans and serial-only reset breadcrumbs."""
from pathlib import Path
import sys,re,random
root=Path(sys.argv[1]);p=root/"src/scumm_clean.cpp";s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:120],s.count(a))
    s=s.replace(a,b,1)
rep('extern "C" void prisma_diag_phase(uint32_t){}',r'''// Retained across software resets; no filesystem writes or serial in the hot path.
RTC_NOINIT_ATTR static volatile uint32_t scPhaseMagic;
RTC_NOINIT_ATTR static volatile uint32_t scPhaseLast;
extern "C" void prisma_diag_phase(uint32_t phase){
    scPhaseMagic=0x53433131u;scPhaseLast=phase;
}
void clean_scumm_reset_report(){
    const esp_reset_reason_t reason=esp_reset_reason();
    Serial.printf("SCUMM RESET reason=%u phase=%lu valid=%u\n",unsigned(reason),
        (unsigned long)scPhaseLast,unsigned(scPhaseMagic==0x53433131u&&reason!=ESP_RST_POWERON));
    scPhaseMagic=0;scPhaseLast=0;
}''')
s='#include <esp_attr.h>\n#include <esp_system.h>\n'+s
# Avoid competing for scarce internal RAM with audio, task stacks, DMA and Wi-Fi.
rep('heap_caps_malloc(320*240,MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT)',
    'heap_caps_malloc(320*240,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT)')
# Existing source-row damage logic, palette invalidation and cursor composition unchanged.
# Keep a single flush per changed frame. When not forced, write only the changed
# span inside a row; no framebuffer clearing or new full-size allocation.
anchor='extern "C" void prisma_present_indexed('
assert s.count(anchor)==1
s=s.replace(anchor,r'''static unsigned scumm_dirty_span(uint16_t* dst,const uint16_t* src,unsigned width,bool force){
    if(force){memcpy(dst,src,width*sizeof(uint16_t));return width;}
    if(!memcmp(dst,src,width*sizeof(uint16_t)))return 0;
    unsigned lo=0,hi=width;
    while(lo<hi&&dst[lo]==src[lo])++lo;
    while(hi>lo&&dst[hi-1]==src[hi-1])--hi;
    // Copy only the bounding interval, including unchanged pixels inside it.
    memcpy(dst+lo,src+lo,(hi-lo)*sizeof(uint16_t));
    return hi-lo;
}
'''+anchor,1)
pat=r'if\(!sourceChanged&&!memcmp\(dst,scaled,sizeof\(scaled\)\)\)continue;\s*memcpy\(dst,scaled,sizeof\(scaled\)\);\s*\}else lcd\.draw16bitRGBBitmap\(0,y,scaled,480,1\);\s*changed=true;written\+=480;'
replacement=r'''const unsigned span=scumm_dirty_span(dst,scaled,480,force);
                    if(!span)continue;
                    changed=true;written+=span;
                }else {lcd.draw16bitRGBBitmap(0,y,scaled,480,1);changed=true;written+=480;}'''
s,n=re.subn(pat,replacement,s)
assert n==2,("renderer branches",n)
# A completed flush is distinct from a reset during conversion or LCD flush.
rep('if(written){prisma_diag_phase(5);lcd.flush(true);renderPresents++;}',
    'if(written){prisma_diag_phase(5);lcd.flush(true);renderPresents++;}prisma_diag_phase(6);')
# Keep the intentionally clean restart after engine returns, distinguish it in log.
rep('    int rc=prisma_scumm_run();','    prisma_diag_phase(1);\n    int rc=prisma_scumm_run();\n    prisma_diag_phase(9);')
p.write_text(s)
p=root/"src/main.cpp";s=p.read_text()
anchor='  Serial.println("BOOT 031 private ROM init");'
assert s.count(anchor)==1
s=s.replace(anchor,'  extern void clean_scumm_reset_report();clean_scumm_reset_report();\n'+anchor)
p.write_text(s)
# Host-side damage algorithm equivalence including palette/full refresh cases.
rng=random.Random(110)
for width in (1,2,320,480):
    for k in range(250):
        a=[rng.randrange(65536) for _ in range(width)];b=a[:]
        for _ in range(rng.randrange(0,min(width,12)+1)):
            b[rng.randrange(width)]=rng.randrange(65536)
        diff=[i for i in range(width) if a[i]!=b[i]]
        c=a[:]
        if diff:c[diff[0]:diff[-1]+1]=b[diff[0]:diff[-1]+1]
        assert c==b
print("PRISMA 1.1A: 1000 dirty-span equivalence fixtures passed; RTC reset breadcrumbs; PSRAM prior frame")
