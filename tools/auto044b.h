#pragma once
// Included immediately before loop(), after the native and DOS handoffs.
#include "auto_upload044b.h"
#include <esp_timer.h>
#include <esp_attr.h>
static constexpr const char* aq="/sd/PRISMA-AUTO.QUEUE",*as="/sd/PRISMA-AUTO.STATE",*ac="/sd/PRISMA-AUTO.CSV",*at="/sd/PRISMA-AUTO.TXT";
static constexpr unsigned AUTO_SECONDS=60;
static unsigned ai=0,ad=AUTO_SECONDS,an=0;
static char arun[32]={},aphase='F',aitem[260]={};
static bool aboot=false,arunning=false,auploadTried=false,aretry=false;
static uint32_t astart=0;
// Independent ESP timer service (task dispatch), not the DOS/SCUMM tick.
// No SD, logging, allocation or locks in the timeout callback.
static constexpr uint32_t AUTO_TIMEOUT_MAGIC=0x41543630u;
struct AutoTimeoutRecord {uint32_t magic,runHash,index;};
RTC_NOINIT_ATTR static AutoTimeoutRecord autoTimeoutRecord;
static esp_timer_handle_t autoDeadline=nullptr;
static uint32_t autoDeadlineHash=0,autoDeadlineIndex=0;
static uint32_t aRunHash(const char* s){
    uint32_t h=2166136261u;
    while(*s)h=(h^uint8_t(*s++))*16777619u;
    return h;
}
static void aDeadlineCallback(void*){
    autoTimeoutRecord.runHash=autoDeadlineHash;
    autoTimeoutRecord.index=autoDeadlineIndex;
    __atomic_store_n(&autoTimeoutRecord.magic,AUTO_TIMEOUT_MAGIC,__ATOMIC_RELEASE);
    esp_restart();
}
static bool aArmDeadline(){
    if(!autoDeadline){
      esp_timer_create_args_t args={};
      args.callback=aDeadlineCallback;args.dispatch_method=ESP_TIMER_TASK;args.name="auto60";
      if(esp_timer_create(&args,&autoDeadline)!=ESP_OK)return false;
    }
    autoDeadlineHash=aRunHash(arun);autoDeadlineIndex=ai;
    __atomic_store_n(&autoTimeoutRecord.magic,0u,__ATOMIC_RELEASE);
    astart=millis();
    return esp_timer_start_once(autoDeadline,uint64_t(AUTO_SECONDS)*1000000ULL)==ESP_OK;
}
static bool aWasHardTimeout(){
    return __atomic_load_n(&autoTimeoutRecord.magic,__ATOMIC_ACQUIRE)==AUTO_TIMEOUT_MAGIC&&
      autoTimeoutRecord.runHash==aRunHash(arun)&&autoTimeoutRecord.index==ai;
}
// Internal NVS guard is committed before launch, and a failed SD write
// leaves it halted. No reboot-driven retry of a permanently failing SD.
struct AGuard {char run[32];uint32_t index,total,seconds;char phase;};
static bool aGuardWrite(unsigned i,char phase){
    AGuard g={};snprintf(g.run,sizeof(g.run),"%s",arun);g.index=i;g.total=an;g.seconds=ad;g.phase=phase;
    Preferences p;if(!p.begin("prisma-auto",false))return false;
    bool ok=p.putBytes("guard",&g,sizeof(g))==sizeof(g);p.end();return ok;
}
static bool aGuardRead(AGuard& g){
    Preferences p;if(!p.begin("prisma-auto",true))return false;
    bool ok=p.getBytesLength("guard")==sizeof(g)&&p.getBytes("guard",&g,sizeof(g))==sizeof(g);p.end();
    return ok&&g.run[0]&&memchr(g.run,0,sizeof(g.run))&&g.total<=300&&g.index<=g.total&&g.seconds>=30&&g.seconds<=180&&strchr("RPFH",g.phase)&&g.phase;
}
static bool aSync(FILE* f){return fflush(f)==0&&fsync(fileno(f))==0;}
static void aHalt(){
    aGuardWrite(ai,'H');aphase='H';arunning=false;
    debug042Log("SC044C AUTO HALTED: checkpoint or SD write failure");debug042Set(false);
    adminOffMagic=0;adminBootChecked=false;adminMode=false;
}
static bool aAlreadyResult(){
    FILE* f=fopen(ac,"rb");if(!f)return false;
    char prefix[64],line[700];snprintf(prefix,sizeof(prefix),"%s,%u,",arun,ai);
    bool found=false;
    while(fgets(line,sizeof(line),f)){
      size_t n=strlen(line);
      if(n>=8&&!strncmp(line,prefix,strlen(prefix))&&!strcmp(line+n-8,",COMMIT\n")){found=true;break;}
    }
    fclose(f);return found;
}
static bool aUploadAllowed(bool manual){
    Preferences p;if(!p.begin("prisma-auto",false))return false;
    // At most one automatic upload attempt per session across hard resets.
    // Explicit web retry is allowed even if the previous upload was interrupted.
    bool ok=(manual||p.getString("upload","")!=arun)&&p.putString("upload",arun)>0;
    p.end();return ok;
}
static bool aSave(unsigned i,char phase){
    FILE* f=fopen(as,"ab");if(!f)return false;
    bool ok=fprintf(f,"\n%s %u %c %u %u\n",arun,i,phase,ad,an)>0&&aSync(f);
    if(fclose(f)!=0)ok=false;
    if(ok)ok=aGuardWrite(i,phase);
    if(ok){ai=i;aphase=phase;}return ok;
}
static bool aLoad(){
    FILE* f=fopen(as,"rb");if(!f)return false;
    char line[100],run[32],phase;unsigned i,d,n;bool ok=false;
    while(fgets(line,sizeof(line),f)){
      if(!strchr(line,'\n'))continue;
      if(sscanf(line,"%31s %u %c %u %u",run,&i,&phase,&d,&n)==5&&strchr("RPF",phase)&&n<=300&&i<=n&&d>=30&&d<=180){
        strcpy(arun,run);ai=i;aphase=phase;ad=d;an=n;ok=true;
      }
    }
    fclose(f);return ok;
}
static bool aItem(unsigned i,char* out,size_t cap){
    FILE* f=fopen(aq,"rb");if(!f)return false;char line[260];bool ok=false;
    for(unsigned j=0;fgets(line,sizeof(line),f);j++)if(j==i){
      char* nl=strchr(line,'\n');if(nl){*nl=0;if(strlen(line)<cap&&line[1]=='\t'){strcpy(out,line);ok=true;}}break;
    }
    fclose(f);return ok;
}
static bool aResult(const char* result,unsigned ms){
    if(aAlreadyResult())return true;
    FILE* f=fopen(ac,"ab");if(!f)return false;
    // Separate a possibly torn last row from the next complete record.
    if(fputc('\n',f)==EOF){fclose(f);return false;}
    bool ok=fprintf(f,"%s,%u,%c,\"",arun,ai,aitem[0])>0;
    for(const char* p=aitem+2;ok&&*p;p++){if(*p=='"')ok=fputc('"',f)!=EOF;if(ok)ok=fputc(*p,f)!=EOF;}
    if(ok)ok=fprintf(f,"\",%s,%u,%u,COMMIT\n",result,ms,(unsigned)esp_reset_reason())>0&&aSync(f);
    if(fclose(f)!=0)ok=false;
    debug042Logf("SC044B AUTO RESULT index=%u status=%s ms=%u path=%s",ai,result,ms,aitem+2);
    debug042Flush(true);
    return ok;
}
static bool aQueueLine(FILE* f,char kind,const char* value){
    if(an>=300||strlen(value)>240||strpbrk(value,"\r\n\t"))return false;
    if(fprintf(f,"%c\t%s\n",kind,value)<=0)return false;
    ++an;return true;
}
static bool aScanDOS(FILE* f,const char* root,bool categories){
    DIR* dir=opendir(root);if(!dir)return true;bool ok=true;
    while(auto* e=readdir(dir)){
      if(e->d_name[0]=='.')continue;
      char path[242];int n=snprintf(path,sizeof(path),"%s/%s",root,e->d_name);
      if(n<0||n>=int(sizeof(path))){ok=false;break;}
      struct stat st;if(stat(path,&st)!=0)continue;
      if(S_ISDIR(st.st_mode)){
        if(categories&&(!strcasecmp(e->d_name,"XT")||!strcasecmp(e->d_name,"386")||!strcasecmp(e->d_name,"486")||!strcasecmp(e->d_name,"386DX")||!strcasecmp(e->d_name,"486DX4")))ok=aScanDOS(f,path,false);
        else ok=aQueueLine(f,'D',path);
      }else if(S_ISREG(st.st_mode)&&dosFileKind(e->d_name))ok=aQueueLine(f,'D',path);
      if(!ok)break;delay(1);
    }
    closedir(dir);return ok;
}
static bool aStart(unsigned seconds){
    if(arunning||(aphase!='F'&&aphase!='H')||!mountLibrarySD())return false;
    if(seconds!=AUTO_SECONDS)return false;
    ad=AUTO_SECONDS;an=0;ai=0;
    snprintf(arun,sizeof(arun),"SC046-%08lx-%08lx",(unsigned long)esp_random(),(unsigned long)esp_random());
    FILE* f=fopen("/sd/PRISMA-AUTO.QTMP","wb");if(!f)return false;
    bool ok=aScanDOS(f,"/sd/DOS",true);
    scanSD();
    if(ok)ok=aQueueLine(f,'F',"monkey");
    for(unsigned j=0;ok&&j<sdCount;j++)ok=aQueueLine(f,'S',sdGames[j].folder);
    if(sdTruncated)ok=false;
    if(!aSync(f))ok=false;if(fclose(f)!=0)ok=false;
    if(!ok||!an){remove("/sd/PRISMA-AUTO.QTMP");return false;}
    // Disable recovery of the previous run before replacing its files.
    if(!aGuardWrite(0,'H'))return false;
    aphase='H';
    debug042Set(false);
    // Keep one prior manual/automatic log locally; new run starts clean.
    remove("/sd/PRISMA-DEBUG-PREV.LOG");rename(debug042Path,"/sd/PRISMA-DEBUG-PREV.LOG");
    if(!debug042Clear()||!debug042Set(true))return false;
    remove(aq);if(rename("/sd/PRISMA-AUTO.QTMP",aq)!=0)return false;
    f=fopen(ac,"wb");if(!f)return false;
    ok=fputs("run,index,engine,path,result,elapsed_ms,boot_reset,record_commit\n",f)>=0;
    if(!aSync(f))ok=false;if(fclose(f)!=0)ok=false;if(!ok)return false;
    remove(as);remove(at);remove("/sd/PRISMA-AUTO.UPLOADED");
    remove("/sd/PRISMA-AUTO.STOP");
    if(!aSave(0,'R'))return false;
    debug042Logf("SC044B AUTO START run=%s count=%u seconds=%u",arun,an,ad);debug042Flush(true);
    aboot=true;auploadTried=false;return true;
}
static void aFinish(){
    debug042Logf("SC044B AUTO FINISH run=%s count=%u dropped=%u full=%d error=%d",arun,an,debug042Dropped(),debug042Full(),debug042WriteError());
    debug042Set(false);
    FILE* f=fopen(at,"wb");bool ok=false;
    if(f){ok=fprintf(f,"Run: %s\nEntries: %u\nDuration limit: %u s\nResults: PRISMA-AUTO.CSV\nRuntime video/CPU observations are not a playability test.\n",arun,an,ad)>0&&aSync(f);if(fclose(f)!=0)ok=false;}
    if(!ok||!aSave(an,'F')){aHalt();homeUI();return;}
    adminOffMagic=0;adminBootChecked=false;adminMode=false;homeUI();
}
static void aRestart(const char* result){
    if(!aResult(result,millis()-astart)||!aSave(ai+1,'R')){
      // Stop instead of risking an infinite reboot loop on a failing SD.
      aHalt();
    }
    if(dosActive)dos_restart_home();else {debug042Flush(true);ESP.restart();}
}
static void aStatus(char* b,size_t cap){
    snprintf(b,cap,"{\"run\":\"%s\",\"index\":%u,\"total\":%u,\"active\":%s,\"halted\":%s,\"uploaded\":%s}",arun,ai,an,(aphase=='R'||aphase=='P')?"true":"false",aphase=='H'?"true":"false",autoUploadDone(arun)?"true":"false");
}
static bool aRetry(){if(aphase!='F'||!arun[0])return false;aretry=true;return true;}
static bool aTick(){
    if(!aboot){
      aboot=true;if(!mountLibrarySD())return false;
      autoUploadImport();
      bool loaded=aLoad();AGuard g={};bool guarded=aGuardRead(g);
      if(guarded){
        if(!loaded||strcmp(g.run,arun)||g.total!=an||g.seconds!=ad||g.phase=='H'){
          snprintf(arun,sizeof(arun),"%s",g.run);ai=g.index;an=g.total;ad=g.seconds;aHalt();return false;
        }
        // SD is written first. Never move backwards if it has a newer checkpoint.
        if(g.index>ai){aHalt();return false;}
        if(g.index==ai&&g.phase=='P'&&aphase=='R')aphase='P';
      }
      if(aphase=='P'){
        bool hard=aWasHardTimeout();
        if(!aItem(ai,aitem,sizeof(aitem))||!aResult(hard?"HARD_TIMEOUT_60S":"RESET_OR_POWER_LOSS",hard?AUTO_SECONDS*1000u:0)||!aSave(ai+1,'R')){aHalt();return false;}
      }
      __atomic_store_n(&autoTimeoutRecord.magic,0u,__ATOMIC_RELEASE);
      // Normalize older unfinished sessions to the new fixed deadline.
      if(aphase=='R'&&ad!=AUTO_SECONDS){ad=AUTO_SECONDS;if(!aSave(ai,'R')){aHalt();return false;}}
      if(aphase!='F'&&aphase!='H')debug042Set(true);
    }
    if(aphase=='H')return false;
    if(aphase=='F'){
      if(arun[0]&&(!auploadTried||aretry)&&!autoUploadDone(arun)&&!dosActive&&!runtimeActive){
        bool manual=aretry;auploadTried=true;aretry=false;
        if(manual)autoUploadImport();
        if(!autoUploadConfigured()){
          upHttpCode=0;upTransport=0;upReport(arun,"NOT_CONFIGURED");
        }else if(aUploadAllowed(manual)){
          debug042Flush(true);
          adminNetworkStop(false);autoUploadRun(arun);adminBootChecked=false;adminOffMagic=0;
        }
      }
      return false;
    }
    if(arunning){
      // Start graceful checkpoint/reboot one second before the hard ceiling.
      // DOS prompt, chooser, loading, graphics and SCUMM all share the same deadline.
      if(dosActive){
        if(millis()-astart>=15000u&&!strcmp(dos_auto_state(),"NEEDS_EXECUTABLE")){aRestart("NEEDS_EXECUTABLE");return true;}
        if(millis()-astart>=(AUTO_SECONDS-1)*1000u){aRestart(dos_auto_state());return true;}
      }else if(runtimeActive){
        if(millis()-astart>=(AUTO_SECONDS-1)*1000u){aRestart(diag.phase>=4?"SCUMM_RENDER_OBSERVED":"SCUMM_RUNTIME_UNVERIFIED");return true;}
      }else {aRestart("START_FAILED");return true;}
      return false;
    }
    if(ai>=an){aFinish();return true;}
    struct stat st;
    if(stat("/sd/PRISMA-AUTO.STOP",&st)==0){remove("/sd/PRISMA-AUTO.STOP");aFinish();return true;}
    if(!aItem(ai,aitem,sizeof(aitem))||!aSave(ai,'P')){aHalt();return false;}
    // Arm before any potentially blocking teardown, SD work or engine startup.
    if(!aArmDeadline()){aHalt();return false;}
    arunning=true;
    adminMode=false;adminNetworkStop(false);
    debug042Set(true);
    debug042Logf("SC044B AUTO TEST index=%u total=%u path=%s",ai,an,aitem+2);debug042Flush(true);
    menuCanvas.release();
    if(aitem[0]=='D'){
      dosActive=dos_start_image(lcd,aitem+2);
      if(!dosActive)aRestart("DOS_START_FAILED");
    }else{
      catalogIndex=0;
      if(aitem[0]=='S'){
        scanSD();bool found=false;
        for(unsigned j=0;j<sdCount;j++)if(!strcmp(sdGames[j].folder,aitem+2)){catalogIndex=j+1;found=true;break;}
        if(!found){aRestart("SCUMM_NOT_FOUND");return true;}
      }
      if(!scumm_start(lcd))aRestart("SCUMM_START_FAILED");
    }
    return true;
}
