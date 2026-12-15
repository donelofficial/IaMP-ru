using System;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Windows.Forms;

static class Launcher {
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string[] Game = {"th075.exe","th075.dat","th075b.dat"};
    static string Hex(byte[] b) { return BitConverter.ToString(b).Replace("-",""); }
    static string Hash(Stream s) { using (var h=SHA256.Create()) return Hex(h.ComputeHash(s)); }
    static string FileHash(string path) { using (var s=File.OpenRead(path)) return Hash(s); }

    static void Apply(BinaryReader r, string folder) {
        for (int i=0;i<Game.Length;i++)
            if (Hex(r.ReadBytes(32))!=FileHash(Path.Combine(Root,Game[i])))
                throw new InvalidDataException("Expected original v1.11 / Нужна оригинальная версия 1.11 — "+Game[i]);
        int count=0;
        for (int length;(length=r.ReadInt32())!=0;count++) {
            string rel=Encoding.ASCII.GetString(r.ReadBytes(length));
            if (rel.Contains("..") || rel.Contains(":") || Path.IsPathRooted(rel))
                throw new InvalidDataException(rel);
            string path=Path.Combine(folder,rel);
            string expected=Hex(r.ReadBytes(32));
            int id=r.ReadInt32(),offset=r.ReadInt32(),size=r.ReadInt32(),parts=r.ReadInt32();
            byte[] original=new byte[size];
            if (id!=0) using (var s=File.OpenRead(Path.Combine(Root,Game[id]))) {
                s.Position=offset;
                for(int at=0;at<size;) {
                    int n=s.Read(original,at,size-at);
                    if(n==0) throw new EndOfStreamException();
                    at+=n;
                }
            }
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            using (var dst=new FileStream(path,FileMode.CreateNew,FileAccess.Write)) {
                int cursor=0;
                for(int j=0;j<parts;j++) {
                    int pos=r.ReadInt32(),old=r.ReadInt32(),len=r.ReadInt32();
                    dst.Write(original,cursor,pos-cursor);
                    byte[] b=r.ReadBytes(len);
                    if (id!=0) for(int k=0;k<len;k++) b[k]^=original[pos+k%old];
                    dst.Write(b,0,len);
                    cursor=pos+old;
                }
                dst.Write(original,cursor,size-cursor);
            }
            if(FileHash(path)!=expected) throw new InvalidDataException(rel);
        }
        if(count!=154) throw new InvalidDataException("Incomplete patch / Неполный патч");
    }

    [STAThread]
    static int Main(string[] args) {
        bool check=args.Length==1 && args[0]=="--check";
        try {
            var asm=Assembly.GetExecutingAssembly();
            string folder=Path.Combine(Root,"IaMP-ru-runtime",FileHash(asm.Location).Substring(0,16));
            string exe=Path.Combine(Root,Game[0]);
            using(var src=asm.GetManifestResourceStream("patch"))
            using(var r=new BinaryReader(new DeflateStream(src,CompressionMode.Decompress))) {
                if(!Directory.Exists(folder)) {
                    string temp=folder+"-"+Guid.NewGuid().ToString("N");
                    try {
                        Apply(r,temp);
                        Directory.Move(temp,folder);
                    } finally {
                        if(Directory.Exists(temp)) Directory.Delete(temp,true);
                    }
                } else {
                    if(Hex(r.ReadBytes(32))!=FileHash(exe)) throw new InvalidDataException("th075.exe v1.11");
                    for(int i=1;i<Game.Length;i++) {
                        string archive=Path.Combine(Root,Game[i]);
                        string expected=Hex(r.ReadBytes(32));
                        if(!File.Exists(archive) || (check && expected!=FileHash(archive))) throw new InvalidDataException(Game[i]);
                    }
                    for(int len;(len=r.ReadInt32())!=0;) {
                        string file=Path.Combine(folder,Encoding.ASCII.GetString(r.ReadBytes(len)));
                        string digest=Hex(r.ReadBytes(32));
                        if(!File.Exists(file) || (check || !file.EndsWith(".dat")) && FileHash(file)!=digest)
                            throw new InvalidDataException("Rebuild cache / Удалите кэш IaMP-ru-runtime — "+file);
                        r.ReadBytes(12);
                        for(int j=r.ReadInt32();j>0;j--) { r.ReadBytes(8); r.ReadBytes(r.ReadInt32()); }
                    }
                }
            }
            if(check) return 0;
            string cfg=Path.Combine(Root,"ru075.ini");
            if(!File.Exists(cfg)) File.Copy(Path.Combine(folder,@"config\ru075.ini"),cfg);
            Directory.CreateDirectory(Path.Combine(Root,"replay"));
            var start=new ProcessStartInfo(Path.Combine(folder,@"bin\thcrap_loader.exe"),
                "config\\ru.js \""+exe+"\"");
            start.WorkingDirectory=folder;
            start.UseShellExecute=false;
            using(var proc=Process.Start(start)) { proc.WaitForExit(); return proc.ExitCode; }
        } catch(Exception e) {
            if(!check) MessageBox.Show(e.Message,"IaMP-ru",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
    }
}
