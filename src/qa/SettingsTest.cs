using System;
using System.IO;
using System.Linq;
using System.Drawing;
using System.Windows.Forms;

// Compile alongside Settings.cs, with /main:SettingsTest in a disposable folder.
internal sealed partial class Settings {
    static void Check(bool ok,string field) {
        if(!ok) throw new Exception(field);
    }
    internal static void Test(string[] args) {
        string[] files={"th075.exe","th075r.exe","th075e.exe","th075e.dat","th075e.dll",
                        "config.ini","ru075.ini","th075.dat","th075b.dat","Launcher.lang",ActiveMod,InactiveMod};
        Check(!files.Any(f=>File.Exists(Local(f))),"Use an empty directory");
        using(var two=new Settings(0)) Check(two.languages.Items.Count==2 && !two.modFound,"No optional mods");
        foreach(string file in files.Take(5).Concat(files.Skip(7).Take(2))) File.WriteAllBytes(Local(file),new byte[0]);
        try {
            string active=Local(ActiveMod), off=Local(InactiveMod);
            File.WriteAllText(active,"MZ other wrapper");
            using(var other=new Settings(0)) Check(!other.modFound,"Ignore unrelated d3d8.dll");
            byte[] mod=args.Length==1 ? File.ReadAllBytes(args[0]) :
                new byte[]{77,90}.Concat(System.Text.Encoding.Unicode.GetBytes("IaMP-debug.ini")).ToArray();
            File.WriteAllBytes(active,mod);
            var jp=Defaults();
            jp[88]=11;
            File.WriteAllBytes(Local("config.ini"),jp);
            using(var form=new Settings(1)) {
                form.Show();
                Application.DoEvents();
                using(var bitmap=new Bitmap(form.Width,form.Height)) {
                    form.DrawToBitmap(bitmap,new Rectangle(Point.Empty,bitmap.Size));
                    bitmap.Save(Local("preview.png"));
                }
                Check(form.languages.Items.Count==3,"English patch");
                Check(form.debugMenu.Visible && form.debugMenu.Checked && form.debugMenu.Enabled,"Installed mod");
                form.debugMenu.Checked=false;
                Check(form.GameStart().FileName==Local("th075r.exe"),"Russian launcher");
                form.Collect();
                Check(form.config.SequenceEqual(Defaults()),"Round trip");
                form.keys[4].PerformClick();
                var msg=Message.Create(form.Handle,0x100,(IntPtr)Keys.F2,(IntPtr)(60<<16));
                form.ProcessCmdKey(ref msg,Keys.F2);
                form.difficulty.SelectedIndex=3;
                form.volume[0].Value=34;
                form.volume[1].Value=72;
                foreach(var option in form.options) option.Checked=!option.Checked;
                foreach(int i in new[]{2,0,1}) {
                    form.ui.SelectedIndex=i;
                    Application.DoEvents();
                    Check(form.languages.SelectedIndex==0 && form.difficulty.SelectedIndex==3 &&
                        form.volume[1].Value==72 && !File.Exists(Local("ru075.ini")),"Language independence");
                    Check(PreferredLanguage(new string[0])==i,"Language persistence");
                    Check(!form.debugMenu.Checked && File.Exists(active) &&
                        form.debugMenu.Text.Contains("F12"),"Pending toggle survives UI language switch");
                    Check(form.AcceptButton is Button && ((Button)form.AcceptButton).Text==
                        new[]{"Play","Играть","ゲーム開始"}[i],"Translated buttons");
                    using(var bitmap=new Bitmap(form.Width,form.Height)) {
                        form.DrawToBitmap(bitmap,new Rectangle(Point.Empty,bitmap.Size));
                        bitmap.Save(Local(Codes[i]+".png"));
                    }
                }
                form.SaveConfig();
                byte[] saved=ReadConfig(Local("ru075.ini")), expected=Defaults();
                expected[20]=60; expected[24]=59;
                expected[86]=3; expected[88]=34; expected[89]=72;
                foreach(int i in Flags) expected[i]^=1;
                Check(saved.SequenceEqual(expected),"RU settings");
                form.languages.SelectedIndex=1;
                Check(form.GameStart().FileName==Local("th075.exe") && form.volume[0].Value==11,"JP settings");
                form.languages.SelectedIndex=2;
                form.ui.SelectedIndex=0;
                Check(form.GameStart().FileName==Local("th075e.exe") && form.config.SequenceEqual(jp),"EN settings");
                form.volume[1].Value=45;
                form.SaveConfig();
                jp[89]=45;
                Check(ReadConfig(Local("config.ini")).SequenceEqual(jp),"Shared profile");
                form.languages.SelectedIndex=0;
                form.Collect();
                Check(form.config.SequenceEqual(expected),"RU profile isolation");
                Check(!form.debugMenu.Checked && File.Exists(active),"Pending toggle survives profile changes");
                form.Controls.OfType<Button>().Single(b=>b.Text=="Save").PerformClick();
            }
            Check(!File.Exists(active) && File.ReadAllBytes(off).SequenceEqual(mod),"Disabled");
            using(var form=new Settings(2)) {
                Check(form.modFound && !form.debugMenu.Checked,"Reopen with disabled mod");
                form.debugMenu.Checked=true;
                File.WriteAllText(active,"MZ other wrapper");
                bool refused=false;
                try { form.ApplyMod(); } catch(IOException) { refused=true; }
                Check(refused && File.ReadAllText(active)=="MZ other wrapper","Never overwrite a new wrapper");
                using(var conflict=new Settings(1))
                    Check(conflict.modFound && !conflict.debugMenu.Enabled,"Conflict");
                File.Delete(active);
                form.ApplyMod();
            }
            Check(!File.Exists(off) && File.ReadAllBytes(active).SequenceEqual(mod),"Restored identical DLL");
            Console.WriteLine("OK: absent, unrelated, active, disabled, conflicting and restored debug DLL");
            Console.WriteLine("OK: 2/3 languages, game paths, key swap, audio, difficulty, display and saved profiles");
        } finally {
            foreach(string file in files) File.Delete(Local(file));
        }
    }
}
static class SettingsTest {
    [STAThread]
    static void Main(string[] args) {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Settings.Test(args);
    }
}
