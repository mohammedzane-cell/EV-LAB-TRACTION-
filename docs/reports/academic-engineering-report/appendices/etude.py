"""Depuis la racine du dépôt, PYTHONPATH=src, Python 3.12 avec requirements.txt."""
from pathlib import Path
from dataclasses import replace
import numpy as np
import matplotlib.pyplot as plt
from evlab.core import session,circuit,identification as ident,drive,losses,inverter as inv,foc,induction as im,winding as wd,thermal,vehicle,battery,forward,optimise,sweep
from evlab.io import loaders,cycles,femm_model as fm
base=Path(__file__).resolve().parents[1]
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'axes.axisbelow':True,'grid.color':'#e4ebf2','axes.edgecolor':'#90a3b4','text.color':'#142d48','axes.prop_cycle':plt.cycler(color=['#0055ae','#c45621','#008378','#7a579f']),'legend.frameon':False,'legend.fontsize':8,'pdf.fonttype':42})
def init(n=1,h=2.9,rows=1):
 fig,a=plt.subplots(rows,n,figsize=(7.45,h),layout='constrained',squeeze=False)
 return a.ravel()
def chart(a,x,ys,xl,yl,names=()):
 for y in ys:a.plot(x,y,lw=1.45)
 a.set(xlabel=xl,ylabel=yl)
 if names:a.legend(names,loc='best')
def save(k):
 for ext in ('pdf','png'):plt.savefig(base/'figures'/(k+'.'+ext),dpi=270)
 plt.close()
m=session.td5_ex1()
b=loaders.load_bench_tests('data/bench_tests_demo.csv')
r=ident.TestRecords(b.dc,b.winding_temperature_k,b.no_load,b.locked,2,230.,50.)
u=loaders.load_load_points('data/load_points_demo.csv')
comp=ident.compare_methods(r,'both',u.points,is_demo=True)
m2=comp.published
print('Effectif',len(u.points),comp.classical.motor,m2,ident.run_identification(r,method='exact').motor)
print('fit',str(comp.fit)[:1000])
v=np.array([x.v_phase for x in b.no_load])
y=np.array([x.p_total-3*m2.r1*x.i_line**2 for x in b.no_load])
a,c=init(2)
a.scatter(v**2/1000,y);a.plot([0,70],np.polyval(np.polyfit(v**2/1000,y,1),[0,70]),lw=1)
a.set(xlabel='Carré de la tension simple (10³ V²)',ylabel='Puissance corrigée (W)')
g=np.linspace(1,0,500)
chart(c,1500*(1-g),[circuit.torque(x,g) for x in (m,comp.classical.motor,m2)],'Vitesse (tr/min)','Couple interne (N·m)',['TD5','Classique','Ajusté'])
save('banc')
a,c=init(2)
g=np.linspace(1,-1,601)
for ax,fun,label in [(a,circuit.torque,'Couple (N·m)'),(c,circuit.stator_current,'Courant efficace (A)')]:
 chart(ax,1500*(1-g),[np.abs(fun(m,g)) if ax==c else fun(m,g)],'Vitesse (tr/min)',label)
 ax.axvline(1500,ls=':',color='grey')
save('gamma')
env=drive.envelope(m,drive.demo_settings());st=losses.LossSettings()
ts,ws=losses.default_grid(m,env,st,80,60)
mapp=losses.efficiency_map(m,ts,ws,env.settings,st,envelope=env)
i,j=np.unravel_index(np.nanargmax(mapp.eta),mapp.eta.shape)
print('map',ts[i],ws[j],{k:round(v[i,j],6) for k,v in vars(mapp).items() if isinstance(v,np.ndarray) and v.ndim==2 and v.dtype==float})
print('env',env.base_speed,env.end_constant_power,env.omega[-1],env.torque[0],max(env.power),np.unique(env.binding,return_counts=True))
a,c=init(2)
for ax,yy,label in [(a,[env.torque,env.torque_breakdown],'Couple (N·m)'),(c,[env.power/1000],'Puissance (kW)')]:
 chart(ax,env.omega,yy,'Vitesse (rad/s)',label,['Admissible','Décrochage'] if ax==a else [])
 ax.axvline(env.base_speed,color='gray',ls=':')
save('env')
a,=init()
z=a.contourf(ws,ts,mapp.eta*100,levels=np.linspace(0,100,26),cmap='viridis')
a.scatter([ws[j]],[ts[i]],c='white',edgecolor='black');a.set(xlabel='Vitesse (rad/s)',ylabel='Couple arbre (N·m)')
plt.colorbar(z,label='Rendement (%)');save('eta')
p=inv.demo_inverter()
a,c=init(2)
for ax,mode in zip((a,c),('spwm','svpwm')):
 pp=replace(p,modulation=mode)
 x=inv.switching_period(pp,180,np.pi/9)
 print(mode,x.edges*1e6,x.mean_phase_v,inv.losses(pp,15,180,.85))
 for idx,y in enumerate([*x.upper_gates.T,x.phase_v[:,0]/600]):
  ax.stairs(y.astype(float)-1.5*idx,x.edges*1e6,baseline=None,lw=1.4)
 ax.set(yticks=[.5,-1,-2.5,-4.5],yticklabels=['A','B','C','vₐ/U'],xlabel='Temps (µs)',title=mode.upper())
