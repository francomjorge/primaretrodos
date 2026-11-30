#pragma once
#include <dirent.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>

struct PrismaLibraryStats { unsigned found=0,created=0,existing=0,errors=0; };
static void prismaLibraryScan(const char* root,const char* system,PrismaLibraryStats& stats,unsigned depth=0){
    if(depth>3)return;
    DIR* d=opendir(root);if(!d){stats.errors++;return;}
    while(auto* e=readdir(d)){
        if(e->d_name[0]=='.')continue;
        char path[384];int n=snprintf(path,sizeof(path),"%s/%s",root,e->d_name);
        struct stat st;
        if(n<0||n>=int(sizeof(path))||stat(path,&st)!=0||!S_ISDIR(st.st_mode))continue;
        if(!strcmp(system,"DOS")&&(!strcasecmp(e->d_name,"XT")||!strcasecmp(e->d_name,"386")||!strcasecmp(e->d_name,"486")||!strcasecmp(e->d_name,"386DX")||!strcasecmp(e->d_name,"486DX4"))){prismaLibraryScan(path,system,stats,depth+1);continue;}
        stats.found++;
        char meta[416];n=snprintf(meta,sizeof(meta),"%s/PRISMA.TXT",path);
        if(n<0||n>=int(sizeof(meta))){stats.errors++;continue;}
        if(stat(meta,&st)==0){stats.existing++;continue;}
        if(errno!=ENOENT){stats.errors++;continue;}
        char title[96];snprintf(title,sizeof(title),"%s",e->d_name);
        for(char* c=title;*c;c++)if(*c=='\r'||*c=='\n'||(unsigned char)*c<32)*c=' ';
        char body[256];n=snprintf(body,sizeof(body),"[TECHNICAL]\n[DESCRIPTION]\nTITLE=%s\n",title);
        if(n<0||n>=int(sizeof(body))){stats.errors++;continue;}
        int fd=open(meta,O_WRONLY|O_CREAT|O_EXCL,0664);
        if(fd<0){stats.errors++;continue;}
        bool ok=write(fd,body,n)==n;
        if(fsync(fd)!=0)ok=false;
        if(close(fd)!=0)ok=false;
        if(ok)stats.created++;else {unlink(meta);stats.errors++;}
    }
    closedir(d);
}
