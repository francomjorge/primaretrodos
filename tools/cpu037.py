#!/usr/bin/env python3
"""Instrument the already-patched 071 CPU interpreter. Keep guest timing
checks every 128 instructions; extend host slice from 12 to 16 ms."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
paths=[p for p in (root/".pio/libdeps").rglob("CPU.cpp") if "prismaDeadline" in p.read_text(errors="ignore")]
assert len(paths)==1,paths
p=paths[0];s=p.read_text()
old="const int64_t prismaDeadline = esp_timer_get_time() + 12000;"
assert s.count(old)==1
s=s.replace(old,r'''const int64_t prismaStart037=esp_timer_get_time();
  const int64_t prismaDeadline = prismaStart037 + 16000;
  struct Profile037 {
    int64_t start;
    ~Profile037(){prisma037ExecUs+=esp_timer_get_time()-start;++prisma037ExecN;}
  } prismaProfile037{prismaStart037};''',1)
old="if (loopcount && esp_timer_get_time() >= prismaDeadline) return;"
assert s.count(old)==1
s=s.replace(old,"if (loopcount && esp_timer_get_time() >= prismaDeadline) {++prisma037DeadlineN;return;}",1)
# Globals belong to Arduino DOS runtime, not the native SCUMMVM engine.
s="#include <stdint.h>\nextern uint64_t prisma037ExecUs;\nextern uint32_t prisma037ExecN,prisma037DeadlineN;\n"+s
p.write_text(s)
print("SC037 CPU slice 16000 us, original timing interval and instruction semantics preserved")
