from pathlib import Path
import sys, shutil
src=Path(sys.argv[1])/"src"
for name in ("storage100.h","library100.h","package100.h","manifest100.h","download100.h","signature100.h","install100.h","engine100.h"):
    shutil.copyfile(Path(__file__).parent/name,src/name)
p=src/"main.cpp";s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
rep("static void homeUI(){",'''#include "storage100.h"
#include "library100.h"
#include "package100.h"
#include "manifest100.h"
#include "download100.h"
#include "signature100.h"
#include "install100.h"
#include "engine100.h"
static bool storage100Ready=false;
static bool storage100Run(){
    if(!prismaStorageInit())return false;
    PrismaLibraryStats stats;
    prismaLibraryScan("/sd/DOS","DOS",stats);
    prismaLibraryScan("/sd/SCUMMVM","SCUMMVM",stats);
    Serial.printf("PRISMA100 STORAGE found=%u created=%u existing=%u errors=%u\\n",stats.found,stats.created,stats.existing,stats.errors);
    Serial.printf("PRISMA100 SHA256 selftest=%s\\n",prismaPackageHashSelfTest100()?"OK":"FAIL");
    Serial.printf("PRISMA100 MANIFEST selftest=%s\\n",prismaManifestSelfTest100()?"OK":"FAIL");
    Serial.printf("PRISMA100 ENGINE selftest=%s\\n",prismaEngineSelfTest100()?"OK":"FAIL");
    Serial.printf("PRISMA100 MEMORY heap=%u heap_max=%u psram=%u psram_free=%u psram_max=%u\\n",ESP.getFreeHeap(),ESP.getMaxAllocHeap(),ESP.getPsramSize(),ESP.getFreePsram(),ESP.getMaxAllocPsram());
    auto packages=prismaPackageScan100();
    Serial.printf("PRISMA100 PACKAGES staged=%u invalid=%u errors=%u\\n",packages.staged,packages.invalid,packages.errors);
    return stats.errors==0;
}
static void homeUI(){
    if(!storage100Ready)storage100Ready=storage100Run();''')
rep('    RetroUI::button(d,24,332,432,54,"VOLVER",t);','    RetroUI::button(d,24,332,432,36,"REPARAR SD",t);\n    RetroUI::button(d,24,374,432,30,"VOLVER",t);')
rep('else if(hit(p,24,332,432,54))homeUI();','else if(hit(p,24,332,432,36)){storage100Ready=storage100Run();configUI045(storage100Ready?"SD LISTA":"REVISAR SD");}\n              else if(hit(p,24,374,432,30))homeUI();')
p.write_text(s)
