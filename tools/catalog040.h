#pragma once
// Bounded metadata reads; the browser and appliance share PRISMA.TXT.
struct CatalogMeta040{
    char title[96]={},year[16]={},company[64]={},description[256]={},image[16]={};
};
static CatalogMeta040 catalogMeta040(const char* folder){
    CatalogMeta040 m;
    if(!folder||!*folder)return m;
    char path[240];int n=snprintf(path,sizeof(path),"%s/PRISMA.TXT",folder);
    if(n<0||n>=int(sizeof(path)))return m;
    FILE* f=fopen(path,"rb");if(!f)return m;
    char b[1026];size_t got=fread(b,1,sizeof(b)-1,f);fclose(f);
    if(got>1024||memchr(b,0,got))return m;
    b[got]=0;
    char* save=nullptr;
    for(char* line=strtok_r(b,"\r\n",&save);line;line=strtok_r(nullptr,"\r\n",&save)){
      if(!strncasecmp(line,"TITLE=",6))snprintf(m.title,sizeof(m.title),"%s",line+6);
      else if(!strncasecmp(line,"YEAR=",5))snprintf(m.year,sizeof(m.year),"%s",line+5);
      else if(!strncasecmp(line,"COMPANY=",8))snprintf(m.company,sizeof(m.company),"%s",line+8);
      else if(!strncasecmp(line,"DESCRIPTION=",12))snprintf(m.description,sizeof(m.description),"%s",line+12);
      else if(!strcasecmp(line,"IMAGE=PRCOVER.BMP"))snprintf(m.image,sizeof(m.image),"PRCOVER.BMP");
    }
    return m;
}
static uint16_t catalogU16(const uint8_t* b){return uint16_t(b[0])|(uint16_t(b[1])<<8);}
static uint32_t catalogU32(const uint8_t* b){return uint32_t(b[0])|(uint32_t(b[1])<<8)|(uint32_t(b[2])<<16)|(uint32_t(b[3])<<24);}
template<class Display> static bool catalogCover040(Display& d,const char* folder,const CatalogMeta040& m){
    if(!m.image[0])return false;
    char path[240];int n=snprintf(path,sizeof(path),"%s/%s",folder,m.image);
    if(n<0||n>=int(sizeof(path)))return false;
    FILE* f=fopen(path,"rb");if(!f)return false;
    uint8_t head[54];bool ok=fread(head,1,54,f)==54;
    if(!ok||head[0]!='B'||head[1]!='M'||catalogU32(head+14)<40||catalogU16(head+26)!=1||catalogU16(head+28)!=24||catalogU32(head+30)!=0){fclose(f);return false;}
    uint32_t w=catalogU32(head+18),h=catalogU32(head+22),off=catalogU32(head+10);
    if(!w||w>320||!h||h>140||off<54||off>4096){fclose(f);return false;}
    unsigned stride=(w*3+3)&~3u;struct stat st;
    if(stat(path,&st)!=0||uint64_t(st.st_size)<uint64_t(off)+uint64_t(stride)*h){fclose(f);return false;}
    if(fseek(f,off,SEEK_SET)!=0){fclose(f);return false;}
    uint8_t row[960];uint16_t pixels[320];
    for(unsigned y=0;y<h;y++){
      if(fread(row,1,stride,f)!=stride){fclose(f);return false;}
      for(unsigned x=0;x<w;x++){const uint8_t* p=row+x*3;pixels[x]=((p[2]&248)<<8)|((p[1]&252)<<3)|(p[0]>>3);}
      d.draw16bitRGBBitmap((480-w)/2,72+(140-h)/2+h-1-y,pixels,w,1);
    }
    fclose(f);return true;
}
static bool catalogFolder040(unsigned idx,char* out,size_t cap){
    if(dosProfile>=0){
      if(idx>=dosCount||dosEntries[idx].kind!=1)return false;
      int n=snprintf(out,cap,"%s/%s",dosRoots[dosProfile],dosEntries[idx].name);
      return n>0&&size_t(n)<cap;
    }
    if(!idx||idx>sdCount)return false;
    int n=snprintf(out,cap,"%s",sdGames[idx-1].path);return n>0&&size_t(n)<cap;
}
