/*
 * NFSHPR_DualDrive.asi — Simultaneous Arrow-Key (Up/Down/Left/Right) + WASD Driving
 * for Need for Speed: Hot Pursuit Remastered (2020) on Linux (Wine/Proton) & Windows.
 *
 * Hooks IDirectInputDevice8::GetDeviceState (vt[9]) and GetDeviceData (vt[10]) on
 * GUID_SysKeyboard so:
 *   - Up/Down/Left/Right Arrow keys drive (Accelerate/Brake/Steer) ALONGSIDE W/S/A/D.
 *   - Keys 1/2/3/4 fire the 4 pursuit weapons (1=Up/Turbo/Heli, 2=Down/Spike,
 *     3=Left/EMP/Jammer, 4=Right/Roadblock) so steering with Arrow keys never
 *     accidentally triggers weapons.
 *   - Configurable via scripts\NFSHPR_DualDrive.ini ([DualDrive] Enabled=1, WeaponsOn1234=1).
 */
typedef unsigned char uint8_t;
typedef unsigned short uint16_t;
typedef unsigned int uint32_t;
typedef unsigned long long uint64_t;
typedef int BOOL;
typedef uint32_t DWORD;
typedef long HRESULT;
typedef void* HANDLE;
typedef void* HMODULE;

#define WINAPI __attribute__((ms_abi))
#define PAGE_READWRITE 0x04
#define GENERIC_WRITE 0x40000000
#define CREATE_ALWAYS 2
#define FILE_ATTRIBUTE_NORMAL 0x80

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

__attribute__((visibility("hidden"))) extern HMODULE (WINAPI *__imp_GetModuleHandleA)(const char* name);
__attribute__((visibility("hidden"))) extern HMODULE (WINAPI *__imp_LoadLibraryA)(const char* name);
__attribute__((visibility("hidden"))) extern void*   (WINAPI *__imp_GetProcAddress)(HMODULE h, const char* name);
__attribute__((visibility("hidden"))) extern BOOL    (WINAPI *__imp_VirtualProtect)(void* addr, uint64_t sz, DWORD prot, DWORD* old);
__attribute__((visibility("hidden"))) extern HANDLE  (WINAPI *__imp_CreateThread)(void* sec, uint64_t stack, void* fn, void* arg, DWORD flags, DWORD* tid);
__attribute__((visibility("hidden"))) extern void    (WINAPI *__imp_Sleep)(DWORD ms);
__attribute__((visibility("hidden"))) extern uint32_t (WINAPI *__imp_GetPrivateProfileIntA)(const char* sec, const char* key, int def, const char* file);
__attribute__((visibility("hidden"))) extern HANDLE  (WINAPI *__imp_CreateFileA)(const char* fn, DWORD acc, DWORD share, void* sec, DWORD disp, DWORD attr, HANDLE tpl);
__attribute__((visibility("hidden"))) extern BOOL    (WINAPI *__imp_WriteFile)(HANDLE h, const void* buf, DWORD len, DWORD* written, void* ovl);
__attribute__((visibility("hidden"))) extern BOOL    (WINAPI *__imp_CloseHandle)(HANDLE h);

typedef HRESULT (WINAPI *GetDeviceState_t)(void* self, DWORD cb, void* data);
typedef HRESULT (WINAPI *GetDeviceData_t)(void* self, DWORD cbObj, void* rgdod, DWORD* inOut, DWORD flags);
typedef HRESULT (WINAPI *DirectInput8Create_t)(HMODULE hinst, DWORD ver, const GUID* iid, void** out, void* unk);

static void* g_vt[2];
static GetDeviceState_t g_origState[2];
static GetDeviceData_t  g_origData[2];
static int g_vtCount = 0;
static int g_enabled = 1;
static int g_weapons1234 = 1;
static int g_loggedPoll = 0;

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

typedef short (WINAPI *GetAsyncKeyState_t)(int vk);
static GetAsyncKeyState_t g_origGetAsyncKeyState = 0;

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

