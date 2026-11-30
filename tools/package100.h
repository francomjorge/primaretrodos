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
