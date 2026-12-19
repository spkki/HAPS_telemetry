import math,urllib.request,pathlib
def xy(lon,lat):
 return (lon+180)/360*131072,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)*65536
x,y=xy(10.43131,55.36789)
if __name__=='__main__':
 for i in range(int(x-.91),int(x+.91)+1):
  for j in range(int(y-.85),int(y+.85)+1):
   p=pathlib.Path(f'{i}-{j}.png')
   if not p.exists():
    req=urllib.request.Request(f'https://tile.openstreetmap.org/17/{i}/{j}.png',headers={'User-Agent':'HAPS student telemetry report/1.0'})
    p.write_bytes(urllib.request.urlopen(req,timeout=10).read())
    print(p,p.stat().st_size)
