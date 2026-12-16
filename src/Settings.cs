using System;
using System.IO;
using System.Linq;
using System.Drawing;
using System.Diagnostics;
using System.Globalization;
using System.Reflection;
using System.Windows.Forms;

// The original config tool stores two 40-byte DirectInput records followed
// by ten bytes of settings. Preserve the device IDs and the reserved byte.
internal sealed partial class Settings : Form {
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string[] Games = {"th075r.exe","th075.exe","th075e.exe"};
    static readonly int[] Flags = {83,85,84,80,82,87};
    static readonly string[] ScanNames = {"Left","Right","Up","Down","A","B","C","D","Pause"};
    readonly ComboBox languages = new ComboBox(), difficulty = new ComboBox();
    readonly CheckBox[] options = new CheckBox[6];
    readonly TrackBar[] volume = new TrackBar[2];
    readonly Button[] keys = new Button[18];
    readonly Label profile = new Label();
    readonly CheckBox debugMenu = new CheckBox();
    const string ActiveMod="d3d8.dll", InactiveMod="d3d8.dll.IaMP-debug.off";
    bool modEnabled, modFound;

    static bool IsDebugMod(string path) {
        try {
            if(!File.Exists(path) || new FileInfo(path).Length>16777216) return false;
            // Inspect data only. Another Direct3D wrapper may use the same filename.
            byte[] bytes=File.ReadAllBytes(path);
            return bytes.Length>2 && bytes[0]=='M' && bytes[1]=='Z' &&
                System.Text.Encoding.Unicode.GetString(bytes).Contains("IaMP-debug.ini");
        } catch(IOException) { return false; }
          catch(UnauthorizedAccessException) { return false; }
    }
    void ApplyMod() {
        if(!modFound || debugMenu.Checked==modEnabled) return;
        string src=Local(modEnabled?ActiveMod:InactiveMod);
        string dst=Local(modEnabled?InactiveMod:ActiveMod);
        if(!IsDebugMod(src) || File.Exists(dst))
            throw new IOException(T("Файлы мода изменились. Откройте лаунчер заново.",
                "Mod files changed. Reopen the launcher.","ファイルが変更されました。再起動してください。"));
        File.Move(src,dst);
        modEnabled=debugMenu.Checked;
    }
    readonly ComboBox ui = new ComboBox();
    static readonly string[] Codes = {"en","ru","ja"};
    readonly System.Collections.Generic.List<Action> translations = new System.Collections.Generic.List<Action>();
    int locale;
    string T(string russian,string english,string japanese) {
        return locale==1 ? russian : locale==2 ? japanese : english;
    }
    void Translate(Control control,string russian,string english,string japanese) {
        translations.Add(delegate { control.Text=T(russian,english,japanese); });
    }
    static int PreferredLanguage(string[] args) {
        string code=CultureInfo.CurrentUICulture.TwoLetterISOLanguageName;
        if(File.Exists(Local("Launcher.lang"))) code=File.ReadAllText(Local("Launcher.lang")).Trim();
        if(args.Length==1 && Codes.Contains(args[0].TrimStart('-'))) code=args[0].TrimStart('-');
        return Math.Max(0,Array.IndexOf(Codes,code));
    }
    void ApplyLanguage() {
        EndCapture();
        locale=ui.SelectedIndex;
        foreach(var update in translations) update();
        int level=difficulty.SelectedIndex;
        difficulty.Items.Clear();
        difficulty.Items.AddRange(T("Легко|Норма|Трудно|Безумие","Easy|Normal|Hard|Lunatic","易しい|普通|難しい|ルナティック").Split('|'));
        difficulty.SelectedIndex=level;
    }
    readonly Color ink = Color.FromArgb(33,39,66), accent = Color.FromArgb(114,45,95);
    byte[] config, original;
    int selected = -1, capture = -1;

    static string Local(string name) { return Path.Combine(Root,name); }
    string ConfigPath { get { return Local(selected==0 ? "ru075.ini" : "config.ini"); } }

