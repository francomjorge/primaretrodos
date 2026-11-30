#pragma once
// Included by main.cpp after mountLibrarySD(). Admin and emulators are mutually exclusive.
#include <WiFi.h>
#include <WebServer.h>
#include <esp_system.h>
#include <esp_attr.h>
static void homeUI();
static RTC_NOINIT_ATTR uint32_t adminOffMagic;
static bool adminDisableRequested=false,adminBootChecked=false;
static constexpr uint32_t adminOffValue=0x504f4646;
static bool adminSessionOff(){return adminOffMagic==adminOffValue;}
#include <errno.h>
#include <unistd.h>
#include "admin_page039.h"
#include "zip044a.h"
static bool aStart(unsigned);
static void aStatus(char*,size_t);
static bool aRetry();
static WebServer* adminHttp=nullptr;
static bool adminMode=false,adminExitHeld=false;
static String adminSSID,adminPass,adminToken,adminIP;
static FILE* adminUpload=nullptr;
static String adminTmp,adminDest,adminUploadError;
static bool adminUploadReady=false;
static unsigned adminUploadCount=0;

static bool adminPath(const String& rel,String& full,bool rootOK=false){
    if(!rel.length()||rel[0]!='/'||rel.length()>220)return false;
    if(rel=="/"){if(!rootOK)return false;full="/sd";return true;}
    if(rel.endsWith("/"))return false;
    unsigned start=1;
    for(unsigned i=1;i<=rel.length();i++){
      if(i==rel.length()||rel[i]=='/'){
        String n=rel.substring(start,i);
        if(!n.length()||n=="."||n==".."||n.endsWith(".")||n.endsWith(" ")||n.startsWith(" "))return false;
        start=i+1;
      }else{
        unsigned char c=rel[i];
        if(c<32||c==127||strchr("\\:*?\"<>|",c))return false;
      }
    }
    if(rel.equalsIgnoreCase("/PRISMA-UPLOAD.TXT"))return false;
    full="/sd"+rel;return true;
}
static bool adminExists(const String& p){struct stat st;return stat(p.c_str(),&st)==0;}
static bool adminDir(const String& p){struct stat st;return stat(p.c_str(),&st)==0&&S_ISDIR(st.st_mode);}
static bool adminReserved(const String& p){
    String n=p.substring(p.lastIndexOf('/')+1);n.toLowerCase();return n.startsWith(".prisma-");
}
static bool adminCopyTree100(const String& p,const String& q,unsigned depth=0){
    if(depth>16)return false;
    struct stat st;if(stat(p.c_str(),&st)!=0||stat(q.c_str(),&st)==0)return false;
    if(S_ISDIR(st.st_mode)){
        DIR* d=opendir(p.c_str());if(!d)return false;
        if(mkdir(q.c_str(),0775)!=0){closedir(d);return false;}
        bool ok=true;struct dirent* e;
        while((e=readdir(d))!=nullptr){
            String n=e->d_name;if(n=="."||n=="..")continue;
            if(!adminCopyTree100(p+"/"+n,q+"/"+n,depth+1)){ok=false;break;}
            delay(1);
        }
        closedir(d);return ok;
    }
    FILE* in=fopen(p.c_str(),"rb");if(!in)return false;
    FILE* out=fopen(q.c_str(),"wb");if(!out){fclose(in);return false;}
    unsigned char buf[1024];size_t n;bool ok=true;
    while((n=fread(buf,1,sizeof(buf),in))>0){if(fwrite(buf,1,n,out)!=n){ok=false;break;}delay(1);}
    if(ferror(in))ok=false;fclose(in);if(fclose(out)!=0)ok=false;
    if(!ok)unlink(q.c_str());return ok;
}
static bool adminWriteOK(){return adminHttp->hasArg("token")&&adminHttp->arg("token")==adminToken;}
static void adminError(int code,const String& msg){debug042Logf("SC043 WEB ERROR status=%d endpoint=%s msg=%s",code,adminHttp->uri().c_str(),msg.c_str());adminHttp->send(code,"text/plain; charset=utf-8",msg);}
static String adminJson(const char* p){
    String s="\"";
    for(;*p;p++){unsigned char c=*p;if(c=='"'||c=='\\'){s+='\\';s+=char(c);}else if(c<32){char hex[7];snprintf(hex,sizeof(hex),"\\u%04x",unsigned(c));s+=hex;}else s+=char(c);}
    s+='"';return s;
}
static String adminRandom(){char s[17];snprintf(s,sizeof(s),"%08lx%08lx",(unsigned long)esp_random(),(unsigned long)esp_random());return String(s);}
static String adminTemp(const String& dest,const char* ext){
    return dest.substring(0,dest.lastIndexOf('/')+1)+".prisma-"+adminRandom()+ext;
}
static bool adminClose(FILE*& f){
    if(!f)return false;
    bool ok=fflush(f)==0;
    if(fclose(f)!=0)ok=false;
    f=nullptr;return ok;
}
static void adminCleanup(){
    if(adminUpload){fclose(adminUpload);adminUpload=nullptr;}
    if(adminTmp.length())unlink(adminTmp.c_str());
    adminTmp="";adminDest="";adminUploadReady=false;
}
static void adminList(){
    String p;
    if(!adminPath(adminHttp->arg("path"),p,true)){adminError(400,"Ruta invalida");return;}
    DIR* d=opendir(p.c_str());if(!d){adminError(404,"Carpeta no disponible");return;}
    adminHttp->setContentLength(CONTENT_LENGTH_UNKNOWN);
    adminHttp->send(200,"application/json; charset=utf-8","");
    adminHttp->sendContent("[");
    bool first=true;
    while(auto* e=readdir(d)){
      if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
      String child=p+"/"+e->d_name;struct stat st;
      if(stat(child.c_str(),&st)!=0)continue;
      if(!first)adminHttp->sendContent(",");first=false;
      char size[40];snprintf(size,sizeof(size),"%llu",(unsigned long long)st.st_size);
      adminHttp->sendContent("{\"name\":"+adminJson(e->d_name)+",\"dir\":"+(S_ISDIR(st.st_mode)?"true":"false")+",\"size\":"+size+"}");
      delay(0);
    }
    closedir(d);adminHttp->sendContent("]");adminHttp->sendContent("");
}
static bool adminTextPath(const String& p){
    String q=p;q.toLowerCase();return q.endsWith(".txt")||q.endsWith(".ini")||q.endsWith(".cfg")||q.endsWith(".bat")||q.endsWith(".conf");
}
static unsigned adminTextLimit(const String& p){String q=p;q.toLowerCase();return q.endsWith("/prisma.txt")?1024:16384;}
static void adminReadText(){
    String p;
    if(!adminPath(adminHttp->arg("path"),p)||!adminTextPath(p)){adminError(400,"Archivo de texto invalido");return;}
    struct stat st;if(stat(p.c_str(),&st)!=0){adminError(404,"No existe");return;}
    if(!S_ISREG(st.st_mode)||st.st_size<0||st.st_size>adminTextLimit(p)){adminError(413,"Archivo demasiado grande");return;}
    FILE* f=fopen(p.c_str(),"rb");if(!f){adminError(500,"No se pudo abrir");return;}
    size_t len=st.st_size;char* b=(char*)malloc(len+1);
    if(!b){fclose(f);adminError(503,"Memoria insuficiente");return;}
    size_t got=fread(b,1,len,f);fclose(f);b[got]=0;
    if(got!=len||memchr(b,0,got)){free(b);adminError(400,"No es texto valido");return;}
    adminHttp->send(200,"text/plain; charset=utf-8",String(b));free(b);
}
static void adminSaveText(){
    String p;
    if(!adminWriteOK()){adminError(403,"Sesion invalida");return;}
    if(!adminPath(adminHttp->arg("path"),p)||!adminTextPath(p)||adminReserved(p)){adminError(400,"Archivo de texto invalido");return;}
    if(!adminHttp->hasArg("plain")){adminError(400,"Falta contenido");return;}
    String body=adminHttp->arg("plain");
    if(body.length()>adminTextLimit(p)){adminError(413,"Texto demasiado grande");return;}
    if(adminDir(p)){adminError(409,"Es una carpeta");return;}
    String tmp=adminTemp(p,".tmp"),bak=adminTemp(p,".bak");
    if(adminExists(tmp)||adminExists(bak)){adminError(409,"Reintentar");return;}
    FILE* f=fopen(tmp.c_str(),"wb");if(!f){adminError(500,"No se pudo crear temporal");return;}
    bool ok=fwrite(body.c_str(),1,body.length(),f)==body.length();
    if(!adminClose(f))ok=false;
    if(!ok){unlink(tmp.c_str());adminError(507,"Error escribiendo SD");return;}
    bool old=adminExists(p);
    if(old&&rename(p.c_str(),bak.c_str())!=0){unlink(tmp.c_str());adminError(500,"No se pudo respaldar");return;}
    if(rename(tmp.c_str(),p.c_str())!=0){
      bool restored=!old||rename(bak.c_str(),p.c_str())==0;unlink(tmp.c_str());
      adminError(500,restored?"Error guardando; original conservado":"Error guardando; recuperar respaldo "+bak);return;
    }
    if(old)unlink(bak.c_str());
    debug042Logf("SC043 WEB SAVED path=%s bytes=%u",p.c_str(),body.length());
    Serial.printf("SC039 SD saved %s bytes=%u\n",p.c_str(),body.length());
    adminHttp->send(200,"text/plain","OK");
}
static void adminUploadChunk(){
    HTTPUpload& u=adminHttp->upload();
    if(u.status==UPLOAD_FILE_START){
      if(adminUploadCount++){adminCleanup();adminUploadError="Solo un archivo por solicitud";return;}
      adminCleanup();adminUploadError="";
      String base=adminHttp->arg("dir"),folder;
      if(!adminWriteOK()){adminUploadError="Sesion invalida";return;}
      if(!adminPath(base,folder,true)||!adminDir(folder)||!u.filename.length()||u.filename.indexOf('/')>=0||u.filename.indexOf('\\')>=0){adminUploadError="Ruta invalida";return;}
      if(!adminPath((base=="/"?String(""):base)+"/"+u.filename,adminDest)||adminReserved(adminDest)){adminUploadError="Nombre invalido";return;}
      if(adminExists(adminDest)){adminUploadError="Ya existe; no se sobrescribe";return;}
      adminTmp=adminTemp(adminDest,".tmp");
      if(adminExists(adminTmp)){adminUploadError="Reintentar";adminTmp="";return;}
      adminUpload=fopen(adminTmp.c_str(),"wb");if(!adminUpload)adminUploadError="No se pudo crear temporal";
    }else if(u.status==UPLOAD_FILE_WRITE){
      if(adminUpload&&fwrite(u.buf,1,u.currentSize,adminUpload)!=u.currentSize){
        adminCleanup();adminUploadError="Error de escritura o SD llena";
      }
    }else if(u.status==UPLOAD_FILE_END){
      if(adminUpload){
        if(adminClose(adminUpload))adminUploadReady=true;
        else{adminCleanup();adminUploadError="Error cerrando archivo";}
      }
    }else if(u.status==UPLOAD_FILE_ABORTED){
      adminCleanup();adminUploadError="Transferencia cancelada";adminUploadCount=0;
    }
}
static void adminUploadFinish(){
    if(!adminWriteOK())adminUploadError="Sesion invalida";
    if(adminUploadReady&&!adminUploadError.length()&&!adminExists(adminDest)){
      if(rename(adminTmp.c_str(),adminDest.c_str())==0){
        debug042Logf("SC043 WEB UPLOAD path=%s",adminDest.c_str());
        Serial.printf("SC039 SD uploaded %s\n",adminDest.c_str());adminTmp="";
        adminCleanup();adminUploadCount=0;adminHttp->send(200,"text/plain","OK");return;
      }
    }
    String error=adminUploadError.length()?adminUploadError:String("No se pudo completar archivo");
    adminCleanup();adminUploadCount=0;adminError(409,error);
}
static void adminNetworkStart(){
    if(adminHttp||adminSessionOff())return;
    bool mounted=mountLibrarySD();
    bool wifi=false;
    {
      adminSSID="PRISMA-RETRO";
      adminPass="";adminToken=adminRandom();
      WiFi.mode(WIFI_AP);
      IPAddress ip(192,168,4,1),mask(255,255,255,0);
      wifi=WiFi.softAPConfig(ip,ip,mask)&&WiFi.softAP(adminSSID.c_str(),nullptr,6,false,2);
      if(wifi){
        adminIP=WiFi.softAPIP().toString();adminHttp=new WebServer(80);
        adminHttp->on("/",HTTP_GET,[]{adminHttp->send_P(200,"text/html; charset=utf-8",adminPage039);});
        adminHttp->on("/api/status",HTTP_GET,[]{
          char b[256];uint64_t total=sdMounted?SD.totalBytes():0,used=sdMounted?SD.usedBytes():0;
          snprintf(b,sizeof(b),"{\"token\":\"%s\",\"total\":%llu,\"free\":%llu,\"sd\":%s,\"heap\":%u,\"psram\":%u}",adminToken.c_str(),(unsigned long long)total,(unsigned long long)(total>used?total-used:0),sdMounted?"true":"false",ESP.getFreeHeap(),ESP.getFreePsram());
          adminHttp->send(200,"application/json",b);
        });
        adminHttp->on("/api/internal/list",HTTP_GET,[]{
          String rel=adminHttp->arg("path"),p;
          if(!adminPath(rel,p,true)){adminError(400,"Ruta invalida");return;}
          p="/flash"+(rel=="/"?String(""):rel);
          DIR* d=opendir(p.c_str());if(!d){adminError(404,"Memoria interna no montada o carpeta ausente");return;}
          adminHttp->setContentLength(CONTENT_LENGTH_UNKNOWN);
          adminHttp->send(200,"application/json; charset=utf-8","");
          adminHttp->sendContent("[");bool first=true;
          while(auto* e=readdir(d)){
            if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
            String child=p+"/"+e->d_name;struct stat st;if(stat(child.c_str(),&st)!=0)continue;
            if(!first)adminHttp->sendContent(",");first=false;
            char size[40];snprintf(size,sizeof(size),"%llu",(unsigned long long)st.st_size);
            adminHttp->sendContent("{\"name\":"+adminJson(e->d_name)+",\"dir\":"+(S_ISDIR(st.st_mode)?"true":"false")+",\"size\":"+size+"}");
            delay(0);
          }
          closedir(d);adminHttp->sendContent("]");adminHttp->sendContent("");
        });
        adminHttp->on("/api/list",HTTP_GET,adminList);
        adminHttp->on("/api/text",HTTP_GET,adminReadText);
        adminHttp->on("/api/text",HTTP_POST,adminSaveText);
        adminHttp->on("/api/mkdir",HTTP_POST,[]{
          String p;if(!adminWriteOK()){adminError(403,"Sesion invalida");return;}
          if(!adminPath(adminHttp->arg("path"),p)||adminReserved(p)){adminError(400,"Ruta invalida");return;}
          if(adminDir(p)||mkdir(p.c_str(),0775)==0)adminHttp->send(200,"text/plain","OK");
          else adminError(409,"No se pudo crear carpeta");
        });
        auto protected100=[](String p){p.toLowerCase();return p=="/sd/prisma"||p.startsWith("/sd/prisma/")||p=="/sd/dos"||p=="/sd/scummvm"||p=="/sd/nes"||p=="/sd/native"||p=="/sd/inbox"||p.startsWith("/sd/prisma-");};
        adminHttp->on("/api/move",HTTP_POST,[protected100](){
          String p,q;struct stat st;
          if(!adminWriteOK()){adminError(403,"Sesion invalida");return;}
          if(!adminPath(adminHttp->arg("path"),p)||!adminPath(adminHttp->arg("dest"),q)||adminReserved(p)||adminReserved(q)||protected100(p)||protected100(q)||q.startsWith(p+"/")){adminError(400,"Ruta invalida");return;}
          if(stat(p.c_str(),&st)!=0||stat(q.c_str(),&st)==0){adminError(409,"Origen ausente o destino existente");return;}
          if(rename(p.c_str(),q.c_str())!=0){adminError(409,"No se pudo mover");return;}
          adminHttp->send(200,"text/plain","OK");
        });
        adminHttp->on("/api/copy",HTTP_POST,[protected100](){
          String p,q;struct stat st;
          if(!adminWriteOK()){adminError(403,"Sesion invalida");return;}
          if(!adminPath(adminHttp->arg("path"),p)||!adminPath(adminHttp->arg("dest"),q)||adminReserved(p)||adminReserved(q)||protected100(p)||protected100(q)){adminError(400,"Ruta invalida");return;}
          String pl=p,ql=q;pl.toLowerCase();ql.toLowerCase();
          if(ql==pl||ql.startsWith(pl+"/")||stat(q.c_str(),&st)==0){adminError(409,"Destino invalido o existente");return;}
          if(!adminCopyTree100(p,q)){adminError(500,"Copia incompleta: revisar destino; origen conservado");return;}
          adminHttp->send(200,"text/plain","OK");
        });
        adminHttp->on("/api/download",HTTP_GET,[]{
          String p;if(!adminPath(adminHttp->arg("path"),p)||adminDir(p)){adminError(400,"Ruta invalida");return;}
          File f=SD.open(p.substring(3).c_str(),FILE_READ);
          if(!f){adminError(404,"Archivo no disponible");return;}
          adminHttp->sendHeader("Content-Disposition","attachment; filename=\""+p.substring(p.lastIndexOf('/')+1)+"\"");
          adminHttp->streamFile(f,"application/octet-stream");f.close();
        });
        adminHttp->on("/api/upload",HTTP_POST,adminUploadFinish,adminUploadChunk);
        adminHttp->on("/api/debug/status",HTTP_GET,[]{
          debug042Flush(true);struct stat st;unsigned bytes=stat(debug042Path,&st)==0?(unsigned)st.st_size:0;
          char b[240];snprintf(b,sizeof(b),"{\"enabled\":%s,\"bytes\":%u,\"pending\":%u,\"dropped\":%u,\"full\":%s,\"error\":%s}",debug042Enabled()?"true":"false",bytes,debug042Pending(),debug042Dropped(),debug042Full()?"true":"false",debug042WriteError()?"true":"false");adminHttp->send(200,"application/json",b);
        });
        adminHttp->on("/api/debug/set",HTTP_POST,[]{
          if(!adminWriteOK()){adminError(403,"Sesion invalida");return;}
          if(!mountLibrarySD()){adminError(503,"SD no montada");return;}
          String mode=adminHttp->arg("mode");if(mode!="on"&&mode!="off"){adminError(400,"Modo invalido");return;}
          if(!debug042Set(mode=="on")){adminError(503,"PSRAM insuficiente");return;}
          if(mode=="on")debug042Logf("SC043 SYSTEM SD total=%llu used=%llu cpu_mhz=%u heap=%u psram=%u", (unsigned long long)SD.totalBytes(),(unsigned long long)SD.usedBytes(),getCpuFrequencyMhz(),ESP.getFreeHeap(),ESP.getFreePsram());
          debug042Flush(true);adminHttp->send(200,"text/plain","OK");
        });
        adminHttp->on("/api/debug/mark",HTTP_POST,[]{
          if(!adminWriteOK()){adminError(403,"Sesion invalida");return;}
          if(!debug042Enabled()){adminError(409,"Activar captura primero");return;}
          String note=adminHttp->arg("note");note.replace("\r"," ");note.replace("\n"," ");
          if(!note.length()||note.length()>160){adminError(400,"Nota invalida (1-160 bytes)");return;}
          debug042Logf("SC043 USER MARK %s",note.c_str());debug042Flush(true);
          adminHttp->send(200,"text/plain","OK");
        });
        adminHttp->on("/api/debug/clear",HTTP_POST,[]{
          if(!adminWriteOK()){adminError(403,"Sesion invalida");return;}
          if(!debug042Clear()){adminError(409,"Desactivar captura antes de borrar");return;}
          adminHttp->send(200,"text/plain","OK");
        });
        adminHttp->on("/api/debug/auto/status",HTTP_GET,[]{
          char b[200];aStatus(b,sizeof(b));adminHttp->send(200,"application/json",b);
        });
        adminHttp->on("/api/debug/auto/start",HTTP_POST,[]{
          if(!adminWriteOK()){adminError(403,"Sesion invalida");return;}
          unsigned seconds=adminHttp->arg("seconds").toInt();
          if(!aStart(seconds)){adminError(409,"No se pudo preparar AUTO (SD, biblioteca o estado)");return;}
          adminHttp->send(200,"text/plain","AUTO iniciado; WiFi se apaga durante pruebas");
        });
        adminHttp->on("/api/debug/auto/retry",HTTP_POST,[]{
          if(!adminWriteOK()){adminError(403,"Sesion invalida");return;}
          if(!aRetry()){adminError(409,"No hay una sesion terminada");return;}
          adminHttp->send(200,"text/plain","Reintento solicitado");
        });
        adminHttp->on("/api/debug/zip",HTTP_GET,[]{
          if(!adminWriteOK()){adminError(403,"Sesion invalida");return;}
          if(!mountLibrarySD()){adminError(503,"SD no montada");return;}
          debug042Flush(true);
          PrismaZip::Entry entries[23]={
            {"/sd/PRISMA-DEBUG.LOG","PRISMA-DEBUG.LOG",0,0,0},
            {"/sd/PRISMA-AUTO.CSV","PRISMA-AUTO.CSV",0,0,0},
            {"/sd/PRISMA-AUTO.TXT","PRISMA-AUTO.TXT",0,0,0},
            {"/sd/PRISMA-AUTO.STATE","PRISMA-AUTO.STATE",0,0,0},
            {"/sd/PRISMA-AUTO.QUEUE","PRISMA-AUTO.QUEUE",0,0,0},
            {"/sd/PRISMA-UPLOAD-STATUS.TXT","PRISMA-UPLOAD-STATUS.TXT",0,0,0}
          };
          char rotated[16][40];unsigned count=6;
          for(unsigned i=0;i<16;i++){
            snprintf(rotated[i],sizeof(rotated[i]),"/sd/PRISMA-DEBUG-%02u.LOG",i+1);
            entries[count++]={rotated[i],rotated[i]+4,0,0,0};
          }
          const char* tmp="/sd/PRISMA-DIAG.TMP";
          if(!PrismaZip::make(tmp,entries,count,[]{delay(1);})){adminError(507,"ZIP sin registros o error de SD");return;}
          File f=SD.open("/PRISMA-DIAG.TMP",FILE_READ);
          if(!f){remove(tmp);adminError(500,"No se puede abrir ZIP");return;}
          adminHttp->sendHeader("Content-Disposition","attachment; filename=PRISMA-DIAGNOSTICS.zip");
          adminHttp->streamFile(f,"application/zip");f.close();remove(tmp);
        });
        adminHttp->on("/api/debug/download",HTTP_GET,[]{
          debug042Flush(true);
          File f=SD.open("/PRISMA-DEBUG.LOG",FILE_READ);
          if(!f){adminError(404,"Todavia no hay registros");return;}
          adminHttp->sendHeader("Content-Disposition","attachment; filename=PRISMA-DEBUG.LOG");
          adminHttp->streamFile(f,"text/plain");f.close();
        });
        adminHttp->on("/api/disable",HTTP_POST,[]{
          if(!adminWriteOK()){adminError(403,"Sesion invalida");return;}
          adminHttp->send(200,"text/plain","WiFi apagado hasta el proximo encendido");
          adminDisableRequested=true;
        });
        adminHttp->on("/api/preview",HTTP_GET,[]{
          String p;if(!adminPath(adminHttp->arg("path"),p)||adminDir(p)){adminError(400,"Ruta invalida");return;}
          String q=p;q.toLowerCase();if(!q.endsWith(".bmp")){adminError(400,"Solo BMP");return;}
          File f=SD.open(p.substring(3).c_str(),FILE_READ);
          if(!f){adminError(404,"Imagen no disponible");return;}
          adminHttp->streamFile(f,"image/bmp");f.close();
        });
        adminHttp->on("/api/packages/capabilities",HTTP_GET,[]{
          adminHttp->send(200,"application/json","{\"inventory\":true,\"signedInstall\":false,\"download\":false,\"ota\":false,\"reason\":\"Trusted key and OTA layout not provisioned\"}");
        });
        adminHttp->on("/api/packages/status",HTTP_GET,[]{
          DIR* d=opendir("/sd/PRISMA/packages");
          if(!d){adminError(404,"Inventario no disponible");return;}
          adminHttp->setContentLength(CONTENT_LENGTH_UNKNOWN);
          adminHttp->send(200,"application/json","");adminHttp->sendContent("[");
          bool first=true;unsigned count=0;struct dirent* e;
          while(count<300&&(e=readdir(d))!=nullptr){
            String id=e->d_name;if(id=="."||id=="..")continue;
            String base=String("/sd/PRISMA/packages/")+id;if(!adminDir(base))continue;
            String item=String(first?"":",")+"{\"id\":"+adminJson(id.c_str())+",\"manifest\":"+(adminExists(base+"/manifest.json")?"true":"false")+",\"signature\":"+(adminExists(base+"/manifest.sig")?"true":"false")+",\"payload\":"+(adminExists(base+"/payload.bin")?"true":"false")+",\"partial\":"+(adminExists(base+"/payload.part")?"true":"false")+"}";
            adminHttp->sendContent(item);first=false;count++;delay(1);
          }
          closedir(d);adminHttp->sendContent("]");adminHttp->sendContent("");
        });
        adminHttp->onNotFound([]{adminError(404,"No encontrado");});
        adminHttp->begin();
        Serial.printf("SC039 ADMIN SD READY %s %s\n",adminSSID.c_str(),adminIP.c_str());
      }
    }
    if(!wifi)WiFi.mode(WIFI_OFF);
    debug042Logf("WIFI AP started=%d SD mounted=%d heap=%u psram=%u",wifi,mounted,ESP.getFreeHeap(),ESP.getFreePsram());
    Serial.printf("SC040 WIFI start heap=%u psram=%u\n",ESP.getFreeHeap(),ESP.getFreePsram());
    Serial.printf("SC041 AP OPEN ssid=PRISMA-RETRO ip=%s sd=%d ready=%d\n",adminIP.c_str(),mounted,wifi);
}
static void adminNetworkStop(bool session){
    if(session)adminOffMagic=adminOffValue;
    adminCleanup();
    if(adminHttp){adminHttp->stop();delete adminHttp;adminHttp=nullptr;}
    WiFi.softAPdisconnect(true);WiFi.mode(WIFI_OFF);
    debug042Logf("WIFI OFF session=%d heap=%u psram=%u",session,ESP.getFreeHeap(),ESP.getFreePsram());
    Serial.printf("SC040 WIFI off session=%d heap=%u psram=%u\n",session,ESP.getFreeHeap(),ESP.getFreePsram());
}
static void adminStart(){
    adminMode=true;adminExitHeld=false;
    adminNetworkStart();
    auto& d=ui();const auto& t=RetroUI::themes[0];d.fillScreen(BG);
    RetroUI::center(d,240,30,"ADMIN SD",3,0xffff);
    if(!adminHttp)RetroUI::center(d,240,180,adminSessionOff()?"WIFI OFF / RECONECTAR EQUIPO":!sdMounted?"SD NO DISPONIBLE":"ERROR WIFI",1,0xfbe0);
    else{
      RetroUI::center(d,240,98,"CONECTAR A RED WIFI",2,0x9cfa);
      RetroUI::center(d,240,136,adminSSID.c_str(),2,0xffff);
      RetroUI::center(d,240,192,"RED ABIERTA",2,0x9cfa);
      RetroUI::center(d,240,226,"SIN CONTRASENA",2,0xffff);
      RetroUI::center(d,240,294,"ABRIR NAVEGADOR",2,0x9cfa);
      String url="http://"+adminIP;
      RetroUI::center(d,240,330,url.c_str(),2,0xffff);
      RetroUI::center(d,240,382,"Salir al terminar las transferencias",1,0x9cfa);
    }
    RetroUI::button(d,12,418,220,48,"VOLVER",t,true);
    RetroUI::button(d,248,418,220,48,"WIFI OFF",t);showUI();
}
static void adminNetworkTick(){
    if(!adminBootChecked){
      adminBootChecked=true;
      if(esp_reset_reason()==ESP_RST_POWERON)adminOffMagic=0;
      if(debug042Enabled())mountLibrarySD();
      adminNetworkStart();
    }
    if(adminHttp)adminHttp->handleClient();
    if(adminDisableRequested){
      adminDisableRequested=false;adminNetworkStop(true);adminMode=false;homeUI();
    }
}
static void adminTick(){
    pollTouch();
    if(npoints){
      if(hit(points[0],248,418,220,48)){adminNetworkStop(true);adminMode=false;homeUI();return;}
      if(hit(points[0],12,418,220,48))adminExitHeld=true;
    }else if(adminExitHeld){adminExitHeld=false;adminMode=false;homeUI();}
    delay(2);
}
