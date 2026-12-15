// IaMP 1.11, Win32. Also buildable separately against the released thcrap ABI.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <string.h>
#include <stdint.h>

#ifdef TH075_STANDALONE
// PUSHFD/PUSHAD layout from thcrap/src/expression.h (32-bit only).
typedef struct {
	uint32_t eflags, edi, esi, ebp, esp, ebx, edx, ecx, eax, retaddr;
} x86_reg_t;
typedef void json_t;
static HANDLE (__cdecl *stack_game_file_stream)(const char *);
static void (__cdecl *trace)(const char *, ...);
#else
#include <thcrap.h>
#define trace log_printf
#endif

// The engine borrows one handle per archive. Keep a distinct rewindable
// handle per replacement instead, for the same lifetime as the archives.
typedef struct {
	char path[110];
	HANDLE file;
	DWORD length;
} entry_t;
static entry_t entries[256];
static size_t count;
static CRITICAL_SECTION lock;
static int initialized;

int th075_init(void)
{
	InitializeCriticalSection(&lock);
	initialized = 1;
	return 0;
}

#ifdef TH075_STANDALONE
int WINAPI thcrap_plugin_init(void)
{
	HMODULE core = GetModuleHandleW(L"thcrap.dll");
	if (!core) return 1;
	const char *(__cdecl *game)(void) = (void *)GetProcAddress(core, "runconfig_game_get");
	stack_game_file_stream = (void *)GetProcAddress(core, "stack_game_file_stream");
	trace = (void *)GetProcAddress(core, "log_printf");
	if (!game || !stack_game_file_stream || !trace || !game() || strcmp(game(), "th075")) return 1;
	return th075_init();
}
#endif

void th075_mod_exit(void)
{
	if (!initialized) return;
	initialized = 0;
	for (size_t i = 0; i < count; ++i) CloseHandle(entries[i].file);
	count = 0;
	DeleteCriticalSection(&lock);
}

// At the successful return of the archive lookup, EDX points to the
// output length. On a miss execute the original handle load unchanged.
static size_t resolve_resource(x86_reg_t *regs, DWORD *size)
{
	if (!initialized) return 1;
	const char *name = *(const char **)(regs->ebp + 8);
	char path[110];
	size_t n = 0;
	if (!name) return 1;
	for (; name[n]; ++n) {
		char c = name[n];
		if (n >= 100 || c == ':' || (c == '.' && name[n+1] == '.')) return 1;
		path[n] = c == '\\' ? '/' : (c >= 'A' && c <= 'Z') ? c + 32 : c;
	}
	path[n] = 0;
	if (strncmp(path, "data/", 5) && strcmp(path, "musicroom.dat")) return 1;
	EnterCriticalSection(&lock);
	size_t i = 0;
	for (; i < count; i++) if (!strcmp(entries[i].path, path)) break;
	size_t original = 1;
	if (i < sizeof(entries)/sizeof(*entries)) {
		entry_t *entry = &entries[i];
		if (i == count) {
			HANDLE file = stack_game_file_stream(path);
			if (file != INVALID_HANDLE_VALUE) {
				LARGE_INTEGER size;
				if (GetFileSizeEx(file, &size) && size.QuadPart > 0 && size.QuadPart <= 0x7fffffff) {
					memcpy(entry->path, path, n+1);
					entry->length = size.LowPart;
					entry->file = file;
					++count;
					trace("[TH075] %s (%lu bytes)\n", path, size.LowPart);
				} else CloseHandle(file);
			}
		}
		if (i < count && SetFilePointer(entry->file, 0, NULL, FILE_BEGIN) == 0) {
			if (size) *size = entry->length;
			regs->eax = (uintptr_t)entry->file;
			original = 0;
		}
	}
	LeaveCriticalSection(&lock);
	return original;
}

size_t __cdecl BP_th075_resource(x86_reg_t *regs, json_t *info)
{
	(void)info;
	return resolve_resource(regs, (DWORD *)(uintptr_t)regs->edx);
}

// The graphics reader uses the overload without a length output.
size_t __cdecl BP_th075_image(x86_reg_t *regs, json_t *info)
{
	(void)info;
	return resolve_resource(regs, NULL);
}

// The game polls DirectInput once per frame. Keep a single frame of taps
// delivered to this window between polls, including on slow menus.
static const BYTE scan_codes[] = {30,32,17,31,59,60,61,62,1,203,205,200,208,67,68,87,88,14,44,45,46,47};
static DWORD pending_keys, pending_since;

size_t __cdecl BP_th075_window_key(x86_reg_t *regs, json_t *info)
{
	(void)info;
	const DWORD *args = (const DWORD *)(uintptr_t)regs->ebp;
	if (args[3] == WM_KILLFOCUS) pending_keys = 0;
	if (args[3] != WM_KEYDOWN || (args[5] & (1u<<30))) return 1;
	unsigned int scan = (args[5] >> 16) & 0x7f;
	if (args[5] & (1u<<24)) scan |= 0x80;
	for (unsigned int i=0; i<sizeof(scan_codes); ++i) {
		if (scan_codes[i] == scan) {
			DWORD now = GetTickCount();
			if (now - pending_since > 120) pending_keys = 0;
			pending_keys |= 1u << i;
			pending_since = now;
		}
	}
	return 1;
}

