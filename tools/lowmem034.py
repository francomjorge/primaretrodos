#!/usr/bin/env python3
"""Keep original DOS and alternate low-memory profile isolated."""
from pathlib import Path
import sys
src=Path(sys.argv[1])/"src"
p=src/"dos_runtime.cpp";s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
rep('#include "freedos_boot027.h"',r'''#include "freedos_boot027.h"
#include "freedos_lite034.h"
class LiteBoot034 final:public Faux86::DiskInterface {
 uint32_t pos=0;
public:
 bool isValid()override{return true;}
 uint64_t getSize()override{return sizeof(prismaFreeDOSBoot);}
 uint64_t seek(uint64_t p)override{pos=min<uint64_t>(p,getSize());return pos;}
 int read(uint8_t* out,unsigned n)override{
   unsigned done=0;
   while(done<n&&pos<getSize()){
     unsigned lba=pos/512,off=pos%512,take=min<unsigned>(n-done,512-off);
     const uint8_t* data=prismaFreeDOSBoot+lba*512;
     for(unsigned i=0;i<sizeof(prismaLiteSectors)/sizeof(prismaLiteSectors[0]);i++){
       if(prismaLiteSectors[i]==lba){data=prismaLiteData[i];break;}
       if(prismaLiteSectors[i]>lba)break;
     }
     memcpy(out+done,data+off,take);done+=take;pos+=take;
   }
   return done;
 }
 int write(const uint8_t*,unsigned)override{return 0;}
};
static bool needsLowMem034(FolderDisk* folder){
 for(unsigned i=0;i<folder->launchCount();i++){
   char dir[96],cmd[13];
   if(folder->launchParts(i,dir,sizeof(dir),cmd)&&
      (!strcasecmp(cmd,"COLONIZE.BAT")||!strcasecmp(cmd,"COLONIZE.EXE")))return true;
 }
 return false;
}''')
rep('    cfg.diskDriveA=new FlashROM(prismaFreeDOSBoot,sizeof(prismaFreeDOSBoot));',
r'''    const bool lite=needsLowMem034(folder);
    if(lite)cfg.diskDriveA=new LiteBoot034();
    else cfg.diskDriveA=new FlashROM(prismaFreeDOSBoot,sizeof(prismaFreeDOSBoot));
    Serial.printf("SC034 DOS boot profile=%s\n",lite?"LOWMEM":"STANDARD");''')
rep('  cfg.singleThreaded=true;',r'''  cfg.ramSize=0x100000;
  Serial.printf("SC034 DOS guest address space=%u conventional_limit=655360 cpu=V20\n",(unsigned)cfg.ramSize);
  cfg.singleThreaded=true;''')
# Capture memory probe output while hidden; no synthetic memory value.
s=s.replace("SC033","SC034")
p.write_text(s)
for name in ("main.cpp","retro_ui.h"):
    p=src/name;p.write_text(p.read_text().replace("SC033","SC034"))
print("SC034: full existing V20 address space, independent low-memory DOS boot profile")
