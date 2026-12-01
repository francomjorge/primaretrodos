#!/usr/bin/env python3
"""4.2A: per-game persistent sector overlay, only on DOS C:, no flash writes."""
from pathlib import Path
import hashlib,sys
src=Path(sys.argv[1])/"src";p=src/"dos_runtime.cpp";s=p.read_text();original=s
protected=[src/n for n in ("main.cpp","nes_core.c","nes_core.h","scumm_clean.cpp","game_video.h","async_video.h")]
protected+=list((src/"native").rglob("*.cpp"))
protected+=list((src.parent/".pio/libdeps/esp32-4848s040-combined").rglob("Video.cpp"))
protected+=list((src.parent/".pio/libdeps/esp32-4848s040-combined").rglob("CPU.cpp"))
hashes={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in protected}
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:120],s.count(a))
    s=s.replace(a,b,1)
rep('#include <esp_partition.h>','#include <esp_partition.h>\n#include <sys/stat.h>\n#include <unistd.h>\n#include <stdio.h>\nextern "C" bool prisma_nes_mount_sd();')
rep('class FlashDisk final : public Faux86::DiskInterface {',r'''// Append-only journal: one complete record per modified 512-byte sector.
// Indexed in PSRAM; unchanged sectors stay on the original flash disk.
class DosCow {
 struct Header {uint32_t magic,version,length,identity,game;};
 struct Record {uint32_t sector,crc;uint8_t data[512];};
 FILE *file=nullptr;
 uint32_t *index=nullptr;
 uint32_t sectors=0,entries=0,identity=0;
 int game=-1;
 bool failed=false;
 static uint32_t crc(const void *ptr,size_t n){
   const uint8_t *p=(const uint8_t*)ptr;uint32_t h=0xffffffffu;
   while(n--){h^=*p++;for(unsigned i=0;i<8;++i)h=(h>>1)^((0u-(h&1u))&0xedb88320u);}
   return ~h;
 }
 static bool sync(FILE *f){return fflush(f)==0&&fsync(fileno(f))==0;}
public:
 void close(){if(file)fclose(file);file=nullptr;free(index);index=nullptr;sectors=entries=0;game=-1;failed=false;}
 ~DosCow(){close();}
 bool ready()const{return file&&index&&!failed&&game==activeGame;}
 bool contains(uint32_t sector)const{return ready()&&sector<sectors&&index[sector]!=0;}
 bool open(int id,uint32_t length,uint32_t fingerprint){
   close();
   if((id!=0&&id!=3)||!length||length%512||!prisma_nes_mount_sd())return false;
   mkdir("/sd/PRISMA",0775);mkdir("/sd/PRISMA/saves",0775);mkdir("/sd/PRISMA/saves/dos",0775);
   const char *path=id==0?"/sd/PRISMA/saves/dos/carmen.cow":"/sd/PRISMA/saves/dos/streetrod2.cow";
   sectors=length/512;identity=fingerprint;
   index=(uint32_t*)heap_caps_calloc(sectors,sizeof(uint32_t),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
   if(!index){close();return false;}
   struct stat st{};bool exists=stat(path,&st)==0;
   if(!exists){FILE *f=fopen(path,"wb");if(!f){close();return false;}
     Header h{0x574f4344u,1,length,identity,uint32_t(id)};
     bool ok=fwrite(&h,sizeof(h),1,f)==1&&sync(f);if(fclose(f)!=0)ok=false;
     if(!ok){close();return false;}
   }
   file=fopen(path,"r+b");if(!file){close();return false;}
   Header h{};
   if(fread(&h,sizeof(h),1,file)!=1||h.magic!=0x574f4344u||h.version!=1||h.length!=length||h.identity!=identity||h.game!=uint32_t(id)){
     Serial.println("DOS COW incompatible header; original journal preserved");close();return false;
   }
   Record r{};uint32_t off=sizeof(h);
   for(;;){
     size_t got=fread(&r,1,sizeof(r),file);
     if(!got&&feof(file))break;
     if(got!=sizeof(r)||r.sector>=sectors||crc(r.data,512)!=r.crc||off>0x7ffff000u){
       Serial.println("DOS COW damaged journal; original preserved, writes disabled");close();return false;
     }
     index[r.sector]=off;++entries;off+=sizeof(r);
     if((entries&31)==0)vTaskDelay(1);
   }
   clearerr(file);game=id;
   Serial.printf("DOS COW mounted game=%d records=%u index_bytes=%u\n",id,entries,sectors*4);
   return true;
 }
 bool read(uint32_t sector,uint8_t *out){
   if(!contains(sector))return false;
   Record r{};
   if(fseek(file,index[sector],SEEK_SET)||fread(&r,sizeof(r),1,file)!=1||r.sector!=sector||crc(r.data,512)!=r.crc){failed=true;Serial.println("DOS COW read error");return false;}
   memcpy(out,r.data,512);return true;
 }
 bool write(uint32_t sector,const uint8_t *data){
   if(!ready()||sector>=sectors)return false;
   Record r{};r.sector=sector;r.crc=crc(data,512);memcpy(r.data,data,512);
   if(fseek(file,0,SEEK_END)){failed=true;return false;}
   long off=ftell(file);
   // Bounded journal; never silently overwrite or truncate a saved game.
   if(off<0||off>32*1024*1024||fwrite(&r,sizeof(r),1,file)!=1||!sync(file)){failed=true;Serial.println("DOS COW write error or journal limit");return false;}
   index[sector]=uint32_t(off);++entries;
   if(entries<=8||(entries&(entries-1))==0)Serial.printf("DOS COW write game=%d sector=%u records=%u\n",game,sector,entries);
   return true;
 }
};
class FlashDisk final : public Faux86::DiskInterface {''')
rep(' const esp_partition_t *part; uint32_t base,len,pos=0;', ' const esp_partition_t *part; uint32_t base,len,pos=0;\n DosCow cow;bool cowAllowed=false,cowFault=false;')
rep(' ~FlashDisk(){if(mapped)',r''' bool enableCow(int id){
   cow.close();cowAllowed=false;cowFault=false;
   if(id!=0&&id!=3)return true;
   // Fingerprint entire original disk, not just its boot sector.
   uint32_t fingerprint=2166136261u;uint8_t chunk[512];
   for(uint32_t off=0;off<len;off+=sizeof(chunk)){
     unsigned n=min<uint32_t>(sizeof(chunk),len-off);
     if(esp_partition_read(part,base+off,chunk,n)!=ESP_OK)return false;
     for(unsigned i=0;i<n;++i)fingerprint=(fingerprint^chunk[i])*16777619u;
     if((off&0xffff)==0)vTaskDelay(1);
   }
   cowAllowed=cow.open(id,len,fingerprint);return cowAllowed;
 }
 ~FlashDisk(){if(mapped)''')
