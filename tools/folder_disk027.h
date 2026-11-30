// SC027: synthesize a DOS FAT16 drive from one selected SD directory.
// Volatile sector writes in PSRAM only; no modifications to source files.
// SC044: grow PSRAM metadata as needed; virtual DOS aliases never rename SD files.
#include "engine100.h"
#include <dirent.h>
#include <ctype.h>
#include <errno.h>
#include <sys/stat.h>
class FolderDisk final : public Faux86::DiskInterface {
 static constexpr uint32_t sectorSize=512,spc=4,part=63,fatSectors=64,rootSectors=128;
 static constexpr uint32_t diskSectors=65536,partSectors=64*16*63-part;
 static constexpr uint32_t rootStart=part+1+2*fatSectors,dataStart=rootStart+rootSectors;
 static constexpr uint32_t clusters=(part+partSectors-dataStart)/spc;
 static constexpr unsigned maxNodes=4096,initialNodes=128,cacheCount=32,cacheSize=4096,overlayCount=512;
 struct Node {
   char path[256],name[11];
   uint32_t bytes;
   uint16_t parent,slot,children,first,blocks;
   bool dir;
 };
 Node* nodes=nullptr;
 uint16_t* fat=nullptr;
 uint16_t* owner=nullptr;
 unsigned count=1,nodeCapacity=0;
 bool valid=false;
 uint64_t pos=0;
 FILE* file=nullptr;
 unsigned fileNode=0;
 struct CacheSlot {uint32_t key=UINT32_MAX;unsigned used=0;};
 CacheSlot cache[cacheCount];
 uint8_t* cacheData=nullptr;
 uint8_t* resident=nullptr;
 uint32_t* residentOffsets=nullptr;
 uint8_t* overlay=nullptr;
 uint32_t overlayTags[overlayCount];
 unsigned overlayUsed=0;
 bool overlayFailed=false;
 char launch[13]={};
 bool carmen=false,pad=false,configured=false,classic071=false;
 uint16_t* choices=nullptr;
 unsigned choiceCount=0;
 int autoChoice=-1;
 static bool executable(const Node& n){
   return !n.dir&&n.bytes&&(!memcmp(n.name+8,"EXE",3)||!memcmp(n.name+8,"COM",3)||!memcmp(n.name+8,"BAT",3));
 }
 static void filename(const Node& n,char* out){
   unsigned b=0;for(unsigned i=0;i<8&&n.name[i]!=' ';i++)out[b++]=n.name[i];
   unsigned ext=0;for(unsigned i=8;i<11&&n.name[i]!=' ';i++)++ext;
   if(ext){out[b++]='.';for(unsigned i=0;i<ext;i++)out[b++]=n.name[8+i];}
   out[b]=0;
 }
 static bool safeShellName(const char* s){
   for(;*s;s++)if(!((*s>='A'&&*s<='Z')||(*s>='0'&&*s<='9')||*s=='_'||*s=='-'||*s=='~'||*s=='.'))return false;
   return true;
 }
 bool commandParts(unsigned id,char* dir,size_t cap,char* cmd)const{
   if(id==0||id>=count||!executable(nodes[id]))return false;
   filename(nodes[id],cmd);
   if(!safeShellName(cmd))return false;
   uint16_t parents[8];unsigned n=0,p=nodes[id].parent;
   while(p){if(n>=8||p>=count)return false;parents[n++]=p;p=nodes[p].parent;}
   if(cap<2)return false;
   strcpy(dir,"\\");
   while(n){
     char name[13];filename(nodes[parents[--n]],name);
     if(!safeShellName(name))return false;
     size_t len=strlen(dir),add=strlen(name);
     if(len+add+2>cap)return false;
     if(len>1)strcat(dir,"\\");
     strcat(dir,name);
   }
   return true;
 }
 static void normalized(const char* in,char* out,size_t cap){
   unsigned k=0;
   for(;*in&&k+1<cap;in++){
     unsigned c=toupper((unsigned char)*in);
     if((c>='A'&&c<='Z')||(c>='0'&&c<='9'))out[k++]=char(c);
   }
   out[k]=0;
 }
 static bool utility(const char* stem){
   const char* names[]={"SETUP","INSTALL","CONFIG","UNINST","UNINSTALL","README","SOUND","SETSOUND","SNDSETUP","TEST","DEMO","HELP","DOSBOX","DOS4GW","CWSDPMI","MOUSE","EDIT","PRINT","INTRO","CRACK","PATCH"};
   for(auto* n:names)if(!strcmp(stem,n))return true;
   return !strncmp(stem,"SETUP",5)||!strncmp(stem,"INSTALL",7)||!strncmp(stem,"UNINST",6);
 }
 int score(unsigned id,const char* folder)const{
   char name[13],stem[13];filename(nodes[id],name);
   strcpy(stem,name);char* dot=strrchr(stem,'.');if(dot)*dot=0;
   if(utility(stem))return -1;
   char norm[16];normalized(stem,norm,sizeof(norm));
   if(!strcmp(stem,"PRISMA"))return !strcmp(name,"PRISMA.BAT")?1000:0;
   int rank=0;
   if(strlen(norm)>=3&&(!strcmp(folder,norm)||strstr(folder,norm)))rank=300;
   struct Alias{const char* folder;const char* stem;};
   static const Alias aliases[]={
     {"OUTRUN","OUTRUN"},{"OUTRUN","OUTRUN1"},{"OUTRUN","OUTRUN2"},
     {"CARMEN","CARMEN"},{"CARMEN","WORLD"},{"CARMEN","CARMEN2"},{"CARMEN","WITWICS"},
     {"PERSIA","PRINCE"},{"PRINCE","PRINCE"},{"STREETROD2","SR2"},{"STREETROD2","STREET2"},
     {"STREETROD2","STREET"},{"STREETROD","SR"},{"SIMCITY","SIMCITY"},{"CIVILIZATION","CIV"},
     {"COLONIZATION","COLONIZE"},{"SR2PC","SR"},{"INCREDIBLE","TIM"},{"WOLFENSTEIN","WOLF3D"},
     {"DUKE","DUKE3D"},{"GRANDTHEFTAUTO","GTA"},{"COMMANDCONQUER","CNC"},
     {"UFO","UFO"},{"UFO","GEOSCAPE"}
   };
   for(const auto& a:aliases)if(strstr(folder,a.folder)&&!strcmp(stem,a.stem))rank=(rank>400?rank:400);
   if(!strcmp(folder,"COL")&&!strcmp(stem,"COLONIZE"))rank=500;
   const char* generic[]={"START","PLAY","RUN","GAME","GO","LAUNCH"};
   for(auto* g:generic)if(!strcmp(stem,g))rank=(rank>100?rank:100);
   if(rank>0){
     // Favor matching batch wrappers, then executable over COM if the names
     // match; unknown programs with multiple candidates remain a choice.
     if(!memcmp(nodes[id].name+8,"BAT",3))rank+=20;
     else if(!memcmp(nodes[id].name+8,"EXE",3))rank+=10;
   }
   return rank;
 }
 void chooseLaunch(const char* path){
   const char* leaf=strrchr(path,'/');leaf=leaf?leaf+1:path;
   char folder[256];normalized(leaf,folder,sizeof(folder));
   carmen=strstr(folder,"CARMEN")!=nullptr;
   int best=-1;unsigned ties=0,eligible=0,lastEligible=0;
   for(unsigned i=1;i<count;i++){
     if(!executable(nodes[i]))continue;
     char dir[96],cmd[13];
     if(!commandParts(i,dir,sizeof(dir),cmd)){Serial.printf("SC032 DOS skip unsafe path %s\n",nodes[i].path);continue;}
     int rank=score(i,folder);
     choices[choiceCount]=i;
     Serial.printf("SC032 DOS candidate %u %s %s rank=%d\n",choiceCount,dir,cmd,rank);
     if(rank>=0){
       ++eligible;lastEligible=choiceCount;
       if(rank>best){best=rank;autoChoice=choiceCount;ties=1;}
       else if(rank==best)++ties;
     }
     ++choiceCount;
   }
   if(eligible==1)autoChoice=lastEligible;
   else if(best<=0||ties!=1)autoChoice=-1;
   if(autoChoice>=0)filename(nodes[choices[autoChoice]],launch);
   Serial.printf("SC032 DOS launch=%s candidates=%u eligible=%u\n",launch[0]?launch:"CHOOSER",choiceCount,eligible);
 }
 // PRISMA.TXT is appliance metadata, not a guest command script.
 // Only an exact path to an existing candidate and a control profile.
 bool applyProfile(const char* root){
   char path[280];int n=snprintf(path,sizeof(path),"%s/PRISMA.TXT",root);
   if(n<0||n>=int(sizeof(path)))return false;
   struct stat st;
   if(stat(path,&st)!=0)return errno==ENOENT;
   if(!S_ISREG(st.st_mode)||st.st_size<1||st.st_size>1024)return false;
   FILE* f=fopen(path,"rb");if(!f)return false;
   char buf[1025];size_t got=fread(buf,1,size_t(st.st_size),f);fclose(f);
   if(got!=size_t(st.st_size)||memchr(buf,0,got))return false;
   buf[got]=0;
   char exec[110]={};bool hasControl=false,hasEmulator=false;
   char* save=nullptr;
   for(char* line=strtok_r(buf,"\r\n",&save);line;line=strtok_r(nullptr,"\r\n",&save)){
     while(*line==' '||*line=='\t')++line;
     char* end=line+strlen(line);
     while(end>line&&(end[-1]==' '||end[-1]=='\t'))*--end=0;
     if(!*line||*line=='#'||*line==';')continue;
     if(!strcasecmp(line,"[TECHNICAL]")||!strcasecmp(line,"[DESCRIPTION]"))continue;
     if(!strncasecmp(line,"EXEC=",5)&&!exec[0]){
       const char* value=line+5;
       if(*value=='\\'||*value=='/')++value;
       size_t len=strlen(value);if(!len||len>=sizeof(exec))return false;
       for(unsigned i=0;i<len;i++){
         char c=toupper((unsigned char)value[i]);if(c=='/')c='\\';
         if(!((c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='~'||c=='.'||c=='\\'))return false;
         exec[i]=c;
       }
     }else if(!strncasecmp(line,"CONTROLS=",9)&&!hasControl){
       const char* value=line+9;
       if(!strcasecmp(value,"CARMEN")){carmen=true;pad=false;}
       else if(!strcasecmp(value,"PAD")){carmen=false;pad=true;}
       else if(!strcasecmp(value,"MOUSE")){carmen=false;pad=false;}
       else return false;
       hasControl=true;
     }else if(!strncasecmp(line,"EMULATOR=",9)&&!hasEmulator){
       const char* value=line+9;
       const auto* engine=prismaEngineResolve100("DOS",value);
       if(!*value||!engine)return false;
       classic071=!strcmp(engine->profile,"CLASSIC071");
       hasEmulator=true;
     }else if(!strncasecmp(line,"TITLE=",6)||!strncasecmp(line,"YEAR=",5)||!strncasecmp(line,"COMPANY=",8)||!strncasecmp(line,"DESCRIPTION=",12)||!strncasecmp(line,"IMAGE=",6)||!strncasecmp(line,"PUBLISHER=",10)||!strncasecmp(line,"GENRE=",6)||!strncasecmp(line,"LANGUAGE=",9)){
       // Launcher metadata, not a DOS execution option.
     }else return false;
   }
   Serial.printf("SC038 EMULATOR=%s\n",classic071?"CLASSIC071":"CURRENT");
   if(!exec[0])return true;
   for(unsigned i=0;i<choiceCount;i++){
     char dir[96],cmd[13],candidate[110];
     if(!commandParts(choices[i],dir,sizeof(dir),cmd))continue;
     int n=snprintf(candidate,sizeof(candidate),"%s%s%s",dir+1,dir[1]?"\\":"",cmd);
     if(n<0||n>=int(sizeof(candidate)))continue;
     if(!strcmp(candidate,exec)){
       autoChoice=i;strcpy(launch,cmd);configured=true;
       Serial.printf("SC035 PROFILE EXEC=%s CONTROLS=%s\n",candidate,carmen?"CARMEN":pad?"PAD":"MOUSE");
       return true;
     }
   }
   return false;
 }
 int overlayFind(uint32_t lba)const{
   for(unsigned i=0;i<overlayUsed;i++)if(overlayTags[i]==lba)return int(i);
   return -1;
 }
 static void put16(uint8_t* p,uint16_t v){p[0]=v;p[1]=v>>8;}
 static void put32(uint8_t* p,uint32_t v){put16(p,v);put16(p+2,v>>16);}
 static bool shortName(const char* in,char* out){
   memset(out,' ',11);
   const char* dot=strchr(in,'.');
   if(dot&&strchr(dot+1,'.'))return false;
   size_t base=dot?size_t(dot-in):strlen(in),ext=dot?strlen(dot+1):0;
   if(!base||base>8||ext>3||(dot&&!ext))return false;
   for(unsigned i=0;i<base+ext;i++){
     unsigned c=(unsigned char)in[i<base?i:i+1];
     if(c>='a'&&c<='z')c-=32;
     if(!((c>='A'&&c<='Z')||(c>='0'&&c<='9')||strchr("!#$%&'()-@^_{}~",c)))return false;
     out[i<base?i:8+i-base]=char(c);
   }
   return true;
 }
 bool growNodes(){
   if(count<nodeCapacity)return true;
   if(nodeCapacity>=maxNodes)return false;
   unsigned next=nodeCapacity?min<unsigned>(nodeCapacity*2,maxNodes):initialNodes;
   Node* fresh=(Node*)ps_calloc(next,sizeof(Node));
   if(!fresh)return false;
   if(nodes){memcpy(fresh,nodes,count*sizeof(Node));free(nodes);}
   nodes=fresh;nodeCapacity=next;
   Serial.printf("SC044 FS GROW nodes=%u bytes=%u\n",next,unsigned(next*sizeof(Node)));
   return true;
 }
 bool nameUsed(unsigned parent,const char* candidate)const{
   for(unsigned i=1;i<count;i++)
     if(nodes[i].parent==parent&&!memcmp(nodes[i].name,candidate,11))return true;
   return false;
 }
 // Reserve exact short names even when readdir returns a long name first.
 // Scan only when an alias is needed; do not touch the host directory.
 bool aliasName(unsigned parent,const char* original,char* out){
   const char* dot=strrchr(original,'.');
   if(dot==original)dot=nullptr;
   char stem[9]={},ext[4]={};unsigned n=0;
   for(const char* p=original;*p&&p!=dot&&n<8;p++){
     unsigned c=toupper((unsigned char)*p);
     if((c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_')stem[n++]=char(c);
   }
   if(!n){strcpy(stem,"FILE");n=4;}
   if(dot){unsigned e=0;for(const char* p=dot+1;*p&&e<3;p++){
     unsigned c=toupper((unsigned char)*p);
     if((c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_')ext[e++]=char(c);
   }}
   DIR* scan=opendir(nodes[parent].path);if(!scan)return false;
   bool found=false;
   for(unsigned k=1;k<=maxNodes;k++){
     char suffix[8],alias[13];snprintf(suffix,sizeof(suffix),"~%u",k);
     unsigned take=min<unsigned>(n,8-strlen(suffix));
     snprintf(alias,sizeof(alias),"%.*s%s%s%s",int(take),stem,suffix,ext[0]?".":"",ext);
     if(!shortName(alias,out)||nameUsed(parent,out))continue;
     rewinddir(scan);bool reserved=false;
     while(auto* entry=readdir(scan)){
       char exact[11];
       if(shortName(entry->d_name,exact)&&!memcmp(exact,out,11)){reserved=true;break;}
     }
     if(!reserved){Serial.printf("SC044 FS ALIAS parent=%s original=%s dos=%s\n",nodes[parent].path,original,alias);found=true;break;}
     if((k&15)==0)delay(1);
   }
   closedir(scan);return found;
 }
 bool walk(unsigned parent,unsigned depth){
   if(depth>6)return false;
   DIR* d=opendir(nodes[parent].path);
   if(!d)return false;
   bool ok=true;
   while(auto* e=readdir(d)){
     const char* name=e->d_name;
     if(!strcmp(name,".")||!strcmp(name,".."))continue;
     if((parent==0&&(!strcasecmp(name,"PRISMA.TXT")||!strcasecmp(name,"PRCOVER.BMP")))||name[0]=='.'||!strcasecmp(name,"DESKTOP.INI")||!strcasecmp(name,"THUMBS.DB"))continue;
     if(parent==0&&nodes[0].children>=rootSectors*16){Serial.printf("SC044 FS ERROR root entries limit=%u path=%s\n",rootSectors*16,nodes[0].path);ok=false;break;}
     if(!growNodes()){Serial.printf("SC044 FS ERROR node allocation count=%u limit=%u path=%s\n",count,maxNodes,nodes[parent].path);ok=false;break;}
     Node& n=nodes[count];
     if(shortName(name,n.name)){
       if(nameUsed(parent,n.name)){Serial.printf("SC044 FS ERROR duplicate DOS name path=%s name=%s\n",nodes[parent].path,name);ok=false;break;}
     }else if(!aliasName(parent,name,n.name)){
       Serial.printf("SC044 FS ERROR alias path=%s name=%s\n",nodes[parent].path,name);ok=false;break;
     }
     const char* ext=strrchr(name,'.');
     if(ext&&(!strcasecmp(ext,".IMG")||!strcasecmp(ext,".IMA")))Serial.printf("SC044 FS IMAGE detected parent=%s name=%s (not mounted by folder adapter)\n",nodes[parent].path,name);
     int len=snprintf(n.path,sizeof(n.path),"%s/%s",nodes[parent].path,name);
     struct stat st;
     if(len<0||len>=int(sizeof(n.path))||stat(n.path,&st)!=0){ok=false;break;}
     if(!S_ISREG(st.st_mode)&&!S_ISDIR(st.st_mode)){ok=false;break;}
     if(st.st_size<0||uint64_t(st.st_size)>uint64_t(clusters)*spc*512){ok=false;break;}
     n.dir=S_ISDIR(st.st_mode);n.bytes=n.dir?0:st.st_size;
     n.parent=parent;n.slot=nodes[parent].children++;
     unsigned id=count++;
     if(n.dir&&!walk(id,depth+1)){ok=false;break;}
     if((count&15)==0)delay(1);
   }
   closedir(d);return ok;
 }
 void directoryEntry(uint8_t* b,unsigned id){
   const Node& n=nodes[id];memcpy(b,n.name,11);
   b[11]=n.dir?0x10:0x20; // writes redirected to volatile PSRAM overlay
   put16(b+24,0x0021); // valid DOS date: 1980-01-01
   put16(b+26,n.first);put32(b+28,n.bytes);
 }
 void directorySector(uint8_t* b,unsigned id,unsigned sector){
   for(unsigned j=0;j<16;j++){
     unsigned slot=sector*16+j;
     uint8_t* dst=b+j*32;
     if(id&&slot<2){
       memset(dst,' ',11);dst[0]='.';if(slot)dst[1]='.';
       dst[11]=0x10;put16(dst+26,slot?nodes[nodes[id].parent].first:nodes[id].first);
       continue;
     }
     if(id)slot-=2;
     if(slot>=nodes[id].children)continue;
     for(unsigned k=1;k<count;k++)if(nodes[k].parent==id&&nodes[k].slot==slot){directoryEntry(dst,k);break;}
   }
 }
 bool sector(uint32_t lba,uint8_t* b){
   int changed=overlayFind(lba);
   if(changed>=0){memcpy(b,overlay+changed*512,512);return true;}
   memset(b,0,512);
   if(lba==0){
     // Nonbootable MBR; BIOS boots FreeDOS from internal A:. Geometry
     // follows the pinned Faux86 non-active partition fallback (16x63).
     uint8_t* p=b+446;p[1]=1;p[2]=1;p[3]=0;p[4]=0x06;p[5]=15;p[6]=63;p[7]=63;
     put32(p+8,part);put32(p+12,partSectors);b[510]=0x55;b[511]=0xaa;return true;
   }
   if(lba==part){
     b[0]=0xeb;b[1]=0x3c;b[2]=0x90;memcpy(b+3,"PRISMA27",8);
     put16(b+11,512);b[13]=spc;put16(b+14,1);b[16]=2;
     put16(b+17,rootSectors*16);put16(b+19,partSectors);b[21]=0xf8;put16(b+22,fatSectors);
     put16(b+24,63);put16(b+26,16);put32(b+28,part);b[36]=0x80;b[38]=0x29;
     put32(b+39,0x27272727);memcpy(b+43,"PRISMA     ",11);memcpy(b+54,"FAT16   ",8);
     b[510]=0x55;b[511]=0xaa;return true;
   }
   if(lba>part&&lba<rootStart){
     uint32_t offset=((lba-part-1)%fatSectors)*256;
     for(unsigned i=0;i<256&&offset+i<clusters+2;i++)put16(b+i*2,fat[offset+i]);
     return true;
   }
   if(lba>=rootStart&&lba<dataStart){directorySector(b,0,lba-rootStart);return true;}
   if(lba<dataStart||lba>=part+partSectors)return true;
   uint32_t rel=lba-dataStart,cl=rel/spc+2;
   if(cl>=clusters+2)return true;
   unsigned id=owner[cl];if(!id)return true;
   Node& n=nodes[id];
   uint32_t offset=(cl-n.first)*spc+rel%spc;
   if(n.dir){directorySector(b,id,offset);return true;}
   offset*=512;if(offset>=n.bytes)return true;
   if(resident){memcpy(b,resident+residentOffsets[id]+offset,min<uint32_t>(512,n.bytes-offset));++diskHits;return true;}
   uint32_t page=offset/cacheSize,key=(id<<16)|page;
   unsigned slot=(id*17+page)%cacheCount;
   unsigned want=min<uint32_t>(512,n.bytes-offset);
   if(cacheData&&cache[slot].key==key){
     memcpy(b,cacheData+slot*cacheSize+offset%cacheSize,want);++diskHits;return true;
   }
   if(fileNode!=id||!file){if(file)fclose(file);file=fopen(n.path,"rb");fileNode=id;}
   if(!file)return false;
   if(cacheData){
     unsigned bytes=min<uint32_t>(cacheSize,n.bytes-page*cacheSize);
     if(fseek(file,page*cacheSize,SEEK_SET)!=0)return false;
     uint8_t* dst=cacheData+slot*cacheSize;
     cache[slot].key=UINT32_MAX;
     if(fread(dst,1,bytes,file)!=bytes)return false;
     cache[slot].key=key;cache[slot].used=bytes;
     memcpy(b,dst+offset%cacheSize,want);return true;
   }
   return fseek(file,offset,SEEK_SET)==0&&fread(b,1,want,file)==want;
 }
public:
 explicit FolderDisk(const char* path){
   if(!growNodes())return;
   fat=(uint16_t*)ps_calloc(clusters+2,sizeof(uint16_t));
   owner=(uint16_t*)ps_calloc(clusters+2,sizeof(uint16_t));
   if(!nodes||!fat||!owner||strlen(path)>=sizeof(nodes[0].path))return;
   strcpy(nodes[0].path,path);nodes[0].dir=true;
   if(!walk(0,0)||!nodes[0].children)return;
   uint32_t next=2;fat[0]=0xfff8;fat[1]=0xffff;
   for(unsigned i=1;i<count;i++){
     Node& n=nodes[i];
     uint32_t bytes=n.dir?(n.children+2)*32:n.bytes;
     uint32_t blocks=(bytes+spc*512-1)/(spc*512);
     if(next+blocks>clusters+2)return;
     n.first=blocks?next:0;n.blocks=blocks;
     for(unsigned j=0;j<blocks;j++){owner[next]=i;fat[next]=j+1==blocks?0xffff:next+1;next++;}
   }
   choices=(uint16_t*)ps_calloc(count,sizeof(uint16_t));
   residentOffsets=(uint32_t*)ps_calloc(count,sizeof(uint32_t));
   if(!choices||!residentOffsets){Serial.printf("SC044 FS ERROR index allocation count=%u\n",count);return;}
   cacheData=(uint8_t*)ps_calloc(cacheCount,cacheSize);
   chooseLaunch(path);
   if(!applyProfile(path)){Serial.println("SC035 invalid PRISMA.TXT or executable absent");return;}
   Serial.printf("PRISMA100 DOS category=%s engine=%s\n",prismaDosClass100(path),classic071?"dos-classic071":"dos-current");
   valid=true;
   Serial.printf("SC027 FAT16 nodes=%u used_clusters=%u PSRAM_metadata=%u\n",count,next-2,unsigned(nodeCapacity*sizeof(Node)+count*6+4*(clusters+2)));
 }
 ~FolderDisk(){if(file)fclose(file);free(nodes);free(fat);free(owner);free(cacheData);free(overlay);free(resident);free(choices);free(residentOffsets);}
 bool primeSmallGame(uint32_t budget){
   if(!valid||resident)return false;
   uint32_t size=0;
   for(unsigned i=1;i<count;i++){
     if(nodes[i].dir)continue;
     if(nodes[i].bytes>budget-size)return false;
     residentOffsets[i]=size;size+=nodes[i].bytes;
   }
   if(!size)return false;
   uint8_t* data=(uint8_t*)ps_calloc(1,size);
   if(!data)return false;
   uint32_t t=micros();
   for(unsigned i=1;i<count;i++){
     if(nodes[i].dir||!nodes[i].bytes)continue;
     FILE* f=fopen(nodes[i].path,"rb");
     if(!f){free(data);return false;}
     uint32_t done=0;
     while(done<nodes[i].bytes){
       unsigned n=min<uint32_t>(8192,nodes[i].bytes-done);
       if(fread(data+residentOffsets[i]+done,1,n,f)!=n){fclose(f);free(data);return false;}
       done+=n;delay(1);
     }
     fclose(f);
   }
   resident=data;
   free(cacheData);cacheData=nullptr;
   Serial.printf("SC033 DISK resident bytes=%u load_us=%u\n",size,micros()-t);
   return true;
 }
 const char* launchCommand()const{return launch;}
 unsigned launchCount()const{return choiceCount;}
 int automaticChoice()const{return autoChoice;}
 bool launchParts(unsigned i,char* dir,size_t cap,char* cmd)const{return i<choiceCount&&commandParts(choices[i],dir,cap,cmd);}
 bool isCarmen()const{return carmen;}
 bool usePad()const{return pad;}
 bool hasProfile()const{return configured;}
 bool useClassic071()const{return classic071;}
 bool isValid() override{return valid;}
 uint64_t getSize() override{return uint64_t(diskSectors)*512;}
 uint64_t seek(uint64_t n) override{pos=min<uint64_t>(n,getSize());return pos;}
 int read(uint8_t* out,unsigned n) override{
   if(!valid)return 0;
   unsigned done=0;uint8_t buf[512];uint32_t start=micros();
   while(done<n&&pos<getSize()){
     if(!sector(pos/512,buf))break;
     unsigned off=pos%512,take=min<unsigned>(n-done,512-off);
     memcpy(out+done,buf+off,take);done+=take;pos+=take;
   }
   ++diskReads;diskReadUs+=micros()-start;return done;
 }
 int write(const uint8_t* in,unsigned count) override{
   if(!valid||!count||pos%512||count%512||pos+count>getSize())return 0;
   if(!overlay)overlay=(uint8_t*)ps_calloc(overlayCount,512);
   if(!overlay)return 0;
   unsigned done=0;
   while(done<count){
     uint32_t lba=pos/512;
     int slot=overlayFind(lba);
     if(slot<0){
       if(overlayUsed>=overlayCount){
         if(!overlayFailed){Serial.println("SC031 DOS temporary write overlay full");overlayFailed=true;}
         break;
       }
       slot=overlayUsed++;overlayTags[slot]=lba;
     }
     memcpy(overlay+slot*512,in+done,512);done+=512;pos+=512;
   }
   return done;
 }
};
