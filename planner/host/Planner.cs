// The planner window: a frame of our own around Microsoft's WebView2. Drift starts it and talks to it over its standard
// input and output, one JSON message a line. No port is opened. Lines that start with ! are from or for the window itself.
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Timer = System.Windows.Forms.Timer;
[assembly: AssemblyTitle("Drift planner")]
[assembly: AssemblyProduct("Drift")]

static class Program {
    static readonly DateTime born = Process.GetCurrentProcess().StartTime;
    static readonly object gate = new object();
    static Stream to;
    public static int Code;
    public static void Say(string line) {
        var b = new UTF8Encoding(false).GetBytes(line + "\n");
        lock (gate) { try { to.Write(b, 0, b.Length); to.Flush(); } catch (IOException) { } }
    }
    public static void Mark(string what) { Say("!mark " + what + " " + (DateTime.Now - born).TotalMilliseconds.ToString("0", CultureInfo.InvariantCulture)); }
    public static void Fault(Exception e) {
        var at = e == null ? null : new StackTrace(e).GetFrame(0);
        Say("!failed error " + Regex.Replace(e == null ? "unknown" : e.GetType().Name + (at == null ? "" : " in " + at.GetMethod().Name) + " " + e.Message, "[\\x00-\\x1f]+", " "));
    }
    [DllImport("shell32.dll", CharSet = CharSet.Unicode)] static extern int SetCurrentProcessExplicitAppUserModelID(string id);
    // Everything this window started ends with it, also when it is killed.
    [DllImport("kernel32.dll")] static extern IntPtr CreateJobObject(IntPtr a, IntPtr name);
    [DllImport("kernel32.dll")] static extern bool SetInformationJobObject(IntPtr job, int kind, IntPtr info, int size);
    [DllImport("kernel32.dll")] static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
    [DllImport("kernel32.dll")] static extern bool QueryInformationJobObject(IntPtr job, int kind, IntPtr info, int size, IntPtr got);
    static IntPtr job;
    static void Together() {
        var info = Marshal.AllocHGlobal(144);   // JOBOBJECT_EXTENDED_LIMIT_INFORMATION, 64 bit
        for (int j = 0; j < 144; j += 4) Marshal.WriteInt32(info, j, 0);
        Marshal.WriteInt32(info, 16, 0x2000); job = CreateJobObject(IntPtr.Zero, IntPtr.Zero);   // Stays open until the process ends.
        if (SetInformationJobObject(job, 9, info, 144)) AssignProcessToJobObject(job, Process.GetCurrentProcess().Handle);
        Marshal.FreeHGlobal(info);
    }
    // Ends everything this window started, and nothing else.
    public static void Clear() {
        var info = Marshal.AllocHGlobal(8192); int me = Process.GetCurrentProcess().Id;
        if (QueryInformationJobObject(job, 3, info, 8192, IntPtr.Zero)) for (int n = Marshal.ReadInt32(info, 4); n-- > 0;) {
            int id = (int)Marshal.ReadIntPtr(info, 8 + 8 * n); if (id == me) continue;
            try { Process.GetProcessById(id).Kill(); } catch (ArgumentException) { } catch (InvalidOperationException) { } catch (Win32Exception) { }   // Gone already.
        }
        Marshal.FreeHGlobal(info);
    }
    [STAThread]
    static int Main(string[] args) {
        to = Console.OpenStandardOutput();
        var o = new Dictionary<string, string>();
        for (int j = 0; j + 1 < args.Length; j += 2) o[args[j].TrimStart('-')] = args[j + 1];
        if (!o.ContainsKey("data") || !o.ContainsKey("page")) return 4;   // Only Drift starts it.
        try {
            foreach (var k in new[] { "data", "page" }) o[k] = Path.GetFullPath(o[k]);
            // Nothing may stand in Drift's own folder: an update replaces it.
            Directory.CreateDirectory(o["data"]); Directory.SetCurrentDirectory(o["data"]);
            Together();
            // Asked before a window exists, so Drift can offer Microsoft's installer instead of showing an empty frame.
            try { Say("!runtime " + CoreWebView2Environment.GetAvailableBrowserVersionString()); }
            catch (WebView2RuntimeNotFoundException) { Say("!missing webview2"); return 3; }
            // One window for one folder. The last one may still be on its way out, so there is a moment of patience.
            var one = new Mutex(false, "Local\\Drift.Planner." + o["data"].ToLowerInvariant().GetHashCode().ToString("x")); bool mine;
            try { mine = one.WaitOne(5000); } catch (AbandonedMutexException) { mine = true; }
            if (!mine) { Say("!failed busy"); return 4; }
            SetCurrentProcessExplicitAppUserModelID("Drift.Planner");
            // Never a .NET error box in front of the person: Drift writes it in its own log.
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
            Application.ThreadException += (x, e) => Fault(e.Exception);
            AppDomain.CurrentDomain.UnhandledException += (x, e) => { Fault(e.ExceptionObject as Exception); Environment.Exit(4); };
            new Planner(o).Begin();
            Application.Run();
            GC.KeepAlive(one);
        } catch (Exception e) { Fault(e); return 4; }
        return Code;
    }
}

