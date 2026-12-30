from pathlib import Path
exec((Path(__file__).with_name('etude.py')).read_text().split('m=session.')[0])
cfg=foc.Settings(im.Machine(session.td5_ex1()))
for name,params in [('charge',dict(mode='load')),('inversion',dict(mode='reverse')),('rapide',dict(speed_rpm=2400))]:
 d=foc.simulate(replace(cfg,**params)).data
 t=d['t_s']
 print(name,t[np.flatnonzero(d['weakening'])[:1]],d['rpm'][np.flatnonzero(d['weakening'])[:1]],d['rotor_Wb'][-1],min(d['dc_W']))
 a,b,c,e=init(2,4.6,2)
 for ax,cols,label,nm in [(a,['rpm','ref_rpm'],'Vitesse (tr/min)',['Machine','Consigne']),(b,['torque_Nm','load_Nm'],'Couple (N·m)',['Interne','Charge']),(c,['rotor_Wb','estimate_Wb'],'Flux (Wb)',['État','Estimé']),(e,['dc_W'],'Puissance CC (W)',[])]:
  chart(ax,t,[d[k] for k in cols],'Temps (s)',label,nm)
  if len(cols)>1:ax.lines[-1].set_linestyle('--')
  if name=='charge' and ax in (a,b):ax.set_xlim(.76,1.22);ax.set_ylim(*((987,1013) if ax==a else (-2,17)))
 save(name)
 if name=='charge':
  a,b,c,e=init(2,4.4,2)
  for ax,keys,ylabel,names in [(a,['ia_A','ib_A','ic_A'],'Courant (A)',['a','b','c']),(b,['vd_V','vq_V'],'Tension (V)',['d','q']),(c,['iq_A','iq_ref_A'],'Courant (A)',['q','q demandé']),(e,['id_A','id_ref_A'],'Courant (A)',['d','d demandé'])]:
   j=(t>=.785)&(t<=.845)
   chart(ax,t[j]*1000,[d[k][j] for k in keys],'Temps (ms)',ylabel,names)
   if ax in (c,e):ax.lines[-1].set_linestyle('--')
  save('dq')
  j=8300
  print('830ms',{k:round(d[k][j],5) for k in ['id_A','iq_A','rotor_Wb','torque_Nm','estimate_rad','rotor_rad']})
  a,b=init(2,3.2)
  for ax,ang,names in [(a,d['estimate_rad'][j],('α','β')),(b,0,('d','q'))]:
   ax.grid(False);ax.set_aspect('equal');ax.axis('off')
   for k,label in enumerate(names):
    x,y=np.exp(1j*np.pi*k/2).real,np.exp(1j*np.pi*k/2).imag
    ax.plot([-.97*x,.97*x],[-.97*y,.97*y],c='#bbcad8');ax.text(x,y,label)
   for z,col,n in [(complex(d['id_A'][j],d['iq_A'][j])/10,'#0055ae','i'),(d['rotor_Wb'][j]*np.exp(1j*(d['rotor_rad'][j]-d['estimate_rad'][j]))/1.5,'#c45621','ψ')]:
    z*=np.exp(1j*ang)
    ax.annotate('',(z.real,z.imag),(0,0),arrowprops=dict(arrowstyle='->',lw=2,color=col))
    ax.text(z.real,z.imag+.055,n,color=col,fontsize=12)
   ax.set(xlim=(-1.12,1.12),ylim=(-1.12,1.12))
  save('reperes')
