#pragma once
// Included immediately before loop(), after the native and DOS handoffs.
#include "auto_upload044b.h"
static constexpr const char* aq="/sd/PRISMA-AUTO.QUEUE",*as="/sd/PRISMA-AUTO.STATE",*ac="/sd/PRISMA-AUTO.CSV",*at="/sd/PRISMA-AUTO.TXT";
static unsigned ai=0,ad=90,an=0;
static char arun[32]={},aphase='F',aitem[260]={};
static bool aboot=false,arunning=false,auploadTried=false,aretry=false;
static uint32_t astart=0;
static bool aSave(unsigned i,char phase){
    FILE* f=fopen(as,"ab");if(!f)return false;
    bool ok=fprintf(f,"%s %u %c %u %u\n",arun,i,phase,ad,an)>0&&fflush(f)==0;
    if(fclose(f)!=0)ok=false;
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
    FILE* f=fopen(ac,"ab");if(!f)return false;
    bool ok=fprintf(f,"%s,%u,%c,\"",arun,ai,aitem[0])>0;
    for(const char* p=aitem+2;ok&&*p;p++){if(*p=='"')ok=fputc('"',f)!=EOF;if(ok)ok=fputc(*p,f)!=EOF;}
    if(ok)ok=fprintf(f,"\",%s,%u,%u\n",result,ms,(unsigned)esp_reset_reason())>0&&fflush(f)==0;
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
    if(arunning||aphase!='F'||!mountLibrarySD())return false;
    if(seconds!=30&&seconds!=90&&seconds!=180)return false;
    ad=seconds;an=0;ai=0;
    snprintf(arun,sizeof(arun),"SC044B-%08lx-%08lx",(unsigned long)esp_random(),(unsigned long)esp_random());
    FILE* f=fopen("/sd/PRISMA-AUTO.QTMP","wb");if(!f)return false;
    bool ok=aScanDOS(f,"/sd/DOS",true);
    scanSD();
    if(ok)ok=aQueueLine(f,'F',"monkey");
    for(unsigned j=0;ok&&j<sdCount;j++)ok=aQueueLine(f,'S',sdGames[j].folder);
    if(sdTruncated)ok=false;
    if(fflush(f)!=0)ok=false;if(fclose(f)!=0)ok=false;
    if(!ok||!an){remove("/sd/PRISMA-AUTO.QTMP");return false;}
    debug042Set(false);
    // Keep one prior manual/automatic log locally; new run starts clean.
    remove("/sd/PRISMA-DEBUG-PREV.LOG");rename(debug042Path,"/sd/PRISMA-DEBUG-PREV.LOG");
    if(!debug042Clear()||!debug042Set(true))return false;
    remove(aq);if(rename("/sd/PRISMA-AUTO.QTMP",aq)!=0)return false;
    f=fopen(ac,"wb");if(!f)return false;
    ok=fputs("run,index,engine,path,result,elapsed_ms,boot_reset\n",f)>=0;
    if(fclose(f)!=0)ok=false;if(!ok)return false;
    remove(as);remove(at);remove("/sd/PRISMA-AUTO.UPLOADED");
    remove("/sd/PRISMA-AUTO.STOP");
    if(!aSave(0,'R'))return false;
    debug042Logf("SC044B AUTO START run=%s count=%u seconds=%u",arun,an,ad);debug042Flush(true);
    aboot=true;auploadTried=false;return true;
}
static void aFinish(){
    if(!aSave(an,'F'))return;
    debug042Logf("SC044B AUTO FINISH run=%s count=%u dropped=%u full=%d error=%d",arun,an,debug042Dropped(),debug042Full(),debug042WriteError());
    debug042Set(false);
    FILE* f=fopen(at,"wb");if(f){fprintf(f,"Run: %s\nEntries: %u\nDuration limit: %u s\nResults: PRISMA-AUTO.CSV\nRuntime video/CPU observations are not a playability test.\n",arun,an,ad);fclose(f);}
    adminOffMagic=0;adminBootChecked=false;adminMode=false;homeUI();
}
static void aRestart(const char* result){
    if(!aResult(result,millis()-astart)||!aSave(ai+1,'R')){
      // Stop instead of risking an infinite reboot loop on a failing SD.
      arunning=false;aphase='F';debug042Log("SC044B AUTO STATE WRITE FAILED");debug042Set(false);
    }
    if(dosActive)dos_restart_home();else {debug042Flush(true);ESP.restart();}
}
static void aStatus(char* b,size_t cap){
    snprintf(b,cap,"{\"run\":\"%s\",\"index\":%u,\"total\":%u,\"active\":%s,\"uploaded\":%s}",arun,ai,an,aphase!='F'?"true":"false",autoUploadDone(arun)?"true":"false");
}
static bool aRetry(){if(aphase!='F'||!arun[0])return false;aretry=true;return true;}
static bool aTick(){
    if(!aboot){
      aboot=true;if(!mountLibrarySD())return false;
      autoUploadImport();
      if(aLoad()&&aphase=='P'){
        if(!aItem(ai,aitem,sizeof(aitem))||!aResult("RESET_OR_POWER_LOSS",0)||!aSave(ai+1,'R')){aphase='F';return false;}
      }
      if(aphase!='F')debug042Set(true);
    }
    if(aphase=='F'){
      if(arun[0]&&(!auploadTried||aretry)&&!autoUploadDone(arun)&&!dosActive&&!runtimeActive){
        auploadTried=true;aretry=false;
        if(autoUploadConfigured()){
          adminNetworkStop(false);autoUploadRun(arun);adminBootChecked=false;adminOffMagic=0;
        }
      }
      return false;
    }
    if(arunning){
      if(dosActive){
        const char* state=dos_auto_state();
        if(!strcmp(state,"NEEDS_EXECUTABLE")){aRestart(state);return true;}
        if(millis()-astart>=ad*1000u){aRestart(state);return true;}
      }else if(runtimeActive){
        if(millis()-astart>=ad*1000u){aRestart(diag.phase>=4?"SCUMM_RENDER_OBSERVED":"SCUMM_RUNTIME_UNVERIFIED");return true;}
      }else {aRestart("START_FAILED");return true;}
      return false;
    }
    if(ai>=an){aFinish();return true;}
    struct stat st;
    if(stat("/sd/PRISMA-AUTO.STOP",&st)==0){remove("/sd/PRISMA-AUTO.STOP");aFinish();return true;}
    if(!aItem(ai,aitem,sizeof(aitem))||!aSave(ai,'P')){aphase='F';debug042Set(false);return false;}
    adminMode=false;adminNetworkStop(false);
    debug042Set(true);
    debug042Logf("SC044B AUTO TEST index=%u total=%u path=%s",ai,an,aitem+2);debug042Flush(true);
    astart=millis();arunning=true;menuCanvas.release();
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
