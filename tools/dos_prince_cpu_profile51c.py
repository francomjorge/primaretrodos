#!/usr/bin/env python3
"""5.1C: sampled opcode cost profile for Prince only, no CPU semantic changes."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);matches=[p for p in (root/".pio/libdeps/esp32-4848s040-combined").rglob("CPU.cpp") if "prismaDeadline" in p.read_text(errors="ignore")]
assert len(matches)==1,matches
p=matches[0];s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:140],s.count(a))
    s=s.replace(a,b,1)
s='#include <esp_cpu.h>\n#include <stdio.h>\nextern int prismaDosGameId();\n'+s
rep("void CPU::exec86(uint32_t execloops, uint16_t timing_interval)\n{",r'''// Sample one instruction every 97..160 dispatches. Variable spacing avoids
// sampling the same position in a short guest loop on each pass.
static uint32_t princeSampleN[256]={},princeSampleCycles[256]={};
static uint32_t princeCountdown=127,princeRandom=0x51c12345;
static int64_t princeProfileAt=0;
static void princeProfileReport(int64_t now){
 if(!princeProfileAt){princeProfileAt=now;return;}
 if(now-princeProfileAt<3000000)return;
 uint32_t n=0;uint64_t total=0;
 for(unsigned i=0;i<256;i++){n+=princeSampleN[i];total+=princeSampleCycles[i];}
 printf("DOS PRINCE CPU samples=%u cycles=%llu interval_us=%lld\n",n,(unsigned long long)total,(long long)(now-princeProfileAt));
 for(unsigned rank=0;rank<8;rank++){
   unsigned best=0;
   for(unsigned i=1;i<256;i++)if(princeSampleCycles[i]>princeSampleCycles[best])best=i;
   if(!princeSampleN[best])break;
   printf("DOS PRINCE OP rank=%u opcode=%02x n=%u cycles=%u avg=%u share=%u%%\n",rank+1,best,princeSampleN[best],princeSampleCycles[best],princeSampleCycles[best]/princeSampleN[best],total?unsigned(uint64_t(princeSampleCycles[best])*100/total):0);
   princeSampleN[best]=princeSampleCycles[best]=0;
 }
 memset(princeSampleN,0,sizeof(princeSampleN));memset(princeSampleCycles,0,sizeof(princeSampleCycles));princeProfileAt=now;
}
void CPU::exec86(uint32_t execloops, uint16_t timing_interval)
{
  const bool princeProfile=::prismaDosGameId()==2;
  if(princeProfile)princeProfileReport(esp_timer_get_time());''')
rep("  for (loopcount = 0; loopcount < execloops; loopcount++)\n  {",'''  for (loopcount = 0; loopcount < execloops; loopcount++)
  {
    bool princeSample=false;
    uint32_t princeStart=0;
    uint8_t princeOpcode=0;''')
rep("    totalexec++;\n\n    if (cpu_type",r'''    totalexec++;
    if(princeProfile&&!--princeCountdown){
      princeRandom=princeRandom*1664525u+1013904223u;
      princeCountdown=97+((princeRandom>>24)&63);
      princeOpcode=opcode;
      princeSample=true;
      princeStart=esp_cpu_get_cycle_count();
    }

    if (cpu_type''')
rep("  skipexecution:\n    if (!vm.running)",'''  skipexecution:
    if(princeSample){
      const uint32_t cycles=esp_cpu_get_cycle_count()-princeStart;
      ++princeSampleN[princeOpcode];princeSampleCycles[princeOpcode]+=cycles;
    }
    if (!vm.running)''')
p.write_text(s)
print("5.1C Prince sampled opcode dispatch cost; no guest semantics, clock or VGA changes")
