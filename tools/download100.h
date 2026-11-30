#pragma once
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
// Caller supplies trusted CA and an authenticated manifest. No installation here.
static bool prismaDownload100(const PrismaManifest100& m,const char* ca){
 if(!ca||!*ca||!prismaManifestValid100(m))return false;
 String base=String("/sd/PRISMA/packages/")+m.id;
 String tmp=base+"/payload.part",dest=base+"/payload.bin";
 struct stat st;
 if(stat(base.c_str(),&st)!=0||!S_ISDIR(st.st_mode)||stat(dest.c_str(),&st)==0||stat(tmp.c_str(),&st)==0)return false;
 WiFiClientSecure client;client.setCACert(ca);
 HTTPClient http;http.setTimeout(15000);http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
 if(!http.begin(client,m.url))return false;
 int code=http.GET();
 if(code!=200||http.getSize()<0||(uint64_t)http.getSize()!=m.bytes){http.end();return false;}
 FILE* f=fopen(tmp.c_str(),"wb");if(!f){http.end();return false;}
 auto* stream=http.getStreamPtr();uint64_t received=0;unsigned char buf[2048];bool ok=true;
 uint32_t last=millis();
 while(received<m.bytes){
   int available=stream->available();
   if(available<=0){if(!http.connected()||millis()-last>15000){ok=false;break;}delay(5);continue;}
   size_t n=(size_t)available;if(n>sizeof(buf))n=sizeof(buf);if(n>m.bytes-received)n=m.bytes-received;
   int got=stream->read(buf,n);if(got<=0){ok=false;break;}
   if(fwrite(buf,1,got,f)!=(size_t)got){ok=false;break;}
   received+=got;last=millis();delay(1);
 }
 if(fclose(f)!=0)ok=false;http.end();
 if(!ok||received!=m.bytes||!prismaPackageHash100(tmp.c_str(),m.sha256.c_str())){unlink(tmp.c_str());return false;}
 if(stat(dest.c_str(),&st)==0||rename(tmp.c_str(),dest.c_str())!=0){unlink(tmp.c_str());return false;}
 return true;
}
