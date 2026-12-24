"""Command dashboard: local geographic anchors, historical overlays and incident evidence."""
import math,tkinter as tk
from tkinter import ttk
import tkinter.font as tkfont
from collections import Counter
from .command import layout,overlay,incidents,rates
from .reference import sector_name
from .adviser import previous_checkpoint
from .history import metrics

COLORS={'player':'#287d6b','xenon':'#843e4c','terran':'#536b9b','argon':'#365e88','boron':'#32727c','teladi':'#827443','paranid':'#6e568f','holyorder':'#835d91','split':'#a55e43','freesplit':'#92633e','antigone':'#447b91'}
class CommandView:
    def __init__(self,app,frame):
        self.app=app;self.frame=frame;self.s=None;self.map_snapshot=None;self.zoom=1.;self.pan=[0.,0.];self.selected=None;self.nodes={};self.rows={};self.ref_recipes=[]
        top=ttk.Frame(frame);top.pack(fill='x');ttk.Label(top,text='Galactic Command',font=('Segoe UI',20,'bold')).pack(side='left');ttk.Button(top,text='Import game reference…',command=lambda:app.adviser_view.import_refs()).pack(side='right')
        self.tabs=ttk.Notebook(frame);self.tabs.pack(fill='both',expand=True,pady=8)
        m=ttk.Frame(self.tabs,padding=6);self.tabs.add(m,text='Galaxy map');bar=ttk.Frame(m);bar.pack(fill='x')
        self.checkpoint=ttk.Combobox(bar,state='readonly',width=26);self.checkpoint.pack(side='left');self.checkpoint.bind('<<ComboboxSelected>>',lambda _:self.choose_checkpoint())
        self.mode=ttk.Combobox(bar,state='readonly',values=('Territory','Player infrastructure','Combat hulls','Xenon hulls','Market buy excess'),width=22);self.mode.current(0);self.mode.pack(side='left',padx=5);self.mode.bind('<<ComboboxSelected>>',lambda _:self.draw())
        self.full=tk.BooleanVar();ttk.Checkbutton(bar,text='Full save (spoilers)',variable=self.full,command=self.scope_changed).pack(side='left',padx=3)
        tools=ttk.Frame(m);tools.pack(fill='x',pady=(4,0));ttk.Button(tools,text='Faction legend',command=self.show_legend).pack(side='left');ttk.Button(tools,text='Inspect sector',command=self.inspect_sector).pack(side='left',padx=5);ttk.Button(tools,text='Fit',command=self.fit).pack(side='right');ttk.Button(tools,text='+',command=lambda:self.scale(1.3)).pack(side='right');ttk.Button(tools,text='−',command=lambda:self.scale(1/1.3)).pack(side='right')
        bar=ttk.Frame(m);bar.pack(fill='x',pady=3);self.market_row=ttk.Frame(bar);ttk.Label(self.market_row,text='Market ware:').pack(side='left');self.ware=ttk.Combobox(self.market_row,state='readonly',width=28);self.ware.pack(side='left',padx=5);self.ware.bind('<<ComboboxSelected>>',lambda _:self.draw());self.mapnote=ttk.Label(bar,text='Import game reference for map positions.',wraplength=580);self.mapnote.pack(side='left',fill='x',expand=True)
        search=ttk.Frame(m);search.pack(fill='x');ttk.Label(search,text='Find sector:').pack(side='left');self.find_sector=ttk.Combobox(search,width=42,state='readonly');self.find_sector.pack(side='left',padx=4);self.find_sector.bind('<<ComboboxSelected>>',lambda _:self.jump_sector());self.hover_label=ttk.Label(search,text='',foreground='#9bb1c7');self.hover_label.pack(side='left',padx=8);self.legend=ttk.Label(m,text='Territory colours • gold border: contested • green dot: player station',foreground='#9bb1c7');self.legend.pack(anchor='w',pady=(0,4));self.canvas=tk.Canvas(m,bg='#0a1421',highlightthickness=0);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda _:self.draw());self.canvas.bind('<MouseWheel>',lambda e:self.scale(1.18 if e.delta>0 else 1/1.18,e.x,e.y));self.canvas.bind('<Button-4>',lambda e:self.scale(1.18,e.x,e.y));self.canvas.bind('<Button-5>',lambda e:self.scale(1/1.18,e.x,e.y));self.canvas.bind('<ButtonPress-1>',self.press);self.canvas.bind('<B1-Motion>',self.drag);self.canvas.bind('<ButtonRelease-1>',self.release);self.canvas.bind('<Motion>',self.hover_sector);self.canvas.bind('<Leave>',lambda _:self.hover_label.configure(text=''))
        self.sync_market_controls()
        self.detail=ttk.Label(m,text='Select a sector. Drag to pan; scroll to zoom.',wraplength=1050);self.detail.pack(fill='x',pady=5)
        inc=ttk.Frame(self.tabs,padding=6);self.tabs.add(inc,text='Incident centre');self.inc_note=ttk.Label(inc,wraplength=1050);self.inc_note.pack(fill='x',pady=6);self.it=app.make_tree(inc,('Asset ID','Ship','Last sector','Commander','Observation'),(90,180,210,100,350));self.it.bind('<<TreeviewSelect>>',self.inc_detail);self.inc_evidence=ttk.Label(inc,wraplength=1050);self.inc_evidence.pack(fill='x',pady=6)
        prod=ttk.Frame(self.tabs,padding=6);self.tabs.add(prod,text='Production planner');self.recipe_note=ttk.Label(prod,wraplength=1050);self.recipe_note.pack(fill='x',pady=6);bar=ttk.Frame(prod);bar.pack(fill='x');ttk.Label(bar,text='Recipe:').pack(side='left');self.recipe=ttk.Combobox(bar,state='readonly',width=49);self.recipe.pack(side='left',padx=5);self.recipe.bind('<<ComboboxSelected>>',lambda _:self.calculate());ttk.Label(bar,text='Modules:').pack(side='left');self.modules=tk.StringVar(value='1');ttk.Entry(bar,textvariable=self.modules,width=7).pack(side='left',padx=5);ttk.Button(bar,text='Calculate',command=self.calculate).pack(side='left');self.output=ttk.Label(prod,font=('Segoe UI',14,'bold'),wraplength=1000);self.output.pack(fill='x',pady=12);self.pt=app.make_tree(prod,('Direct input','Units per cycle / module','Nominal units / hour'),(260,180,210));ttk.Label(prod,text='Local XML recipe only • 100% nominal cycle rate • no workforce, sunlight, downtime, build cost or profit assumptions. Method selection is explicit; does not change diagnostics.',wraplength=1050).pack(fill='x',pady=6)
    def sync_market_controls(self):
        if self.mode.get()=='Market buy excess':
            if not self.market_row.winfo_manager():self.market_row.pack(side='left',before=self.mapnote)
        else:self.market_row.pack_forget()
    def selected_market(self):
        return getattr(self,'ware_map',{}).get(self.ware.get(),'') if self.mode.get()=='Market buy excess' else ''
    def show_legend(self):
        from .app import faction_name
        if self.mode.get()!='Territory':
            win=tk.Toplevel(self.frame);win.title('Overlay legend');win.configure(bg='#0b1420');ttk.Label(win,text=self.mode.get(),font=('Segoe UI',16,'bold'),padding=12).pack(anchor='w');ttk.Label(win,text='Darker = lower count; brighter = higher count. Scale is relative to visible sectors in this checkpoint. Gold border = contested.',wraplength=430,padding=12).pack(anchor='w');row=ttk.Frame(win,padding=12);row.pack(fill='x');
            for i in range(6):
                a=i/5;tk.Label(row,bg='#%02x%02x%02x'%(int(27+20*a),int(43+133*a),int(57+103*a)),width=5).pack(side='left')
            ttk.Label(win,text='Market buy excess = max(0, recorded buys − sells). Not guaranteed demand or profit.',wraplength=430,padding=12).pack(anchor='w');return win
        win=tk.Toplevel(self.frame);win.title('Territory colour legend');win.configure(bg='#0b1420');ttk.Label(win,text='Territory overlay',font=('Segoe UI',16,'bold'),padding=12).pack(anchor='w')
        ttk.Label(win,text='Other factions / ownerless share a neutral colour. Numeric overlays use intensity instead.',wraplength=400,padding=10).pack(anchor='w')
        for k,v in list(COLORS.items())+[('','#34495b')]:
            row=ttk.Frame(win,padding=(12,3));row.pack(fill='x');tk.Label(row,bg=v,width=5).pack(side='left');ttk.Label(row,text=faction_name(k) if k else 'Other / ownerless',padding=(8,0)).pack(side='left')
        ttk.Label(win,text='Gold border: contested · Green dot: player station\nWhite border: selected sector',padding=12).pack(anchor='w');return win
    def inspect_sector(self):
        from .app import faction_name
        from tkinter import messagebox
        d=(self.map_snapshot or {}).get('strategic') or {};vis,counts=overlay(d,self.full.get(),self.selected_market()) if d else ({},{})
        if self.selected not in vis:return messagebox.showinfo('Sector inspection','Select a visible mapped sector first.',parent=self.frame)
        k=self.selected;row=vis[k];n=counts[k];win=tk.Toplevel(self.frame);win.title(self.name(row)+' | Sector intelligence');win.geometry('720x500');win.configure(bg='#0b1420');ttk.Label(win,text=self.name(row),font=('Segoe UI',20,'bold'),padding=12).pack(anchor='w');ttk.Label(win,text=f"{k} · {faction_name(row['owner']) if row['owner'] else 'Ownerless'} · {self.checkpoint.get()}",wraplength=680,padding=12).pack(anchor='w');ttk.Label(win,text=f"{n['player_stations']} player stations · {n['combat']} recognised combat hulls · {n['xenon']} Xenon hulls\n{self.market_detail(n)}",padding=12).pack(anchor='w');tree=self.app.make_tree(win,('Station ID','Owned station'),(110,450),height=7)
        for st in self.map_snapshot.get('player_stations',[]):
            if st.get('sector_macro')==k:tree.insert('','end',values=(st['code'],st.get('name') or st['macro']))
        ttk.Label(win,text='Only owned station records with matching sector IDs are listed. Snapshot evidence, not live sensor coverage.',wraplength=680,padding=12).pack(fill='x');return win
    def market_detail(self,n):
        return f"{self.ware.get()}: {n['buy']:,} buy / {n['sell']:,} sell" if self.selected_market() else 'Select Market buy excess to inspect a ware.'
    def name(self,r):return sector_name(r,self.app.references)
    def ref_name(self,w):
        from .app import ware
        return self.app.references.get('wares',{}).get(w,ware(w))
    def render(self,s):
        from .app import duration,clear,ship_name
        self.s=s;self.map_snapshot=s;self.selected=None;self.zoom=1.;self.pan=[0.,0.]
        rows=self.app.history.list(s['campaign_guid']) if self.app.history else []
        self.rows={f"#{r['id']} · {duration(r['game_time'])} · {r['name']}":r['id'] for r in rows};self.checkpoint['values']=list(self.rows);self.checkpoint.set(next((k for k,v in self.rows.items() if v==self.app.active_id),'Active unarchived snapshot'))
        old=previous_checkpoint(self.app.history,s);self.incidents=incidents(old,s);clear(self.it);self.inc_evidence.configure(text='Select an incident for recorded details.')
        self.inc_note.configure(text=f"{len(self.incidents)} ship(s) absent since {duration(old['game_seconds'])}. Snapshot comparison only; not confirmed losses. Reloads may branch history." if old else 'No unambiguous earlier checkpoint available.')
        for i,r in enumerate(self.incidents):self.it.insert('','end',iid=str(i),values=(r['code'],ship_name(r,self.app.references),self.name({'macro':r['sector']}) if r['sector'] else 'Unknown',r['commander'] or '—',r['state']))
        self.refresh_refs();self.draw();return len(self.incidents) if old else None
    def refresh_refs(self):
        self.ref_recipes=self.app.references.get('recipes',[]);self.recipe_map={f"{self.ref_name(r['ware'])} · {r['method']} [{r['ware']}]":r for r in self.ref_recipes};self.recipe['values']=list(self.recipe_map);self.recipe.set(next(iter(self.recipe_map),''));self.recipe_note.configure(text=f'{len(self.recipe_map)} imported recipe methods. Version unverified; unsupported DLC/mod patches omitted. Reimport game reference to refresh.' if self.recipe_map else 'No local recipes yet. Use Import game reference…');self.calculate();self.update_wares();self.draw()
    def update_wares(self):
        previous=self.ware.get();d=(self.map_snapshot or {}).get('strategic') or {};visible={r['macro'] for r in d.get('sectors',[]) if self.full.get() or r['known']};self.ware_map={f'{self.ref_name(w)} [{w}]':w for w in sorted({r['ware'] for r in d.get('offers',[]) if r['sector'] in visible and (self.full.get() or r['known'])})};self.ware['values']=list(self.ware_map);self.ware.set(previous if previous in self.ware_map else next(iter(self.ware_map),''))
    def scope_changed(self):
        self.selected=None;self.update_wares();self.fit()
    def choose_checkpoint(self):
        i=self.rows.get(self.checkpoint.get());self.map_snapshot=self.app.history.get(i) if i else self.s;self.selected=None;self.detail.configure(text='Select a sector. Historical map selection does not change active snapshot.');self.update_wares();self.fit()
    def fit(self):self.zoom=1.;self.pan=[0.,0.];self.draw()
    def scale(self,f,x=None,y=None):
        w=max(1,self.canvas.winfo_width());h=max(1,self.canvas.winfo_height());x=w/2 if x is None else x;y=h/2 if y is None else y;z=max(.5,min(12,self.zoom*f));q=z/self.zoom;self.pan=[x-w/2-(x-w/2-self.pan[0])*q,y-h/2-(y-h/2-self.pan[1])*q];self.zoom=z;self.draw()
    def press(self,e):self.start=(e.x,e.y);self.last=self.start;self.moved=False
    def drag(self,e):
        if abs(e.x-self.start[0])+abs(e.y-self.start[1])>4:self.moved=True
        if self.moved:self.pan[0]+=e.x-self.last[0];self.pan[1]+=e.y-self.last[1];self.draw()
        self.last=(e.x,e.y)
    def release(self,e):
        if self.moved:return
        for item in reversed(self.canvas.find_overlapping(e.x,e.y,e.x,e.y)):
            for tag in self.canvas.gettags(item):
                if tag in self.nodes:self.selected=self.nodes[tag];self.draw();return
    def hover_sector(self,e):
        for item in reversed(self.canvas.find_overlapping(e.x,e.y,e.x,e.y)):
            for tag in self.canvas.gettags(item):
                if tag in self.nodes:
                    self.hover_label.configure(text=self.name({'macro':self.nodes[tag]}));return
        self.hover_label.configure(text='')
    def jump_sector(self):
        k=getattr(self,'search_map',{}).get(self.find_sector.get())
        if not k:return
        self.selected=k;self.fit();self.zoom=3.;self.draw()
        point=getattr(self,'draw_coords',{}).get(k)
        if point:
            self.pan=[self.canvas.winfo_width()/2-point[0],self.canvas.winfo_height()/2-point[1]];self.draw()
    def draw(self):
        from .app import faction_name
        self.sync_market_controls();c=self.canvas;c.delete('all');self.nodes={};self.draw_coords={};w=max(1,c.winfo_width());h=max(1,c.winfo_height());d=(self.map_snapshot or {}).get('strategic');geometry=self.app.references.get('geometry',{})
        if not d or not geometry:
            self.find_sector['values']=[];self.find_sector.set('');self.search_map={}
            self.mapnote.configure(text='Geographic reference unavailable for this view.');self.detail.configure(text='Select a supported checkpoint or import local game reference.');c.create_text(w/2,h/2,text='No geographic reference for this view.\nImport game reference or use Galaxy → Sector atlas.',fill='#9bb1c7',font=('Segoe UI',13),justify='center');return
        vis,counts=overlay(d,self.full.get(),self.selected_market());# geometry of visible sectors only; hidden sectors never rendered
        # All cluster members needed for stable sublayout; fit only visible data.
        pos={k:v for k,v in layout(geometry).items() if k in vis};self.mapnote.configure(text=f'{len(pos)}/{len(vis)} visible sectors mapped · cluster anchors; sublayout schematic')
        self.search_map={f'{self.name(vis[k])} [{k}]':k for k in sorted(pos,key=lambda k:self.name(vis[k]).casefold())};self.find_sector['values']=list(self.search_map)
        if self.find_sector.get() not in self.search_map:self.find_sector.set('')
        if not pos:c.create_text(w/2,h/2,text='No matching sector coordinates.',fill='#9bb1c7');return
        x0=min(x-r for x,z,r in pos.values());x1=max(x+r for x,z,r in pos.values());z0=min(z-r for x,z,r in pos.values());z1=max(z+r for x,z,r in pos.values());scale=max(1e-12,min(max(1,w-56)/(x1-x0),max(1,h-56)/(z1-z0)))*self.zoom
        coords={k:(w/2+(x-(x0+x1)/2)*scale+self.pan[0],h/2-(z-(z0+z1)/2)*scale+self.pan[1],r*scale) for k,(x,z,r) in pos.items()}
        self.draw_coords=coords
        for link in d.get('gate_links',[]):
            a,b=link['a'],link['b']
            if a in coords and b in coords and (self.full.get() or link['known']):c.create_line(*coords[a][:2],*coords[b][:2],fill='#7b9db9',width=1)
        mode=self.mode.get();key={'Player infrastructure':'player_stations','Combat hulls':'combat','Xenon hulls':'xenon','Market buy excess':'excess'}.get(mode);v=lambda k:max(0,counts[k]['buy']-counts[k]['sell']) if key=='excess' else counts[k][key] if key else 0;peak=max(1,max(v(k) for k in pos));self.legend.configure(text='Territory colours • gold border: contested • green dot: player station' if not key else f'{mode} · darker = lower, brighter = higher · visible maximum {max(v(k) for k in pos):,} · gold border: contested'+(' · positive buys − sells; not guaranteed sales' if key=='excess' else ''))
        for i,(k,(x,y,r)) in enumerate(coords.items()):
            row=vis[k];tag='sector'+str(i);self.nodes[tag]=k;value=v(k);fill=COLORS.get(row['owner'],'#34495b')
            if key:
                a=math.sqrt(value/peak);fill='#%02x%02x%02x'%(int(27+20*a),int(43+133*a),int(57+103*a))
            points=[n for j in range(6) for n in (x+r*math.cos(j*math.pi/3),y+r*math.sin(j*math.pi/3))];border='#f1d08a' if row['contested']=='1' else '#7393ad';c.create_polygon(points,fill=fill,outline='#ffffff' if k==self.selected else border,width=2 if k==self.selected else 1,tags=tag)
            if r>=17:
                label=self.name(row);size=max(7,min(12,int(r/4)));font=tkfont.Font(root=c,family='Segoe UI',size=size);limit=r*1.65
                if font.measure(label)>limit:
                    while label and font.measure(label+'…')>limit:label=label[:-1]
                    label+='…'
                c.create_text(x,y-3,text=label,fill='#edf5ff',font=('Segoe UI',size),tags=tag)
                if key and value:c.create_text(x,y+10,text=f'{value:,}',fill='#e3fff8',font=('Segoe UI',8),tags=tag)
            if counts[k]['player_stations'] and mode=='Territory':c.create_oval(x-2,y+r*.48-2,x+2,y+r*.48+2,fill='#b1ffdc',outline='',tags=tag)
        if self.selected in vis:
            row=vis[self.selected];n=counts[self.selected];self.detail.configure(text=f"{self.name(row)} [{row['macro']}] · {faction_name(row['owner']) if row['owner'] else 'Ownerless'} · {n['player_stations']} player stations · {n['combat']} recognised combat hulls · {n['xenon']} Xenon{(' · '+self.market_detail(n)) if self.selected_market() else ''}. Recorded links/counts, not live coverage.")
        else:self.detail.configure(text='Select sector for full name and counts. Drag to pan, scroll to zoom. Gold edge = recorded contested flag.')
    def inc_detail(self,*_):
        sel=self.it.selection()
        if sel:
            r=self.incidents[int(sel[0])];self.inc_evidence.configure(text=f"Last recorded sector: {r['sector'] or 'unknown'} · model: {r['macro']} · orders: {', '.join(r['orders']) or 'none recorded'}. Check in-game logbook. Crew association and destruction cause unverified.")
    def calculate(self):
        from .app import clear
        clear(self.pt);r=self.recipe_map.get(self.recipe.get())
        if not r:self.output.configure(text='Select a recipe after importing reference.');return
        try:o,ins=rates(r,int(self.modules.get()))
        except (ValueError,TypeError):self.output.configure(text='Enter a whole number of modules (1–10,000).');return
        self.output.configure(text=f"{self.ref_name(r['ware'])}: {o:,.2f} units/h · {r['amount']} per {r['seconds']}s cycle per module\nSource: {r['source']}")
        for k,v in sorted(ins.items()):self.pt.insert('','end',values=(self.ref_name(k),r['inputs'][k],f'{v:,.2f}'))