    static byte[] Defaults() {
        using(var s=Assembly.GetExecutingAssembly().GetManifestResourceStream("defaults"))
        using(var r=new BinaryReader(s)) return r.ReadBytes(90);
    }
    static byte[] ReadConfig(string path) {
        byte[] b=File.Exists(path) ? File.ReadAllBytes(path) : Defaults();
        if(b.Length!=90 || b[86]>3 || b[88]>100 || b[89]>100 ||
           Flags.Any(i=>b[i]>1)) throw new InvalidDataException(Path.GetFileName(path));
        return b;
    }
    static void WriteConfig(string path,byte[] b) {
        string tmp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
        try {
            File.WriteAllBytes(tmp,b);
            if(File.Exists(path)) File.Replace(tmp,path,null);
            else File.Move(tmp,path);
        } finally { if(File.Exists(tmp)) File.Delete(tmp); }
    }
    C Place<C>(C c,int x,int y,int w,int h) where C:Control {
        c.SetBounds(x,y,w,h);
        Controls.Add(c);
        return c;
    }
    Label Caption(string text,int x,int y,int width,bool bold=false) {
        var label=new Label {Text=text,TextAlign=ContentAlignment.MiddleLeft};
        if(bold) { label.Font=new Font(Font,FontStyle.Bold); label.ForeColor=accent; }
        return Place(label,x,y,width,26);
    }
    Button ActionButton(string text,int x,int y,int w,int h,Action action,bool primary=false) {
        var b=new Button {Text=text,FlatStyle=FlatStyle.Flat,BackColor=primary?accent:Color.White,
            ForeColor=primary?Color.White:ink,Cursor=Cursors.Hand};
        b.FlatAppearance.BorderColor=primary?accent:Color.FromArgb(202,204,217);
        b.Click+=delegate { try { action(); } catch(Exception e) { Error(e); } };
        return Place(b,x,y,w,h);
    }
    void Error(Exception e) { MessageBox.Show(this,e.Message,Text,MessageBoxButtons.OK,MessageBoxIcon.Error); }

    protected override void OnPaintBackground(PaintEventArgs e) {
        base.OnPaintBackground(e);
        using(var brush=new SolidBrush(ink))
            e.Graphics.FillRectangle(brush,0,0,ClientSize.Width,ClientSize.Height*70/(modFound?584:548));
    }

