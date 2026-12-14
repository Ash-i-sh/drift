using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

static class Launcher {
    [STAThread]
    static void Main() {
        string dir = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "runtime");
        try {
            var info = new ProcessStartInfo(Path.Combine(dir, "pythonw.exe"), "-B drift.py");
            info.WorkingDirectory = dir;
            info.UseShellExecute = false;
            Process.Start(info);
        } catch (Exception e) {
            MessageBox.Show(e.Message, "Drift could not start");
        }
    }
}