class Planner : Form {
    const string Home = "planner.drift.example";
    const int Most = 64 * 1024;   // bytes in one line from the page
    readonly Dictionary<string, string> o;
    readonly bool test, still;   // still: a test without the keyboard. Only a test on a desktop of its own may ask for it with --keys 1.
    readonly int shift, patience = 25000;   // In a test the window stands beside every screen, by this much.
    readonly Edge edge;
    readonly Timer late = new Timer(), rest = new Timer { Interval = 30000 }, look = new Timer { Interval = 700 }, watch = new Timer { Interval = 700 };
    IntPtr browser, graphics; uint chip; bool veil;
    readonly Queue<DateTime> falls = new Queue<DateTime>();
    CoreWebView2Environment env;
    CoreWebView2Controller view;
    Panel sorry;
    Screen screen;
    Rectangle box;              // its place when it is not maximised, in real pixels
    bool big = true, up, over, covered, awake = true, thrifty;
    string told;
    bool asked;
    int beats, dots, folder, turns, mourned;

    [StructLayout(LayoutKind.Sequential)] struct Rect { public int l, t, r, b; }
    [StructLayout(LayoutKind.Sequential)] struct Pos { public IntPtr h, after; public int x, y, w, t; public uint flags; }
    [StructLayout(LayoutKind.Sequential, Pack = 4)] struct Key { public Guid set; public int id; }
    [StructLayout(LayoutKind.Explicit, Size = 24)] struct Value { [FieldOffset(0)] public short kind; [FieldOffset(8)] public IntPtr p; }
    [ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IStore { void Count(out int n); void At(int n, out Key k); void Get(ref Key k, out Value v); void Set(ref Key k, ref Value v); void Commit(); }
    delegate bool Visit(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int t, uint flags);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int how);
    [DllImport("user32.dll")] static extern bool IsZoomed(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr h, int n);
    [DllImport("user32.dll")] static extern int SetWindowLong(IntPtr h, int n, int v);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out Rect r);
    [DllImport("user32.dll")] static extern bool EnumWindows(Visit f, IntPtr l);
    [DllImport("user32.dll")] static extern IntPtr GetFocus();
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] static extern IntPtr OpenInputDesktop(int flags, bool inherit, int access);
    [DllImport("user32.dll")] static extern bool CloseDesktop(IntPtr d);
    [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
    [DllImport("user32.dll")] static extern int GetDpiForWindow(IntPtr h);
    [DllImport("user32.dll")] static extern int GetSystemMetricsForDpi(int n, int dpi);
    [DllImport("user32.dll")] static extern IntPtr LoadImage(IntPtr from, IntPtr name, int kind, int w, int t, int flags);
    [DllImport("kernel32.dll")] static extern IntPtr GetModuleHandle(IntPtr name);
    [DllImport("kernel32.dll")] static extern IntPtr OpenProcess(int access, bool inherit, uint id);
    [DllImport("kernel32.dll")] static extern bool GetExitCodeProcess(IntPtr process, out int code);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll")] static extern bool TerminateProcess(IntPtr process, int code);
    [DllImport("shell32.dll")] static extern int SHGetPropertyStoreForWindow(IntPtr h, ref Guid kind, out IStore s);
    [DllImport("user32.dll")] static extern bool RedrawWindow(IntPtr h, IntPtr part, IntPtr region, int how);
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr h, int what, ref int v, int size);
    [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr h, int what, out Rect v, int size);
    [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr h, int what, out int v, int size);
    [DllImport("user32.dll")] public static extern bool ReleaseCapture();
    [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr h, int m, IntPtr w, IntPtr l);

    public Planner(Dictionary<string, string> options) {
        o = options; test = o.ContainsKey("test"); still = test && !o.ContainsKey("keys"); if (still) guard = SetWindowsHookEx(5, no, IntPtr.Zero, GetCurrentThreadId());
        if (test) { shift = SystemInformation.VirtualScreen.Width + 200; if (o.ContainsKey("patience")) patience = int.Parse(o["patience"]); }
        Text = "Drift planner"; BackColor = Color.FromArgb(0x12, 0x19, 0x1E); StartPosition = FormStartPosition.Manual; AutoScaleMode = AutoScaleMode.None;
        Controls.Add(edge = new Edge());
        Resize += delegate { Remember(); Fit(); Tell(); };
        Activated += delegate { Look(); };
        late.Interval = patience; late.Tick += delegate { late.Stop(); Program.Say("!failed start"); Stuck(); };
        rest.Tick += delegate { Rested(); };
        look.Tick += delegate { Look(); Pulse(); }; watch.Tick += delegate { Watch(); };
    }
    // A test must never take the keyboard from the person at the computer, and never put a button into the taskbar. Windows asks before it makes
    // a window of this thread active or gives it the focus, and in a test the answer is no.
    delegate IntPtr Ask(int code, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] static extern IntPtr SetWindowsHookEx(int kind, Ask f, IntPtr module, int thread);
    [DllImport("user32.dll")] static extern IntPtr CallNextHookEx(IntPtr hook, int code, IntPtr w, IntPtr l);
    [DllImport("kernel32.dll")] static extern int GetCurrentThreadId();
    [DllImport("user32.dll")] static extern bool UnhookWindowsHookEx(IntPtr hook);
    readonly IntPtr guard;
    static readonly Ask no = (code, w, l) => code == 5 || code == 9 ? (IntPtr)1 : CallNextHookEx(IntPtr.Zero, code, w, l);
    // The window paints its dark colour under the page too: the browser part leaves its own ground to Windows, which makes it white.
    protected override CreateParams CreateParams { get { var p = base.CreateParams; p.Style &= ~0x02000000; if (test) p.ExStyle = p.ExStyle & ~0x40000 | (still ? 0x08000000 : 0); return p; } }

    // Windows Forms counts a title bar into the size it gives back after maximising. Every size here is set directly.
    protected override void SetBoundsCore(int x, int y, int w, int t, BoundsSpecified what) { }
    protected override bool ShowWithoutActivation { get { return still; } }

    public async void Begin() {
        var h = Handle; int round = 2, dark = 1, back = ColorTranslator.ToWin32(BackColor);
        DwmSetWindowAttribute(h, 33, ref round, 4); DwmSetWindowAttribute(h, 20, ref dark, 4); DwmSetWindowAttribute(h, 35, ref back, 4);
        Named(h);
        try { var v = Array.ConvertAll(File.ReadAllText(Spot).Split(' '), int.Parse); box = Rectangle.FromLTRB(v[0], v[1], v[2], v[3]); big = v[4] == 1; } catch (Exception) { box = Rectangle.Empty; }
        Put(Wanted(o.ContainsKey("near") ? o["near"] : ""));
        new Thread(Listen) { IsBackground = true }.Start();
        if (!o.ContainsKey("hidden")) Reveal(screen);
        await Open();
    }
    // Pinned to the taskbar it could not start without Drift, so Windows does not offer that.
    static void Named(IntPtr h) {
        var kind = typeof(IStore).GUID; IStore s; if (SHGetPropertyStoreForWindow(h, ref kind, out s) != 0) return;
        var set = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"); Key pin = new Key { set = set, id = 9 }, id = new Key { set = set, id = 5 };
        Value yes = new Value { kind = 11, p = (IntPtr)0xFFFF }, name = new Value { kind = 31, p = Marshal.StringToCoTaskMemUni("Drift.Planner") };
        try { s.Set(ref pin, ref yes); s.Set(ref id, ref name); } catch (COMException) { } finally { Marshal.FreeCoTaskMem(name.p); Marshal.ReleaseComObject(s); }
    }

    // ---- the page
    string Switches() {
        bool battery = test && o.ContainsKey("battery") ? o["battery"] == "1" : SystemInformation.PowerStatus.PowerLineStatus == PowerLineStatus.Offline;
        return "--autoplay-policy=no-user-gesture-required --disable-features=HardwareMediaKeyHandling,MediaSessionService" + (test ? ",CalculateNativeWinOcclusion" : "")
            + " --host-resolver-rules=\"MAP * ~NOTFOUND\" --disable-background-networking --disable-component-update" + (battery ? "" : " --force-high-performance-gpu");
    }
    async Task Open() {
        Exception wrong = null; int silent = 0;
        try {
            Environment.SetEnvironmentVariable("WEBVIEW2_DEFAULT_BACKGROUND_COLOR", "0xFF" + (BackColor.ToArgb() & 0xFFFFFF).ToString("X6"));   // No white before the page has painted.
            // The browser part of the last window may hold on to its folder for a while, above all after a crash. The folder keeps nothing but copies, so after two
            // refusals or twelve seconds of silence another one will do. When that is silent as well, a third would be too. The spare ones are cleared away the next time the first is free.
            CoreWebView2Controller v = null; int tries = 0;
            while (v == null && !over) {
                env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(o["data"], folder == 0 ? "web" : "web-" + (folder + 1)), new CoreWebView2EnvironmentOptions(Switches()) { IsCustomCrashReportingEnabled = true, AreBrowserExtensionsEnabled = false });
                Program.Mark(folder == 0 ? "environment" : "spare");
                for (int n = 0; n < 2 && v == null && !over; n++) {
                    if (n > 0) await Task.Delay(250);
                    if (++tries > 10) throw new TimeoutException("no browser part");
                    var making = env.CreateCoreWebView2ControllerAsync(Handle);
                    if (await Task.WhenAny(making, Task.Delay(silent == 0 ? 12000 : 20000)) != making) { Forget(making); Program.Clear(); if (++silent > 1) throw new TimeoutException("no answer"); break; }
                    try { v = await making; } catch (COMException e) { if (e.ErrorCode != unchecked((int)0x800700AA) && e.ErrorCode != unchecked((int)0x8007139F)) throw; }
                }
                if (v == null) folder++;
                else if (folder == 0) { var spare = Task.Run(() => { foreach (var d in Directory.GetDirectories(o["data"], "web-*")) try { Directory.Delete(d, true); } catch (IOException) { } catch (UnauthorizedAccessException) { } }); }
            }
            if (over) { if (v != null) v.Close(); return; }
            Program.Mark("controller");
            view = v; thrifty = false; v.DefaultBackgroundColor = BackColor; v.AllowExternalDrop = false; awake = true; rest.Stop(); rest.Start(); Fit(); edge.BringToFront();
            var w = v.CoreWebView2; var s = w.Settings; Unwatch(); browser = OpenProcess(0x1000, false, w.BrowserProcessId); watch.Start();
            s.IsStatusBarEnabled = false; s.IsZoomControlEnabled = false; s.AreBrowserAcceleratorKeysEnabled = false; s.IsPinchZoomEnabled = false;
            s.IsPasswordAutosaveEnabled = false; s.IsGeneralAutofillEnabled = false; s.IsBuiltInErrorPageEnabled = false; s.AreDevToolsEnabled = test; s.AreHostObjectsAllowed = false;
            foreach (var newer in new Action[] { () => s.IsSwipeNavigationEnabled = false, () => s.IsReputationCheckingRequired = false, () => s.IsNonClientRegionSupportEnabled = true }) try { newer(); } catch (NotImplementedException) { }
            try { w.ContextMenuRequested += Offer; } catch (NotImplementedException) { s.AreDefaultContextMenusEnabled = false; }
            w.SetVirtualHostNameToFolderMapping(Home, o["page"], CoreWebView2HostResourceAccessKind.Deny);
            // Only our own page. Whatever leads elsewhere goes through Drift.
            w.NavigationStarting += (x, e) => { if (new Uri(e.Uri).Host != Home) { e.Cancel = true; Program.Mark("blocked"); } };
            w.FrameNavigationStarting += (x, e) => { e.Cancel = true; Program.Mark("blocked"); };
            w.NewWindowRequested += (x, e) => { e.Handled = true; Program.Mark("blocked"); };
            w.PermissionRequested += (x, e) => { e.State = CoreWebView2PermissionState.Deny; };
            w.DownloadStarting += (x, e) => { e.Cancel = true; Program.Mark("blocked"); };
            w.ProcessFailed += (x, e) => BeginInvoke((Action)(() => { if (view == v && !over) Broke(e.ProcessFailedKind); }));
            w.WebMessageReceived += Heard;
            v.AcceleratorKeyPressed += (x, e) => {
                if (e.KeyEventKind != CoreWebView2KeyEventKind.SystemKeyDown) return;
                if (e.VirtualKey == 0x73) { e.Handled = true; BeginInvoke((Action)Conceal); }
                if (e.VirtualKey == 0x20) { e.Handled = true; BeginInvoke((Action)(() => SendMessage(Handle, 0x112, (IntPtr)0xF100, (IntPtr)0x20))); }
            };
            late.Stop(); late.Start();   // Before the first question to it that waits for an answer.
            // A call between two browsers would go to a number, past the rule for names, and the page has no use for one.
            await w.AddScriptToExecuteOnDocumentCreatedAsync("delete globalThis.RTCPeerConnection;delete globalThis.webkitRTCPeerConnection"); if (over || view != v) return;
            w.Navigate("https://" + Home + "/index.html");
        } catch (Exception e) { wrong = e; }
        if (wrong == null || over) return;
        Program.Fault(wrong); Unwatch(); if (silent > 1) { await Task.Delay(1500); if (over) return; Program.Clear(); Stuck(); return; }   // WebView2 tries once more by itself when its browser part dies.
        await Task.Delay(700); if (!over) Fell();
    }
    // One that comes after all, when nobody waits for it any more.
    static void Forget(Task<CoreWebView2Controller> late) { late.ContinueWith(x => { if (x.Status == TaskStatus.RanToCompletion) Safely(x.Result.Close); else { var seen = x.Exception; } }, TaskScheduler.FromCurrentSynchronizationContext()); }
    void Heard(object sender, CoreWebView2WebMessageReceivedEventArgs e) {
        if (new Uri(e.Source).Host != Home) return;
        string json = e.WebMessageAsJson;
        switch (json) {
            case "\"min\"": ShowWindow(Handle, test ? 7 : 6); break;
            case "\"max\"": ShowWindow(Handle, IsZoomed(Handle) ? 9 : 3); break;
            case "\"close\"": Conceal(); break;
            case "\"ready\"": late.Stop(); if (sorry != null) sorry.Hide(); Program.Say("!ready"); told = null; Fit(); Tell(); Typing(); break;
            case "\"frame\"": Program.Mark("frame"); break;
            case "\"warm\"": Rested(); break;
            default:
                // Only one JSON object goes on to Drift, so the page can never speak for the window.
                if (json.Length < 2 || json[0] != '{' || json[json.Length - 1] != '}') break;
                if (Encoding.UTF8.GetByteCount(json) > Most) { Program.Mark("refused"); break; }
                Program.Say(json); break;
        }
    }
    // The right button gives a menu only where somebody writes, and of the menu of a web browser only what helps with that.
    static readonly string[] writing = { "spellcheck", "undo", "redo", "cut", "copy", "paste", "selectAll" };
    void Offer(object sender, CoreWebView2ContextMenuRequestedEventArgs e) {
        var all = e.MenuItems; if (!e.ContextMenuTarget.IsEditable) { e.Handled = true; return; }
        bool line = true;   // No line at an end, nor two together.
        for (int j = all.Count - 1; j >= 0; j--) {
            bool now = all[j].Kind == CoreWebView2ContextMenuItemKind.Separator;
            if (now ? line : Array.IndexOf(writing, all[j].Name) < 0) all.RemoveAt(j); else line = now;
        }
        if (all.Count > 0 && line) all.RemoveAt(0);
        if (test) { var names = new List<string>(); foreach (var x in all) if (x.Kind != CoreWebView2ContextMenuItemKind.Separator) names.Add(x.Name); Program.Mark("menu " + string.Join(",", names)); }
    }
    // Hidden, the page may draw until it says "warm", so the first picture is ready before it is asked for. Then it rests.
    void Rested() { rest.Stop(); awake = false; Fit(); }
    void Tell() {
        string now = !up ? "Hidden" : IsIconic(Handle) ? "Minimized" : covered ? "Covered" : IsZoomed(Handle) ? "Maximized" : "Normal";
        if (now == told || view == null) return;
        told = now; Post("{\"window\":\"" + now + "\"}");
    }
    void Post(string json) { try { Safely(() => view.CoreWebView2.PostWebMessageAsJson(json)); } catch (ArgumentException) { Program.Mark("refused"); } }
    // Between the end of the browser part and the news of it every call fails. It starts again a moment later.
    static void Safely(Action f) { try { f(); } catch (InvalidOperationException) { } catch (COMException) { } }
    void Listen() {
        using (var from = new StreamReader(Console.OpenStandardInput(), new UTF8Encoding(false), false, 1 << 16)) {
            string line;
            try {
                while ((line = from.ReadLine()) != null) { var s = line; if (s == "!close") Limit(); BeginInvoke((Action)(() => Told(s))); }
                Limit(); BeginInvoke((Action)(() => End(0)));   // Drift is gone.
            } catch (InvalidOperationException) { }    // The window went first.
        }
    }
    // When the browser part freezes, the window waits for it and hears nothing more. It must not stay for ever: it would keep its files, and the next one out.
    static void Limit() { new Thread(() => { Thread.Sleep(4000); TerminateProcess((IntPtr)(-1), Program.Code); }) { IsBackground = true }.Start(); }
    async void Told(string s) {
        if (over) return;
        if (s.StartsWith("{")) { if (view != null) Post(s); }
        else if (s == "!show" || s.StartsWith("!show ")) Reveal(Wanted(s.Substring(5)));
        else if (s == "!hide") Conceal();
        else if (s == "!close") End(0);
        else if (test && view != null && s.StartsWith("!clicked ")) {
            // Counts as a click of the person.
            var b = new StringBuilder(); foreach (char c in s.Substring(9)) b.Append(c == '"' || c == '\\' ? "\\" + c : c < ' ' ? " " : c.ToString());
            await view.CoreWebView2.CallDevToolsProtocolMethodAsync("Runtime.evaluate", "{\"userGesture\":true,\"expression\":\"" + b + "\"}");
        } else if (test && s.StartsWith("!shot ")) {
            // The page alone, and beside it the whole window with its frame.
            if (view != null && view.IsVisible) using (var f = File.Create(s.Substring(6))) await view.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png, f);
            using (var b = new Bitmap(Width, Height)) { using (var g = Graphics.FromImage(b)) { var dc = g.GetHdc(); PrintWindow(Handle, dc, 2); g.ReleaseHdc(dc); } b.Save(s.Substring(6) + ".window.png", ImageFormat.Png); }
            Program.Mark("shot");
        }
    }

    // ---- when something breaks: say so, start that part again, and after the third time in a minute stop trying
    void Broke(CoreWebView2ProcessFailedKind kind) {
        if (kind == CoreWebView2ProcessFailedKind.GpuProcessExited) Program.Say("!failed graphics");   // It comes back by itself, the page draws its scene anew.
        else if (kind == CoreWebView2ProcessFailedKind.RenderProcessExited) Fallen("page");
        else if (kind == CoreWebView2ProcessFailedKind.BrowserProcessExited) Fallen("browser");
    }
    // With a busy graphics card a dead browser part can hang on to its last thread for a minute or more, and only then does WebView2 say that it is gone.
    // Its exit code is there at once, so that is what counts.
    void Watch() {
        int code; if (view == null) return;
        if (browser != IntPtr.Zero && GetExitCodeProcess(browser, out code) && code != 259) { Fallen("browser"); return; }
        // The graphics part normally comes back by itself. When it does not within four seconds, the page is stuck and all of it starts again.
        uint now = 0; Safely(() => { foreach (var x in env.GetProcessInfos()) if (x.Kind == CoreWebView2ProcessKind.Gpu) now = (uint)x.ProcessId; });
        if (now != chip) { if (graphics != IntPtr.Zero) CloseHandle(graphics); chip = now; mourned = 0; graphics = now == 0 ? IntPtr.Zero : OpenProcess(0x1000, false, now); }
        if (graphics != IntPtr.Zero && GetExitCodeProcess(graphics, out code) && code != 259 && ++mourned > 5) Fallen("graphics");
    }
    void Unwatch() { watch.Stop(); foreach (var x in new[] { browser, graphics }) if (x != IntPtr.Zero) CloseHandle(x); browser = graphics = IntPtr.Zero; chip = 0; mourned = 0; }
    void Fallen(string what) {
        Unwatch(); Program.Say("!failed " + what); if (what != "page") folder++;   // The dead one may still hold on to this one.
        Fell();
    }
    void Fell() {
        falls.Enqueue(DateTime.Now); while ((DateTime.Now - falls.Peek()).TotalSeconds > 60) falls.Dequeue();
        if (falls.Count > 2) Stuck(); else Again();
    }
    // Asks the page for a sign of life every five seconds. Building the scene for the first time may keep it busy for a while, so it has half a minute to answer.
    // Counted in beats of the timer, which rest while the computer sleeps.
    void Pulse() {
        bool on = false; if (view != null && !late.Enabled) Safely(() => on = view.IsVisible);
        if (!on) { asked = false; beats = 0; return; }
        beats++;
        if (!asked && beats > 6) {
            asked = true; beats = 0; var v = view;
            try { v.CoreWebView2.ExecuteScriptAsync("0").ContinueWith(x => { if (v == view) { asked = false; beats = 0; } }, TaskScheduler.FromCurrentSynchronizationContext()); } catch (Exception) { asked = false; }
        } else if (asked && beats * look.Interval > patience + 5000) { asked = false; beats = 0; Program.Clear(); Fallen("page"); }   // Closing one that is frozen would freeze the window as well.
    }
    async void Again() {
        if (sorry != null) sorry.Hide();
        var was = view; view = null; told = null; asked = false; if (was != null) Safely(was.Close);
        await Open();
    }
    // Seen by nobody, it ends and Drift starts it anew when it is wanted. In front of a person it says what is wrong.
    void Stuck() {
        late.Stop(); if (!up) { End(4); return; }
        if (sorry == null) {
            sorry = new Panel { Dock = DockStyle.None, BackColor = BackColor }; float k = GetDpiForWindow(Handle) / 96f;
            Func<string, float, Color, int, Label> text = (t, size, c, y) => new Label { Text = t, AutoSize = false, TextAlign = ContentAlignment.MiddleCenter, ForeColor = c, Font = new Font("Segoe UI", size * k, GraphicsUnit.Pixel), Bounds = new Rectangle(0, (int)(y * k), (int)(460 * k), (int)(size * 1.7f * k)) };
            Func<string, int, Action, Button> button = (t, x, f) => { var b = new Button { Text = t, FlatStyle = FlatStyle.Flat, ForeColor = Color.FromArgb(0xEE, 0xF1, 0xEA), BackColor = Color.FromArgb(0x2B, 0x32, 0x35), Font = new Font("Segoe UI", 15 * k, GraphicsUnit.Pixel), Bounds = new Rectangle((int)(x * k), (int)(112 * k), (int)(120 * k), (int)(38 * k)) }; b.FlatAppearance.BorderColor = Color.FromArgb(0x4A, 0x5F, 0x70); b.Click += delegate { f(); }; return b; };
            sorry.Size = new Size((int)(460 * k), (int)(160 * k));
            sorry.Controls.AddRange(new Control[] { text("The planner could not open", 26, Color.FromArgb(0xEE, 0xF1, 0xEA), 0), text("Your tasks are safe in Drift.", 16, Color.FromArgb(0xB4, 0xBD, 0xBA), 54), button("Try again", 102, () => { falls.Clear(); Program.Clear(); Again(); }), button("Close", 238, Conceal) });
            Controls.Add(sorry);
        }
        sorry.Show(); Fit();
    }

    // ---- where it stands
    string Spot { get { return Path.Combine(o["data"], "place.txt"); } }
    Rectangle Work(Screen s) { return test && o.ContainsKey("bare") ? s.Bounds : s.WorkingArea; }
    // A maximised window, with the invisible border Windows gives it. Where no taskbar takes room two rows stay free: Windows and Drift would
    // otherwise take it for a full screen window, and the notch would go away.
    Rectangle Largest(Screen s) { var a = Work(s); int e = Border; return new Rectangle(a.X - e, a.Y - e, a.Width + 2 * e, a == s.Bounds ? a.Height + e - 2 : a.Height + 2 * e); }
    int Border { get { int dpi = GetDpiForWindow(Handle); return GetSystemMetricsForDpi(33, dpi) + GetSystemMetricsForDpi(92, dpi); } }
    Rectangle Now { get { Rect r; GetWindowRect(Handle, out r); return Rectangle.FromLTRB(r.l - shift, r.t, r.r - shift, r.b); } }
    static Point Middle(Rectangle r) { return new Point(r.X + r.Width / 2, r.Y + r.Height / 2); }
    // The screen Drift names: "x,y" or {"x":..,"y":..,"w":..,"h":..}. Without either the one with the pointer.
    Screen Wanted(string s) {
        var n = new List<int>(); foreach (Match m in Regex.Matches(s, @"-?\d+(\.\d+)?")) n.Add((int)double.Parse(m.Value, CultureInfo.InvariantCulture));
        return Screen.FromPoint(n.Count >= 4 ? Middle(new Rectangle(n[0], n[1], n[2], n[3])) : n.Count >= 2 ? new Point(n[0], n[1]) : screen != null && up ? Middle(screen.Bounds) : Cursor.Position);
    }
    void Put(Screen s) {
        var h = Handle; screen = s; var a = Work(s); const uint quiet = 0x14;
        int style = GetWindowLong(h, -16); if ((style & 0x21000000) != 0) SetWindowLong(h, -16, style & ~0x21000000);   // Hidden, it goes back to its small size without a movement.
        MinimumSize = Size.Empty; SetWindowPos(h, IntPtr.Zero, a.X + a.Width / 4 + shift, a.Y + a.Height / 4, a.Width / 2, a.Height / 2, quiet | 0x20);   // First onto the screen, so its scale is known.
        Scaled(); float k = GetDpiForWindow(h) / 96f; int e = Border; var b = box;
        if (b.IsEmpty) { int w = Math.Min((int)(1280 * k), a.Width * 9 / 10), t = Math.Min((int)(800 * k), a.Height * 9 / 10); b = new Rectangle(a.X + (a.Width - w) / 2, a.Y + (a.Height - t) / 2, w, t); }
        if (!s.Bounds.Contains(Middle(b))) { var was = Screen.FromRectangle(b).Bounds; b.Offset(s.Bounds.X - was.X, s.Bounds.Y - was.Y); }
        // It may come from a larger screen. All of it has to be in reach, above all its buttons. Only its invisible border may lie outside, as Windows does it.
        b.Size = new Size(Math.Max(b.Width, MinimumSize.Width), Math.Max(b.Height, MinimumSize.Height));
        if (!new Rectangle(a.X - e, a.Y, a.Width + 2 * e, a.Height + e).Contains(b)) { b.Size = new Size(Math.Min(b.Width, a.Width), Math.Min(b.Height, a.Height)); b.X = Math.Max(a.X, Math.Min(b.X, a.Right - b.Width)); b.Y = Math.Max(a.Y, Math.Min(b.Y, a.Bottom - b.Height)); }
        SetWindowPos(h, IntPtr.Zero, b.X + shift, b.Y, b.Width, b.Height, quiet); box = b; Fit();
    }
    void Scaled() {
        int dpi = GetDpiForWindow(Handle), e = Border; float k = dpi / 96f; var a = Work(Screen.FromRectangle(Now)); MinimumSize = new Size(Math.Min((int)(760 * k) + 2 * e, a.Width), Math.Min((int)(520 * k) + e, a.Height)); edge.Tall = Math.Max(4, (int)(5 * k));
        if (dpi != dots) for (int j = 0; j < 2; j++) { int n = GetSystemMetricsForDpi(j == 0 ? 49 : 11, dpi); SendMessage(Handle, 0x80, (IntPtr)j, LoadImage(GetModuleHandle(IntPtr.Zero), (IntPtr)32512, 1, n, n, 0)); }
        dots = dpi;
    }
    // Windows shows a window before anything is painted in it, which can be a white flash, and the page needs a moment to draw again. So the window comes under a veil,
    // which goes when the page has drawn twice, or after a quarter of a second at the latest.
    void Veil(bool on) { int v = on ? 1 : 0; veil = on; DwmSetWindowAttribute(Handle, 13, ref v, 4); }
    async Task Drawn() {
        try { await view.CoreWebView2.CallDevToolsProtocolMethodAsync("Runtime.evaluate", "{\"expression\":\"new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(0))))\",\"awaitPromise\":true}"); return; } catch (Exception) { }
        await Task.Delay(250);
    }
    // Shown again, a window from the taskbar goes back there, or to where it was before. So it has to leave the taskbar first, where nobody sees it.
    void Lift() { if (IsIconic(Handle)) { Veil(true); ShowWindow(Handle, 4); } }
    // Whether its buttons can be reached. Its screen may have become smaller while it was open.
    bool Near { get { var r = Now; int e = Border; var p = new Point(r.Right - 2 * e, r.Top + 2 * e); return Work(Screen.FromPoint(p)).Contains(p); } }
    async void Reveal(Screen s) {
        var h = Handle; int turn = ++turns; bool here = up && s.DeviceName == (IsIconic(h) ? screen : Screen.FromRectangle(Now)).DeviceName;
        if (here && IsIconic(h)) ShowWindow(h, 9);
        if (!here || !Near) {
            if (up) { up = false; Lift(); Visible = false; }
            Put(s); up = true; Veil(true); WindowState = big ? FormWindowState.Maximized : FormWindowState.Normal; Visible = true; RedrawWindow(h, IntPtr.Zero, IntPtr.Zero, 0x585);
        }
        up = true; covered = false; rest.Stop(); awake = false; look.Start(); Fit(); Tell();
        if (veil) {
            if (view != null && !late.Enabled) await Task.WhenAny(Drawn(), Task.Delay(250));
            if (turn != turns || over) return;
            Veil(false);
        }
        if (!still) {
            // Without the right to take the keyboard it still comes to the front.
            SetForegroundWindow(h); if (GetForegroundWindow() != h) { SetWindowPos(h, (IntPtr)(-1), 0, 0, 0, 0, 0x13); SetWindowPos(h, (IntPtr)(-2), 0, 0, 0, 0, 0x13); }
        }
        Typing(); Program.Say("!shown");
    }
    void Conceal() {
        if (!up) { Program.Say("!hidden"); return; }
        if (sorry != null && sorry.Visible) { End(4); return; }   // Nothing here to keep: the next time starts from the beginning.
        if (veil) Program.Say("!shown");   // It was only just coming, and Drift waits for this word.
        Remember(); up = awake = false; turns++; look.Stop(); rest.Stop(); Lift(); Visible = false; Fit(); Tell(); Keep(); Program.Say("!hidden");
    }
    async void End(int code) {
        if (over) return;
        Limit(); over = true; Unwatch(); look.Stop(); late.Stop(); Remember(); Keep(); Program.Code = code; up = false; Visible = false;
        if (view != null) { Tell(); await Words(); }
        // The browser part gets a second to finish its writing. What is left of it then ends with this process.
        var last = new Timer { Interval = 1000 }; Action done = () => { last.Stop(); if (still) UnhookWindowsHookEx(guard); Program.Say("!closed"); Application.ExitThread(); }; last.Tick += delegate { done(); };
        if (view == null) { done(); return; }
        last.Start(); env.BrowserProcessExited += delegate { if (last.Enabled) done(); };
        Safely(view.Close);
    }
    // When the page hears that nobody sees it any more, it sends at once what was just written. It has heard that when it answers a question that came later.
    async Task Words() {
        var longest = Task.Delay(600);
        try { await Task.WhenAny(view.CoreWebView2.ExecuteScriptAsync("0"), longest); await Task.WhenAny(Task.Delay(100), longest); } catch (InvalidOperationException) { } catch (COMException) { }
    }
    void Remember() {
        if (!up || IsIconic(Handle)) return;
        big = IsZoomed(Handle); var r = Now; if (!big) box = r; screen = Screen.FromPoint(Middle(r));
    }
    void Keep() { try { File.WriteAllText(Spot, box.Left + " " + box.Top + " " + box.Right + " " + box.Bottom + " " + (big ? 1 : 0)); } catch (IOException) { } catch (UnauthorizedAccessException) { } }
    void Fit() {
        if (screen == null) return;
        bool small = up && IsIconic(Handle), wrong = sorry != null && sorry.Visible; var a = up ? ClientRectangle : big ? new Rectangle(Point.Empty, Rectangle.Intersect(Largest(screen), Work(screen)).Size) : ClientRectangle;
        if (wrong) sorry.Location = new Point((ClientSize.Width - sorry.Width) / 2, (ClientSize.Height - sorry.Height) / 2);
        edge.Bounds = new Rectangle(0, 0, ClientSize.Width, edge.Tall); edge.Visible = !big && !wrong;
        if (view == null) return;
        Safely(() => { if (!small) view.Bounds = a; view.IsVisible = (up ? !small : awake) && !wrong; });
        // Put away, the page gives back half of its memory. It is still there at once when it is wanted.
        if (thrifty == (up || awake)) try { thrifty = !thrifty; Safely(() => view.CoreWebView2.MemoryUsageTargetLevel = thrifty ? CoreWebView2MemoryUsageTargetLevel.Low : CoreWebView2MemoryUsageTargetLevel.Normal); } catch (NotImplementedException) { }
    }
    // Whenever the frame gets the keyboard the page has it, so typing always writes.
    void Typing() { if (up && view != null && GetFocus() == Handle) Safely(() => { if (view.IsVisible) view.MoveFocus(CoreWebView2MoveFocusReason.Programmatic); }); }
    // Behind another window, or with the screen locked, the page can rest. It cannot see that by itself.
    void Look() {
        if (!up || IsIconic(Handle)) { covered = false; return; }
        bool now = false; var desk = OpenInputDesktop(0, false, 0x100);
        if (desk == IntPtr.Zero) now = true;
        else {
            CloseDesktop(desk); Rect me; DwmGetWindowAttribute(Handle, 9, out me, 16);
            if (GetForegroundWindow() != Handle) EnumWindows((h, l) => {
                if (h == Handle) return false;
                int cloaked; Rect r;
                if (!IsWindowVisible(h) || IsIconic(h) || (GetWindowLong(h, -20) & 0x2800A0) != 0 || DwmGetWindowAttribute(h, 14, out cloaked, 4) == 0 && cloaked != 0 || DwmGetWindowAttribute(h, 9, out r, 16) != 0) return true;
                now = r.l <= me.l && r.t <= me.t && r.r >= me.r && r.b >= me.b; return !now;
            }, IntPtr.Zero);
        }
        if (now != covered) { covered = now; Tell(); }
    }
    protected override void WndProc(ref Message m) {
        // Its own button, the taskbar and Alt+F4 only put it away, so it is there at once the next time. Drift ends it, or a program that asks it to go.
        if (m.Msg == 0x112 && ((long)m.WParam & 0xFFF0) == 0xF060) { Conceal(); return; }
        if (m.Msg == 0x10) { End(0); return; }
        if (m.Msg == 0x16 && m.WParam != IntPtr.Zero) { Remember(); Keep(); }   // Windows shuts down.
        bool large = m.Msg == 0x46 || m.Msg == 0x83 ? (GetWindowLong(m.HWnd, -16) & 0x21000000) == 0x01000000 : false;
        if (m.Msg == 0x46) {
            var p = (Pos)Marshal.PtrToStructure(m.LParam, typeof(Pos));
            if (large && (p.flags & 3) == 0) { var a = Largest(test ? screen : Screen.FromPoint(Middle(new Rectangle(p.x, p.y, p.w, p.t)))); p.x = a.X + shift; p.y = a.Y; p.w = a.Width; p.t = a.Height; }
            if (test) { if (still) p.flags |= 0x10; if ((GetWindowLong(m.HWnd, -16) & 0x20000000) != 0) p.x = p.y = -32000; }
            Marshal.StructureToPtr(p, m.LParam, false);
        }
        if (m.Msg == 0x83 && m.WParam != IntPtr.Zero) {   // The page reaches the upper edge. Sides, shadow, snapping and rounding stay those of Windows.
            var before = (Rect)Marshal.PtrToStructure(m.LParam, typeof(Rect));
            base.WndProc(ref m);
            var after = (Rect)Marshal.PtrToStructure(m.LParam, typeof(Rect)); after.t = before.t;
            if (large) {
                var a = Rectangle.FromLTRB(before.l - shift, before.t, before.r - shift, before.b); a.Intersect(Work(test ? screen : Screen.FromPoint(Middle(a))));
                after = new Rect { l = a.Left + shift, t = a.Top, r = a.Right + shift, b = a.Bottom };
            }
            Marshal.StructureToPtr(after, m.LParam, false); m.Result = IntPtr.Zero; return;
        }
        if (m.Msg == 0x2E0) {   // Another screen, another scale.
            Scaled(); if (up) { var r = (Rect)Marshal.PtrToStructure(m.LParam, typeof(Rect)); SetWindowPos(Handle, IntPtr.Zero, r.l, r.t, r.r - r.l, r.b - r.t, 0x14); }
            return;
        }
        if (m.Msg == 0x7) BeginInvoke((Action)Typing);
        if (m.Msg == 0x3) { Remember(); if (view != null) Safely(view.NotifyParentWindowPositionChanged); }
        base.WndProc(ref m);
        // Until the page is there its upper strip still moves the window.
        if (m.Msg == 0x84 && m.Result == (IntPtr)1 && PointToClient(new Point((short)(long)m.LParam, (short)((long)m.LParam >> 16))).Y < 44) m.Result = (IntPtr)2;
    }
}

