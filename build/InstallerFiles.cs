// File transactions for the per-user Windows setup. The installer embeds a pinned release ZIP.
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text.RegularExpressions;

static class InstallerFiles {
    const string Marker = "Drift.install";
    static readonly string[] Owned = {
        "runtime", "Drift.exe", "NOTICE.txt", "GPL-3.0-only.txt", "LGPL-3.0-only.txt",
        "Uninstall.exe", Marker
    };

    static void Require(bool ok, string why) {
        if (!ok) throw new InvalidOperationException(why);
    }

    static void CheckLinks(string folder) {
        foreach (var path in Directory.EnumerateFileSystemEntries(folder)) {
            var attrs = File.GetAttributes(path);
            Require((attrs & FileAttributes.ReparsePoint) == 0, "Drift cannot manage linked files.");
            if ((attrs & FileAttributes.Directory) != 0) CheckLinks(path);
        }
    }

    static Version Release(string folder) {
        var channel = File.ReadAllText(Path.Combine(folder, "runtime", "channel.json"));
        return new Version(Regex.Match(channel, "\"version\"\\s*:\\s*\"([0-9.]+)\"").Groups[1].Value);
    }

    static void Move(string src, string dst) {
        if (Directory.Exists(src)) Directory.Move(src, dst);
        else File.Move(src, dst);
    }

    static void Apply(string target, string zip, string expected, string uninstaller) {
        bool install = zip != null;
        var dest = new DirectoryInfo(target);
        Require(dest.Parent != null && dest.FullName.Length <= 120
                && Regex.IsMatch(target, @"^[A-Za-z]:\\") && !target.Substring(2).Contains(":")
                && !Regex.IsMatch(target, @"(^|\\)\.{1,2}(\\|$)"),
                "Choose a shorter, local app folder.");
        // Windows can supply an 8.3 spelling for a parent. Use one path for every comparison.
        target = dest.FullName;
        for (var p = dest; p != null; p = p.Parent) {
            Require(!p.Exists || (p.Attributes & FileAttributes.ReparsePoint) == 0,
                    "Choose a folder without directory links.");
            Require(!String.Equals(p.FullName, Path.Combine(Environment.GetFolderPath(
                Environment.SpecialFolder.LocalApplicationData), "Drift"), StringComparison.OrdinalIgnoreCase),
                "Choose a separate folder for the app, outside Drift's settings.");
        }
        string marker = Path.Combine(target, Marker);
        bool existing = File.Exists(marker) &&
            String.Equals(File.ReadAllText(marker), target, StringComparison.OrdinalIgnoreCase);
        Require(existing || (install && (!dest.Exists || Directory.GetFileSystemEntries(target).Length == 0)),
                "Choose an empty folder or the original Drift Setup folder. Portable copies are separate.");
        var data = Path.Combine(target, "runtime", "DriftData");
        if (existing) {
            foreach (string name in new[] {"Drift", "python", "pythonw"}) {
                foreach (var proc in System.Diagnostics.Process.GetProcessesByName(name)) {
                    using (proc) {
                        string file;
                        try { file = proc.MainModule.FileName; }
                        catch (System.ComponentModel.Win32Exception) { continue; }
                        catch (InvalidOperationException) { continue; }
                        Require(!file.StartsWith(target + "\\", StringComparison.OrdinalIgnoreCase),
                            "Quit Drift from the system tray and try again.");
                    }
                }
            }
            foreach (var name in Owned) {
                var path = Path.Combine(target, name);
                if (!File.Exists(path) && !Directory.Exists(path)) continue;
                var attrs = File.GetAttributes(path);
                Require((attrs & FileAttributes.ReparsePoint) == 0 && Directory.Exists(path) == (name == "runtime"),
                        "Unexpected file or link in the installation.");
                if (Directory.Exists(path)) CheckLinks(path);
            }
            foreach (var path in Directory.GetFiles(target, "Drift.exe")) CheckClosed(path);
            var runtime = Path.Combine(target, "runtime");
            if (Directory.Exists(runtime))
                foreach (var path in Directory.GetFiles(runtime, "python*.dll")) CheckClosed(path);
            Require(install || !Directory.Exists(data) || !Directory.Exists(Path.Combine(target, "DriftData")),
                    "Move the existing DriftData backup elsewhere, then retry.");
        }
        string temp = Path.Combine(dest.Parent.FullName, ".d-" + Path.GetRandomFileName());
        string stage = Path.Combine(temp, "Drift");
        string backup = Path.Combine(temp, "previous");
        Require(!Directory.Exists(temp), "Temporary directory already exists.");
        Directory.CreateDirectory(backup);
        bool clean = true;
        try {
            if (install) {
                using (var hash = SHA256.Create())
                using (var file = File.OpenRead(zip)) {
                    Require(BitConverter.ToString(hash.ComputeHash(file)).Replace("-", "").ToLowerInvariant()
                        == expected, "The Windows package checksum failed. Download Setup again.");
                    file.Position = 0;
                    using (var archive = new ZipArchive(file)) archive.ExtractToDirectory(temp);
                }
                if (existing && File.Exists(Path.Combine(target, "runtime", "channel.json")))
                    Require(Release(stage) >= Release(target), "A newer Drift is already installed.");
                File.Copy(uninstaller, Path.Combine(stage, "Uninstall.exe"));
                File.WriteAllText(Path.Combine(stage, Marker), target);
                Directory.CreateDirectory(target);
            }
            var undo = new Stack<Action>();
            Action<string,string> replace = (src, dst) => {
                Move(src, dst);
                undo.Push(() => Move(dst, src));
            };
            try {
                bool preserve = Directory.Exists(data);
                if (preserve) replace(data, Path.Combine(temp, "DriftData"));
                foreach (var name in Owned) {
                    var path = Path.Combine(target, name);
                    if (File.Exists(path) || Directory.Exists(path))
                        replace(path, Path.Combine(backup, name));
                    if (install) replace(Path.Combine(stage, name), path);
                }
                if (preserve) replace(Path.Combine(temp, "DriftData"),
                    install ? data : Path.Combine(target, "DriftData"));
            } catch {
                // Never discard the backup if Windows also blocks rollback.
                clean = false;
                while (undo.Count > 0) undo.Pop()();
                clean = true;
                throw;
            }
        } finally {
            if (clean && Directory.GetParent(temp).FullName == dest.Parent.FullName) {
                try { Directory.Delete(temp, true); } catch (IOException) { }
            }
        }
    }

    static void CheckClosed(string path) {
        try { using (File.Open(path, FileMode.Open, FileAccess.Read, FileShare.None)) {} }
        catch (IOException) {
            throw new InvalidOperationException("Quit Drift from the system tray and try again.");
        }
    }

    public static int Main(string[] args) {
        try {
            if (args.Length == 5 && args[0] == "install") Apply(args[1], args[2], args[3], args[4]);
            else if (args.Length == 2 && args[0] == "remove") Apply(args[1], null, null, null);
            else return 2;
            return 0;
        } catch (Exception error) {
            Console.WriteLine(error.Message);
            return 1;
        }
    }
}
