#pragma once
#include <sys/stat.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>

// Non-destructive, repeatable SD bootstrap. Never format or rename existing data.
static bool prismaStorageInit(const char* root="/sd"){
    static const char* dirs[]={"PRISMA","PRISMA/engines","PRISMA/packages","PRISMA/catalog","PRISMA/cache","PRISMA/updates","PRISMA/backups","PRISMA/diagnostics","PRISMA/quarantine","INBOX","DOS","SCUMMVM","NES","NATIVE"};
    struct stat st;
    if(stat(root,&st)!=0||!S_ISDIR(st.st_mode))return false;
    for(const char* dir:dirs){
        char path[320];
        int n=snprintf(path,sizeof(path),"%s/%s",root,dir);
        if(n<0||n>=int(sizeof(path)))return false;
        if(stat(path,&st)==0){if(!S_ISDIR(st.st_mode))return false;continue;}
        if(errno!=ENOENT)return false;
        if(mkdir(path,0775)!=0&&errno!=EEXIST)return false;
        if(stat(path,&st)!=0||!S_ISDIR(st.st_mode))return false;
    }
    return true;
}