    internal Settings(int language) {
        SuspendLayout();
        Font=new Font("Segoe UI",10);
        AutoScaleDimensions=new SizeF(96,96);
        AutoScaleMode=AutoScaleMode.Dpi;
        modEnabled=IsDebugMod(Local(ActiveMod));
        modFound=modEnabled || IsDebugMod(Local(InactiveMod));
        int extra=modFound?36:0;
        ClientSize=new Size(658,548+extra);
        Text="Touhou 7.5  ·  Immaterial and Missing Power";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        FormBorderStyle=FormBorderStyle.FixedSingle;
        StartPosition=FormStartPosition.CenterScreen;
        MaximizeBox=false;
        BackColor=Color.FromArgb(246,246,251);
        ForeColor=ink;
        var heading=Caption("",22,21,128,true);
        Translate(heading,"Язык игры","Game language","ゲームの言語");
        heading.BackColor=ink;
        heading.ForeColor=Color.White;
        var interfaceLabel=Caption("",338,21,151,true);
        Translate(interfaceLabel,"Язык лаунчера","Launcher language","ランチャーの言語");
        interfaceLabel.BackColor=ink;
        interfaceLabel.ForeColor=Color.White;
        ui.DropDownStyle=ComboBoxStyle.DropDownList;
        ui.Items.AddRange(new[]{"English","Русский","日本語"});
        Place(ui,490,21,143,28);
        languages.DropDownStyle=ComboBoxStyle.DropDownList;
        languages.Items.AddRange(new object[]{"Русский","日本語"});
        if(new[]{"th075e.exe","th075e.dll","th075e.dat"}.All(n=>File.Exists(Local(n))))
            languages.Items.Add("English");
        Place(languages,151,21,143,28);
        profile.ForeColor=ink;
        profile.Font=new Font(Font.FontFamily,8);
        profile.TextAlign=ContentAlignment.MiddleRight;
        Place(profile,140,501+extra,174,26);

        Translate(Caption("",22,88,119,true),"Сложность","Difficulty","難易度");
        difficulty.DropDownStyle=ComboBoxStyle.DropDownList;
        Place(difficulty,143,88,151,28);
        Translate(Caption("",22,131,256,true),"Изображение","Display","画面");
        string[] names={"Полный экран","16-битный цвет","Масштабировать текстуры",
            "Упростить фон","Пропускать каждый второй кадр","Таймер уязвимости"};
        string[] en={"Fullscreen","16-bit color","Resize textures","Simple backgrounds",
                  "Half frame rate","Show juggle meter"};
        string[] ja={"フルスクリーン","16ビットカラー","テクスチャのリサイズ","背景を簡易にする","描画周期を半分にする","受け身不能ゲージ表示"};
        for(int i=0;i<6;i++) {
            options[i]=Place(new CheckBox(),24,164+i*30,286,26);
            Translate(options[i],names[i],en[i],ja[i]);
        }
        Translate(Caption("",22,355,256,true),"Звук","Audio","音声");
        for(int i=0;i<2;i++) {
            Translate(Caption("",22,392+39*i,80),i==0?"Музыка":"Эффекты",i==0?"Music":"Effects",i==0?"音楽":"効果音");
            var v=volume[i]=Place(new TrackBar {Maximum=100,TickStyle=TickStyle.None,
                AutoSize=false,LargeChange=10},100,393+i*39,158,30);
            var value=Caption("",260,392+i*39,55);
            v.ValueChanged+=delegate { value.Text=v.Value+"%"; };
            value.Text="0%";
        }
        Place(new Label {BackColor=Color.FromArgb(221,222,233)},316,94,1,365);
        Translate(Caption("",338,88,90,true),"Клавиши","Keyboard","キー");
        Translate(Caption("",452,88,86,true),"Игрок 1","Player 1","1P");
        Translate(Caption("",555,88,86,true),"Игрок 2","Player 2","2P");
        string[] actions={"Влево","Вправо","Вверх","Вниз","A · Удар","B · Нога","C · Выстрел","D · Дух","Пауза"};
        string[] jp={"左","右","上","下","A · 拳","B · 蹴","C · 射","D · 霊","一時停止"};
        for(int row=0;row<9;row++) {
            Translate(Caption("",338,125+row*34,96),actions[row],ScanNames[row],jp[row]);
            for(int player=0;player<2;player++) {
                int slot=row+player*9;
                keys[slot]=ActionButton("",435+player*103,123+row*34,95,30,delegate {
                    EndCapture();
                    capture=slot;
                    keys[slot].Text=T("Нажмите…","Press key…","キー入力…");
                    keys[slot].BackColor=Color.FromArgb(255,230,184);
                });
                keys[slot].LostFocus+=delegate { if(capture==slot) EndCapture(); };
            }
        }
        var native=ActionButton("",338,435,295,31,
                     NativeConfig);
        Translate(native,"Настройки через config.exe…","Open config.exe…","config.exe を開く…");
        native.Enabled=File.Exists(Local("config.exe"));
        if(modFound) {
            Place(debugMenu,24,474,610,32);
            debugMenu.Checked=modEnabled;
            debugMenu.Enabled=!(File.Exists(Local(ActiveMod)) && File.Exists(Local(InactiveMod)));
            if(debugMenu.Enabled)
                Translate(debugMenu,"Меню отладки (IaMP-debug, F12)","Debug menu (IaMP-debug, F12)","デバッグメニュー (IaMP-debug, F12)");
            else
                Translate(debugMenu,"Конфликт файлов d3d8.dll и IaMP-debug","Conflicting d3d8.dll and IaMP-debug files","d3d8.dll と IaMP-debug が競合しています");
        }
        Place(new Label {BackColor=Color.FromArgb(221,222,233)},0,482+extra,658,1);
        var reset=ActionButton("",22,495+extra,116,38,delegate {
            config=Defaults(); Render();
        });
        var save=ActionButton("",322,495+extra,130,38,delegate { SaveConfig(); ApplyMod(); Close(); });
        var play=ActionButton("",463,495+extra,170,38,delegate {
            var info=GameStart();
            SaveConfig();
            ApplyMod();
            using(Process.Start(info)) {}
            Close();
        },true);
        Translate(reset,"Сбросить","Reset","初期設定");
        Translate(save,"Сохранить","Save","保存");
        Translate(play,"Играть","Play","ゲーム開始");
        ui.SelectedIndex=language;
        ApplyLanguage();
        ui.SelectedIndexChanged+=delegate {
            ApplyLanguage();
            try { WriteConfig(Local("Launcher.lang"),System.Text.Encoding.ASCII.GetBytes(Codes[locale])); }
            catch(Exception e) { Error(e); }
        };
        AcceptButton=play;
        languages.SelectedIndexChanged+=delegate {
            int next=languages.SelectedIndex;
            if(next==selected) return;
            try {
                if(selected>=0 && (selected==0)!=(next==0) && !ConfirmChanges()) {
                    languages.SelectedIndex=selected;
                    return;
                }
                SelectGame(next);
            } catch(Exception e) { languages.SelectedIndex=selected; Error(e); }
        };
        FormClosing+=delegate(object sender,FormClosingEventArgs e) {
            try { if(selected>=0 && !ConfirmChanges(true)) e.Cancel=true; }
            catch(Exception err) { Error(err); e.Cancel=true; }
        };
        SelectGame(0);
        languages.SelectedIndex=0;
        ResumeLayout(true);
    }

