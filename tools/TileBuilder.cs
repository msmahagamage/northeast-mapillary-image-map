using System;
using System.IO;
using System.IO.Compression;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

// Static MVT encoding for the existing research snapshot; no sampling or clustering.
public class TileBuilder {
 const int Extent=65536,Size=2048;
 static string[] States={"CT","MA","ME","NH","NJ","NY","PA","RI","VT"};
 static string Assets,Overview;static double WX0,WY0,WX1,WY1;
 static Dictionary<string,byte[]> Masks=new Dictionary<string,byte[]>();
 static StreamWriter Manifest;static long EncodedImages=0,EncodedSequences=0,SkippedLines=0;static int Tiles=0;
 static void V(Stream s,ulong n){while(n>127){s.WriteByte((byte)((n&127)|128));n>>=7;}s.WriteByte((byte)n);}
 static void Field(Stream s,int field,byte[] b){V(s,(ulong)((field<<3)|2));V(s,(ulong)b.Length);s.Write(b,0,b.Length);}
 static void Str(Stream s,int field,string text){Field(s,field,Encoding.UTF8.GetBytes(text));}
 static uint ZZ(int n){return (uint)((n<<1)^(n>>31));}
 class Layer {
  public string Name;public string[] Keys;public long Count=0;
  MemoryStream Features=new MemoryStream(),Values=new MemoryStream();
  Dictionary<string,uint> ValueIds=new Dictionary<string,uint>();Dictionary<int,uint> NumberIds=new Dictionary<int,uint>();uint NextValue=0;byte[] PointBuffer=new byte[96];
  public Layer(string name,string[] keys){Name=name;Keys=keys;}
  public uint S(string value){uint index;if(ValueIds.TryGetValue(value,out index))return index;index=NextValue++;ValueIds.Add(value,index);using(var b=new MemoryStream()){Str(b,1,value);Field(Values,4,b.ToArray());}return index;}
  public uint N(int value){uint index;if(NumberIds.TryGetValue(value,out index))return index;index=NextValue++;NumberIds.Add(value,index);byte[] b=new byte[12];int at=0;b[at++]=32;Put(b,ref at,(uint)value);Values.WriteByte(34);V(Values,(ulong)at);Values.Write(b,0,at);return index;}
  static void Put(byte[] b,ref int at,uint n){while(n>127){b[at++]=(byte)((n&127)|128);n>>=7;}b[at++]=(byte)n;}
  public void AddPoint(ulong id,int x,int y,int day,int pano,string state){
   string sid=id.ToString(CultureInfo.InvariantCulture);uint imageIndex=NextValue++;
   Values.WriteByte(34);V(Values,(ulong)(sid.Length+2));Values.WriteByte(10);Values.WriteByte((byte)sid.Length);for(int i=0;i<sid.Length;i++)Values.WriteByte((byte)sid[i]);
   uint pi=N(pano),di=N(day),si=S(state);byte[] b=PointBuffer;int at=0;b[at++]=18;int tagsAt=at++;b[at++]=0;Put(b,ref at,imageIndex);b[at++]=1;Put(b,ref at,pi);b[at++]=2;Put(b,ref at,di);b[at++]=3;Put(b,ref at,si);b[tagsAt]=(byte)(at-tagsAt-1);
   b[at++]=24;b[at++]=1;b[at++]=34;int geometryAt=at++;b[at++]=9;Put(b,ref at,(uint)(x*2));Put(b,ref at,(uint)(y*2));b[geometryAt]=(byte)(at-geometryAt-1);
   Features.WriteByte(18);V(Features,(ulong)at);Features.Write(b,0,at);Count++;
  }
  public void Add(int type,uint[] tags,byte[] geometry){using(var f=new MemoryStream()){using(var t=new MemoryStream()){foreach(uint v in tags)V(t,v);Field(f,2,t.ToArray());}V(f,24);V(f,(ulong)type);Field(f,4,geometry);Field(Features,2,f.ToArray());}Count++;}
  public byte[] Serialize(){using(var l=new MemoryStream()){Str(l,1,Name);foreach(var k in Keys)Str(l,3,k);V(l,40);V(l,Extent);V(l,120);V(l,2);Features.Position=0;Features.CopyTo(l);Values.Position=0;Values.CopyTo(l);using(var tile=new MemoryStream()){Field(tile,3,l.ToArray());return tile.ToArray();}}}
 }
 static void Save(Layer layer,uint code){
  if(layer.Count==0)return;int x=(int)(code>>14),y=(int)(code&16383);string path=Path.Combine(Assets,"tiles",layer.Name,"14",x.ToString(),y+".pbf.gz");Directory.CreateDirectory(Path.GetDirectoryName(path));
  byte[] raw=layer.Serialize();using(var file=File.Create(path))using(var zip=new GZipStream(file,CompressionLevel.Fastest)){zip.Write(raw,0,raw.Length);}
  Manifest.WriteLine(layer.Name+","+code+","+layer.Count+","+new FileInfo(path).Length);Tiles++;
 }
 static void Points(string input,long start=0,long end=long.MaxValue){
  Console.WriteLine("[START] Encoding every individual image location");
  Layer layer=null;uint current=0;byte[] buffer=new byte[20*500000];
  using(var file=File.OpenRead(input)){file.Position=start*20;long stop=end==long.MaxValue?file.Length:Math.Min(file.Length,end*20);
   while(file.Position<stop){int want=(int)Math.Min(buffer.Length,stop-file.Position),got=0;while(got<want){int n=file.Read(buffer,got,want-got);if(n==0)throw new Exception("Truncated image input");got+=n;}if(want%20!=0)throw new Exception("Invalid image input size");
    for(int offset=0;offset<want;offset+=20){uint code=BitConverter.ToUInt32(buffer,offset);if(layer==null||code!=current){if(layer!=null){if(code<current)throw new Exception("Unsorted image input");Save(layer,current);}current=code;layer=new Layer("images",new[]{"image_id","p","d","s"});}
     ulong id=BitConverter.ToUInt64(buffer,offset+4);int x=BitConverter.ToUInt16(buffer,offset+12),y=BitConverter.ToUInt16(buffer,offset+14),d=BitConverter.ToUInt16(buffer,offset+16),p=buffer[offset+18],s=buffer[offset+19];
     layer.AddPoint(id,x,y,d,p,States[s]);EncodedImages++;
    }
    if(EncodedImages%5000000==0)Console.WriteLine("[IMAGES] "+EncodedImages.ToString("N0")+" encoded; "+Tiles+" tiles");
   }
  }if(layer!=null)Save(layer,current);Console.WriteLine("[FINISHED] "+EncodedImages+" image IDs encoded");
 }
 static double MX(double lon){return (lon+180)/360;}
 static double MY(double lat){return (1-Math.Log(Math.Tan(Math.PI/4+lat*Math.PI/360))/Math.PI)/2;}
 static uint U(BinaryReader r,bool little){var b=r.ReadBytes(4);if(!little)Array.Reverse(b);return BitConverter.ToUInt32(b,0);}
 static double D(BinaryReader r,bool little){var b=r.ReadBytes(8);if(!little)Array.Reverse(b);return BitConverter.ToDouble(b,0);}
 static void ReadGeometry(BinaryReader r,List<List<double[]>> paths){
  bool little=r.ReadByte()==1;uint raw=U(r,little);bool z=(raw&0x80000000)!=0,m=(raw&0x40000000)!=0;uint t=raw&0x0fffffff;int dim=2+(z?1:0)+(m?1:0);if((raw&0x20000000)!=0)U(r,little);
  if(t>=3000){dim=4;t-=3000;}else if(t>=2000){dim=3;t-=2000;}else if(t>=1000){dim=3;t-=1000;}
  if(t==2){uint n=U(r,little);var path=new List<double[]>((int)n);for(int i=0;i<n;i++){double x=D(r,little),y=D(r,little);for(int j=2;j<dim;j++)D(r,little);path.Add(new[]{x,y});}paths.Add(path);}
  else if(t==5||t==7){uint n=U(r,little);for(int i=0;i<n;i++)ReadGeometry(r,paths);}
  else if(t==1){for(int j=0;j<dim;j++)D(r,little);}
  else throw new Exception("Expected line WKB, received type "+t);
 }
 static byte[][] MaskSet(int state,int day,int pano){
  string year=new DateTime(1970,1,1).AddDays(day).Year.ToString();string s=States[state],p=pano.ToString();
  string[] keys={"all/all/"+p,"all/"+year+"/"+p,s+"/all/"+p,s+"/"+year+"/"+p};var result=new byte[4][];
  for(int i=0;i<4;i++){if(!Masks.TryGetValue(keys[i],out result[i])){result[i]=new byte[(Size*Size+7)/8];Masks.Add(keys[i],result[i]);}}return result;
 }
 static void Plot(byte[][] masks,int x0,int y0,int x1,int y1){
  // Source geometry is within the region; clamp subpixel border rounding.
  x0=Math.Max(0,Math.Min(Size-1,x0));x1=Math.Max(0,Math.Min(Size-1,x1));y0=Math.Max(0,Math.Min(Size-1,y0));y1=Math.Max(0,Math.Min(Size-1,y1));
  int dx=Math.Abs(x1-x0),sx=x0<x1?1:-1,dy=-Math.Abs(y1-y0),sy=y0<y1?1:-1,err=dx+dy;
  while(true){int i=y0*Size+x0;byte bit=(byte)(1<<(i&7));foreach(var mask in masks)mask[i>>3]|=bit;if(x0==x1&&y0==y1)break;int e=2*err;if(e>=dy){err+=dy;x0+=sx;}if(e<=dx){err+=dx;y0+=sy;}}
 }
 static byte[] LineBytes(List<List<double[]>> paths,uint code,byte[][] masks){
  int tx=(int)(code>>14),ty=(int)(code&16383),cursorX=0,cursorY=0;
  using(var g=new MemoryStream()){
   foreach(var path in paths){var coords=new List<int[]>();int lastX=int.MinValue,lastY=int.MinValue,ox=0,oy=0;bool first=true;
    foreach(var point in path){double wx=MX(point[0]),wy=MY(point[1]);int x=(int)Math.Round((wx*16384-tx)*Extent),y=(int)Math.Round((wy*16384-ty)*Extent);
     int px=(int)Math.Round((wx-WX0)/(WX1-WX0)*(Size-1)),py=(int)Math.Round((wy-WY0)/(WY1-WY0)*(Size-1));if(!first)Plot(masks,ox,oy,px,py);ox=px;oy=py;first=false;
     if(x!=lastX||y!=lastY){coords.Add(new[]{x,y});lastX=x;lastY=y;}
    }
    if(coords.Count<2)continue;V(g,9);V(g,ZZ(coords[0][0]-cursorX));V(g,ZZ(coords[0][1]-cursorY));cursorX=coords[0][0];cursorY=coords[0][1];V(g,(ulong)(((coords.Count-1)<<3)|2));
    for(int i=1;i<coords.Count;i++){V(g,ZZ(coords[i][0]-cursorX));V(g,ZZ(coords[i][1]-cursorY));cursorX=coords[i][0];cursorY=coords[i][1];}
   }return g.ToArray();
  }
 }
 static void Sequences(string input){
  Console.WriteLine("[START] Encoding retained sequence lines and overview");Layer layer=null;uint current=0;long read=0;
  using(var r=new BinaryReader(File.OpenRead(input))){while(r.BaseStream.Position<r.BaseStream.Length){uint code=r.ReadUInt32();int day=r.ReadUInt16(),pano=r.ReadByte(),state=r.ReadByte(),flag=r.ReadByte();string id=Encoding.UTF8.GetString(r.ReadBytes(r.ReadByte()));int size=r.ReadInt32();byte[] wkb=r.ReadBytes(size);if(wkb.Length!=size)throw new Exception("Truncated sequence WKB");
    if(layer==null||code!=current){if(layer!=null){if(code<current)throw new Exception("Unsorted sequence input");Save(layer,current);}current=code;layer=new Layer("sequences",new[]{"sequence_id","d","p","s","long_step"});}
    var paths=new List<List<double[]>>();using(var reader=new BinaryReader(new MemoryStream(wkb)))ReadGeometry(reader,paths);byte[] geometry=LineBytes(paths,code,MaskSet(state,day,pano));
    if(geometry.Length>0){layer.Add(2,new uint[]{0,layer.S(id),1,layer.N(day),2,layer.N(pano),3,layer.S(States[state]),4,layer.N(flag)},geometry);EncodedSequences++;}else SkippedLines++;
    read++;if(read%100000==0)Console.WriteLine("[SEQUENCES] "+read.ToString("N0")+" state fragments processed");
  }}if(layer!=null)Save(layer,current);
  Console.WriteLine("[START] Saving "+Masks.Count+" overview layers");byte[] pixels=new byte[Size*Size*4];var keys=new List<string>();
  foreach(var entry in Masks){var mask=entry.Value;for(int i=0;i<Size*Size;i++){int at=i*4;pixels[at]=196;pixels[at+1]=47;pixels[at+2]=116;pixels[at+3]=(byte)((mask[i>>3]&(1<<(i&7)))!=0?220:0);}
   using(var bitmap=new Bitmap(Size,Size,PixelFormat.Format32bppArgb)){var bits=bitmap.LockBits(new Rectangle(0,0,Size,Size),ImageLockMode.WriteOnly,PixelFormat.Format32bppArgb);Marshal.Copy(pixels,0,bits.Scan0,pixels.Length);bitmap.UnlockBits(bits);string path=Path.Combine(Overview,entry.Key.Replace('/',Path.DirectorySeparatorChar)+".png");Directory.CreateDirectory(Path.GetDirectoryName(path));bitmap.Save(path,ImageFormat.Png);}keys.Add(entry.Key);
  }File.WriteAllLines(Path.Combine(Overview,"keys.txt"),keys);Console.WriteLine("[FINISHED] "+EncodedSequences+" sequence features; "+SkippedLines+" subpixel features; "+Masks.Count+" overviews");
 }
 public static int Main(string[] args){try{
  if(args[0]=="points"){
   Assets=args[2];using(Manifest=new StreamWriter(args[3])){Manifest.WriteLine("layer,tile_code,features,bytes");Points(args[1],long.Parse(args[4]),long.Parse(args[5]));}
   File.WriteAllText(args[3]+".json","{\"image_count\":"+EncodedImages+",\"tiles\":"+Tiles+"}");return 0;
  }
  if(args[0]=="sequences"){
   Assets=args[2];Overview=args[3];Directory.CreateDirectory(Overview);var ci=CultureInfo.InvariantCulture;
   WX0=MX(double.Parse(args[4],ci));WY1=MY(double.Parse(args[5],ci));WX1=MX(double.Parse(args[6],ci));WY0=MY(double.Parse(args[7],ci));
   using(Manifest=new StreamWriter(Path.Combine(Assets,"sequence_tile_counts.csv"))){Manifest.WriteLine("layer,tile_code,features,bytes");Sequences(args[1]);}
   File.WriteAllText(Path.Combine(Assets,"sequence_encoding_complete.json"),"{\"sequence_features\":"+EncodedSequences+",\"subpixel_sequence_features\":"+SkippedLines+",\"tiles\":"+Tiles+"}");return 0;
  }
  Assets=args[2];Overview=args[3];Directory.CreateDirectory(Assets);Directory.CreateDirectory(Overview);
  var c=CultureInfo.InvariantCulture;WX0=MX(double.Parse(args[4],c));WY1=MY(double.Parse(args[5],c));WX1=MX(double.Parse(args[6],c));WY0=MY(double.Parse(args[7],c));
  using(Manifest=new StreamWriter(Path.Combine(Assets,"tile_counts.csv"))){Manifest.WriteLine("layer,tile_code,features,bytes");Points(args[0]);while(!File.Exists(args[1])){Console.WriteLine("[WAITING] Sequence input is still being prepared");System.Threading.Thread.Sleep(10000);}Sequences(args[1]);}
  File.WriteAllText(Path.Combine(Assets,"encoding_complete.json"),"{\"image_count\":"+EncodedImages+",\"sequence_features\":"+EncodedSequences+",\"subpixel_sequence_features\":"+SkippedLines+",\"tiles\":"+Tiles+"}");return 0;
 }catch(Exception error){Console.Error.WriteLine(error.ToString());return 1;}}
}
