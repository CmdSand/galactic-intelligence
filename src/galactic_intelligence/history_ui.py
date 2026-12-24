"""Tkinter history workspace, composed into the accepted v0.1 viewer."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from .history import compare, metrics

class HistoryView:
    def __init__(self,app,frame):
        from .app import BG,PANEL,TEXT,MUTED,ACCENT
        self.app=app; self.frame=frame; self.BG=BG; self.PANEL=PANEL; self.TEXT=TEXT; self.MUTED=MUTED; self.ACCENT=ACCENT
        self.rows=[]; self.campaigns={}; self.labels={}; self.points=[]
        bar=ttk.Frame(frame);bar.pack(fill='x',pady=(0,5))
        ttk.Label(bar,text='Campaign:').pack(side='left'); self.campaign=ttk.Combobox(bar,state='readonly',width=48);self.campaign.pack(side='left',padx=6);self.campaign.bind('<<ComboboxSelected>>',lambda _:self.refresh_choices())
        ttk.Button(bar,text='Open selected later checkpoint',command=self.open_selected).pack(side='right')
        self.count=ttk.Label(bar,text='',foreground=MUTED);self.count.pack(side='right',padx=8)
        sel=ttk.Frame(frame);sel.pack(fill='x',pady=4)
        ttk.Label(sel,text='Earlier:').pack(side='left');self.before=ttk.Combobox(sel,state='readonly',width=40);self.before.pack(side='left',padx=5)
        ttk.Label(sel,text='Later:').pack(side='left');self.after=ttk.Combobox(sel,state='readonly',width=40);self.after.pack(side='left',padx=5)
        ttk.Button(sel,text='Compare',command=self.update_comparison).pack(side='left',padx=4)
        self.before.bind('<<ComboboxSelected>>',lambda _:self.update_comparison());self.after.bind('<<ComboboxSelected>>',lambda _:self.update_comparison())
        self.message=ttk.Label(frame,text='Import two saves from the same campaign to compare.',foreground=MUTED,wraplength=1050);self.message.pack(fill='x',pady=4)
        self.kpi=ttk.Frame(frame);self.kpi.pack(fill='x',pady=3);self.values={}
        for i,(key,title) in enumerate((('cash','PERSONAL CASH Δ'),('accounts','STATION CASH Δ'),('combined','COMBINED CASH Δ'),('rate','COMBINED CASH / H'))):
            box=tk.Frame(self.kpi,bg=PANEL,padx=12,pady=7);box.grid(row=0,column=i,sticky='nsew',padx=3);self.kpi.columnconfigure(i,weight=1)
            tk.Label(box,text=title,bg=PANEL,fg=MUTED,font=('Segoe UI',9)).pack(anchor='w');v=tk.Label(box,text='—',bg=PANEL,fg=ACCENT,font=('Segoe UI',17,'bold'));v.pack(anchor='w');self.values[key]=v
        self.tabs=ttk.Notebook(frame);self.tabs.pack(fill='both',expand=True,pady=(7,0)); self.trees={}
        chart=ttk.Frame(self.tabs,padding=8);self.tabs.add(chart,text='Trends')
        controls=ttk.Frame(chart);controls.pack(fill='x');ttk.Label(controls,text='Metric:').pack(side='left')
        self.metric=ttk.Combobox(controls,state='readonly',width=32,values=['Personal treasury','Station accounts','Combined cash','Owned ship components','Owned stations','Failed-order flags','Faction ship components','Faction stations','Station ware stock']);self.metric.current(2);self.metric.pack(side='left',padx=6);self.metric.bind('<<ComboboxSelected>>',lambda _:self.metric_changed())
        self.subject=ttk.Combobox(controls,state='disabled',width=28);self.subject.pack(side='left',padx=4);self.subject.bind('<<ComboboxSelected>>',lambda _:self.metric_changed(False))
        self.ware=ttk.Combobox(controls,state='disabled',width=24);self.ware.pack(side='left',padx=4);self.ware.bind('<<ComboboxSelected>>',lambda _:self.draw())
        self.zoom_axis=tk.BooleanVar(value=False);ttk.Checkbutton(chart,text='Zoom Y-axis to observed values',variable=self.zoom_axis,command=self.draw).pack(anchor='w');self.chart_hover=ttk.Label(chart,text='Hover a point to inspect its value.',foreground=MUTED);self.chart_hover.pack(anchor='w');self.chart_points=[]
        self.canvas=tk.Canvas(chart,background=PANEL,highlightthickness=0,height=240);self.canvas.pack(fill='both',expand=True,pady=6);self.canvas.bind('<Configure>',lambda _:self.draw());self.canvas.bind('<Motion>',self.hover);self.canvas.bind('<Leave>',lambda _:self.chart_hover.configure(text='Hover a point to inspect its value.'))
        ttk.Label(chart,text='Sampled checkpoints only. Lines connect observed snapshots; not continuous measurements. Same-time variants are shown separately.',foreground=MUTED,wraplength=1000).pack(anchor='w')
        specs={'stations':('Station accounts',('ID','Station','State','Before Cr','After Cr','Change Cr'),(85,330,120,115,115,115)), 'wares':('Ware & setting changes',('Station ID','Ware','Stock before','Stock after','Δ stock','Buy before','Buy after','Sell before','Sell after'),(90,170,105,105,90,105,105,105,105)), 'fleet':('Fleet changes',('ID','Ship / macro','State','Commander before','Commander after','Group before','Group after'),(85,300,145,135,135,110,110)), 'factions':('Faction changes',('Faction','Ships before','Ships after','Δ ships','Stations before','Stations after','Δ stations'),(210,115,115,95,125,125,95))}
        for key,(name,cols,widths) in specs.items():
            f=ttk.Frame(self.tabs,padding=6);self.tabs.add(f,text=name);self.trees[key]=app.make_tree(f,cols,widths,10)
        self.refresh()
    def refresh(self,focus_id=None):
        if self.app.history is None:return
        self.rows=self.app.history.list(); groups={}
        for r in self.rows: groups[r['campaign']]=r
        previous=self.campaigns.get(self.campaign.get()); self.campaigns={f"{r['name']} · {guid[:12]}":guid for guid,r in groups.items()}
        self.campaign['values']=list(self.campaigns)
        focus=next((r for r in self.rows if r['id']==focus_id),None)
        guid=focus['campaign'] if focus else previous
        labels=list(self.campaigns); target=next((label for label,v in self.campaigns.items() if v==guid),labels[-1] if labels else '')
        self.campaign.set(target);self.refresh_choices()
    def refresh_choices(self,focus_id=None):
        from .app import duration
        guid=self.campaigns.get(self.campaign.get());rows=[r for r in self.rows if r['campaign']==guid]
        self.labels={f"#{r['id']} · {duration(r['game_time'])} · {r['name']}":r['id'] for r in rows}
        labels=list(self.labels);self.before['values']=labels;self.after['values']=labels
        later=next((l for l,i in self.labels.items() if i==focus_id),labels[-1] if labels else '')
        idx=labels.index(later) if later else 0
        self.after.set(later); self.before.set(labels[idx-1] if idx>0 else '')
        self.count.configure(text=f'{len(rows)} checkpoint(s)')
        self.points=[self.app.history.get(r['id']) for r in rows];self.metric_changed();self.update_comparison()
    def open_selected(self):
        i=self.labels.get(self.after.get())
        if i is not None and not self.app.loading:self.app.render(self.app.history.get(i),f'Archived checkpoint #{i}')
    def update_comparison(self):
        from .app import clear,ware,faction_name,SHIP_NAMES
        for t in self.trees.values():clear(t)
        for v in self.values.values():v.configure(text='—')
        i,j=self.labels.get(self.before.get()),self.labels.get(self.after.get())
        if i is None or j is None:self.message.configure(text='Select two different checkpoints from this campaign.');return
        try:d=compare(self.app.history.get(i),self.app.history.get(j))
        except ValueError as e:self.message.configure(text=str(e));return
        self.message.configure(text=f"{d['hours']:.3f} game hours · ships Δ {d['delta']['ships']:+,} · stations Δ {d['delta']['stations']:+,} · failed flags Δ {d['delta']['failed']:+,}. Cash movement, not profit; reloads may branch history. {'Short interval: rate may be volatile.' if d['hours']<1 else ''}")
        for k in ('cash','accounts','combined','rate'):
            n=d['cash_per_hour'] if k=='rate' else d['delta'][k];self.values[k].configure(text=f'{n/1e6:+.2f}m Cr',fg=self.ACCENT if n>=0 else '#ef9d91')
        for key,t in self.trees.items():
            for row in d[key]:
                row=list(row)
                if key=='wares':row[1]=ware(row[1])
                if key=='factions':row[0]=faction_name(row[0])
                if key=='fleet':row[1]=self.app.references.get('ships',{}).get(row[1],SHIP_NAMES.get(row[1],row[1]))
                t.insert('','end',values=tuple('—' if v is None else f'{v:,}' if type(v) is int else v for v in row))
    def metric_changed(self,reset=True):
        from .app import ware
        m=self.metric.get();old=self.subject.get()
        if m.startswith('Faction'):
            options=sorted({f for s in self.points for f in s['faction_component_counts']});self.subject.configure(state='readonly',values=options);self.subject.set(old if old in options else 'xenon' if 'xenon' in options else options[0] if options else '');self.ware.configure(state='disabled',values=[]);self.ware.set('')
        elif m=='Station ware stock':
            options=sorted({r['code'] for s in self.points for r in s['player_stations']});self.subject.configure(state='readonly',values=options);self.subject.set(old if old in options else options[0] if options else '')
            ws=sorted({w for s in self.points for r in s['player_stations'] if r['code']==self.subject.get() for w in r['cargo']});self.ware.configure(state='readonly',values=ws);self.ware.set(self.ware.get() if self.ware.get() in ws else 'ore' if 'ore' in ws else ws[0] if ws else '')
        else:
            self.subject.configure(state='disabled',values=[]);self.subject.set('');self.ware.configure(state='disabled',values=[]);self.ware.set('')
        self.draw()
    def hover(self,e):
        from .app import duration
        if not self.chart_points:return
        x,y,t,v=min(self.chart_points,key=lambda p:(p[0]-e.x)**2+(p[1]-e.y)**2)
        if (x-e.x)**2+(y-e.y)**2<=225:self.chart_hover.configure(text=f'{duration(t)} · {v:,} · sampled checkpoint')
        else:self.chart_hover.configure(text='Hover a point to inspect its value.')
    def draw(self):
        from .app import duration
        c=self.canvas;c.delete('all');self.chart_points=[];w=max(300,c.winfo_width());h=max(180,c.winfo_height());m=self.metric.get();keys={'Personal treasury':'cash','Station accounts':'accounts','Combined cash':'combined','Owned ship components':'ships','Owned stations':'stations','Failed-order flags':'failed'}; pts=[]
        for s in self.points:
            if m in keys:v=metrics(s)[keys[m]]
            elif m.startswith('Faction'):
                f=s['faction_component_counts'].get(self.subject.get(),{});v=f.get('station',0) if m=='Faction stations' else sum(f.get('ship_'+k,0) for k in ('s','m','l','xl'))
            else:
                r=next((r for r in s['player_stations'] if r['code']==self.subject.get()),None);v=r['cargo'].get(self.ware.get(),0) if r is not None and self.ware.get() else None
            if v is not None:pts.append((s['game_seconds'],v))
        if not pts:c.create_text(w/2,h/2,text='No data for this selection',fill=self.MUTED);return
        left,right,top,bottom=90,w-30,24,h-35;lo=0;hi=max(1,max(v for _,v in pts))*1.1
        if self.zoom_axis.get():
            low=min(v for _,v in pts);high=max(v for _,v in pts);pad=max(1,(high-low)*.1);lo=max(0,low-pad);hi=max(lo+1,high+pad)
        t0,t1=pts[0][0],pts[-1][0];span=max(1,t1-t0)
        for i in range(5):
            v=lo+(hi-lo)*i/4;y=bottom-(bottom-top)*i/4;c.create_line(left,y,right,y,fill='#304459');c.create_text(left-8,y,text=f'{v/1e6:.1f}m' if hi>=1e6 else f'{v:,.0f}',fill=self.MUTED,anchor='e')
        coords=[(left+(right-left)*(t-t0)/span,bottom-(bottom-top)*(v-lo)/(hi-lo)) for t,v in pts]
        self.chart_points=[(x,y,t,v) for (x,y),(t,v) in zip(coords,pts)]
        # Same-time variants have points but no artificial vertical trend line.
        for i in range(1,len(coords)):
            if pts[i][0]>pts[i-1][0] and (i<2 or pts[i-1][0]!=pts[i-2][0]) and (i+1==len(pts) or pts[i][0]!=pts[i+1][0]):c.create_line(*coords[i-1],*coords[i],fill=self.ACCENT,width=2)
        for i,(x,y) in enumerate(coords):
            c.create_oval(x-4,y-4,x+4,y+4,fill=self.ACCENT,outline='');
            if i==0 or i==len(coords)-1 and x-coords[0][0]>90 or 0<i<len(coords)-1 and x-coords[i-1][0]>100 and coords[-1][0]-x>100:c.create_text(x,y-10,text=f'{pts[i][1]/1e6:.2f}m' if hi>=1e6 else f'{pts[i][1]:,}',fill=self.TEXT,anchor='e' if i==len(coords)-1 and i>0 else 'w')
        c.create_text(left,bottom+15,text=duration(t0),anchor='w',fill=self.MUTED)
        if t1!=t0:c.create_text(right,bottom+15,text=duration(t1),anchor='e',fill=self.MUTED)
