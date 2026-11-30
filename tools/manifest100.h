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
