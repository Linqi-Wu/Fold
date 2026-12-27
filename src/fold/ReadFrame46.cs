// Read a single in-memory BGRA frame. No screen, window, network or file access.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.IO;
using System.Web.Script.Serialization;
using Windows.Storage.Streams;
using Windows.Foundation;
using Windows.Media.Ocr;
using Windows.Graphics.Imaging;
using Windows.Globalization;

internal static class ReadFrame46 {
    static int Main(string[] args) {
        try {
            Console.OutputEncoding = new UTF8Encoding(false);
            using (var input = new BinaryReader(Console.OpenStandardInput())) {
                int w=input.ReadInt32(), h=input.ReadInt32();
                if (w<=0 || h<=0 || w>OcrEngine.MaxImageDimension || h>OcrEngine.MaxImageDimension ||
                    (long)w*h>8800000) return 2;
                var data=input.ReadBytes(w*h*4);
                if (data.Length!=w*h*4) return 3;
                for (int i=0;i<data.Length;i+=4) {
                    byte red=data[i]; data[i]=data[i+2]; data[i+2]=red;
                }
                var found=OcrEngine.AvailableRecognizerLanguages;
                var lang=found.FirstOrDefault(l=>l.LanguageTag.StartsWith(args[0],StringComparison.OrdinalIgnoreCase));
                var engine=lang==null?OcrEngine.TryCreateFromUserProfileLanguages():OcrEngine.TryCreateFromLanguage(lang);
                if (engine==null) return 4;
                using (var bitmap=new SoftwareBitmap(BitmapPixelFormat.Bgra8,w,h,BitmapAlphaMode.Ignore)) {
                    using (var writer=new DataWriter()) {
                        writer.WriteBytes(data);
                        bitmap.CopyFromBuffer(writer.DetachBuffer());
                    }
                    var pending=engine.RecognizeAsync(bitmap);
                    while(pending.Status==AsyncStatus.Started) System.Threading.Thread.Sleep(8);
                    var result=pending.GetResults();
                    var lines=new List<object>();
                    foreach (var line in result.Lines.Take(260)) {
                        if(line.Words.Count==0 || line.Text.Length>240) continue;
                        var boxes=line.Words.Select(i=>i.BoundingRect);
                        int x=(int)(boxes.Min(r=>r.X)*1000/w), y=(int)(boxes.Min(r=>r.Y)*1000/h);
                        int u=(int)(boxes.Max(r=>r.X+r.Width)*1000/w), v=(int)(boxes.Max(r=>r.Y+r.Height)*1000/h);
                        lines.Add(new object[]{line.Text,x,y,u,v});
                    }
                    Console.Write(new JavaScriptSerializer().Serialize(lines));
                }
            }
            return 0;
        } catch { return 5; }
    }
}
