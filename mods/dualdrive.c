/*
 * NFSHPR_DualDrive.asi — Simultaneous Arrow-Key (Up/Down/Left/Right) + WASD Driving
 * for Need for Speed: Hot Pursuit Remastered (2020) on Linux (Wine/Proton) & Windows.
 *
 * Covers all 3 Windows keyboard input paths used by Criterion's engine:
 *   1. Win32 WndProc (WM_KEYDOWN / WM_KEYUP / WM_SYSKEYDOWN / WM_SYSKEYUP):
 *      Subclasses the game's main HWND once unpacked so Up/Down/Left/Right
 *      emit W/S/A/D (with matching scan codes) alongside physical W/S/A/D,
 *      while keys 1/2/3/4 emit Up/Down/Left/Right for the 4 pursuit weapons.
 *      Installed at startup before NFSHPR_SingleRace's lazy F5 overlay hook,
 *      so F5 menu navigation still sees raw Arrow keys when open.
 *   2. Unpacked .rdata IAT hook on USER32.dll!GetAsyncKeyState (RVA 0xdc19c0):
 *      Scans .rdata (0xdc1000..0x11c1000) after unpacking so polling via
 *      GetAsyncKeyState('W'/'S'/'A'/'D') also responds to Arrow keys.
 *   3. DirectInput8 keyboard vtable (GetDeviceState vt[9] & GetDeviceData vt[10]).
 */
typedef unsigned char uint8_t;
typedef unsigned short uint16_t;
typedef unsigned int uint32_t;
typedef unsigned long long uint64_t;
typedef long long int64_t;
typedef int BOOL;
typedef uint32_t DWORD;
typedef uint32_t UINT;
typedef uint64_t WPARAM;
typedef int64_t  LPARAM;
typedef int64_t  LRESULT;
typedef long HRESULT;
typedef void* HANDLE;
typedef void* HMODULE;
typedef void* HWND;

#define WINAPI __attribute__((ms_abi))
#define PAGE_READWRITE 0x04
#define GENERIC_WRITE 0x40000000
#define CREATE_ALWAYS 2
#define FILE_ATTRIBUTE_NORMAL 0x80
#define GWLP_WNDPROC (-4)

#define WM_KEYDOWN    0x0100
#define WM_KEYUP      0x0101
#define WM_SYSKEYDOWN 0x0104
#define WM_SYSKEYUP   0x0105

typedef struct {
    uint32_t Data1;
    uint16_t Data2;
    uint16_t Data3;
    uint8_t  Data4[8];
} GUID;

typedef struct {
    DWORD dwOfs;
    DWORD dwData;
    DWORD dwTimeStamp;
    DWORD dwSequence;
    uint64_t uAppData;
} DIDEVICEOBJECTDATA64;

/* KERNEL32.dll imports */
__attribute__((visibility("hidden"))) extern HMODULE  (WINAPI *__imp_GetModuleHandleA)(const char* name);
__attribute__((visibility("hidden"))) extern HMODULE  (WINAPI *__imp_LoadLibraryA)(const char* name);
__attribute__((visibility("hidden"))) extern void*    (WINAPI *__imp_GetProcAddress)(HMODULE h, const char* name);
__attribute__((visibility("hidden"))) extern BOOL     (WINAPI *__imp_VirtualProtect)(void* addr, uint64_t sz, DWORD prot, DWORD* old);
__attribute__((visibility("hidden"))) extern HANDLE   (WINAPI *__imp_CreateThread)(void* sec, uint64_t stack, void* fn, void* arg, DWORD flags, DWORD* tid);
__attribute__((visibility("hidden"))) extern void     (WINAPI *__imp_Sleep)(DWORD ms);
__attribute__((visibility("hidden"))) extern uint32_t (WINAPI *__imp_GetPrivateProfileIntA)(const char* sec, const char* key, int def, const char* file);
__attribute__((visibility("hidden"))) extern HANDLE   (WINAPI *__imp_CreateFileA)(const char* fn, DWORD acc, DWORD share, void* sec, DWORD disp, DWORD attr, HANDLE tpl);
__attribute__((visibility("hidden"))) extern BOOL     (WINAPI *__imp_WriteFile)(HANDLE h, const void* buf, DWORD len, DWORD* written, void* ovl);
__attribute__((visibility("hidden"))) extern BOOL     (WINAPI *__imp_CloseHandle)(HANDLE h);
__attribute__((visibility("hidden"))) extern DWORD    (WINAPI *__imp_GetCurrentProcessId)(void);