static void hook_exe_getasynckeystate(HMODULE exe) {
    if (!exe) return;
    HMODULE u32 = __imp_GetModuleHandleA("user32.dll");
    if (!u32) u32 = __imp_LoadLibraryA("user32.dll");
    if (!u32) return;
    void* target = __imp_GetProcAddress(u32, "GetAsyncKeyState");
    if (!target) return;

    uint8_t* base = (uint8_t*)exe;
    if (base[0] != 'M' || base[1] != 'Z') return;
    uint32_t pe_off = *(uint32_t*)(base + 0x3C);
    uint8_t* pe = base + pe_off;
    if (pe[0] != 'P' || pe[1] != 'E') return;
    /* PE32+ Import Directory RVA is at OptionalHeader (pe+24) + 120 */
    uint32_t imp_rva = *(uint32_t*)(pe + 24 + 120);
    if (!imp_rva) return;

    typedef struct { uint32_t ilt, ts, fwd, name, iat; } IMP_DESC;
    IMP_DESC* d = (IMP_DESC*)(base + imp_rva);
    for (; d->iat; ++d) {
        void** iat = (void**)(base + d->iat);
        for (; *iat; ++iat) {
            if (*iat == target) {
                g_origGetAsyncKeyState = (GetAsyncKeyState_t)target;
                DWORD old = 0;
                if (__imp_VirtualProtect(iat, sizeof(void*), PAGE_READWRITE, &old)) {
                    *iat = (void*)Hook_GetAsyncKeyState;
                    __imp_VirtualProtect(iat, sizeof(void*), old, &old);
                }
                return;
            }
        }
    }
}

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
        if (!g_loggedPoll) {
            g_loggedPoll = 1;
            write_log("NFSHPR_DualDrive: keyboard GetDeviceState active (Arrows + WASD drive, 1-4 weapons)\n");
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
        if (!g_loggedPoll) {
            g_loggedPoll = 1;
            write_log("NFSHPR_DualDrive: keyboard GetDeviceData active (Arrows + WASD drive, 1-4 weapons)\n");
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
    __imp_Sleep(1200);
    g_enabled     = (int)__imp_GetPrivateProfileIntA("DualDrive", "Enabled", 1, ".\\scripts\\NFSHPR_DualDrive.ini");
    g_weapons1234 = (int)__imp_GetPrivateProfileIntA("DualDrive", "WeaponsOn1234", 1, ".\\scripts\\NFSHPR_DualDrive.ini");
    if (!g_enabled) {
        write_log("NFSHPR_DualDrive: disabled via INI\n");
        return 0;
    }

    /* Hook Wine's underlying system32\dinput8.dll keyboard device vtable */
    HMODULE di = __imp_LoadLibraryA("C:\\windows\\system32\\dinput8.dll");
    if (!di) di = __imp_GetModuleHandleA("dinput8.dll");
    if (!di) {
        write_log("NFSHPR_DualDrive: dinput8.dll not found\n");
        return 0;
    }

    DirectInput8Create_t create = (DirectInput8Create_t)__imp_GetProcAddress(di, "DirectInput8Create");
    if (!create) {
        write_log("NFSHPR_DualDrive: DirectInput8Create not found\n");
        return 0;
    }

    static const GUID iidW   = {0xBF798031, 0x483A, 0x4DA2, {0xAA, 0x99, 0x5D, 0x64, 0xED, 0x36, 0x97, 0x00}};
    static const GUID iidA   = {0xBF798030, 0x483A, 0x4DA2, {0xAA, 0x99, 0x5D, 0x64, 0xED, 0x36, 0x97, 0x00}};
    static const GUID guidKb = {0x6F1D2B61, 0xD5A0, 0x11CF, {0xBF, 0xC7, 0x44, 0x45, 0x53, 0x54, 0x00, 0x00}};

    HMODULE exe = __imp_GetModuleHandleA(0);
    hook_exe_getasynckeystate(exe);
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
            if (!known && g_vtCount < 2) {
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
    write_log("NFSHPR_DualDrive: DirectInput8 keyboard vtable hooked\n");
    return 0;
}

BOOL WINAPI DllMain(HMODULE hinst, DWORD reason, void* reserved) {
    (void)hinst; (void)reserved;
    if (reason == 1) {
        __imp_CreateThread(0, 0, (void*)InitThread, 0, 0, 0);
    }
    return 1;
}
