#!/usr/bin/env python3
"""PRISMA015: NES labels, release-gated exit confirmation, four SD save slots."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);src=root/"src"
protected=["scumm_clean.cpp","dos_runtime.cpp","async_video.h"]
before={n:hashlib.sha256((src/n).read_bytes()).hexdigest() for n in protected}
def rep(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
p=src/"game_video.h";s=p.read_text()
s=rep(s,'{308,385,78,77,"B",2},','{308,385,78,77,"A",2},')
s=rep(s,'{395,385,78,77,"A",1},','{395,385,78,77,"B",1},')
s=rep(s,'{174,440,120,37,"EXIT",0}','{174,440,120,37,"MENU",0}')
p.write_text(s)
# Native SNSS serializer: preserve zeroed RAM, correct variable block lengths,
# avoid the unaligned 6502 PC load and uninitialized data.
p=root/"lib/nofrendo/src/nes/state.c";s=p.read_text()
s=rep(s,'   uint8 buffer[600];\n   nes_t *machine','   uint8 buffer[600] = {0};\n   nes_t *machine')
s=rep(s,'   _fwrite(&buffer, 0x100);','   memset(buffer,0,sizeof(buffer));\n   _fwrite(&buffer, 0x100);')
s=rep(s,'if (memory_zone_dirty(machine->cart->chr_ram, 0x2000 * machine->cart->chr_ram_banks))','if (machine->cart->chr_ram && machine->cart->chr_ram_banks > 0)')
s=rep(s,'      _fwrite("VRAM\\x00\\x00\\x00\\x01\\x00\\x00\\x20\\x00", 12);',r'''      uint32 length=swap32(0x2000u * machine->cart->chr_ram_banks);
      _fwrite("VRAM\x00\x00\x00\x01", 8);
      _fwrite(&length, 4);''')
s=rep(s,'if (memory_zone_dirty(machine->cart->prg_ram, 0x2000 * machine->cart->prg_ram_banks))','if (machine->cart->prg_ram && machine->cart->prg_ram_banks > 0)')
s=rep(s,'      _fwrite("SRAM\\x00\\x00\\x00\\x01\\x00\\x00\\x20\\x01\\x01", 13);',r'''      uint32 length=swap32(1u + 0x2000u * machine->cart->prg_ram_banks);
      _fwrite("SRAM\x00\x00\x00\x01", 8);
      _fwrite(&length, 4);
      _fwrite("\x01", 1);''')
s=rep(s,'machine->cpu->pc_reg = swap16(*((uint16*)&buffer[0x5]));','machine->cpu->pc_reg = ((uint16)buffer[5]<<8)|buffer[6];')
s=rep(s,'   fclose(file);\n\n   MESSAGE_INFO("state_save: Game saved!\\n");','   if(fclose(file)!=0)return -1;\n\n   MESSAGE_INFO("state_save: Game saved!\\n");')
p.write_text(s)
# Core state I/O occurs exclusively between guest frames. Reject invalid SNSS
# block sizes before handing a file to the original loader.
p=src/"nes_core.h";s=p.read_text()
s=rep(s,'void nes_core_stop(void);','void nes_core_stop(void);\nint nes_core_save(const char *path);\nint nes_core_load(const char *path);\nint nes_core_check(const char *path);')
p.write_text(s)
p=src/"nes_core.c";s=p.read_text()
s=rep(s,'#include "nofrendo.h"','#include "nofrendo.h"\n#include "nes/state.h"\n#include <stdio.h>')
s+=r'''
static uint32_t readbe32(const uint8_t *p){
 return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];
}
int nes_core_check(const char *path){
 if(!active)return -1;
 nes_t *m=nes_getptr();
 FILE *f=fopen(path,"rb");if(!f)return -2;
 uint8_t h[12];int rc=-3;unsigned mask=0;
 if(fseek(f,0,SEEK_END)!=0)goto done;
 long total=ftell(f);if(total<8||total>262144)goto done;
 rewind(f);
 if(fread(h,1,8,f)!=8||memcmp(h,"SNSS",4))goto done;
 uint32_t count=readbe32(h+4);if(count<3||count>6)goto done;
 for(unsigned i=0;i<count;i++){
  if(fread(h,1,12,f)!=12||readbe32(h+4)!=1)goto done;
  uint32_t len=readbe32(h+8),expected=0;unsigned bit=0;
  if(!memcmp(h,"BASR",4)){bit=1;expected=6449;}
  else if(!memcmp(h,"INFO",4)){bit=2;expected=256;}
  else if(!memcmp(h,"SOUN",4)){bit=4;expected=22;}
  else if(!memcmp(h,"VRAM",4)){bit=8;expected=8192u*m->cart->chr_ram_banks;if(!m->cart->chr_ram||!expected)goto done;}
  else if(!memcmp(h,"SRAM",4)){bit=16;expected=1+8192u*m->cart->prg_ram_banks;if(!m->cart->prg_ram||expected==1)goto done;}
  else if(!memcmp(h,"MPRD",4)){bit=32;expected=536;if(!m->mapper->number)goto done;}
  else goto done;
  long pos=ftell(f);
  if((mask&bit)||len!=expected||pos<0||len>(uint32_t)(total-pos))goto done;
  mask|=bit;
  // Mirroring indices must be in range, mapper ROM banks must be valid.
  if(bit==1){
   if(fseek(f,pos+6441,SEEK_SET)||fread(h,1,4,f)!=4)goto done;
   for(int j=0;j<4;j++)if(h[j]>3)goto done;
  }
  if(bit==32){
   if(fread(h,1,8,f)!=8)goto done;
   for(int j=0;j<4;j++)if(((unsigned)h[2*j]*256+h[2*j+1])>=(unsigned)m->cart->prg_rom_banks)goto done;
   if(m->cart->chr_rom_banks){
    for(int j=0;j<8;j++){if(fread(h,1,2,f)!=2)goto done;
     if(((unsigned)h[0]*256+h[1])>=(unsigned)m->cart->chr_rom_banks*8)goto done;}
   }
  }
  if(fseek(f,pos+len,SEEK_SET)!=0)goto done;
 }
 if((mask&7)!=7||ftell(f)!=total)goto done;
 if((m->cart->chr_ram_banks>0)!=!!(mask&8))goto done;
 if((m->cart->prg_ram_banks>0)!=!!(mask&16))goto done;
 if((m->mapper->number>0)!=!!(mask&32))goto done;
 rc=0;
 done:fclose(f);return rc;
}
int nes_core_save(const char *path){
 if(!active)return -1;
 int rc=state_save(path);return rc?rc:nes_core_check(path);
}
int nes_core_load(const char *path){
 int rc=nes_core_check(path);return rc?rc:state_load(path);
}
'''
p.write_text(s)
# Main menu, no additional task or framebuffer. Preserve the upper game frame.
p=src/"main.cpp";s=p.read_text()
s=rep(s,'static bool playing=false,wasDown=false;',r'''static bool playing=false,wasDown=false;
static uint64_t nesSaveId=0;
static uint8_t nesMenuStage=0;
static bool nesMenuArmed=false,nesMenuDown=false;
static int nesMenuPick=-1;
''')
s=rep(s,' int err=nesMode?nes_core_start(rom,bytes,nullptr):core_start(rom,bytes,ram,128*1024,frame);',r''' if(nesMode){
   nesSaveId=14695981039346656037ULL;
   for(size_t i=0;i<bytes;i++){nesSaveId^=rom[i];nesSaveId*=1099511628211ULL;}
   nesMenuStage=0;nesMenuArmed=nesMenuDown=false;nesMenuPick=-1;
 }
 int err=nesMode?nes_core_start(rom,bytes,nullptr):core_start(rom,bytes,ram,128*1024,frame);''')
# mountLibrarySD and the original LCD/touch declarations already precede loop.
s=rep(s,'void loop(){',r'''
#ifdef PRISMA_COMBINED
extern "C" bool prisma_nes_mount_sd();
static bool nesSaveDir(){
 if(!prisma_nes_mount_sd())return false;
 mkdir("/sd/PRISMA",0775);mkdir("/sd/PRISMA/saves",0775);mkdir("/sd/PRISMA/saves/nes",0775);
 struct stat st;
 return stat("/sd/PRISMA/saves/nes",&st)==0&&S_ISDIR(st.st_mode);
}
static void nesSlotPath(char *out,size_t cap,int slot){
 snprintf(out,cap,"/sd/PRISMA/saves/nes/%016llx-%d.snss",(unsigned long long)nesSaveId,slot);
}
static int nesSaveSlot(int slot,bool loadState){
 if(!nesSaveDir())return -20;
 char path[96],tmp[104],bak[104];
 nesSlotPath(path,sizeof(path),slot);
 snprintf(tmp,sizeof(tmp),"%s.tmp",path);snprintf(bak,sizeof(bak),"%s.bak",path);
 if(loadState){
   int rc=nes_core_check(path);
   if(!rc)return nes_core_load(path);
   if(!nes_core_check(bak))return nes_core_load(bak);
   return rc;
 }
 remove(tmp);
 int rc=nes_core_save(tmp);
 if(rc){remove(tmp);return rc;}
 struct stat st;
 bool existed=stat(path,&st)==0;
 if(existed){
   // Keep the last good save until the new file has been validated.
   if(nes_core_check(path)==0){remove(bak);if(rename(path,bak)){remove(tmp);return -21;}}
   else if(remove(path)){remove(tmp);return -21;}
 }
 if(rename(tmp,path)){if(existed&&stat(path,&st)!=0)rename(bak,path);return -22;}
 return 0;
}
static void nesMenuButton(int x,int y,int w,int h,const char *label){
 lcd.fillRoundRect(x,y,w,h,5,0x2124);lcd.drawRoundRect(x,y,w,h,5,0x7bef);
 lcd.setTextSize(2);lcd.setTextColor(0xffff);
 lcd.setCursor(x+(w-int(strlen(label))*12)/2,y+(h-16)/2);lcd.print(label);
}
static void nesMenuPaint(const char *message=nullptr){
 lcd.fillRect(0,360,480,120,0x0842);
 lcd.setTextSize(2);lcd.setTextColor(0xffff);lcd.setCursor(8,364);
 lcd.print(message?message:nesMenuStage==1?"NES PAUSA":nesMenuStage==2?"GRABAR PARTIDA":nesMenuStage==3?"CARGAR PARTIDA":"CONFIRMAR SALIDA?");
 if(nesMenuStage==1){
   nesMenuButton(4,390,115,40,"GRABAR");nesMenuButton(123,390,115,40,"CARGAR");
   nesMenuButton(242,390,115,40,"SALIR");nesMenuButton(361,390,115,40,"VOLVER");
 }else if(nesMenuStage==2||nesMenuStage==3){
   for(int i=0;i<4;i++){
     char label[12];snprintf(label,sizeof(label),"SLOT %d",i+1);
     nesMenuButton(4+119*i,390,115,40,label);
   }
   nesMenuButton(180,435,120,40,"VOLVER");
 }else{
   nesMenuButton(12,400,220,62,"CANCELAR");nesMenuButton(248,400,220,62,"CONFIRMAR");
 }
 lcd.flush(true);
}
static void nesMenuResume(){
 nesMenuStage=0;nesMenuArmed=nesMenuDown=false;nesMenuPick=-1;
 GameVideo::reset();launchRelease=true;frameDeadline=micros();nextPresent=frameSeq;
 perfStart=millis();perfFrames=perfShown=perfWork=perfOver=0;
 queuedFrames=droppedFrames=drawUs=coreUs=maxWork=0;uint32_t u,n;AsyncVideo::stats(u,n);
}
static int nesMenuHit(int x,int y){
 if(nesMenuStage==4){
  if(y>=400&&y<462){if(x>=12&&x<232)return 0;if(x>=248&&x<468)return 1;}
  return -1;
 }
 if(y>=390&&y<430&&x>=4&&x<476&&(x-4)%119<115)return (x-4)/119;
 if(nesMenuStage>=2&&y>=435&&y<475&&x>=180&&x<300)return 4;
 return -1;
}
static void nesMenuTick(){
 markPhase(0);
 if(!nesMenuArmed){if(!npoints)nesMenuArmed=true;return;}
 if(npoints){
   int pick=npoints==1?nesMenuHit(points[0].x,points[0].y):-1;
   if(!nesMenuDown){nesMenuDown=true;nesMenuPick=pick;}
   else if(pick!=nesMenuPick)nesMenuPick=-1;
   return;
 }
 if(!nesMenuDown)return;
 int pick=nesMenuPick;nesMenuDown=false;nesMenuPick=-1;if(pick<0)return;
 if(nesMenuStage==1){
   if(pick==3){nesMenuResume();return;}
   nesMenuStage=pick==0?2:pick==1?3:4;nesMenuPaint();return;
 }
 if(nesMenuStage==4){
   if(pick==1){Serial.println("NES EXIT confirmed");restartToNes();return;}
   nesMenuStage=1;nesMenuPaint();return;
 }
 if(pick==4){nesMenuStage=1;nesMenuPaint();return;}
 bool loading=nesMenuStage==3;
 int rc=nesSaveSlot(pick+1,loading);
 Serial.printf("NES STATE %s id=%016llx slot=%d rc=%d\n",loading?"LOAD":"SAVE",(unsigned long long)nesSaveId,pick+1,rc);
 if(!rc){nesMenuResume();return;}
 char msg[32];snprintf(msg,sizeof(msg),"ERROR SD/SLOT %d (%d)",pick+1,rc);nesMenuPaint(msg);
}
#endif
void loop(){''')
s=rep(s,'  uint8_t keys=0;\n  bool exit=false;',r'''#ifdef PRISMA_COMBINED
  if(nesMode&&nesMenuStage){nesMenuTick();delay(12);return;}
#endif
  uint8_t keys=0;
  bool exit=false;''')
s=rep(s,'    if(nesMode){restartToNes();return;}',r'''    if(nesMode){
      markPhase(0);AsyncVideo::drain();nesMenuStage=1;
      nesMenuArmed=nesMenuDown=false;nesMenuPick=-1;nesMenuPaint();return;
    }''')
p.write_text(s)
for n,d in before.items():assert hashlib.sha256((src/n).read_bytes()).hexdigest()==d,n
# Export only a mount bridge from the existing SD owner translation unit.
# No existing SCUMM function or rendering logic is modified.
p=src/"scumm_clean.cpp";original=p.read_text()
assert original.count("static bool mountLibrarySD(){")==1
bridge='\nextern "C" bool prisma_nes_mount_sd(){return mountLibrarySD();}\n'
p.write_text(original+bridge)
assert hashlib.sha256(p.read_bytes()[:-len(bridge.encode())]).hexdigest()==before["scumm_clean.cpp"]

print("PRISMA015: swapped labels only; paused NES menu, confirmation, four SD slots; SCUMM/DOS/worker intact")