typedef LRESULT (WINAPI *WNDPROC_t)(HWND, UINT, WPARAM, LPARAM);
typedef BOOL    (WINAPI *WNDENUMPROC_t)(HWND, LPARAM);
typedef BOOL    (WINAPI *EnumWindows_t)(WNDENUMPROC_t, LPARAM);
typedef DWORD   (WINAPI *GetWindowThreadProcessId_t)(HWND, DWORD*);
typedef BOOL    (WINAPI *IsWindowVisible_t)(HWND);
typedef void*   (WINAPI *SetWindowLongPtrW_t)(HWND, int, void*);
typedef LRESULT (WINAPI *CallWindowProcW_t)(WNDPROC_t, HWND, UINT, WPARAM, LPARAM);
typedef short   (WINAPI *GetAsyncKeyState_t)(int);

typedef HRESULT (WINAPI *GetDeviceState_t)(void* self, DWORD cb, void* data);
typedef HRESULT (WINAPI *GetDeviceData_t)(void* self, DWORD cbObj, void* rgdod, DWORD* inOut, DWORD flags);
typedef HRESULT (WINAPI *DirectInput8Create_t)(HMODULE hinst, DWORD ver, const GUID* iid, void** out, void* unk);

static void* g_vt[4];
static GetDeviceState_t g_origState[4];
static GetDeviceData_t  g_origData[4];
static int g_vtCount = 0;

static WNDPROC_t          g_origWndProc = 0;
static CallWindowProcW_t  g_callWindowProcW = 0;
static GetAsyncKeyState_t g_origGetAsyncKeyState = 0;
static HWND               g_gameHwnd = 0;
static DWORD              g_selfPid = 0;
static GetWindowThreadProcessId_t g_getWinPid = 0;
static IsWindowVisible_t          g_isWinVis = 0;

static int g_enabled = 1;
static int g_weapons1234 = 1;
static int g_loggedActive = 0;

#define DIK_1     0x02
#define DIK_2     0x03
#define DIK_3     0x04
#define DIK_4     0x05
#define DIK_W     0x11
#define DIK_A     0x1E
#define DIK_S     0x1F
#define DIK_D     0x20
#define DIK_UP    0xC8
#define DIK_LEFT  0xCB
#define DIK_RIGHT 0xCD
#define DIK_DOWN  0xD0

#define VK_LEFT   0x25
#define VK_UP     0x26
#define VK_RIGHT  0x27
#define VK_DOWN   0x28

