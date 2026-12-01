#!/usr/bin/env python3
"""PRISMA 1.1B: retain historical R58 graphics and isolate the NES worker.
R58 corresponding source from CI run 46517426586/artifact 15425064124.
Do not apply clean005_scumm_stability.py: that is an independent experiment.
"""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);src=root/"src"
p=src/"scumm_clean.cpp";s=p.read_text()
a=s.index('extern "C" void prisma_present_indexed(')
b=s.index('extern "C" void prisma_lcd_flush(){',a)
expected="9fb6f8ec864c6a25e28b7b7eefbffc7cdd5755e4e07c5e1811c7d3827b060966"
actual=hashlib.sha256(s[a:b].encode()).hexdigest()
assert actual==expected,("R58 renderer differs; inspect historical source instead of rewriting",actual,expected)
backend=src/"native/components/backends/platform/esp32"
hashes={
"osystem-display.cpp":"191e9687e90fa41d1d3cf9fa436fe344c297fe5af96357ab060fa04111eee8e0",
"osystem-input.cpp":"7d91e839d2199bfe226defc0a2955c768a3a7742fe4e67112db1b0d6572e8e0b",
"osystem-events.cpp":"7d01256e18682eaf8a94be4e385228c7dc60369ed571b147f2b09461b0733943",
"osystem-audio.cpp":"b460c91e133fe7c0692a92fb9cb76e6d6ed2fabe49ac7a84b83e2999e4aa053b",
"osystem_gfx.cpp":"c7c89e9fbe0ae3adfe9c1de2a28e483f9989a174dd4d98ff1bdb6e25b3263be5",
"osystem.cpp":"7e4f36dbc6e99146b2dd29fec80c638727c787ce8630e9dcacc28055895cca54",
}
for name,digest in hashes.items():
    got=hashlib.sha256((backend/name).read_bytes()).hexdigest()
    assert got==digest,("R58 native backend differs",name,got,digest)
print("R58 renderer and six native backend files are byte-identical")
# Leave historical renderer, original internal prior-frame allocation, touch,
# and save UI untouched. SCUMM retains SD-only saves and the merged catalog.
p=src/"main.cpp";s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
# R58 never started the NES-specific worker or retroMon at boot.
# Its NES worker allocates 60 KiB internal SRAM and a 4 KiB stack.
rep('  Serial.printf("LCD worker core0=%s\\n",AsyncVideo::begin(lcd,BG)?"ready":"fallback sync");\n  xTaskCreatePinnedToCore(stallMonitor,"retroMon",3072,nullptr,1,nullptr,0);',
    '  Serial.println("LCD worker deferred until NES launch");')
# Original NES ordering: start the same worker before ROM/core allocations.
rep('static bool load(const String &p){',
r'''static bool load(const String &p){
 if(nesMode&&!AsyncVideo::enabled()){
   Serial.printf("LCD worker core0=%s\n",AsyncVideo::begin(lcd,BG)?"ready":"fallback sync");
 }
''')
# Classic NES deliberately reboots on exit; do not add new teardown or
# change the old renderer, timer, task priority, CPU frequency, LCD clocks.
p.write_text(s)
print("PRISMA 1.1B: original R58 renderer/backend verified, NES worker lazy, no boot retroMon")
