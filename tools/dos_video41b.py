#!/usr/bin/env python3
"""4.1B: accept the actual Street Rod 2 mode-0Dh register signature observed on hardware."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);src=root/"src"
protected=[src/n for n in ("main.cpp","nes_core.c","nes_core.h","dos_runtime.cpp","game_video.h","async_video.h","scumm_clean.cpp")]
protected+=list((src/"native").rglob("*.cpp"))
hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
matches=[p for p in (root/".pio/libdeps/esp32-4848s040-combined").rglob("Video.cpp") if "void Video::prismaRenderSnapshot()" in p.read_text(errors="ignore")]
assert len(matches)==1,matches
p=matches[0];s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
# The physical log reports mode 0d, shift 0, CRT09 c0, CRT13 00, SR01 29,
# timing 640x400. The legacy 4bpp renderer calculates a 40-byte pitch
# but iterates over 80 bytes per displayed row and 400 rows without
# applying its xscanpixels/yscanpixels. Decode each native row once.
# Accept missing offset ONLY for this exact double-scan signature.
rep('s.crt[0x13]==20&&(s.w==320||s.w==640)&&(s.h==200||s.h==400)){',
    '''(s.crt[0x13]==20||(s.crt[0x13]==0&&s.w==640&&s.h==400&&
                 (s.seq[1]&8)&&(s.crt[9]&0x80)&&(s.crt[9]&31)==0))&&
               (s.w==320||s.w==640)&&(s.h==200||s.h==400)){''')
rep('const bool full=prismaFullRender||!wasStreetPlanar||wasFused;\n              wasStreetPlanar=true;wasFused=false;',
    '''const bool full=prismaFullRender||!wasStreetPlanar||wasFused;
              if(!wasStreetPlanar)printf("DOS STREET PLANAR ACTIVE native=320x200 pitch=40 offset=%02x seq01=%02x crt09=%02x\\n",s.crt[0x13],s.seq[1],s.crt[9]);
              wasStreetPlanar=true;wasFused=false;''')
p.write_text(s)
for f,d in hashes.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==d,f
# Model the observed geometry, contrasting the old renderer's address
# calculation with the native path. The old renderer's second half reads
# into the next row; the new path cannot do so.
def allowed(offset,w,h,seq,crt):
    return (offset==20 or (offset==0 and w==640 and h==400 and seq&8 and crt&128 and crt&31==0)) and w in (320,640) and h in (200,400)
assert allowed(0,640,400,0x29,0xc0)
assert allowed(20,320,200,1,0)
assert not allowed(0,640,400,1,0xc0)
assert not allowed(0,640,400,0x29,0x40)
assert not allowed(0,640,400,0x29,0xc1)
assert not allowed(0,320,200,0x29,0xc0)
assert not allowed(21,640,400,0x29,0xc0)
for start in (0,123,65520):
    rows=[[(start+y*40+x//8)&65535 for x in range(0,320,8)] for y in range(200)]
    assert len({a for row in rows for a in row})==8000
    assert all(len(set(row))==40 for row in rows)
    assert (start+40)&65535==rows[1][0]
print("4.1B: observed Street Rod 2 VGA signature accepted, native 320x200, no changes to other render paths; reference geometry checks passed")
