import math
import os,json,csv
from datetime import datetime
from pathlib import Path
import numpy as np
os.chdir(Path(__file__).parent)
rows=list(map(json.loads,open('../telemetry.jsonl')))
start=datetime.fromisoformat(rows[0]['recorded_at'])
def time(r):return (datetime.fromisoformat(r['recorded_at'])-start).total_seconds()
def save(name,cols,data):
 with open(name+'.csv','w') as f:
  w=csv.writer(f);w.writerow(cols.split());w.writerows(data)
groups={s:[r for r in rows if r['sensor']==s] for s in dict.fromkeys(r['sensor'] for r in rows)}
times={s:np.array(list(map(time,v))) for s,v in groups.items()}
stats=[]
for s,t in times.items():
 d=np.diff(t)
 stats.append([s,len(t),1/d.mean(),d.min(),d.max(),np.percentile(abs(d-1),95)*1000])
 print(s,len(t),np.round(stats[-1][2:],4))
save('timing','stream count Hz min_s max_s p95_absolute_deviation_from_1s_ms',stats)
p,c,h=['bme280_'+k for k in ('pressure','temperature','humidity')]
def stamps(s):return [tuple(r['header']['stamp'].values()) for r in groups[s]]
assert stamps(p)==stamps(c)==stamps(h) and len(set(stamps(p)))==len(times[p])
def values(s):return np.array([next(iter(r['data'].values())) for r in groups[s]])
b=times[p];T=values(c)-273.15;H=values(h)*100;P=values(p)/100
save('bme280','pressure_elapsed_s temperature_elapsed_s humidity_elapsed_s degC RH_percent hPa',zip(b,times[c],times[h],T,H,P))
u=times['imu']
def axes(k):return np.array([[r['data'][k][a] for r in groups['imu']] for a in 'xyz'])
a=axes('linear_acceleration');w=axes('angular_velocity')
A,W=[np.linalg.norm(v,axis=0) for v in (a,w)]
save('imu','elapsed_s ax ay az wx wy wz norm_m_s2 norm_rad_s',zip(u,*a,*w,A,W))
print(set(stamps('imu')),len(set(str(r['data']['orientation']) for r in groups['imu'])))
g=times['gps']
status,lat,lon,z=np.array([[r['data'][k] for r in groups['gps']] for k in ('status','latitude','longitude','altitude')],float)
ok=(status>=0)&np.isfinite(lat+lon)
edges=np.flatnonzero(np.diff(ok))+1
runs=np.split(np.arange(len(g)),edges)
print([(int(ok[r[0]]),r[0],len(r)) for r in runs])
save('gps','elapsed_s status latitude longitude altitude_m',zip(g,status,*[np.where(ok,v.astype(object),None) for v in (lat,lon,z)]))
save('gps_segments','fix first_s last_s messages',[(int(ok[r[0]]),g[r[0]],g[r[-1]],len(r)) for r in runs])
stats=[]
for name,v in zip('degC RH_percent hPa acceleration_m_s2 rotation_rad_s GPS_altitude_m'.split(),[T,H,P,A,W,z[ok]]):
 assert np.isfinite(v).all()
 stats.append([name,len(v),v.mean(),v.std(),v.min(),np.median(v),v.max(),v[:60].mean(),v[-60:].mean()])
 print(name,np.round(stats[-1][2:],4))
save('summary','quantity count mean population_SD min median max first60samples_mean last60samples_mean',stats)
print(u[A.argmax()],u[W.argmax()],g[ok][np.nanargmin(z[ok])])
for r in runs:
 if len(r)>30:
  m=(u>=g[r[0]])&(u<=g[r[-1]])
  print(r[0],np.median(W[m]),A[m].std())
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from tiles import xy,x,y
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#ccd4da','text.color':'#152b44','axes.labelcolor':'#152b44','font.size':10,'pdf.fonttype':42})
blue,green,red='#1758aa','#00796b','#be481d'
pdf=PdfPages('figures.pdf')
def output(name):
 plt.savefig(name+'.png',dpi=300)
 plt.savefig(name+'.pdf')
 pdf.savefig()
 plt.close()
def panels(title,subtitle,labels):
 f,axs=plt.subplots(len(labels),1,figsize=(8,6),sharex=True)
 f.subplots_adjust(left=.1,right=.97,top=.81,bottom=.1,hspace=.52)
 f.text(.05,.93,title,fontsize=17,weight='bold')
 f.text(.05,.88,subtitle)
 for ax,label in zip(axs,labels):
  ax.set_title(label,loc='left',fontsize=10,weight='bold')
  ax.grid(alpha=.22);ax.set_axisbelow(True)
  ax.set_xticks(np.arange(0,601,60));ax.set_xlim(0,600)
 axs[-1].set_xlabel('Elapsed time (s)')
 return axs
