#pragma once
#include <string.h>
#include <strings.h>
struct PrismaEngine100 {const char* id;const char* system;const char* runtime;const char* profile;};
static constexpr PrismaEngine100 prismaEngines100[]={
 {"dos-current","DOS","Faux86","CURRENT"},
 {"dos-classic071","DOS","Faux86","CLASSIC071"},
 {"scummvm","SCUMMVM","SCUMMVM",""},
 {"nes","NES","NES",""}
};
static const PrismaEngine100* prismaEngineResolve100(const char* system,const char* profile){
 if(!system)return nullptr;
 for(const auto& e:prismaEngines100){
  if(strcasecmp(system,e.system))continue;
  if(!strcasecmp(system,"DOS")){
   if(!strcasecmp(profile&&*profile?profile:"CURRENT",e.profile))return &e;
  }else if(!profile||!*profile)return &e;
 }
 return nullptr;
}
static const char* prismaDosClass100(const char* path){
 if(!path)return "UNSPECIFIED";

 if(!strncasecmp(path,"/sd/dos/xt/",11))return "XT";
 if(!strncasecmp(path,"/sd/dos/386/",12)||!strncasecmp(path,"/sd/dos/386dx/",14))return "386";
 if(!strncasecmp(path,"/sd/dos/486/",12)||!strncasecmp(path,"/sd/dos/486dx4/",15))return "486";
 return "UNSPECIFIED";
}
static bool prismaEngineSelfTest100(){
 auto* e=prismaEngineResolve100("DOS","CLASSIC071");
 return e&&!strcmp(e->id,"dos-classic071")&&prismaEngineResolve100("DOS","CURRENT")
 &&!prismaEngineResolve100("DOS","486")&&prismaEngineResolve100("NES","")
 &&prismaEngineResolve100("SCUMMVM","")&&!strcmp(prismaDosClass100("/sd/DOS/486DX4/game"),"486");
}
