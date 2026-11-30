#pragma once
#include <Preferences.h>
#include <esp_http_client.h>
#include <mbedtls/base64.h>
#include <time.h>
#if defined(CONFIG_MBEDTLS_CERTIFICATE_BUNDLE) && CONFIG_MBEDTLS_CERTIFICATE_BUNDLE
#include <esp_crt_bundle.h>
#endif
// Provision by physical SD only, never via the open administration AP.
static constexpr const char* upConfig="/sd/PRISMA-UPLOAD.TXT";
static bool upRepoOK(const String& v){
    if(v.length()<3||v.length()>100)return false;unsigned slashes=0;
    for(unsigned i=0;i<v.length();i++){char c=v[i];if(c=='/')++slashes;else if(!isalnum((unsigned char)c)&&c!='-'&&c!='_'&&c!='.')return false;}
    return slashes==1&&v[0]!='/'&&v[v.length()-1]!='/'&&v.indexOf("..")<0;
}
static void autoUploadImport(){
    FILE* f=fopen(upConfig,"rb");if(!f)return;
    char line[512];String ssid,pass,repo,token;bool ok=true;
    while(fgets(line,sizeof(line),f)){
      size_t n=strlen(line);if(n==sizeof(line)-1&&!strchr(line,'\n')){ok=false;break;}
      while(n&&(line[n-1]=='\r'||line[n-1]=='\n'))line[--n]=0;
      char* eq=strchr(line,'=');if(!eq)continue;*eq++=0;
      if(!strcmp(line,"SSID"))ssid=eq;else if(!strcmp(line,"PASSWORD"))pass=eq;else if(!strcmp(line,"REPO"))repo=eq;else if(!strcmp(line,"TOKEN"))token=eq;
    }
    fclose(f);
    if(ok&&ssid.length()&&ssid.length()<=32&&pass.length()<=63&&upRepoOK(repo)&&token.length()>20&&token.length()<300){
      Preferences p;if(p.begin("prisma-upload",false)){
        bool saved=p.putString("ssid",ssid)>0;
        p.putString("pass",pass);
        saved=p.putString("repo",repo)>0&&saved;
        saved=p.putString("token",token)>0&&saved;p.end();
        if(saved)remove(upConfig);
      }
    }
}
static bool autoUploadConfigured(){
    Preferences p;if(!p.begin("prisma-upload",true))return false;
    bool ok=p.isKey("ssid")&&p.isKey("repo")&&p.isKey("token");p.end();return ok;
}
static bool autoUploadDone(const char* run){
    if(!run||!*run)return false;FILE* f=fopen("/sd/PRISMA-AUTO.UPLOADED","rb");if(!f)return false;
    char b[40]={};bool ok=fgets(b,sizeof(b),f)&&!strcmp(b,run);fclose(f);return ok;
}
// Persist only non-secret diagnostic fields, even when capture is disabled.
static char upStage[40]="IDLE";
static int upHttpCode=0;
static int upTransport=0;
static void upReport(const char* run,const char* stage,const char* file="",unsigned part=0){
    snprintf(upStage,sizeof(upStage),"%s",stage);
    Serial.printf("PRISMA UPLOAD stage=%s file=%s part=%u http=%d transport=%d\n",stage,file,part,upHttpCode,upTransport);
    FILE* f=fopen("/sd/PRISMA-UPLOAD-STATUS.TXT","wb");
    if(f){fprintf(f,"Run: %s\nStatus: %s\nFile: %s\nPart: %u\nHTTP: %d\nTransport: %d\n",run?run:"",stage,file,part,upHttpCode,upTransport);fflush(f);fsync(fileno(f));fclose(f);}
}
static bool upWrite(esp_http_client_handle_t h,const char* p,unsigned n){
    while(n){int k=esp_http_client_write(h,p,n);if(k<=0){upTransport=k;return false;}p+=k;n-=k;}return true;
}
static bool upPart(const String& repo,const String& token,const String& remote,FILE* f,unsigned len){
#if defined(CONFIG_MBEDTLS_CERTIFICATE_BUNDLE) && CONFIG_MBEDTLS_CERTIFICATE_BUNDLE
    String url="https://api.github.com/repos/"+repo+"/contents/"+remote;
    String auth="Bearer "+token;
    esp_http_client_config_t cfg={};cfg.url=url.c_str();cfg.crt_bundle_attach=esp_crt_bundle_attach;cfg.timeout_ms=30000;cfg.disable_auto_redirect=true;cfg.buffer_size=2048;cfg.buffer_size_tx=2048;
    auto h=esp_http_client_init(&cfg);if(!h){upTransport=-1;return false;}
    esp_http_client_set_method(h,HTTP_METHOD_PUT);
    esp_http_client_set_header(h,"Authorization",auth.c_str());esp_http_client_set_header(h,"User-Agent","PRISMA-Diagnostics");esp_http_client_set_header(h,"Accept","application/vnd.github+json");esp_http_client_set_header(h,"Content-Type","application/json");
    const char* pre="{\"message\":\"PRISMA diagnostics\",\"content\":\"";const char* post="\"}";
    esp_err_t openResult=esp_http_client_open(h,strlen(pre)+4*((len+2)/3)+strlen(post));upTransport=(int)openResult;bool ok=openResult==ESP_OK;
    if(ok)ok=upWrite(h,pre,strlen(pre));
    unsigned char in[768],out[1028];unsigned left=len;
    while(ok&&left){
      unsigned n=min<unsigned>(left,sizeof(in));size_t encoded=0;
      ok=fread(in,1,n,f)==n&&mbedtls_base64_encode(out,sizeof(out),&encoded,in,n)==0&&upWrite(h,(const char*)out,encoded);left-=n;delay(1);
    }
    if(ok)ok=upWrite(h,post,strlen(post));
    if(ok){esp_http_client_fetch_headers(h);int code=esp_http_client_get_status_code(h);upHttpCode=code;ok=code==201||code==200;Serial.printf("SC044B UPLOAD HTTP %d\n",code);}
    esp_http_client_close(h);esp_http_client_cleanup(h);return ok;
#else
    // Never fall back to insecure TLS or transmit credentials unverified.
    upTransport=-2;return false;
#endif
}
static bool upFile(const char* run,const String& repo,const String& token,const String& prefix,const char* path,const char* name){
    upHttpCode=0;upTransport=0;upReport(run,"FILE_OPEN",name);
    FILE* f=fopen(path,"rb");if(!f){upReport(run,"FILE_MISSING",name);return false;}
    struct stat st;if(stat(path,&st)!=0||st.st_size<0||st.st_size>32*1024*1024){fclose(f);upReport(run,"FILE_SIZE_ERROR",name);return false;}
    unsigned left=st.st_size,index=0;bool ok=true;
    do{
      unsigned len=min<unsigned>(left,384*1024);
      // Align log chunks with line ends when possible.
      if(left>len){long start=ftell(f);if(start>=0&&fseek(f,start+len-1,SEEK_SET)==0){
        unsigned adjust=0;while(adjust<512&&fgetc(f)!='\n'){++adjust;if(fseek(f,start+len-1-adjust,SEEK_SET)!=0)break;}
        if(adjust<512)len-=adjust;fseek(f,start,SEEK_SET);
      }}
      char suffix[24];snprintf(suffix,sizeof(suffix),".part%03u.txt",index++);
      String dest=prefix+name;if(st.st_size>384*1024)dest+=suffix;
      upHttpCode=0;upTransport=0;upReport(run,"SENDING",name,index-1);
      ok=upPart(repo,token,dest,f,len);if(!ok)upReport(run,upTransport==-2?"TLS_BUNDLE_UNAVAILABLE":upHttpCode?"HTTP_ERROR":"TRANSPORT_OR_READ_ERROR",name,index-1);left-=len;
    }while(ok&&left);
    fclose(f);return ok;
}
static void autoUploadRun(const char* run){
    upHttpCode=0;upTransport=0;
    Preferences p;if(!p.begin("prisma-upload",true)){upReport(run,"NOT_CONFIGURED");return;}
    String ssid=p.getString("ssid"),pass=p.getString("pass"),repo=p.getString("repo"),token=p.getString("token");p.end();
    if(!ssid.length()||!upRepoOK(repo)||token.length()<20){upReport(run,"INVALID_CONFIG");return;}
    upReport(run,"WIFI_CONNECT");
    WiFi.mode(WIFI_STA);WiFi.begin(ssid.c_str(),pass.c_str());
    uint32_t started=millis();while(WiFi.status()!=WL_CONNECTED&&millis()-started<25000)delay(100);
    bool ok=WiFi.status()==WL_CONNECTED;
    if(!ok)upReport(run,"WIFI_FAILED");
    if(ok){upReport(run,"NTP_SYNC");configTime(0,0,"pool.ntp.org","time.nist.gov");started=millis();while(time(nullptr)<1700000000&&millis()-started<15000)delay(100);ok=time(nullptr)>=1700000000;if(!ok)upReport(run,"NTP_FAILED");}
    char attempt[20];snprintf(attempt,sizeof(attempt),"%08lx/",(unsigned long)esp_random());
    String prefix=String("runs/")+run+"/"+attempt;
    if(ok)ok=upFile(run,repo,token,prefix,"/sd/PRISMA-AUTO.CSV","PRISMA-AUTO.CSV")&&upFile(run,repo,token,prefix,"/sd/PRISMA-AUTO.TXT","PRISMA-AUTO.TXT")&&upFile(run,repo,token,prefix,"/sd/PRISMA-DEBUG.LOG","PRISMA-DEBUG.LOG");
    if(ok){FILE* f=fopen("/sd/PRISMA-AUTO.UPLOADED","wb");if(f){bool saved=fputs(run,f)>=0&&fflush(f)==0&&fsync(fileno(f))==0;if(fclose(f)!=0)saved=false;ok=saved;}else ok=false;upReport(run,ok?"UPLOADED":"CHECKPOINT_FAILED");}
    WiFi.disconnect(false,false);WiFi.mode(WIFI_OFF);
}
