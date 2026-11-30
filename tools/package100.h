#pragma once
#include <sys/stat.h>
#include <dirent.h>
#include <string.h>
#include <stdint.h>
struct PrismaPackageStats { unsigned staged=0, invalid=0, errors=0; };
static bool prismaPackageId100(const char* id){
    size_t n=strlen(id);if(!n||n>64)return false;
    for(size_t i=0;i<n;i++){char c=id[i];if(!((c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='-'||c=='_'))return false;}
    return true;
}
static PrismaPackageStats prismaPackageScan100(){
    PrismaPackageStats r;
    DIR* d=opendir("/sd/PRISMA/packages");if(!d){r.errors++;return r;}
    while(auto* e=readdir(d)){
        if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
        if(!prismaPackageId100(e->d_name)){r.invalid++;continue;}
        char p[256];snprintf(p,sizeof(p),"/sd/PRISMA/packages/%s/manifest.json",e->d_name);
        struct stat st;
        if(stat(p,&st)==0&&S_ISREG(st.st_mode)&&st.st_size>0&&st.st_size<=16384)r.staged++;
        else r.invalid++;
    }
    closedir(d);return r;
}

#include <stdio.h>
#include <mbedtls/sha256.h>
static bool prismaPackageHash100(const char* path,const char* expected){
    if(!expected||strlen(expected)!=64)return false;
    for(unsigned i=0;i<64;i++)if(!((expected[i]>='0'&&expected[i]<='9')||(expected[i]>='a'&&expected[i]<='f')))return false;
    FILE* f=fopen(path,"rb");if(!f)return false;
    mbedtls_sha256_context ctx;mbedtls_sha256_init(&ctx);
    bool ok=mbedtls_sha256_starts(&ctx,0)==0;
    unsigned char buf[1024],digest[32];size_t n;
    while(ok&&(n=fread(buf,1,sizeof(buf),f))>0){ok=mbedtls_sha256_update(&ctx,buf,n)==0;delay(1);}
    if(ferror(f))ok=false;fclose(f);
    if(ok)ok=mbedtls_sha256_finish(&ctx,digest)==0;
    mbedtls_sha256_free(&ctx);
    if(!ok)return false;
    char hex[65];for(unsigned i=0;i<32;i++)snprintf(hex+i*2,3,"%02x",digest[i]);
    return strcmp(hex,expected)==0;
}
static bool prismaPackageHashSelfTest100(){
    unsigned char digest[32];
    const unsigned char input[]={'a','b','c'};
    if(mbedtls_sha256(input,3,digest,0)!=0)return false;
    char hex[65];for(unsigned i=0;i<32;i++)snprintf(hex+i*2,3,"%02x",digest[i]);
    return strcmp(hex,"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")==0;
}