size_t __cdecl BP_th075_poll_keys(x86_reg_t *regs, json_t *info)
{
	(void)info;
	if (regs->ecx != 0x671638 || !pending_keys) return 1;
	BYTE *keys = (BYTE *)(uintptr_t)0x671240;
	if (GetTickCount() - pending_since <= 120) {
		for (unsigned int i=0; i<sizeof(scan_codes); ++i) {
			if (pending_keys & (1u << i)) keys[scan_codes[i]] |= 0x80;
		}
	}
	pending_keys = 0;
	return 1;
}

// On the title screen only, C can also confirm. All other screens
// retain the native C action, for example random character selection.
size_t __cdecl BP_th075_title_keys(x86_reg_t *regs, json_t *info)
{
	(void)regs;
	(void)info;
	int *buttons = (int *)(uintptr_t)0x67166c;
	if (buttons[2] == 1 && buttons[0] == 0) buttons[0] = 1;
	return 1;
}

// Read the game's eight atlas indices and the following date. Replace
// only the display pointer for empty records. Never change score.dat.
static uintptr_t display_name(uintptr_t original)
{
	static const unsigned char empty[] = {13,14,100,4,13,19,17,24,0,0,0,0};
	static const unsigned char translated[] = {7,4,19,100,101,102,103,100};
	return original && !memcmp((const void *)original, empty, sizeof(empty)) ?
		(uintptr_t)translated : original;
}

size_t __cdecl BP_th075_empty_score(x86_reg_t *regs, json_t *info)
{
	(void)info;
	regs->edx = display_name(regs->edx);
	return 1;
}

size_t __cdecl BP_th075_empty_record(x86_reg_t *regs, json_t *info)
{
	(void)info;
	regs->ecx = display_name(regs->ecx);
	return 1;
}

// Draw 768px wide translated captions inside the 640px viewport.
// Caption 1 uses the game's original 512px layout. The drawing routine
// applies zoom to the quad, but expects its pivot in screen coordinates.
size_t __cdecl BP_th075_caption(x86_reg_t *regs, json_t *info)
{
	(void)info;
	struct caption {
		int frame;
		float x, y;
		DWORD color;
		float pivot_x, pivot_y, zoom;
	};
	struct caption *args = (struct caption *)(uintptr_t)(regs->esp + 4);
	if (args->frame >= 2 && args->frame <= 12) {
		args->zoom = 0.8125f;
		args->pivot_x = 312.f;
		args->pivot_y = 58.f;
	}
	return 1;
}

// The story and VS screens both allocate 560x78 for the dialog body.
// Only compact long messages. Leave the ending's 16px font and pauses alone.
size_t __cdecl BP_th075_dialog(x86_reg_t *regs, json_t *info)
{
	(void)info;
	unsigned char *box = (unsigned char *)(uintptr_t)regs->eax;
	const char *text = *(const char **)(uintptr_t)(regs->ebp + 8);
	if (box[0x24] != 24 || !text) return 1;
	const char *line = strstr(text, "\\n");
	if (!line || (!strstr(line + 2, "\\n") && line-text <= 46 && strlen(line+2) <= 46)) return 1;
	box[0x24] = 20;
	*(float *)(box + 0x20) = 2.f;
	*(unsigned char *)(uintptr_t)(regs->ebp + 0x1c) = 3;
	return 0;
}

// Use the game's single-byte slots for Russian. Two-byte characters
// (including Japanese fallback text) retain their original Shift-JIS values.
DWORD WINAPI th075_glyph(HDC dc, UINT code, UINT mode, LPGLYPHMETRICS metrics,
	DWORD capacity, LPVOID buffer, const MAT2 *matrix)
{
	code &= 0xffff;
	if (code >= 0xff80) code &= 0xff;
	WCHAR wc;
	if (code >= 0xa0 && code <= 0xdf) wc = (WCHAR)(0x410 + code - 0xa0);
	else if (code == 0x80) wc = 0x401;
	else if (code == 0xff) wc = 0x451;
	else if (code == 0x7f) wc = L','; // CSV delimiter escaped by prepare.py
	else if (code == 0x60) wc = 0x2116;
	else if (code < 128) wc = (WCHAR)code;
	else {
		char pair[] = {(char)(code >> 8), (char)code};
		if (!MultiByteToWideChar(932, 0, pair, 2, &wc, 1)) wc = L'?';
	}
	return GetGlyphOutlineW(dc, wc, mode, metrics, capacity, buffer, matrix);
}

HFONT WINAPI th075_font(int height, int width, int esc, int orient, int weight,
	DWORD italic, DWORD underline, DWORD strike, DWORD charset, DWORD precision,
	DWORD clip, DWORD quality, DWORD pitch, LPCSTR name)
{
	(void)name; (void)width; (void)charset; (void)pitch;
	return CreateFontW(height, height / 2, esc, orient, weight, italic, underline,
		strike, RUSSIAN_CHARSET, precision, clip, quality, FIXED_PITCH, L"Consolas");
}
