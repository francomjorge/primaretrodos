#pragma once
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <sys/stat.h>
// ZIP32 STORE; stream twice (CRC, data) with constant RAM.
namespace PrismaZip {
struct Entry {const char* path;const char* name;uint32_t crc,size,offset;};
static bool u16(FILE* f,uint16_t n){unsigned char b[]={uint8_t(n),uint8_t(n>>8)};return fwrite(b,1,2,f)==2;}
static bool u32(FILE* f,uint32_t n){return u16(f,n)&&u16(f,n>>16);}
static uint32_t crcUpdate(uint32_t crc,const unsigned char* b,size_t n){
    while(n--){crc^=*b++;for(unsigned k=0;k<8;k++)crc=(crc>>1)^(0xedb88320u&uint32_t(-int(crc&1)));}return crc;
}
static bool make(const char* dest,Entry* e,unsigned count,void (*yieldFn)()=nullptr){
    FILE* out=fopen(dest,"wb");if(!out)return false;
    bool ok=true;unsigned used=0;unsigned char b[2048];
    for(unsigned i=0;i<count&&ok;i++){
        struct stat st;if(stat(e[i].path,&st)!=0)continue;
        if(!S_ISREG(st.st_mode)||st.st_size<0||uint64_t(st.st_size)>0x7fffffffu){ok=false;break;}
        FILE* in=fopen(e[i].path,"rb");if(!in){ok=false;break;}
        auto x=e[i];uint32_t crc=~0u,size=0;size_t n;
        while((n=fread(b,1,sizeof(b),in))){if(size>0x7fffffffu-n){ok=false;break;}size+=n;crc=crcUpdate(crc,b,n);if(yieldFn)yieldFn();}
        if(ferror(in)||fseek(in,0,SEEK_SET)!=0)ok=false;
        x.crc=~crc;x.size=size;long pos=ftell(out);if(pos<0)ok=false;x.offset=uint32_t(pos);
        unsigned len=strlen(x.name);
        if(ok)ok=u32(out,0x04034b50)&&u16(out,20)&&u16(out,0)&&u16(out,0)&&u16(out,0)&&u16(out,0x21)&&u32(out,x.crc)&&u32(out,size)&&u32(out,size)&&u16(out,len)&&u16(out,0)&&fwrite(x.name,1,len,out)==len;
        uint32_t written=0,verify=~0u;
        while(ok&&(n=fread(b,1,sizeof(b),in))){ok=fwrite(b,1,n,out)==n;written+=n;verify=crcUpdate(verify,b,n);if(yieldFn)yieldFn();}
        if(ferror(in)||written!=size||~verify!=x.crc)ok=false;
        fclose(in);if(ok)e[used++]=x;
    }
    long central=ftell(out);if(central<0||!used)ok=false;
    for(unsigned i=0;i<used&&ok;i++){
        auto& x=e[i];unsigned len=strlen(x.name);
        ok=u32(out,0x02014b50)&&u16(out,20)&&u16(out,20)&&u16(out,0)&&u16(out,0)&&u16(out,0)&&u16(out,0x21)&&u32(out,x.crc)&&u32(out,x.size)&&u32(out,x.size)&&u16(out,len)&&u16(out,0)&&u16(out,0)&&u16(out,0)&&u16(out,0)&&u32(out,0)&&u32(out,x.offset)&&fwrite(x.name,1,len,out)==len;
    }
    long end=ftell(out);
    if(ok&&end>=central)ok=u32(out,0x06054b50)&&u16(out,0)&&u16(out,0)&&u16(out,used)&&u16(out,used)&&u32(out,end-central)&&u32(out,central)&&u16(out,0);
    else ok=false;
    if(fflush(out)!=0)ok=false;if(fclose(out)!=0)ok=false;if(!ok)remove(dest);return ok;
}
}