    void SelectGame(int index) {
        if(selected<0 || (selected==0)!=(index==0)) {
            string path=Local(index==0?"ru075.ini":"config.ini");
            original=ReadConfig(path);
            config=(byte[])original.Clone();
            Render();
        }
        selected=index;
        profile.Text=Games[index]+"    /    "+Path.GetFileName(ConfigPath);
    }
    ProcessStartInfo GameStart() {
        string exe=Local(Games[selected]);
        foreach(string name in new[]{"th075.exe","th075.dat","th075b.dat",Games[selected]})
            if(!File.Exists(Local(name))) throw new FileNotFoundException(name);
        return new ProcessStartInfo(exe) {WorkingDirectory=Root,UseShellExecute=false};
    }
    void Render() {
        difficulty.SelectedIndex=config[86];
        for(int i=0;i<6;i++) options[i].Checked=(config[Flags[i]]!=0)^(i==3 || i==4);
        for(int i=0;i<2;i++) volume[i].Value=config[88+i];
        for(int i=0;i<18;i++) keys[i].Text=KeyText(i);
    }
    void Collect() {
        config[86]=(byte)difficulty.SelectedIndex;
        for(int i=0;i<6;i++) config[Flags[i]]=(byte)((options[i].Checked^(i==3 || i==4))?1:0);
        for(int i=0;i<2;i++) config[88+i]=(byte)volume[i].Value;
    }
    void SaveConfig() {
        Collect();
        if(File.Exists(ConfigPath) && original.SequenceEqual(config)) return;
        if(!original.SequenceEqual(ReadConfig(ConfigPath)))
            throw new IOException(T("Настройки изменились. Откройте лаунчер заново.","Settings changed. Reopen the launcher.","設定が変更されました。再起動してください。"));
        WriteConfig(ConfigPath,config);
        original=(byte[])config.Clone();
    }
    bool ConfirmChanges(bool closing=false) {
        Collect();
        bool pendingMod=closing && modFound && debugMenu.Checked!=modEnabled;
        if(!pendingMod && config.SequenceEqual(original)) return true;
        string question=pendingMod
            ? T("Сохранить изменения, включая меню отладки?","Save changes including the debug menu?","デバッグメニューを含む変更を保存しますか？")
            : T("Сохранить изменения в ","Save changes to ","変更を保存しますか？ ")+Path.GetFileName(ConfigPath)+"?";
        var answer=MessageBox.Show(this,question,Text,MessageBoxButtons.YesNoCancel,MessageBoxIcon.Question);
        if(answer==DialogResult.Yes) {
            SaveConfig();
            if(pendingMod) ApplyMod();
        }
        return answer!=DialogResult.Cancel;
    }


