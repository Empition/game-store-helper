/* A real Windows program that behaves like a store with the fault: a small top window in the corner,
   painted black, with one message in it. Argument: "tool" (default), "plain" or "alpha". Ends after 7 seconds. */
#include <windows.h>
#include <string.h>
static LRESULT CALLBACK proc(HWND h, UINT m, WPARAM w, LPARAM l) {
    if (m == WM_PAINT) {
        PAINTSTRUCT p; HDC dc = BeginPaint(h, &p); RECT all; GetClientRect(h, &all);
        FillRect(dc, &all, (HBRUSH)GetStockObject(BLACK_BRUSH));
        RECT card = {30, 180, 410, 270}; HBRUSH b = CreateSolidBrush(RGB(200, 60, 40));
        FillRect(dc, &card, b); DeleteObject(b); EndPaint(h, &p); return 0;
    }
    if (m == WM_LBUTTONDOWN) { HANDLE f = CreateFileA("clicked.txt", GENERIC_WRITE, 0, 0, CREATE_ALWAYS, 0, 0); CloseHandle(f); return 0; }
    if (m == WM_MOUSEACTIVATE) return MA_NOACTIVATE;
    if (m == WM_TIMER) PostQuitMessage(0);
    return DefWindowProcA(h, m, w, l);
}
int WINAPI WinMain(HINSTANCE i, HINSTANCE p, LPSTR arg, int show) {
    WNDCLASSA c = {0}; c.lpfnWndProc = proc; c.hInstance = i; c.lpszClassName = "Popup"; RegisterClassA(&c);
    DWORD ex = WS_EX_TOPMOST | (strstr(arg, "plain") ? 0 : WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE) | (strstr(arg, "alpha") ? WS_EX_LAYERED : 0);
    int W = GetSystemMetrics(SM_CXSCREEN), H = GetSystemMetrics(SM_CYSCREEN);
    HWND h = CreateWindowExA(ex, "Popup", "", WS_POPUP, W - 448, H - 348, 440, 300, 0, 0, i, 0);
    if (strstr(arg, "alpha")) SetLayeredWindowAttributes(h, 0, 255, LWA_ALPHA);
    ShowWindow(h, SW_SHOWNOACTIVATE); SetTimer(h, 1, 7000, 0);
    MSG m; while (GetMessageA(&m, 0, 0, 0) > 0) { TranslateMessage(&m); DispatchMessageA(&m); }
    return 0;
}
