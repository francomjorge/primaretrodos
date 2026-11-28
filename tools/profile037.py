#!/usr/bin/env python3
"""SC037: measure CPU execution, scheduler and yields; modest bounded tuning.
No guest clock change, no new emulated instructions, no graphics or disk edits."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);p=root/"src/dos_runtime.cpp";s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
rep('void dos_tick(){',r'''// Main-task instrumentation; durations include time preempted by RTOS.
uint64_t prisma037ExecUs=0;
uint32_t prisma037ExecN=0,prisma037DeadlineN=0;
static uint64_t prisma037YieldUs=0,prisma037TouchUs=0;
static uint32_t prisma037YieldN=0,prisma037TouchN=0;
void dos_profile_touch037(uint32_t elapsed){
  prisma037TouchUs+=elapsed;++prisma037TouchN;
}
void dos_tick(){''')
rep('    simulateTotalUs=0;',r'''    const uint64_t execUs=prisma037ExecUs;
    const uint32_t execN=prisma037ExecN;
    const uint32_t deadlineN=prisma037DeadlineN;
    const uint64_t totalUs=uint64_t(elapsed)*1000;
    const uint64_t otherSim=simulateTotalUs>execUs?simulateTotalUs-execUs:0;
    const uint64_t known=simulateTotalUs+prisma037YieldUs+prisma037TouchUs+captureTotalUs;
    diag_logf(true,"SC037 CPU ms=%u ips=%.0f exec_us=%lu calls=%u deadlines=%u exec_pct=%.1f other_sim_us=%lu yield_us=%lu yield_n=%u touch_us=%lu touch_n=%u other_us=%lu\n",
      elapsed,(nowInstructions-lastInstructions)*1000.0/elapsed,(unsigned long)execUs,execN,deadlineN,
      100.0*execUs/totalUs,(unsigned long)otherSim,(unsigned long)prisma037YieldUs,prisma037YieldN,
      (unsigned long)prisma037TouchUs,prisma037TouchN,(unsigned long)(totalUs>known?totalUs-known:0));
    diag_photo_line(14,"CPU %.0f IPS %.0f%%", (nowInstructions-lastInstructions)*1000.0/elapsed,100.0*execUs/totalUs);
    diag_photo_line(15,"slice %u deadline %u",execN,deadlineN);
    prisma037ExecUs=prisma037YieldUs=prisma037TouchUs=0;
    prisma037ExecN=prisma037DeadlineN=prisma037YieldN=prisma037TouchN=0;
    simulateTotalUs=0;''')
# Keep mandatory RTOS cooperation. A longer CPU slice does not remove
# the yield: after each 16 ms deadline there is still a 1-tick delay.
rep('if(launcher||millis()-lastYield>=8){lastYield=millis();delay(1);}',
    'if(launcher||millis()-lastYield>=8){uint32_t t=micros();lastYield=millis();delay(1);prisma037YieldUs+=micros()-t;++prisma037YieldN;}')
s=s.replace("SC035","SC037")
p.write_text(s)
p=root/"src/main.cpp";s=p.read_text()
rep('void dos_tick();','void dos_tick();\nvoid dos_profile_touch037(uint32_t);')
rep('lastDosTouch=millis();pollTouch();','lastDosTouch=millis();uint32_t touchStart=micros();pollTouch();')
rep('          dos_touch_game(npoints,npoints?points[0].x:0,npoints?points[0].y:0);\n      }',
    '          dos_touch_game(npoints,npoints?points[0].x:0,npoints?points[0].y:0);\n      dos_profile_touch037(micros()-touchStart);\n      }')
p.write_text(s.replace("SC036","SC037"))
p=root/"src/retro_ui.h";p.write_text(p.read_text().replace("SC036","SC037"))
print("SC037: CPU duty, deadline count, scheduler, touch and RTOS yield metrics")