    static int Offset(int slot) { return 40*(slot/9)+4*(1+slot%9); }
    [System.Runtime.InteropServices.DllImport("user32.dll",CharSet=System.Runtime.InteropServices.CharSet.Unicode)]
    static extern int GetKeyNameText(int key,System.Text.StringBuilder text,int length);
    string KeyText(int slot) {
        int id=BitConverter.ToInt32(config,40*(slot/9)), scan=BitConverter.ToInt32(config,Offset(slot));
        if(id!=255) return "Pad "+(id+1)+" / "+scan;
        switch(scan) {
            case 203: return "←";
            case 205: return "→";
            case 200: return "↑";
            case 208: return "↓";
        }
        var name=new System.Text.StringBuilder(80);
        if(GetKeyNameText(((scan&127)<<16)|((scan&128)<<17),name,name.Capacity)>0) return name.ToString();
        return "#"+scan;
    }
    void EndCapture() {
        if(capture<0) return;
        keys[capture].BackColor=Color.White;
        keys[capture].Text=KeyText(capture);
        capture=-1;
    }
    protected override bool ProcessCmdKey(ref Message msg,Keys keyData) {
        if(capture<0) return base.ProcessCmdKey(ref msg,keyData);
        int bits=unchecked((int)msg.LParam.ToInt64());
        int scan=((bits>>16)&127)|((bits>>17)&128);
        if((keyData&Keys.KeyCode)==Keys.F4 && (keyData&Keys.Alt)!=0)
            return base.ProcessCmdKey(ref msg,keyData);
        if(scan!=0 && (bits&(1<<30))==0) {
            int slot=capture;
            EndCapture();
            if(BitConverter.ToInt32(config,40*(slot/9))!=255) {
                MessageBox.Show(this,T("Выберите клавиатуру в config.exe.","Choose the keyboard in config.exe.","config.exe でキーボードを選んでください。"));
                return true;
            }
            // Swap assignments within a player, allowing a key to be rebound in one click.
            int first=slot/9*9;
            for(int j=first;j<first+9;j++)
                if(BitConverter.ToInt32(config,Offset(j))==scan)
                    Array.Copy(config,Offset(slot),config,Offset(j),4);
            BitConverter.GetBytes(scan).CopyTo(config,Offset(slot));
            for(int i=first;i<first+9;i++) keys[i].Text=KeyText(i);
        }
        return true;
    }
    // config.exe always edits config.ini beside itself. Give it a private
    // working copy so Cancel and Russian controls cannot alter the JP profile.
    void NativeConfig() {
        Collect();
        string dir=Path.Combine(Path.GetTempPath(),"IaMP-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        string exe=Path.Combine(dir,"config.exe"), ini=Path.Combine(dir,"config.ini");
        try {
            File.Copy(Local("config.exe"),exe);
            File.WriteAllBytes(ini,config);
            using(var child=Process.Start(new ProcessStartInfo(exe) {WorkingDirectory=dir,UseShellExecute=false}))
                child.WaitForExit();
            config=ReadConfig(ini);
            Render();
        } finally {
            File.Delete(exe);
            File.Delete(ini);
            Directory.Delete(dir);
        }
    }

    [STAThread]
    static int Main(string[] args) {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        try {
            using(var form=new Settings(PreferredLanguage(args))) Application.Run(form);
            return 0;
        } catch(Exception e) {
            MessageBox.Show(e.Message,"IaMP-ru",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
    }
}
