using System;
using System.IO;

// Build the shell icon from the user's 32x32 indexed ICO. Keeping the original
// palette indices outside the corner lets the game supply the entire background.
static class IconBuilder {
    static readonly string[] R = {
        "######..",
        "#######.",
        "##...##.",
        "##...##.",
        "#######.",
        "######..",
        "##.###..",
        "##..###.",
        "##...###",
        "##....##"
    };
    const int Palette=22+40, Pixels=Palette+256*4, Mask=Pixels+32*32;
    static void Pixel(byte[] icon,int x,int y,int index) {
        int row=31-y;
        icon[Pixels+32*row+x]=(byte)index;
        icon[Mask+4*row+x/8]&=(byte)~(128>>(x%8));
    }
    static void Main(string[] args) {
        byte[] icon=File.ReadAllBytes(args[0]);
        if(icon.Length!=Mask+128) throw new InvalidDataException();
        byte[] tones={255,230,204,178};
        for(int i=0;i<tones.Length;i++) {
            int index=8+i;
            if(Array.IndexOf(icon,(byte)index,Pixels,1024)>=0) throw new InvalidDataException("Palette slot in use");
            int p=Palette+4*index;
            icon[p]=255;
            icon[p+1]=icon[p+2]=tones[i];
        }
        // Bold stems, a cool vertical gradient and a one-pixel drop shadow.
        for(int shadow=1;shadow>=0;shadow--)
            for(int y=0;y<R.Length;y++)
                for(int x=0;x<R[y].Length;x++)
                    if(R[y][x]=='#')
                        Pixel(icon,22+x+shadow,20+y+shadow,shadow==1?0:8+(y<2?0:y<5?1:y<8?2:3));
        File.WriteAllBytes(args[1],icon);
    }
}
