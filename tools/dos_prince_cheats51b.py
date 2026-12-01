#!/usr/bin/env python3
"""5.1B: Prince-only acknowledged keyboard macros and optional IMPROVED start."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"src/dos_runtime.cpp";s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:120],s.count(a))
    s=s.replace(a,b,1)
# The game version is not assumed. Allow both documented startup switches.
rep("static constexpr int gameCount=4;","static constexpr int gameCount=4;\nstatic bool princeImproved=false;")
rep('  PrismaCatalog::card(*dosLcd,"DOS",ids[i],gameNames[i],years[i],genres[i]);','''  PrismaCatalog::card(*dosLcd,"DOS",ids[i],gameNames[i],years[i],genres[i]);
  if(i==1)dosButton(12,436,150,32,princeImproved?"IMPROVED":"MEGAHIT");''')
rep('  if(sx>=318&&sx<468&&sy>=436&&sy<468){','''  if(menuGame==1&&sx>=12&&sx<162&&sy>=436&&sy<468){
   princeImproved=!princeImproved;drawDosCarousel();return true;
  }
  if(sx>=318&&sx<468&&sy>=436&&sy<468){''')
# IMPROVED command is longer than the 15 usable BIOS ring entries.
# Use the existing bounded streaming text queue, not BIOS buffer overwrite.
rep('const char *cmd=gameCmds[choice];','const char *cmd=choice==1&&princeImproved?"prince improved":gameCmds[choice];')
rep('if(!injectCommand(cmd)){Serial.println("DOS command rejected: not at empty prompt");return true;}','''if(choice==1&&princeImproved){
     if(!atPrompt()||vm->memory.readWord(0x41a)!=vm->memory.readWord(0x41c)){Serial.println("DOS Prince: prompt not ready");return true;}
     clearText();
     for(const char *c=cmd;*c;c++)if(!textChar(*c)){clearText();return true;}
     if(!textChar(13)){clearText();return true;}
   }else if(!injectCommand(cmd)){Serial.println("DOS command rejected: not at empty prompt");return true;}''')
# Preserve the queued command in the sole IMPROVED launch branch.
rep('activeGame=choice==0?0:choice+1;streetVgaSelected=false;clearText();','activeGame=choice==0?0:choice+1;streetVgaSelected=false;if(!(choice==1&&princeImproved))clearText();')
rep('{"REINICIAR NIVEL",30,29},{"INVERTIR",23,42}','{"REINICIAR NIVEL",30,29},{"INVERTIR",23,42},{"VERSION",47,29},{"COORDENADAS",46,42}')
rep('for(unsigned i=0;i<10;++i)cell({princeCheats[i].label,uint8_t(210+i)},(i%2)*240,top+(i/2)*32,240,32);','for(unsigned i=0;i<12;++i)cell({princeCheats[i].label,uint8_t(210+i)},(i%2)*240,top+(i/2)*26,240,26);')
rep('if(activeGame==2&&m==11)return y>=160?244:210+(y/32)*2+x/240;','if(activeGame==2&&m==11)return y>=160?244:y<156?210+(y/26)*2+x/240:0;')
rep('static uint8_t princeCheatScan=0,princeCheatMod=0;','''static uint8_t princeCheatScan=0,princeCheatMod=0;
static uint8_t princeCheatPhase=0;
static uint32_t princeCheatAck=0,princeCheatDue=0;
static bool princeCheatKeyDown=false,princeCheatModDown=false;
static void princeCheatEvent(uint8_t scan,bool down){
 princeCheatAck=vm->input.prismaReadCount+1;
 princeCheatDue=0;
 if(down)vm->input.handleKeyDown(scan);else vm->input.handleKeyUp(scan);
 vm->input.tick();
}''')
a=s.index('static void princeCheatTick(){');b=s.index('bool dos_prince_touch(',a)
s=s[:a]+r'''static void princeCheatTick(){
 if(!princeCheatUntil)return;
 uint32_t now=millis();
 if(int32_t(now-princeCheatUntil)>=0){
   if(vm->input.freeSlots()<4)return;
   if(princeCheatKeyDown)vm->input.handleKeyUp(princeCheatScan);
   if(princeCheatModDown)vm->input.handleKeyUp(princeCheatMod);
   Serial.printf("DOS PRINCE CHEAT TIMEOUT phase=%u scan=%u mod=%u reads=%u target=%u\n",princeCheatPhase,princeCheatScan,princeCheatMod,vm->input.prismaReadCount,princeCheatAck);
   princeCheatUntil=0;princeCheatKeyDown=princeCheatModDown=false;vm->input.tick();return;
 }
 if(princeCheatPhase==0){
   if(princeHeld||vm->input.freeSlots()!=256||vm->input.prismaReadCount!=vm->input.prismaSentCount)return;
   if(princeCheatMod){
     princeCheatModDown=true;princeCheatEvent(princeCheatMod,true);princeCheatPhase=1;
   }else{
     princeCheatKeyDown=true;princeCheatEvent(princeCheatScan,true);princeCheatPhase=2;
   }
   return;
 }
 if(int32_t(vm->input.prismaReadCount-princeCheatAck)<0)return;
 if(!princeCheatDue){
   princeCheatDue=now+(princeCheatPhase==2?320:45);return;
 }
 if(int32_t(now-princeCheatDue)<0||vm->input.freeSlots()<4)return;
 if(princeCheatPhase==1){
   princeCheatKeyDown=true;princeCheatEvent(princeCheatScan,true);princeCheatPhase=2;
 }else if(princeCheatPhase==2){
   princeCheatKeyDown=false;princeCheatEvent(princeCheatScan,false);princeCheatPhase=3;
 }else if(princeCheatPhase==3&&princeCheatModDown){
   princeCheatModDown=false;princeCheatEvent(princeCheatMod,false);princeCheatPhase=4;
 }else{
   Serial.printf("DOS PRINCE CHEAT ACK scan=%u modifier=%u reads=%u\n",princeCheatScan,princeCheatMod,vm->input.prismaReadCount);
   princeCheatUntil=0;
 }
}
'''+s[b:]
rep('else if(mode==11&&k>=210&&k<220&&vm->input.freeSlots()>=16){','else if(mode==11&&k>=210&&k<222&&vm->input.freeSlots()>=16){')
rep('''     if(c.modifier)vm->input.handleKeyDown(c.modifier);
     vm->input.handleKeyDown(c.scan);vm->input.tick();princeCheatUntil=millis()+180;''','''     princeCheatPhase=0;princeCheatDue=0;princeCheatKeyDown=princeCheatModDown=false;
     princeCheatUntil=millis()+4000;''')
p.write_text(s)
print("5.1B Prince macros acknowledged, modifiers paced, VERSION and COORDENADAS, alternate IMPROVED launch through bounded text queue")