print('durees',inv.svpwm(180*np.sqrt(2)*np.cos(np.pi/9),180*np.sqrt(2)*np.sin(np.pi/9),600,.0001))
save('pwm')
a,c=init(2)
for pitch in (9,7):
 w=wd.Winding(36,4,3,pitch);y=wd.analytical_spectrum(w)
 print(pitch,[wd.winding_factor(w,k) for k in [1,5,7]],[y[k] for k in [5,7]])
 a.plot(np.arange(36),wd.slot_conductors(w,'A',10),drawstyle='steps-mid',label='y = '+str(pitch))
 c.bar(np.arange(3,26,2)+(.27 if pitch==9 else -.27),[y[k]*100 for k in range(3,26,2)],width=.54)
a.legend();a.set(xlabel='Indice d’encoche (base 0)',ylabel='Conducteurs signés, A');c.set(xlabel='Rang électrique',ylabel='FMM relative (%)')
save('pas')
a,c=init(2)
for f in fm.cached_runs():
 x=fm.load_cache(f);z=x.frames[0];cmp,ref=fm.analytic_fields(x)
 sp=np.abs(np.fft.rfft(z.b_r))*2/len(z.theta)
 print('FEM',x.case.current,cmp,sp[[2,34,38]],np.rad2deg(z.theta[119]),z.b_r[119],max(abs(z.b_r)))
 a.plot(np.degrees(z.theta),z.b_r,label=f'{x.case.current:.2f} A',lw=.9)
 c.plot(np.arange(1,81),sp[1:81],lw=1.1)
a.legend();a.set(xlabel='Angle mécanique (°)',ylabel='Induction radiale (T)',xlim=(0,180));c.set(xlabel='Ordre mécanique',ylabel='Amplitude crête (T)')
save('champ')
car=vehicle.demo_quadricycle();pack=battery.demo_pack()
t=np.arange(61.);cy=vehicle.Cycle(t,np.interp(t,[0,10,40,60],[0,16,16,0]),'rampe',True)
a,c=init(2)
a.plot(t,cy.v,color='gray',ls='--',label='Cible')
for mode in ('5 A','50 A','140 °C','52 °C'):
 batt=replace(pack,cell=replace(pack.cell,i_discharge_max=5)) if mode=='5 A' else pack
 rr=forward.simulate_forward(cy,car,m,env,mapp,batt,.8,motor_initial_c=140 if mode=='140 °C' else None,pack_thermal=forward.PackThermal(initial_c=52) if mode=='52 °C' else None)
 print(mode,rr.drive.summary,rr.speed_error_rms,rr.battery.soc[-1],rr.drive.balance)
 a.plot(t,rr.achieved.v,label=mode);c.plot(rr.drive.t,rr.drive.p_battery/1000)
a.set(xlabel='Temps (s)',ylabel='Vitesse (m/s)');a.legend(ncol=2);c.set(xlabel='Temps (s)',ylabel='Puissance aux bornes (kW)')
save('route')
a,c=init(2)
for ax,poww in zip((a,c),[200,400]):
 r=thermal.simulate(thermal.demo_thermal(),np.full(3600,poww),np.full(3600,300))
 print('temp',r.t_w[-1]-273.15,r.t_s[-1]-273.15,thermal.steady_state(thermal.demo_thermal(),poww,300))
 chart(ax,r.t/60,[r.t_w-273.15,r.t_s-273.15],'Temps (min)','Température (°C)',['Cuivre','Bâti'])
 ax.set_title(f'Cuivre à {poww} W')
save('chaleur')
problem=optimise.Problem(m2,drive.demo_settings(),st,car,cycles.load_cycle('data/cycle_demo.csv'),thermal.demo_thermal())
rows=sweep.run_sweep(problem,sweep.SweepSettings('gear_ratio',3,7,9)).points
a,c=init(2)
for ax,key,lab in [(a,'wh_per_km','Consommation (Wh/km)'),(c,'t_0_50','Temps 0–50 km/h (s)')]:
 for row in rows:
  ax.scatter(row.design.gear_ratio,getattr(row,key),color='#0055ae' if row.feasible else '#c45621',marker='o' if row.feasible else 'x')
 ax.set(xlabel='Réduction G',ylabel=lab)
for row in rows:print(row)
save('etude')