static void write_log(const char* msg) {
    DWORD len = 0;
    while (msg[len]) len++;
    HANDLE f = __imp_CreateFileA(".\\scripts\\NFSHPR_DualDrive.log", GENERIC_WRITE, 1, 0, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
    if (f && f != (HANDLE)(long long)-1) {
        DWORD w = 0;
        __imp_WriteFile(f, msg, len, &w, 0);
        __imp_CloseHandle(f);
    }
}

/* 1. Win32 WndProc Hook */
static LPARAM replace_scancode(LPARAM lp, uint32_t sc, int extended) {
    /* Clear bits 16..24 (scancode + extended flag), preserve repeat, prev-state & transition bits */
    uint64_t u = (uint64_t)lp & ~0x01FF0000ULL;
    u |= ((uint64_t)(sc & 0xFF)) << 16;
    if (extended) u |= (1ULL << 24);
    return (LPARAM)u;
}

static LRESULT WINAPI DualDriveWndProc(HWND h, UINT msg, WPARAM wp, LPARAM lp) {
    if (g_enabled && (msg == WM_KEYDOWN || msg == WM_KEYUP || msg == WM_SYSKEYDOWN || msg == WM_SYSKEYUP)) {
        switch (wp) {
            case VK_UP:
                if (!g_loggedActive) { g_loggedActive = 1; write_log("NFSHPR_DualDrive: WndProc Arrow-key input active!\n"); }
                wp = 'W'; lp = replace_scancode(lp, DIK_W, 0);
                break;
            case VK_DOWN:
                if (!g_loggedActive) { g_loggedActive = 1; write_log("NFSHPR_DualDrive: WndProc Arrow-key input active!\n"); }
                wp = 'S'; lp = replace_scancode(lp, DIK_S, 0);
                break;
            case VK_LEFT:
                if (!g_loggedActive) { g_loggedActive = 1; write_log("NFSHPR_DualDrive: WndProc Arrow-key input active!\n"); }
                wp = 'A'; lp = replace_scancode(lp, DIK_A, 0);
                break;
            case VK_RIGHT:
                if (!g_loggedActive) { g_loggedActive = 1; write_log("NFSHPR_DualDrive: WndProc Arrow-key input active!\n"); }
                wp = 'D'; lp = replace_scancode(lp, DIK_D, 0);
                break;
            case '1':
                if (g_weapons1234) { wp = VK_UP;    lp = replace_scancode(lp, 0x48, 1); }
                break;
            case '2':
                if (g_weapons1234) { wp = VK_DOWN;  lp = replace_scancode(lp, 0x50, 1); }
                break;
            case '3':
                if (g_weapons1234) { wp = VK_LEFT;  lp = replace_scancode(lp, 0x4B, 1); }
                break;
            case '4':
                if (g_weapons1234) { wp = VK_RIGHT; lp = replace_scancode(lp, 0x4D, 1); }
                break;
        }
    }
    return g_callWindowProcW(g_origWndProc, h, msg, wp, lp);
}

static BOOL WINAPI EnumWinCb(HWND h, LPARAM unused) {
    (void)unused;
    DWORD pid = 0;
    g_getWinPid(h, &pid);
    if (pid == g_selfPid && g_isWinVis(h)) {
        g_gameHwnd = h;
        return 0; /* stop enumeration */
    }
    return 1;
}

/* 2. Unpacked .rdata IAT GetAsyncKeyState Hook */
static short WINAPI Hook_GetAsyncKeyState(int vk) {
    if (!g_origGetAsyncKeyState) return 0;
    if (!g_enabled) return g_origGetAsyncKeyState(vk);
    switch (vk) {
        case 'W': return (short)(g_origGetAsyncKeyState('W') | g_origGetAsyncKeyState(VK_UP));
        case 'S': return (short)(g_origGetAsyncKeyState('S') | g_origGetAsyncKeyState(VK_DOWN));
        case 'A': return (short)(g_origGetAsyncKeyState('A') | g_origGetAsyncKeyState(VK_LEFT));
        case 'D': return (short)(g_origGetAsyncKeyState('D') | g_origGetAsyncKeyState(VK_RIGHT));
        case VK_UP:    if (g_weapons1234) return g_origGetAsyncKeyState('1'); break;
        case VK_DOWN:  if (g_weapons1234) return g_origGetAsyncKeyState('2'); break;
        case VK_LEFT:  if (g_weapons1234) return g_origGetAsyncKeyState('3'); break;
        case VK_RIGHT: if (g_weapons1234) return g_origGetAsyncKeyState('4'); break;
    }
    return g_origGetAsyncKeyState(vk);
}

static int hook_rdata_getasynckeystate(HMODULE exe, HMODULE u32) {
    if (!exe || !u32) return 0;
    void* target = __imp_GetProcAddress(u32, "GetAsyncKeyState");
    if (!target) return 0;

    uint8_t* base = (uint8_t*)exe;
    if (base[0] != 'M' || base[1] != 'Z') return 0;
    uint32_t pe_off = *(uint32_t*)(base + 0x3C);
    uint8_t* pe = base + pe_off;
    if (pe[0] != 'P' || pe[1] != 'E') return 0;

    uint16_t nsec = *(uint16_t*)(pe + 6);
    uint16_t optsz = *(uint16_t*)(pe + 20);
    uint8_t* sec = pe + 24 + optsz;

    int hooked = 0;
    for (uint16_t i = 0; i < nsec; ++i, sec += 40) {
        /* Scan .rdata (where NFS11Remastered.exe's real unpacked IAT lives at 0xdc1000) */
        if (sec[0] == '.' && sec[1] == 'r' && sec[2] == 'd' && sec[3] == 'a') {
            uint32_t vsz = *(uint32_t*)(sec + 8);
            uint32_t va  = *(uint32_t*)(sec + 12);
            void** ptr = (void**)(base + va);
            uint32_t count = vsz / 8;
            for (uint32_t j = 0; j < count; ++j) {
                if (ptr[j] == target) {
                    g_origGetAsyncKeyState = (GetAsyncKeyState_t)target;
                    DWORD old = 0;
                    if (__imp_VirtualProtect(&ptr[j], sizeof(void*), PAGE_READWRITE, &old)) {
                        ptr[j] = (void*)Hook_GetAsyncKeyState;
                        __imp_VirtualProtect(&ptr[j], sizeof(void*), old, &old);
                        hooked++;
                    }
                }
            }
        }
    }
    return hooked;
}

/* 3. DirectInput8 Keyboard Vtable Hook */
static int find_vt(void* self) {
    void** vt = *(void***)self;
    for (int i = 0; i < g_vtCount; ++i) {
        if (g_vt[i] == (void*)vt) return i;
    }
    return -1;
}

static HRESULT WINAPI Hook_GetDeviceState(void* self, DWORD cb, void* data) {
    int idx = find_vt(self);
    if (idx < 0) return -1;
    HRESULT hr = g_origState[idx](self, cb, data);
    if (hr >= 0 && g_enabled && data && cb == 256) {
        if (!g_loggedActive) {
            g_loggedActive = 1;
            write_log("NFSHPR_DualDrive: DirectInput8 GetDeviceState active!\n");
        }
        uint8_t* k = (uint8_t*)data;
        uint8_t up    = k[DIK_UP]    & 0x80;
        uint8_t down  = k[DIK_DOWN]  & 0x80;
        uint8_t left  = k[DIK_LEFT]  & 0x80;
        uint8_t right = k[DIK_RIGHT] & 0x80;

        k[DIK_W] |= up;
        k[DIK_S] |= down;
        k[DIK_A] |= left;
        k[DIK_D] |= right;

        if (g_weapons1234) {
            k[DIK_UP]    = k[DIK_1] & 0x80;
            k[DIK_DOWN]  = k[DIK_2] & 0x80;
            k[DIK_LEFT]  = k[DIK_3] & 0x80;
            k[DIK_RIGHT] = k[DIK_4] & 0x80;
        }
    }
    return hr;
}

static HRESULT WINAPI Hook_GetDeviceData(void* self, DWORD cbObj, void* rgdod, DWORD* inOut, DWORD flags) {
    int idx = find_vt(self);
    if (idx < 0) return -1;
    HRESULT hr = g_origData[idx](self, cbObj, rgdod, inOut, flags);
    if (hr >= 0 && g_enabled && rgdod && inOut && cbObj >= 20) {
        if (!g_loggedActive) {
            g_loggedActive = 1;
            write_log("NFSHPR_DualDrive: DirectInput8 GetDeviceData active!\n");
        }
        DWORD count = *inOut;
        uint8_t* ptr = (uint8_t*)rgdod;
        for (DWORD i = 0; i < count; ++i) {
            DIDEVICEOBJECTDATA64* ev = (DIDEVICEOBJECTDATA64*)(ptr + i * cbObj);
            switch (ev->dwOfs) {
                case DIK_UP:    ev->dwOfs = DIK_W; break;
                case DIK_DOWN:  ev->dwOfs = DIK_S; break;
                case DIK_LEFT:  ev->dwOfs = DIK_A; break;
                case DIK_RIGHT: ev->dwOfs = DIK_D; break;
                case DIK_1: if (g_weapons1234) ev->dwOfs = DIK_UP;    break;
                case DIK_2: if (g_weapons1234) ev->dwOfs = DIK_DOWN;  break;
                case DIK_3: if (g_weapons1234) ev->dwOfs = DIK_LEFT;  break;
                case DIK_4: if (g_weapons1234) ev->dwOfs = DIK_RIGHT; break;
            }
        }
    }
    return hr;
}

static void patch_vt(void** vt, int slot, void* fn) {
    DWORD old = 0;
    if (__imp_VirtualProtect(&vt[slot], sizeof(void*), PAGE_READWRITE, &old)) {
        vt[slot] = fn;
        __imp_VirtualProtect(&vt[slot], sizeof(void*), old, &old);
    }
}

static DWORD WINAPI InitThread(void* unused) {
    (void)unused;
    __imp_Sleep(1000);
    g_enabled     = (int)__imp_GetPrivateProfileIntA("DualDrive", "Enabled", 1, ".\\scripts\\NFSHPR_DualDrive.ini");
    g_weapons1234 = (int)__imp_GetPrivateProfileIntA("DualDrive", "WeaponsOn1234", 1, ".\\scripts\\NFSHPR_DualDrive.ini");
    if (!g_enabled) {
        write_log("NFSHPR_DualDrive: disabled via INI\n");
        return 0;
    }

    HMODULE u32 = __imp_GetModuleHandleA("user32.dll");
    if (!u32) u32 = __imp_LoadLibraryA("user32.dll");
    if (!u32) {
        write_log("NFSHPR_DualDrive: user32.dll not found\n");
        return 0;
    }

    EnumWindows_t enumWin = (EnumWindows_t)__imp_GetProcAddress(u32, "EnumWindows");
    g_getWinPid           = (GetWindowThreadProcessId_t)__imp_GetProcAddress(u32, "GetWindowThreadProcessId");
    g_isWinVis            = (IsWindowVisible_t)__imp_GetProcAddress(u32, "IsWindowVisible");
    SetWindowLongPtrW_t setWinLongW = (SetWindowLongPtrW_t)__imp_GetProcAddress(u32, "SetWindowLongPtrW");
    g_callWindowProcW     = (CallWindowProcW_t)__imp_GetProcAddress(u32, "CallWindowProcW");
    g_selfPid             = __imp_GetCurrentProcessId();

    /* Wait up to 45s for Denuvo unpacking to finish and the main game HWND to appear */
    if (enumWin && g_getWinPid && g_isWinVis) {
        for (int tries = 0; tries < 180 && !g_gameHwnd; ++tries) {
            enumWin(EnumWinCb, 0);
            if (!g_gameHwnd) __imp_Sleep(250);
        }
    }

    /* 1. Subclass main game HWND WndProc */
    if (g_gameHwnd && setWinLongW && g_callWindowProcW) {
        g_origWndProc = (WNDPROC_t)setWinLongW(g_gameHwnd, GWLP_WNDPROC, (void*)DualDriveWndProc);
    }

    /* 2. Hook GetAsyncKeyState in unpacked .rdata IAT */
    HMODULE exe = __imp_GetModuleHandleA(0);
    int iat_cnt = hook_rdata_getasynckeystate(exe, u32);

    /* 3. Hook DirectInput8 keyboard vtable on BOTH wrapper dinput8.dll AND system32\dinput8.dll */
    HMODULE dis[2];
    dis[0] = __imp_GetModuleHandleA("dinput8.dll");
    dis[1] = __imp_LoadLibraryA("C:\\windows\\system32\\dinput8.dll");
    static const GUID iidW   = {0xBF798031, 0x483A, 0x4DA2, {0xAA, 0x99, 0x5D, 0x64, 0xED, 0x36, 0x97, 0x00}};
    static const GUID iidA   = {0xBF798030, 0x483A, 0x4DA2, {0xAA, 0x99, 0x5D, 0x64, 0xED, 0x36, 0x97, 0x00}};
    static const GUID guidKb = {0x6F1D2B61, 0xD5A0, 0x11CF, {0xBF, 0xC7, 0x44, 0x45, 0x53, 0x54, 0x00, 0x00}};

    for (int m = 0; m < 2; ++m) {
        HMODULE di = dis[m];
        if (!di || (m == 1 && di == dis[0])) continue;
        DirectInput8Create_t create = (DirectInput8Create_t)__imp_GetProcAddress(di, "DirectInput8Create");
        if (!create) continue;
        for (int k = 0; k < 2; ++k) {
            const GUID* iid = (k == 0) ? &iidW : &iidA;
            void* dinput = 0;
            if (create(exe, 0x0800, iid, &dinput, 0) < 0 || !dinput) continue;
            void** divt = *(void***)dinput;
            typedef HRESULT (WINAPI *CreateDevice_t)(void*, const GUID*, void**, void*);
            typedef uint32_t (WINAPI *Release_t)(void*);
            void* dev = 0;
            if (((CreateDevice_t)divt[3])(dinput, &guidKb, &dev, 0) >= 0 && dev) {
                void** vt = *(void***)dev;
                int known = 0;
                for (int i = 0; i < g_vtCount; ++i) if (g_vt[i] == (void*)vt) known = 1;
                if (!known && g_vtCount < 4) {
                    int slot = g_vtCount;
                    g_vt[slot] = (void*)vt;
                    g_origState[slot] = (GetDeviceState_t)vt[9];
                    g_origData[slot]  = (GetDeviceData_t)vt[10];
                    g_vtCount++;
                    patch_vt(vt, 9,  (void*)Hook_GetDeviceState);
                    patch_vt(vt, 10, (void*)Hook_GetDeviceData);
                }
                ((Release_t)vt[2])(dev);
            }
            ((Release_t)divt[2])(dinput);
        }
    }

    char buf[128] = "NFSHPR_DualDrive: ready (WndProc=0, IAT=0, DI8=0)\n";
    buf[33] = g_origWndProc ? '1' : '0';
    buf[40] = (char)('0' + (iat_cnt > 9 ? 9 : iat_cnt));
    buf[47] = (char)('0' + (g_vtCount > 9 ? 9 : g_vtCount));
    write_log(buf);
    return 0;
}

BOOL WINAPI DllMain(HMODULE hinst, DWORD reason, void* reserved) {
    (void)hinst; (void)reserved;
    if (reason == 1) {
        __imp_CreateThread(0, 0, (void*)InitThread, 0, 0, 0);
    }
    return 1;
}
