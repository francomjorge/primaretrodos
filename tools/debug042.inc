// Appended to prisma_diag.cpp, compiled in the existing diagnostic unit.
#include "debug042.h"
#include <sys/stat.h>
#include <unistd.h>
#include <esp_heap_caps.h>
#include <esp_attr.h>
#include <stdarg.h>
namespace {
constexpr unsigned DB_CAP=16384,DB_MAX=1024*1024,DB_MAGIC=0x44423042;
RTC_NOINIT_ATTR uint32_t dbRetained;
portMUX_TYPE dbMux=portMUX_INITIALIZER_UNLOCKED;
char* dbBuf=nullptr;
unsigned dbHead=0,dbCount=0,dbDropped=0;
bool dbOn=false,dbBusy=false,dbFull=false,dbError=false;
uint32_t dbLast=0;
}
bool debug042Enabled(){return __atomic_load_n(&dbOn,__ATOMIC_RELAXED);}
bool debug042Set(bool on){
    if(on){
      if(debug042Enabled())return true;
      if(!dbBuf){dbBuf=(char*)heap_caps_malloc(DB_CAP,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);if(!dbBuf)return false;}
      dbFull=false;dbError=false;dbRetained=DB_MAGIC;
      __atomic_store_n(&dbOn,true,__ATOMIC_RELAXED);
      debug042Log("DEBUG CAPTURE ENABLED");
    }else{
      debug042Log("DEBUG CAPTURE DISABLED");
      __atomic_store_n(&dbOn,false,__ATOMIC_RELAXED);dbRetained=0;
      debug042Flush(true);
    }
    return true;
}
void debug042Init(){
    auto reason=esp_reset_reason();
    if(reason==ESP_RST_POWERON||reason==ESP_RST_BROWNOUT)dbRetained=0;
    if(dbRetained==DB_MAGIC)debug042Set(true);
    debug042Logf("SC042 BOOT reset=%d cpu_mhz=%u heap=%u psram=%u",(int)reason,getCpuFrequencyMhz(),ESP.getFreeHeap(),ESP.getFreePsram());
}
void debug042Log(const char* text){
    if(!debug042Enabled()||!text)return;
    char line[352];
    int n=snprintf(line,sizeof(line),"[%lu] %.320s",(unsigned long)millis(),text);
    if(n<0)return;unsigned len=min<unsigned>(n,sizeof(line)-2);
    while(len&&(line[len-1]=='\r'||line[len-1]=='\n'))--len;
    line[len++]='\n';
    portENTER_CRITICAL(&dbMux);
    if(dbBuf&&dbCount+len<=DB_CAP){
      unsigned tail=(dbHead+dbCount)%DB_CAP,first=min<unsigned>(len,DB_CAP-tail);
      memcpy(dbBuf+tail,line,first);if(first<len)memcpy(dbBuf,line+first,len-first);
      dbCount+=len;
    }else ++dbDropped;
    portEXIT_CRITICAL(&dbMux);
}
void debug042Logf(const char* fmt,...){
    if(!debug042Enabled())return;
    char b[321];va_list ap;va_start(ap,fmt);vsnprintf(b,sizeof(b),fmt,ap);va_end(ap);
    debug042Log(b);
}
unsigned debug042Dropped(){portENTER_CRITICAL(&dbMux);unsigned n=dbDropped;portEXIT_CRITICAL(&dbMux);return n;}
unsigned debug042Pending(){portENTER_CRITICAL(&dbMux);unsigned n=dbCount;portEXIT_CRITICAL(&dbMux);return n;}
bool debug042Full(){return dbFull;}
bool debug042WriteError(){return dbError;}
void debug042Flush(bool force){
    if(!dbBuf||!debug042Pending()||dbFull)return;
    if(!force&&millis()-dbLast<5000)return;
    if(__atomic_exchange_n(&dbBusy,true,__ATOMIC_ACQUIRE))return;
    dbLast=millis();
    struct stat st;size_t size=stat(debug042Path,&st)==0?size_t(st.st_size):0;
    FILE* f=size<DB_MAX?fopen(debug042Path,"ab"):nullptr;
    if(size>=DB_MAX){dbFull=true;__atomic_store_n(&dbOn,false,__ATOMIC_RELAXED);dbRetained=0;}
    else if(!f)dbError=true;
    else{
      char chunk[1024];unsigned budget=force?DB_CAP:8192;
      while(budget&&size<DB_MAX){
        portENTER_CRITICAL(&dbMux);
        unsigned n=min<unsigned>(dbCount,min<unsigned>(sizeof(chunk),min<unsigned>(budget,DB_MAX-size)));
        unsigned first=min<unsigned>(n,DB_CAP-dbHead);
        memcpy(chunk,dbBuf+dbHead,first);if(first<n)memcpy(chunk+first,dbBuf,n-first);
        portEXIT_CRITICAL(&dbMux);
        if(!n)break;
        size_t wrote=fwrite(chunk,1,n,f);
        if(fflush(f)!=0||wrote!=n){dbError=true;break;}
        portENTER_CRITICAL(&dbMux);dbHead=(dbHead+n)%DB_CAP;dbCount-=n;portEXIT_CRITICAL(&dbMux);
        size+=n;budget-=n;
      }
      if(fclose(f)!=0)dbError=true;
      if(size>=DB_MAX){dbFull=true;__atomic_store_n(&dbOn,false,__ATOMIC_RELAXED);dbRetained=0;}
    }
    __atomic_store_n(&dbBusy,false,__ATOMIC_RELEASE);
}
bool debug042Clear(){
    if(debug042Enabled()||__atomic_load_n(&dbBusy,__ATOMIC_ACQUIRE))return false;
    if(unlink(debug042Path)!=0){struct stat st;if(stat(debug042Path,&st)==0)return false;}
    portENTER_CRITICAL(&dbMux);dbHead=dbCount=dbDropped=0;portEXIT_CRITICAL(&dbMux);
    dbFull=dbError=false;return true;
}