axs=panels('System timing and GPS availability','17 December 2026    /    Start 15:59:29 UTC    /    2,971 messages',['GPS status','GPS message interval (s)','IMU and BME280 message intervals (s)'])
for r in runs:
 axs[0].axvspan(g[r[0]],g[r[-1]+1] if r[-1]+1<len(g) else g[-1]+1,color=green if ok[r[0]] else red,lw=0)
axs[0].set_yticks([])
axs[0].text(395,.45,'Fix',color='white');axs[0].text(65,.45,'No fix',color='white',fontsize=8)
for s,color in zip(['gps','imu',p,c,h],[blue,blue,green,red,'#8050a0']):
 t=times[s];axs[1 if s=='gps' else 2].plot(t[1:],np.diff(t),color=color,lw=.75,label=s.split('_')[-1])
axs[2].legend(ncol=4,fontsize=8,loc='upper center')
output('01_system')
axs=panels('BME280 environmental measurements','594 matched sets    /    Each set shares one sensor timestamp',['Temperature (°C)','Relative humidity (%)','Pressure (hPa)'])
for ax,v,color in zip(axs,[T,H,P],[red,green,blue]):ax.plot(b,v,color=color,lw=1.4)
output('02_bme280')
axs=panels('IMU motion measurements','Three-axis vector magnitudes    /    594 samples    /    Gravity included',['Acceleration (m/s²)','Angular speed (rad/s)'])
axs[0].axhline(9.82,color='gray',ls='--',label='Driver gravity reference (9.82 m/s²)')
axs[0].legend(fontsize=8,loc='lower left')
for ax,v,color in zip(axs,[A,W],[blue,red]):
 ax.plot(u,v,color=color,lw=.9);ax.scatter(u[v.argmax()],v.max(),color=color)
output('03_imu')
axs=panels('GPS fix availability and altitude','408 of 595 messages had a fix    /    Shading marks no-fix periods',['Fixes in each 30 s interval (%)','Reported altitude (m)'])
bins=np.arange(0,601,30)
axs[0].bar(bins[:-1]+15,100*np.histogram(g[ok],bins)[0]/np.histogram(g,bins)[0],28,color=green)
for r in runs:
 if not ok[r[0]]:axs[1].axvspan(g[r[0]],g[r[-1]+1],color=red,alpha=.14,lw=0)
axs[1].plot(g,z,'.-',ms=3,color=blue,lw=.9)
output('04_gps')
f,ax=plt.subplots(figsize=(8,8))
f.subplots_adjust(top=.89,bottom=.09,left=.05,right=.95)
f.text(.06,.946,'GPS positions  /  Odense, Denmark',fontsize=17,weight='bold')
f.text(.06,.906,'Blue line: 335 consecutive fixes (246–580 s)      •      Orange dots: other fixes')
for tile in Path('.').glob('69*-*.png'):
 i,j=map(int,tile.stem.split('-'))
 ax.imshow(plt.imread(tile),extent=(i,i+1,j+1,j),alpha=.85)
X,Y=np.array([xy(lo,la) for lo,la in zip(lon,lat)]).T
main=max(runs,key=len)
rest=ok.copy();rest[main]=False
ax.scatter(X[rest],Y[rest],s=20,c=red,edgecolor='white',linewidth=.45)
for color,width in [('white',4),(blue,1.9)]:ax.plot(X[main],Y[main],color=color,lw=width,zorder=3)
for idx,marker,label in [(0,'o','First fix'),(-1,'s','Last fix')]:
 ax.scatter(X[idx],Y[idx],s=85,marker=marker,color='#19243c',edgecolor='white',zorder=4,label=label)
ax.legend(loc='upper right',framealpha=1)
ax.set(xlim=(x-.91,x+.91),ylim=(y+.85,y-.85));ax.axis('off')
ax.plot([x-.83,x-.83+50/(40075017*math.cos(math.radians(55.368))/131072)],[y+.77]*2,color='black',lw=3)
ax.text(x-.83,y+.73,'50 m',bbox=dict(fc='white',ec='none'))
f.text(.06,.05,'North up    /    Map © OpenStreetMap contributors    •    openstreetmap.org/copyright',fontsize=9)
output('05_map')
pdf.close()
