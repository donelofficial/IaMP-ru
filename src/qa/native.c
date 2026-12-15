// Read-only game data tests. Build in an isolated copy with an empty audio archive.
// Only invoked by test configuration. No input is sent to the desktop.
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <stdlib.h>

#define METHOD(ret, at, ...) ((ret (__thiscall *)(void *, ##__VA_ARGS__))(uintptr_t)(at))
static const char *names[] = {"reimu","marisa","sakuya","alice","patchouli","youmu",
	"remilia","yuyuko","yukari","suika","meiling"};
static unsigned char pixels[1024*256*4];
static unsigned char font[3][64];

static void render(FILE *out, const char *text, int end)
{
	const char *lf = strstr(text, "\\n");
	int small = lf && (strstr(lf + 2, "\\n") || lf-text > 46 || strlen(lf+2) > 46);
	int index = end ? 2 : small;
	// Drawing releases the selected HFONT. Create a fresh one for each line.
	METHOD(void,0x41bf90,int)(font[index],0);
	METHOD(void,0x41c060,const char *,int,int,int,int)(font[index],"Consolas",24-4*index,255,255,255);
	METHOD(void,0x41c2e0,const char *,void *,int,int,int,int,int,int,int)(
		font[index],text,pixels,1024,256,560,0,index == 1 ? 2 : 6,4,end ? 5 : 3);
	int right=0,bottom=0;
	for(int y=0;y<130;y++) {
		for(int x=0;x<600;x++) if(pixels[4*(y*1024+x)+3]) {
			if(x+1>right)right=x+1;
			bottom=y+1;
		}
	}
	fprintf(out," %d %d ",right,bottom);
	for(const unsigned char *p=(const unsigned char *)text; *p; ++p) fprintf(out,"%02x",*p);
}

static void scenarios(FILE *out)
{
	for(int i=0;i<11;i++) {
		unsigned char script[4096] = {0};
		char file[100];
		snprintf(file,sizeof(file),"data\\character\\%s\\%s.sce",names[i],names[i]);
		fprintf(out,"actor %s\n",names[i]);
		METHOD(void,0x420440)(script);
		METHOD(void,0x4205f0,const char *,const char *)(script,file,"datab");
		for(int section=0;section<=300;section++) {
			if (((short *)script)[section] < 0) continue;
			int n=METHOD(short,0x45dd00,int)(script,section);
			fprintf(out,"block %d %d\n",section,n);
			for(int k=0;k<n;k++) {
				int kind=METHOD(unsigned char,0x420530,int,int)(script,section,k);
				int arg=METHOD(short,0x420570,int,int)(script,section,k);
				fprintf(out,"%d %d",kind,arg);
				if(kind<=2) {
					const char *s=METHOD(const char *,0x4205b0,int,int)(script,section,k);
					if (s) render(out,s,!strncmp(s,"\\c",2));
				}
				fputc('\n',out);
			}
		}
		METHOD(void,0x4204d0)(script);
	}
}

static void controls(FILE *out)
{
	// Exercise the real key decoder on a private copy of player 1's
	// controller with a temporary synthetic DirectInput state.
	unsigned char pad[0x48];
	memcpy(pad,(const void *)0x671638,sizeof(pad));
	unsigned char *keyboard=(unsigned char *)0x671240, saved[256];
	memcpy(saved,keyboard,sizeof(saved));
	const int scan[]={203,205,200,208,44,45,46,47,1};
	for(int i=0;i<9;i++) {
		int slot = i<4 ? i/2 : i-2;
		memset(keyboard,0,256);
		METHOD(void,0x406e80)(pad);
		keyboard[scan[i]]=0x80;
		int *state=(int *)(pad+0x2c);
		fprintf(out,"input %d",scan[i]);
		for (int k=0;k<3;k++) {
			if(k==2)keyboard[scan[i]]=0;
			METHOD(void,0x406e80)(pad);
			fprintf(out," %d",state[slot]);
		}
		fputc('\n',out);
	}
	memcpy(keyboard,saved,256);
}

int WINAPI thcrap_plugin_init(void)
{
	HMODULE mod=GetModuleHandleW(L"thcrap.dll");
	if (!mod || GetModuleHandleW(NULL)!=(HMODULE)0x400000) return 1;
	const char *(__cdecl *game)(void)=(void*)GetProcAddress(mod,"runconfig_game_get");
	const char *(__cdecl *build)(void)=(void*)GetProcAddress(mod,"runconfig_build_get");
	return !game || !build || !game() || !build() || strcmp(game(),"th075") || strcmp(build(),"v1.11");
}

size_t __cdecl BP_qa075(void *regs,void *info)
{
	static int done;
	if(done++)return 1;
	static char io[512*1024];
	FILE *out=fopen("native-test.tmp","wb");
	if(!out)return 1;
	setvbuf(out,io,_IOFBF,sizeof(io));
	controls(out);
	scenarios(out);
	fputs("done\n",out);
	if(!fclose(out))MoveFileExW(L"native-test.tmp",L"native-test.log",MOVEFILE_REPLACE_EXISTING);
	return 1;
}

// Test-only, frame-based integration checks. Call the plugin's own handler
// with synthetic arguments before the native menu polls the keyboard.
// No system key events, window messages or real input devices are used.
static int step, elapsed;
static void record(const char *scene,int cursor,int scan)
{
	static char entries[4096];
	size_t n=strlen(entries);
	snprintf(entries+n,sizeof(entries)-n,"%d %s %d %d\n",step,scene,cursor,scan);
	if(step==10) {
		FILE *f=fopen("menu-test.log","wb");
		if(f){fputs(entries,f);fclose(f);}
	}
}

static void tap(const char *scene,int cursor,int scan)
{
	HMODULE mod=GetModuleHandleW(L"thcrap_tasofro_075.dll");
	size_t (__cdecl *handler)(void *,void *)=(void*)GetProcAddress(mod,"BP_th075_window_key");
	if(!handler)return;
	DWORD args[6]={0,0,0,WM_KEYDOWN,0,(scan&127)<<16 | (scan>127?1<<24:0)};
	DWORD regs[10]={0,0,0,(DWORD)(uintptr_t)args};
	handler(regs,NULL);
	record(scene,cursor,scan);
	elapsed=0;
}

size_t __cdecl BP_qa_title(DWORD *regs,void *info)
{
	unsigned char *menu=*(unsigned char **)(uintptr_t)(regs[3]-4);
	int cursor=menu[0x38];
	if(++elapsed<45 || step>=8)return 1;
	if(step==0) { tap("title",cursor,45); step++; }
	else if(step==1 && cursor==9) { tap("title",cursor,200); step++; }
	else if(step==2 && cursor==8) { tap("title",cursor,44); step++; }
	else if(step==4 || step==6 || step==7) {
		int target=step==4 ? 7 : 0;
		if(cursor!=target)tap("title",cursor,(target-cursor+10)%10<5 ? 208 : 200);
		else {tap("title",cursor,step==7 ? 46 : 44);step++;}
	}
	return 1;
}

size_t __cdecl BP_qa_options(void *regs,void *info)
{
	if(step==3 && ++elapsed==240){tap("options",0,45);step++;}
	return 1;
}

size_t __cdecl BP_qa_scores(void *regs,void *info)
{
	if(step==5 && ++elapsed==360){tap("scores",0,45);step++;}
	return 1;
}

size_t __cdecl BP_qa_select(void *regs,void *info)
{
	if(step==7 && ++elapsed==90)tap("select",0,45);
	else if(step>=8 && step<=10 && ++elapsed==90){tap("select",0,44);step++;}
	return 1;
}