// The upper edge lies under the page, where Windows cannot see the pointer. This strip, too thin a veil to be seen, makes it resize the window.
class Edge : Control {
    [DllImport("user32.dll")] static extern bool SetLayeredWindowAttributes(IntPtr h, int color, byte alpha, int how);
    public int Tall = 5;
    public Edge() { SetStyle(ControlStyles.Selectable, false); BackColor = Color.Black; TabStop = false; Visible = false; }
    protected override CreateParams CreateParams { get { var p = base.CreateParams; p.ExStyle |= 0x80000; return p; } }
    protected override void OnHandleCreated(EventArgs e) { base.OnHandleCreated(e); SetLayeredWindowAttributes(Handle, 0, 1, 2); }
    int Side(int x) { return x < Tall * 3 ? 13 : x > Width - Tall * 3 ? 14 : 12; }
    protected override void OnMouseMove(MouseEventArgs e) { int s = Side(e.X); Cursor = s == 13 ? Cursors.SizeNWSE : s == 14 ? Cursors.SizeNESW : Cursors.SizeNS; }
    protected override void OnMouseDown(MouseEventArgs e) {
        if (e.Button != MouseButtons.Left) return;
        var p = PointToScreen(e.Location); Planner.ReleaseCapture(); Planner.SendMessage(Parent.Handle, e.Clicks > 1 ? 0xA3 : 0xA1, (IntPtr)Side(e.X), (IntPtr)((p.Y & 0xFFFF) << 16 | p.X & 0xFFFF));
    }
}
