#pragma once
static bool prismaReadBounded100(const String& path,unsigned char* buf,size_t cap,size_t& n){
 n=0;struct stat st;
 if(stat(path.c_str(),&st)!=0||!S_ISREG(st.st_mode)||st.st_size<=0||(uint64_t)st.st_size>cap)return false;
 FILE* f=fopen(path.c_str(),"rb");if(!f)return false;
 n=fread(buf,1,(size_t)st.st_size,f);
 bool ok=n==(size_t)st.st_size&&fgetc(f)==EOF&&!ferror(f);fclose(f);return ok;
}
// Preflight only. Caller must serialize storage access and supply pinned trust key.
static bool prismaInstallPreflight100(const char* id,const char* trustedPem,PrismaManifest100& out){
 if(!id||!prismaPackageId100(id)||!trustedPem||!*trustedPem)return false;
 String base=String("/sd/PRISMA/packages/")+id;
 unsigned char* raw=(unsigned char*)malloc(16384);if(!raw)return false;
 unsigned char sig[80];size_t n=0,sn=0;
 PrismaManifest100 m;
 bool ok=prismaReadBounded100(base+"/manifest.json",raw,16384,n)
 &&prismaReadBounded100(base+"/manifest.sig",sig,sizeof(sig),sn)
 &&prismaSignature100(raw,n,sig,sn,trustedPem)
 &&prismaManifestParse100((const char*)raw,n,m)&&m.id==id;
 free(raw);if(!ok)return false;
 String payload=base+"/payload.bin";struct stat st;
 if(stat(payload.c_str(),&st)!=0||!S_ISREG(st.st_mode)||(uint64_t)st.st_size!=m.bytes)return false;
 if(!prismaPackageHash100(payload.c_str(),m.sha256.c_str()))return false;
 out=m;return true;
}
