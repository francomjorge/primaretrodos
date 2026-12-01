#!/usr/bin/env python3
"""CLEAN004B: restore SC028/SC039 SD mount and extracted-folder detection."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"src/scumm_clean.cpp"
s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:140],s.count(a))
    s=s.replace(a,b,1)
def cut(a,b,new):
    global s
    i=s.index(a);j=s.index(b,i);s=s[:i]+new+s[j:]
rep('char folder[64],id[24];','char folder[200],id[24],path[224];')
rep('static GameInfo sdGames[maxSDGames];','static GameInfo* sdGames=nullptr;')
cut('static const char* scRoot=','extern "C" void prisma_diag_line(int,const char*,...);',r'''extern "C" void prisma_diag_line(int,const char*,...);
static bool mountLibrarySD(){
    pinMode(39,OUTPUT);digitalWrite(39,HIGH);
    pinMode(42,OUTPUT);digitalWrite(42,HIGH);
    if(!sdMounted){
        SPI.begin(48,41,47,42);
        const uint32_t clocks[]={4000000,400000};
        for(uint32_t hz:clocks){
            sdMounted=SD.begin(42,SPI,hz,"/sd",10,false);
            Serial.printf("SCUMM SD hz=%lu mounted=%d\n",(unsigned long)hz,sdMounted);
            if(sdMounted)break;
            SD.end();digitalWrite(42,HIGH);delay(20);
        }
    }
    return sdMounted;
}
static bool detectExtracted039(char* path,size_t cap,char* id,unsigned idCap){
    if(prisma_detect_sd(path,id,idCap))return true;
    DIR* d=opendir(path);
    if(!d){prisma_diag_line(2,"SCUMM DETECT opendir failed %s errno=%d",path,errno);return false;}
    char winner[224]={},winnerId[24]={};unsigned matches=0,visited=0;
    bool incomplete=false;
    while(auto* e=readdir(d)){
        if(e->d_name[0]=='.')continue;
        char child[224];int n=snprintf(child,sizeof(child),"%s/%s",path,e->d_name);
        if(n<0||n>=int(sizeof(child)))continue;
        struct stat st;if(stat(child,&st)!=0||!S_ISDIR(st.st_mode))continue;
        if(++visited>32){incomplete=true;break;}
        char detected[24]={};
        if(prisma_detect_sd(child,detected,sizeof(detected))){
            if(++matches==1){snprintf(winner,sizeof(winner),"%s",child);snprintf(winnerId,sizeof(winnerId),"%s",detected);}
            else break;
        }
        delay(1);
    }
    closedir(d);
    if(matches!=1||incomplete){
        prisma_diag_line(2,"SCUMM WRAPPER rejected path=%s matches=%u limit=%d",path,matches,incomplete);return false;
    }
    if(strlen(winner)>=cap||strlen(winnerId)>=idCap)return false;
    prisma_diag_line(2,"SCUMM WRAPPER resolved %s -> %s id=%s",path,winner,winnerId);
    snprintf(path,cap,"%s",winner);snprintf(id,idCap,"%s",winnerId);return true;
}
static void scanSCUMMRoot(const char* root){
    DIR* dir=opendir(root);
    if(!dir){prisma_diag_line(2,"SCUMM SCAN unavailable %s",root);return;}
    prisma_diag_line(2,"SCUMM SCAN root=%s",root);
    while(auto* entry=readdir(dir)){
        const char* n=entry->d_name;
        if(n[0]=='.'||!n[0])continue;
        if(strlen(n)>=sizeof(sdGames[0].folder)){sdSkipped++;prisma_diag_line(2,"SCUMM REJECT long name %.100s",n);continue;}
        char path[224];int len=snprintf(path,sizeof(path),"%s/%s",root,n);
        if(len<0||len>=int(sizeof(path))){sdSkipped++;prisma_diag_line(2,"SCUMM REJECT path too long %.80s",n);continue;}
        struct stat st;
        if(stat(path,&st)!=0||!S_ISDIR(st.st_mode))continue;
        if(sdCount==maxSDGames){sdTruncated=true;break;}
        char id[24]={};
        if(!detectExtracted039(path,sizeof(path),id,sizeof(id))||!findGameMeta(id)){
            sdSkipped++;prisma_diag_line(2,"SCUMM REJECT unsupported or unrecognized %s",path);continue;
        }
        bool duplicate=false;
        for(unsigned i=0;i<sdCount;i++)if(!strcasecmp(sdGames[i].path,path)){duplicate=true;break;}
        if(duplicate)continue;
        snprintf(sdGames[sdCount].folder,sizeof(sdGames[0].folder),"%s",n);
        snprintf(sdGames[sdCount].id,sizeof(sdGames[0].id),"%s",id);
        snprintf(sdGames[sdCount].path,sizeof(sdGames[0].path),"%s",path);
        sdCount++;prisma_diag_line(2,"SCUMM DETECT id=%s path=%s",id,path);
        delay(1);
    }
    closedir(dir);
}
static void scanSD(){
    sdCount=0;sdSkipped=0;sdTruncated=false;catalogIndex=0;
    if(!mountLibrarySD())return;
    if(!sdGames)sdGames=(GameInfo*)heap_caps_calloc(maxSDGames,sizeof(GameInfo),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
    if(!sdGames){prisma_diag_line(2,"SCUMM ERROR no PSRAM for catalog");return;}
    // Existing layouts are always scanned, even when the new 486 directory exists.
    scanSCUMMRoot("/sd/SCUMMVM");
    scanSCUMMRoot("/sd/roms/scummvm");
    scanSCUMMRoot("/sd/486");
    for(unsigned i=1;i<sdCount;i++){
        for(unsigned j=i;j>0&&strcasecmp(findGameMeta(sdGames[j].id)->title1,findGameMeta(sdGames[j-1].id)->title1)<0;j--){
            GameInfo tmp=sdGames[j];sdGames[j]=sdGames[j-1];sdGames[j-1]=tmp;
        }
    }
    prisma_diag_line(2,"SCUMM SCAN complete count=%u skipped=%u truncated=%d",sdCount,sdSkipped,sdTruncated);
}
''')
rep('snprintf(path,256,"%s/%s",scRoot,name);','snprintf(path,256,"%s",sdGames[catalogIndex-1].path);')
rep('if(kind==0||kind==1||kind==3||strstr(buf,"ERROR")||strstr(buf,"SAVE"))','if(kind==0||kind==1||kind==3||strstr(buf,"ERROR")||strstr(buf,"SAVE")||!strncmp(buf,"SCUMM ",6))')
rep('    if(!sdCount)RetroUI::center(d,240,220,sdMounted?"SIN JUEGOS":"INSERTAR SD",2,0xffff);',r'''    if(!sdCount)RetroUI::center(d,240,220,sdMounted?"SIN JUEGOS DETECTADOS":"INSERTAR SD",2,0xffff);
    char skipped[64];snprintf(skipped,sizeof(skipped),"NO DET: %u / ZIP: EXTRAER",sdSkipped);
    RetroUI::center(d,240,413,skipped,1,0x9cfa);
    RetroUI::button(d,166,436,148,32,"ESCANEAR",t);''')
rep('                if(hit(p,12,436,100,32))','                if(hit(p,166,436,148,32)){SD.end();sdMounted=false;scanSD();firstRow=0;scumm_list();}\n                else if(hit(p,12,436,100,32))')
rep('    int rc=prisma_scumm_run();',r'''    char launchTarget[256]={},launchPath[256]={};
    prisma_game_choice(launchTarget,launchPath);
    prisma_diag_line(2,"SCUMM START target=%s path=%s id=%s",launchTarget,launchPath,prisma_selected_id());
    int rc=prisma_scumm_run();
    prisma_diag_line(2,"SCUMM RETURN rc=%d target=%s path=%s",rc,launchTarget,launchPath);''')
assert 'scRoot' not in s
p.write_text(s)
print("CLEAN004B: restored SC028 SPI retries, SC039 nested detection, all three roots, manual rescan and actual launch paths")
