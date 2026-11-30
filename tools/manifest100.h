#pragma once
#include <Arduino.h>
struct PrismaManifest100 {
 String id,version,kind,sha256,url;
 uint64_t bytes=0;
};
static bool prismaManifestValid100(const PrismaManifest100& m){
 if(!prismaPackageId100(m.id.c_str())||!m.version.length()||m.version.length()>32)return false;
 if(m.kind!="game"&&m.kind!="resource"&&m.kind!="engine"&&m.kind!="firmware")return false;
 if(!m.bytes||m.bytes>512ULL*1024*1024||m.sha256.length()!=64)return false;
 for(unsigned i=0;i<m.sha256.length();i++){char c=m.sha256[i];if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return false;}
 if(!m.url.startsWith("https://github.com/francomjorge/")&&!m.url.startsWith("https://raw.githubusercontent.com/francomjorge/"))return false;
 if(m.url.indexOf('?')>=0||m.url.indexOf('#')>=0||m.url.indexOf('%')>=0||m.url.indexOf("..")>=0)return false;
 return true;
}
static bool prismaManifestSelfTest100(){
 PrismaManifest100 m;
 m.id="demo";m.version="1.0";m.kind="game";m.bytes=1;
 m.sha256="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
 m.url="https://github.com/francomjorge/primaretrodos/releases/download/demo/demo.zip";
 if(!prismaManifestValid100(m))return false;
 m.url="http://github.com/francomjorge/demo";return !prismaManifestValid100(m);
}

#include <ArduinoJson.h>
static bool prismaManifestParse100(const char* buf,size_t n,PrismaManifest100& m){
 if(!buf||!n||n>16384)return false;
 JsonDocument doc;
 if(deserializeJson(doc,buf,n)||!doc.is<JsonObject>())return false;
 m.id=doc["id"]|"";
 m.version=doc["version"]|"";
 m.kind=doc["kind"]|"";
 m.sha256=doc["sha256"]|"";
 m.url=doc["url"]|"";
 if(!doc["bytes"].is<uint64_t>())return false;
 m.bytes=doc["bytes"].as<uint64_t>();
 return prismaManifestValid100(m);
}
static bool prismaManifestRead100(const char* path,PrismaManifest100& m){
 struct stat st;if(stat(path,&st)!=0||st.st_size<=0||st.st_size>16384)return false;
 FILE* f=fopen(path,"rb");if(!f)return false;
 size_t n=st.st_size;char* buf=(char*)malloc(n+1);if(!buf){fclose(f);return false;}
 bool ok=fread(buf,1,n,f)==n;fclose(f);buf[n]=0;
 if(ok)ok=prismaManifestParse100(buf,n,m);
 free(buf);return ok;
}
static bool prismaPackagePayload100(const char* id){
 if(!prismaPackageId100(id))return false;
 String base=String("/sd/PRISMA/packages/")+id;
 PrismaManifest100 m;
 if(!prismaManifestRead100((base+"/manifest.json").c_str(),m)||m.id!=id)return false;
 String payload=base+"/payload.bin";struct stat st;
 if(stat(payload.c_str(),&st)!=0||!S_ISREG(st.st_mode)||(uint64_t)st.st_size!=m.bytes)return false;
 return prismaPackageHash100(payload.c_str(),m.sha256.c_str());
}
