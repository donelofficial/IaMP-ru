// Isolated in-engine story regression test, version 1.11 only.
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#define U8(a) (*(uint8_t *)(a))
#define INT(a) (*(int *)(a))
#define HP(p) (*(short *)((p)+0x324))
#define PTR(a) (*(uint8_t **)(a))
#define STAGE U8(0x67161e)
#define CREDITS U8(0x671623)
#define LIVES U8(0x671622)
#define BATTLE 0x658334
#define ENDING 0x657b7c
static int actor,branch,frames,last,phase,scene,batch,assist,completed,lines,gameframes;
static int mode,seen,playing;
static int banner;
static uint8_t *world;
#define LOSE (CREDITS==3 && (branch==1 || (branch==2 && STAGE==6)))
static char history[512*1024];
static int used;
#define LOG(...) do {if(used<(int)sizeof(history)-256){used+=sprintf(history+used,__VA_ARGS__);history[used++]='\n';}}while(0)
static void save_log(void){
    FILE *f=fopen("route.tmp","wb");
    if(!f)return;
    size_t written=fwrite(history,1,used,f);
    if(fclose(f) || written!=(size_t)used)return;
    for(int i=0;i<20;i++) {
        if(MoveFileExW(L"route.tmp",L"route.log",MOVEFILE_REPLACE_EXISTING))return;
        Sleep(25);
    }
}

int WINAPI thcrap_plugin_init(void)
{
    if(GetModuleHandleW(NULL)!=(HMODULE)0x400000)return 1;
    return 0;
}

size_t __cdecl BP_route_step(unsigned *regs,void *info)
{
    static int started;
    if(!started) {
        FILE *f=fopen("route.ini","r");
        if(!f || fscanf(f,"%d%d%d%d%d",&actor,&branch,&batch,&assist,&mode)!=5)return 1;
        fclose(f);
        started=1;
        LOG("start %d %d",actor,branch);
    }
    world=PTR(regs[3]-0x184);
    scene=INT(world);
    if(scene!=last) {
        LOG("scene %x %d %d %d %d %d %d",scene,STAGE,U8(0x6714c8),U8(0x6714c9),CREDITS,LIVES,frames);
        LOG("texts %d",lines); lines=0;
        if(scene==BATTLE){++seen;playing=0;}
        frames=0;last=scene;phase=-1;gameframes=0;
        save_log();
    }
    ++frames;
    if(frames%600==0 && scene!=BATTLE && frames<6000) {LOG("waiting %x %d",scene,frames);save_log();}
    if(scene==BATTLE){
        uint8_t *a=PTR(world+0x44),*b=PTR(world+0x48);
        int state=world[0x18]+256*world[0xa0];
        if(mode==7 && state==9 && phase==1)banner=1;
        if(mode==7 && banner && state==1)++banner;
        if(mode==1 || mode==2 || mode==5){
            if(state==1 || playing){
                if(playing%30==0)LOG("sample %d %d %d %d %d %d %d",seen,playing,HP(a),HP(b),
                                    HP(a+2),HP(b+2),INT(a+0x2d0));
                ++playing;
            }
        }
        if(state!=phase || frames%1800==0) {
            LOG("battle %d %d %d %d %d %d %d %d",frames,state,HP(a),HP(b),a[0x713],LIVES,CREDITS,U8(0x66c238));
            phase=state;
        }
        if(state==1 && assist){
            int lose = LOSE;
            if(++gameframes>70){
                uint8_t *target=lose?a:b,*other=lose?b:a;
                if(HP(target)>125) HP(target)=125;
                if(HP(target+2)>125) HP(target+2)=125;
                if(HP(other)>0 && !lose)HP(other)=HP(other+2)=10000;
            }
        }else gameframes=0;
        if(frames%9000==0){
            LOG("debug %d %d %d %d %d %d %d",INT(world+12),a[0x3ce],a[0x3cf],b[0x3ce],b[0x3cf],HP(a+2),HP(b+2));
            save_log();
        }
    }
    return 1;
}