# Existing read path retained verbatim as readBase; overlay lookup only for active C:.
rep(' int read(uint8_t *buf,unsigned count) override {\n   if(!isValid())return 0;', ' int readBase(uint8_t *buf,unsigned count) {\n   if(!isValid())return 0;')
a=s.index(' int write(const uint8_t *,unsigned count) override {',s.index('class FlashDisk'))
b=s.index('\n};',a)
s=s[:a]+r''' int read(uint8_t *buf,unsigned count) override {
   if(!cowAllowed)return readBase(buf,count);
   if(cowFault||!cow.ready())return 0;
   count=min<uint32_t>(count,len-pos);unsigned done=0;uint8_t sector[512];
   while(done<count){
     unsigned sec=pos/512,within=pos%512,n=min<unsigned>(count-done,512-within);
     if(cow.contains(sec)){
       if(!cow.read(sec,sector)){cowFault=true;break;}
       memcpy(buf+done,sector+within,n);pos+=n;
     }else if(readBase(buf+done,n)!=int(n))break;
     done+=n;
   }
   return done;
 }
 int write(const uint8_t *buf,unsigned count) override {
   if(!cowAllowed||cowFault||!cow.ready()){
     static unsigned attempts=0;if(++attempts<=8)Serial.printf("DOS WRITE BLOCKED game=%d offset=%u bytes=%u\n",activeGame,pos,count);
     return 0;
   }
   count=min<uint32_t>(count,len-pos);unsigned done=0;uint8_t sector[512];
   while(done<count){
     unsigned sec=pos/512,within=pos%512,n=min<unsigned>(count-done,512-within);
     if(within||n!=512){
       if(cow.contains(sec)){if(!cow.read(sec,sector)){cowFault=true;break;}}
       else{uint32_t saved=pos;pos=sec*512;int got=readBase(sector,512);pos=saved;if(got!=512)break;}
     }
     memcpy(sector+within,buf+done,n);
     if(!cow.write(sec,sector)){cowFault=true;break;}
     pos+=n;done+=n;
   }
   return done;
 }'''+s[b:]
rep('static Faux86::Config cfg(&host);','static Faux86::Config cfg(&host);\nstatic FlashDisk *dosHardDisk=nullptr;')
rep('cfg.diskDriveC=new FlashDisk(part,h.hardOffset,h.hardSize);','cfg.diskDriveC=dosHardDisk=new FlashDisk(part,h.hardOffset,h.hardSize);')
# Open per-game journal before command is consumed. The VM is still at prompt.
rep('streetVgaAttempts=0;streetVgaAt=0;clearText();',r'''streetVgaAttempts=0;streetVgaAt=0;clearText();
   if(dosHardDisk){
     bool ok=dosHardDisk->enableCow(activeGame);
     if(!ok)Serial.printf("DOS SAVE SD unavailable game=%d; read-only session\n",activeGame);
   }''')
# Close overlay before returning to launcher. Existing reset paths remain intact.
rep('consoleMode=false;activeGame=-1;clearText();','consoleMode=false;activeGame=-1;if(dosHardDisk)dosHardDisk->enableCow(-1);clearText();')
a=original.index("class PrismaVideo final");b=original.index("class FlashROM final",a)
assert original[a:b]==s[s.index("class PrismaVideo final"):s.index("class FlashROM final")]
p.write_text(s)
for f,d in hashes.items():assert hashlib.sha256(f.read_bytes()).hexdigest()==d,f
print("4.2A per-game COW journal on SD; no flash writes; renderer/CPU/NES/SCUMM unchanged")
