# GTA Project: check, install, uninstall. Needs nothing but Windows.
# The package holds only our own data. Whatever comes from the game or from Project Eagle is copied out of your own files.
param([ValidateSet('check','install','uninstall')][string]$Action = 'check', [string]$Game = '', [switch]$Quiet)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

Add-Type -ReferencedAssemblies System.IO.Compression, System.IO.Compression.FileSystem -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;

public class Stop : Exception { public Stop(string what) : base(what) { } }

public static class Project {
    class Row { public string Kind, Name, Sha, OldSha; public long Size, OldSize; }
    const string Own = "gta-project";
    static string game, here;
    static List<Row> files, gone, sources;

    static string In(string name) { return Path.Combine(game, name.Replace('/', '\\')); }
    static string Kept(string name) { return Path.Combine(game, Own, "backup", name.Replace('/', '\\')); }
    static string Ready(string name) { return Path.Combine(game, Own, "new", name.Replace('/', '\\')); }
    static void Say(string text) { Console.WriteLine(text); }
    static void Folder(string file) { Directory.CreateDirectory(Path.GetDirectoryName(file)); }

    static string Digest(string path) {
        using (var sha = SHA256.Create()) using (var f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20))
            return BitConverter.ToString(sha.ComputeHash(f)).Replace("-", "").ToLowerInvariant();
    }

    static bool Is(string path, long size, string sha) {
        var f = new FileInfo(path);
        return f.Exists && f.Length == size && Digest(path) == sha;
    }

    static void Open(string folder, string package, string list) {
        here = package; game = Path.GetFullPath(folder);
        if (!File.Exists(In("gta_sa.exe"))) throw new Stop("There is no gta_sa.exe in " + game + ". Please give the folder of the game.");
        foreach (var p in System.Diagnostics.Process.GetProcessesByName("gta_sa")) {
            string where = null;
            try { where = p.MainModule.FileName; } catch (Exception) { }
            if (where == null || where.StartsWith(game + "\\", StringComparison.OrdinalIgnoreCase)) throw new Stop("The game is running. Please close it first.");
        }
        files = new List<Row>(); gone = new List<Row>(); sources = new List<Row>();
        foreach (var line in File.ReadAllLines(list)) {
            var a = line.Split('\t');
            if (a.Length < 6) continue;
            var r = new Row { Kind = a[0], Name = a[1], Size = long.Parse(a[2]), Sha = a[3], OldSize = a[4] == "-" ? -1 : long.Parse(a[4]), OldSha = a[5] };
            if (r.Name.Contains("..") || Path.IsPathRooted(r.Name)) throw new Stop("The file list is damaged.");
            (r.Kind == "file" ? files : r.Kind == "remove" ? gone : sources).Add(r);
        }
    }

    static void Version() {
        using (var f = new BinaryReader(File.OpenRead(In("gta_sa.exe")))) {
            f.BaseStream.Position = 0x3C;
            long at = f.ReadUInt32();
            f.BaseStream.Position = at + 8;
            if (f.ReadUInt32() != 0x427101CA) throw new Stop("This gta_sa.exe is not version 1.0 US, which Project Eagle needs.");
        }
    }

    public static void Check(string folder, string package) {
        Open(folder, package, Path.Combine(package, "files.txt"));
        if (Directory.Exists(Path.Combine(game, Own))) throw new Stop("GTA Project is installed here already, or an earlier try did not finish. Run Uninstall first.");
        Version();
        var wrong = new List<string>();
        foreach (var r in files) if (r.OldSize < 0 && File.Exists(In(r.Name))) wrong.Add(r.Name + "  (must not be there)");
        var must = new Dictionary<string, Row>();
        foreach (var r in sources) must[r.Name] = r;
        foreach (var r in files) if (r.OldSize >= 0) must[r.Name] = new Row { Name = r.Name, Size = r.OldSize, Sha = r.OldSha };
        foreach (var r in gone) must[r.Name] = new Row { Name = r.Name, Size = r.OldSize, Sha = r.OldSha };
        Say("Checking " + must.Count + " files of your game. This can take a few minutes.");
        foreach (var r in must.Values) {
            if (!File.Exists(In(r.Name))) wrong.Add(r.Name + "  (missing)");
            else if (!Is(In(r.Name), r.Size, r.Sha)) wrong.Add(r.Name + "  (different)");
        }
        if (wrong.Count > 0) {
            foreach (var w in wrong.GetRange(0, Math.Min(15, wrong.Count))) Say("   " + w);
            throw new Stop(wrong.Count + " files are not as in Project Eagle 1.3. Nothing was changed. Use an unchanged copy of Project Eagle 1.3.");
        }
        long need = 200L << 20;
        foreach (var r in files) need += r.Size;
        if (new DriveInfo(Path.GetPathRoot(game)).AvailableFreeSpace < need) throw new Stop("Not enough free space: " + (need >> 20) + " MB are needed.");
        Say("Your game fits.");
    }

    static void Build(ZipArchive zip, int k, Row r, Dictionary<int, FileStream> open) {
        string path = Ready(r.Name);
        Folder(path);
        var part = new byte[1 << 16];
        using (var target = new FileStream(path, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20))
        using (var steps = new BinaryReader(new BufferedStream(zip.GetEntry(k + ".steps").Open(), 1 << 16)))
        using (var own = new BufferedStream(zip.GetEntry(k + ".own").Open(), 1 << 16)) {
            for (long count = zip.GetEntry(k + ".steps").Length / 18; count > 0; count--) {
                long mine = steps.ReadUInt32(); int source = steps.ReadUInt16(); long place = steps.ReadInt64(), length = steps.ReadUInt32();
                Pass(own, target, mine, part);
                if (length == 0) continue;
                FileStream from;
                if (!open.TryGetValue(source, out from)) open[source] = from = new FileStream(In(sources[source].Name), FileMode.Open, FileAccess.Read, FileShare.Read, 4096);
                from.Position = place;
                Pass(from, target, length, part);
            }
        }
        if (!Is(path, r.Size, r.Sha)) throw new Stop(r.Name + " was not built correctly.");
    }

    static void Pass(Stream from, Stream to, long length, byte[] part) {
        while (length > 0) {
            int n = from.Read(part, 0, (int)Math.Min(length, part.Length));
            if (n == 0) throw new Stop("A file ended too early.");
            to.Write(part, 0, n);
            length -= n;
        }
    }

    public static void Install(string folder, string package) {
        Check(folder, package);
        string own = Path.Combine(game, Own);
        Directory.CreateDirectory(own);
        try {
            File.Copy(Path.Combine(package, "files.txt"), Path.Combine(own, "files.txt"));
            Say("Building " + files.Count + " files.");
            var open = new Dictionary<int, FileStream>();
            try {
                using (var zip = ZipFile.OpenRead(Path.Combine(package, "data.zip")))
                    for (int k = 0; k < files.Count; k++) {
                        Build(zip, k, files[k], open);
                        if ((k + 1) % 50 == 0) Say("   " + (k + 1) + " of " + files.Count);
                    }
            } finally { foreach (var f in open.Values) f.Dispose(); }
            // Nothing of the game has been touched until here. The originals are moved, not copied, so they stay exactly as they are.
            Say("Saving your originals and putting the new files in.");
            foreach (var r in gone) Move(In(r.Name), Kept(r.Name));
            foreach (var r in files) {
                if (r.OldSize >= 0) Move(In(r.Name), Kept(r.Name));
                Move(Ready(r.Name), In(r.Name));
            }
            Directory.Delete(Path.Combine(own, "new"), true);
        } catch (Exception) {
            Say("Something went wrong. Putting everything back.");
            Back();
            throw;
        }
        Say("Done. Start the game as usual. Your originals are in the folder " + Own + "\\backup: please leave it there.");
    }

    static void Move(string from, string to) { Folder(to); File.Move(from, to); }

    static void Back() {
        int kept = 0;
        foreach (var r in files) {
            string now = In(r.Name);
            bool saved = File.Exists(Kept(r.Name));
            if (r.OldSize >= 0 && !saved) continue;  // not exchanged yet
            if (File.Exists(now)) {
                if (Is(now, r.Size, r.Sha)) File.Delete(now);
                else {  // you changed it after the install: it is not thrown away
                    string aside = Path.Combine(game, "gta-project-your-changes", r.Name.Replace('/', '\\'));
                    Folder(aside);
                    if (File.Exists(aside)) aside += "." + DateTime.Now.Ticks;
                    File.Move(now, aside);
                    kept++;
                }
            }
            if (saved) Move(Kept(r.Name), now);
            else Tidy(Path.GetDirectoryName(now));
        }
        foreach (var r in gone) if (File.Exists(Kept(r.Name)) && !File.Exists(In(r.Name))) Move(Kept(r.Name), In(r.Name));
        string backup = Path.Combine(game, Own, "backup");
        if (Directory.Exists(backup) && Directory.GetFiles(backup, "*", SearchOption.AllDirectories).Length > 0) throw new Stop("Some originals could not be put back. They are still in " + backup + ".");
        Directory.Delete(Path.Combine(game, Own), true);
        if (kept > 0) Say(kept + " files you had changed yourself are in the folder gta-project-your-changes.");
    }

    static void Tidy(string folder) {
        while (folder.Length > game.Length && Directory.Exists(folder) && Directory.GetFileSystemEntries(folder).Length == 0) { Directory.Delete(folder); folder = Path.GetDirectoryName(folder); }
    }

    public static void Uninstall(string folder, string package) {
        string list = Path.Combine(Path.GetFullPath(folder), Own, "files.txt");
        if (!File.Exists(list)) throw new Stop("GTA Project is not installed in this folder.");
        Open(folder, package, list);
        Say("Putting your originals back.");
        Back();
        foreach (var r in files) if (r.OldSize >= 0 && !Is(In(r.Name), r.OldSize, r.OldSha)) throw new Stop(r.Name + " is not as it was before.");
        foreach (var r in gone) if (!Is(In(r.Name), r.OldSize, r.OldSha)) throw new Stop(r.Name + " is not as it was before.");
        Say("Done. The game is as it was before.");
    }
}
'@

$code = 0
try {
    if (-not $Game) {
        $up = Split-Path -Parent (Split-Path -Parent $here)
        if (Test-Path (Join-Path $up 'gta_sa.exe')) { $Game = $up }
        else { $Game = (Read-Host 'Folder of the game (the one with gta_sa.exe)').Trim().Trim('"') }
    }
    if (-not $Game -or -not (Test-Path -LiteralPath $Game -PathType Container)) { throw (New-Object Stop 'This folder does not exist.') }
    $Game = (Resolve-Path -LiteralPath $Game).ProviderPath.TrimEnd('\')
    if ($Action -eq 'check') { [Project]::Check($Game, $here) }
    elseif ($Action -eq 'install') { [Project]::Install($Game, $here) }
    else { [Project]::Uninstall($Game, $here) }
} catch {
    $e = $_.Exception
    while ($e.InnerException) { $e = $e.InnerException }
    Write-Host ('STOPPED: ' + $e.Message)
    $code = 1
}
if (-not $Quiet) { Read-Host 'Press Enter to close' | Out-Null }
exit $code