size_t __cdecl BP_route_line(unsigned *regs,void *info)
{
    const char *s=*(const char **)(regs[3]+8);
    if(s && (scene==BATTLE || scene==ENDING)){
        ++lines;
        uint32_t hash=2166136261u;
        for(const unsigned char *c=(const unsigned char *)s;*c;c++)hash=(hash^*c)*16777619u;
        LOG("line %08x",hash);
        const char *n=strstr(s,"\x60 ");
        if(scene==ENDING && n) {
            completed=atoi(n+2);
            LOG("ending %d %d %d %d %d",actor,branch,STAGE,completed,lines);
            save_log();
        }
    }
    return 1;
}

size_t __cdecl BP_route_after(unsigned *regs,void *info)
{
    if(scene==0x658308 && frames==1 && completed && batch){
        if(branch==1)branch=2;
        else if(branch==2)branch=0;
        else {actor++;branch=actor<8?1:0;}
        if(actor<10){
            U8(0x6714b4)=3;
            U8(0x6714c8)=actor;
            U8(0x671620)=0;
            *(short *)(regs[3]-0x3c)=0x2203;
            completed=0;
            LOG("start %d %d",actor,branch);
        }
    }
    return 1;
}

size_t __cdecl BP_route_fade(unsigned *regs,void *info)
{
    if(INT(0x66c240)>2)INT(0x66c240)=2;
    return 1;
}

size_t __cdecl BP_route_keys(void *regs,void *info)
{
    uint8_t *k=(void *)0x671240;
    memset(k,0,256);
    if(mode==8 && scene==BATTLE){
        if(phase==1 || playing){
            ++playing;
            if(playing>205 && !world[0xa0])k[1]=128;
            // Training checks the held count on the second tick of F3.
            if((playing>=32 && playing<=34) || (playing>=41 && playing<=43))k[61]=128;
            if((playing>=110 && playing<=112) || (playing>=116 && playing<=119))k[208]=128;
            if(playing==117)k[47]=128;
        }
    }else if(mode==7 && scene==BATTLE && (banner>50 || world[0xa0])){
        if(!world[0xa0])k[1]=128;
    }else if(mode==3){
        if(frames%100==0)k[205]=128;
    }else if(mode==6){
        if(frames==650)k[44]=128;
    }else if(mode==2 && scene==0x658008){
        if(seen){
            if(frames==50 || frames==90)k[45]=128;
        }else if(frames==100 || (frames==130 && world[0x51]))k[44]=128;
    }else if(mode==2 && scene==BATTLE){
        // Never supply any battle controls during playback.
        return 1;
    }else if((mode==1 || mode==5) && scene==BATTLE && world[0xa0]){
        if(frames%10==0)k[world[0x118]==(CREDITS==3?2:1)?44:208]=128;
    }else if(scene==BATTLE && phase==1 && ((mode==1 && playing>=3000) ||
             (mode==5 && ((seen==2 && playing>=900) || CREDITS<3)))){
        k[1]=128;
    }else if(scene==BATTLE && phase==1){
        if(assist && LOSE)return 1;
        if(assist && gameframes>500) {
            unsigned q=(gameframes/31)*2654435761u;
            if((q>>29)<6)k[(q&0x4000)?205:203]=128;
            if((q>>30)==0)k[200]=128;
            if((q>>30)==2)k[208]=128;
            if(frames%8<3)k[44+((q>>8)%3)]=128;
            if((q&128) && frames%36<10)k[47]=128;
        }else{
            if(frames%38>2)k[frames%420<300?205:203]=128;
            if(frames%5==1)k[44]=128;
            if(frames%19==2)k[45]=128;
        }
    } else if(scene==0x658308) {
        if(frames==45 || frames==75)k[45]=128;
    } else if(scene==0x657fac && assist) {
        if(frames%7==1)k[world[0xc]?(world[0x14]?44:205):45]=128;
    } else if(scene==0x657fac){
        if(frames%7==1)k[(world[0xc] && world[0x14])?203:44]=128;
    } else if(frames%7==1)k[44]=128;
    return 1;
}
