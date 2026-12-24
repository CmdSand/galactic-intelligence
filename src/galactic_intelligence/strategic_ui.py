"""Strategic atlas, hull-role counts, market offers and blueprints."""
import tkinter as tk
from tkinter import ttk, font as tkfont
from collections import Counter
from .strategic import military,market,blueprint_category,COMBAT
from .reference import sector_name,blueprint_label


def bounded_text(canvas,x,y,text,width,max_height,**kwargs):
    """Native Tk wrapping, with ellipsis when the measured box exceeds its slot."""
    text=' '.join(text.split());item=canvas.create_text(x,y,text=text,width=max(1,width),**kwargs)
    def fits():
        box=canvas.bbox(item)
        return not box or box[3]-box[1]<=max_height
    if not fits():
        lo,hi=0,len(text)
        while lo<hi:
            mid=(lo+hi+1)//2
            canvas.itemconfigure(item,text=text[:mid].rstrip()+'…')
            if fits():lo=mid
            else:hi=mid-1
        canvas.itemconfigure(item,text=text[:lo].rstrip()+'…')
    return item

class StrategicView:
    def __init__(self,app,frame):
        self.app=app;self.frame=frame;self.data=None;self.snapshot=None;self.tiles={};self.sector='';self.full=tk.BooleanVar(value=False);self.network_window=None;self.breakdown_window=None
        top=ttk.Frame(frame);top.pack(fill='x');ttk.Label(top,text='Galactic Strategic Intelligence',font=('Segoe UI',19,'bold')).pack(side='left')
        ttk.Checkbutton(top,text='Full save intelligence (spoilers)',variable=self.full,command=self.refresh).pack(side='right')
        self.note=ttk.Label(frame,text='Import an XML save using v0.4 to unlock strategic data.',wraplength=1050);self.note.pack(fill='x',pady=8)
        self.tabs=ttk.Notebook(frame);self.tabs.pack(fill='both',expand=True)
        atlas=ttk.Frame(self.tabs,padding=8);self.tabs.add(atlas,text='Sector atlas')
        bar=ttk.Frame(atlas);bar.pack(fill='x');ttk.Label(bar,text='Search sector / owner:').pack(side='left');self.query=tk.StringVar();ttk.Entry(bar,textvariable=self.query,width=28).pack(side='left',padx=8);self.query.trace_add('write',lambda *_:self.draw())
        ttk.Label(bar,text='Categorical layout • not geography').pack(side='left',padx=8);ttk.Button(bar,text='Import game names…',command=lambda:self.app.adviser_view.import_refs()).pack(side='right')
        body=ttk.Frame(atlas);body.pack(fill='both',expand=True);self.canvas=tk.Canvas(body,bg='#18283a',highlightthickness=0);self.canvas.pack(side='left',fill='both',expand=True);scroll=ttk.Scrollbar(body,orient='vertical',command=self.canvas.yview);scroll.pack(side='right',fill='y');self.canvas.configure(yscrollcommand=scroll.set);self.canvas.bind('<Configure>',lambda _:self.draw());self.canvas.bind('<MouseWheel>',lambda e:self.canvas.yview_scroll(-int(e.delta/120),'units'))
        self.detail=ttk.Label(atlas,text='Select a tile to inspect sector ownership and recorded station counts.',wraplength=1050);self.detail.pack(fill='x',pady=5)
        actions=ttk.Frame(atlas);actions.pack(fill='x');ttk.Button(actions,text='View selected sector market',command=self.open_market).pack(side='left');ttk.Button(actions,text='View gate connections',command=self.show_network).pack(side='left',padx=6)
        mil=ttk.Frame(self.tabs,padding=8);self.tabs.add(mil,text='Military');ttk.Label(mil,text='Macro-derived hull roles, not operational fleet strength. Counts include non-active and docked components.',wraplength=1000).pack(anchor='w',pady=5)
        self.mt=app.make_tree(mil,('Faction','Combat hulls','Destroyers','Carriers','Support / civilian','Unclassified','All hulls','Sectors','Combat Δ'),(180,100,90,90,115,100,90,80,100))
        mk=ttk.Frame(self.tabs,padding=8);self.tabs.add(mk,text='Markets');bar=ttk.Frame(mk);bar.pack(fill='x');ttk.Label(bar,text='Sector:').pack(side='left');self.scope=ttk.Combobox(bar,state='readonly',width=40);self.scope.pack(side='left',padx=5);self.scope.bind('<<ComboboxSelected>>',lambda _:self.fill_market());ttk.Label(bar,text='Ware filter:').pack(side='left');self.wquery=tk.StringVar();ttk.Entry(bar,textvariable=self.wquery,width=23).pack(side='left',padx=5);self.wquery.trace_add('write',lambda *_:self.fill_market())
        ttk.Label(mk,text='Outstanding NPC production offers, excluding virtual, shady and supply offers. Access, price, logistics and profit unverified. Compare only like wares.',wraplength=1050).pack(fill='x',pady=6)
        ttk.Label(mk,text='Double-click a ware for sector/faction offer breakdown.',foreground='#9bb1c7').pack(anchor='w');self.ot=app.make_tree(mk,('Ware','Buy units','Sell units','Buy minus sell','Candidate signal','Production blueprint'),(205,115,115,130,245,245));self.ot.bind('<Double-1>',lambda _:self.market_breakdown())
        bp=ttk.Frame(self.tabs,padding=8);self.tabs.add(bp,text='Blueprints');self.bpnote=ttk.Label(bp,text='Blueprint records unavailable.',wraplength=1050);self.bpnote.pack(fill='x',pady=8);self.bt=app.make_tree(bp,('Category','Readable label (reference / derived)','Recorded ware identifier'),(180,360,440))
    def name(self,r):return sector_name(r,self.app.references)
    def render(self,s):
        self.snapshot=s;self.data=s.get('strategic');self.sector='';self.detail.configure(text='Select a sector tile.');self.refresh()
    def visible_sectors(self):
        return [r for r in self.data['sectors'] if self.full.get() or r['known']] if self.data else []
    def refresh(self):
        from .app import clear,faction_name
        if self.network_window is not None:
            try:self.network_window.destroy()
            except tk.TclError:pass
            self.network_window=None
        if self.breakdown_window is not None:
            try:self.breakdown_window.destroy()
            except tk.TclError:pass
            self.breakdown_window=None
        for t in (self.mt,self.ot,self.bt):clear(t)
        self.draw(); self.detail.configure(text='Select a sector tile.');self.sector=''
        sectors=self.visible_sectors();self.scope_map={'All visible sectors':''};self.scope_map.update({f"{self.name(r)} · {r['code']}":r['macro'] for r in sectors});self.scope.configure(values=list(self.scope_map));self.scope.set('All visible sectors')
        if not self.data:
            self.note.configure(text='This archived checkpoint predates v0.4 strategic extraction. Reimport the original XML or import a fresh quicksave. Historical data is retained.');self.bpnote.configure(text='Blueprint records unavailable.');return
        self.note.configure(text=f"{len(sectors)} sector records · {'Full save — spoilers enabled' if self.full.get() else 'Discovery-marker filter — not current sensor coverage'} · snapshot only")
        previous=None
        if self.app.history:
            rows=[r for r in self.app.history.list(self.snapshot['campaign_guid']) if r['game_time']<self.snapshot['game_seconds']]
            for r in reversed(rows):
                candidate=self.app.history.get(r['id'])
                if 'strategic' in candidate:
                    if sum(x['game_time']==r['game_time'] for x in rows)==1:previous=candidate
                    break
        old=military(previous['strategic'],self.full.get()) if previous else None
        if previous:
            from .app import duration
            self.note.configure(text=self.note['text']+' · Combat Δ vs '+duration(previous['game_seconds'])+' (net count / discovery changes, not losses)')
        sector_counts=Counter(r['owner'] for r in sectors)
        for f,c in sorted(military(self.data,self.full.get()).items(),key=lambda x:-x[1]['combat']):
            self.mt.insert('','end',values=(faction_name(f),c['combat'],c['destroyer'],c['carrier'],c['support'],c['unclassified'],c['total'],sector_counts[f],f"{c['combat']-old[f]['combat']:+,}" if old is not None else '—'))
        b=self.data['blueprints'];self.bpnote.configure(text=f"{len(b)} unique owned blueprint ware IDs. Fabrication / maintenance candidates are identifier-based; full build requirements and missing blueprint catalogue not verified." if self.data['blueprints_seen'] else 'No player-owned blueprint container identified; ownership unknown.')
        for w in sorted(b,key=lambda w:(blueprint_category(w),w)):self.bt.insert('','end',values=(blueprint_category(w),blueprint_label(w,self.app.references),w))
        self.fill_market()
    def fill_market(self):
        from .app import clear,ware
        clear(self.ot)
        if not self.data:return
        scope=self.scope_map.get(self.scope.get(),'');q=self.wquery.get().lower()
        for w,c in sorted(market(self.data,self.full.get(),scope).items(),key=lambda x:-(x[1]['buy']-x[1]['sell'])):
            if q not in (ware(w)+' '+w).lower():continue
            b,s=c['buy'],c['sell'];owned=any('_prod_'+w+'_' in x for x in self.data['blueprints'])
            bp='Matching owned ID' if owned else 'No matching ID found' if self.data['blueprints_seen'] else 'Unknown'
            self.ot.insert('','end',iid=w,values=(ware(w),f'{b:,}',f'{s:,}',f'{b-s:+,}','Investigate buy excess' if b>s else 'Supply exceeds recorded buys' if s>b else 'Balanced recorded units',bp))
    def market_breakdown(self):
        from .app import ware,faction_name
        sel=self.ot.selection()
        if not sel or not self.data:return
        w=sel[0];scope=self.scope_map.get(self.scope.get(),'');sectors={r['macro']:r for r in self.visible_sectors()};groups={}
        for r in self.data['offers']:
            if r['ware']!=w or (scope and r['sector']!=scope) or (not self.full.get() and not (r['known'] and r['sector'] in sectors)):continue
            k=(r['sector'],r['owner']);groups.setdefault(k,Counter())[r['side']]+=r['amount']
        if self.breakdown_window is not None:
            try:self.breakdown_window.destroy()
            except tk.TclError:pass
        win=tk.Toplevel(self.app.root);win.title(ware(w)+' — regional offers');win.geometry('920x500');win.configure(bg='#0e1724')
        ttk.Label(win,text='Aggregated sector/faction offers, not individual station buyers or confirmed access.',padding=10,wraplength=850).pack(fill='x')
        t=self.app.make_tree(win,('Sector','Faction','Buy units','Sell units','Buy minus sell'),(280,190,120,120,120))
        for (sector,owner),c in sorted(groups.items(),key=lambda x:-x[1]['buy']):
            t.insert('','end',values=(self.name(sectors.get(sector,{'macro':sector})) if sector else 'Unknown',faction_name(owner),f"{c['buy']:,}",f"{c['sell']:,}",f"{c['buy']-c['sell']:+,}"))
        self.breakdown_window=win
    def draw(self):
        from .app import faction_name
        c=self.canvas;c.delete('all');width=max(c.winfo_width(),320);cols=max(1,width//210);tw=width/cols
        titlefont=tkfont.Font(root=c,font=('Segoe UI',9,'bold'));bodyfont=tkfont.Font(root=c,font=('Segoe UI',9));smallfont=tkfont.Font(root=c,font=('Segoe UI',8));th=titlefont.metrics('linespace');bh=bodyfont.metrics('linespace');sh=smallfont.metrics('linespace');rh=2*th+bh+sh+36
        q=self.query.get().lower();rows=sorted(self.visible_sectors(),key=lambda r:(r['owner'],r['macro']));rows=[r for r in rows if q in ' '.join((r['macro'],r['code'],r['owner'],self.name(r),faction_name(r['owner']))).lower()]
        if not rows:c.create_text(width/2,60,text='No sector data for this selection',fill='#9bb1c7');return
        own=Counter(r.get('sector_macro') for r in self.snapshot['player_stations'])
        colors={'player':'#246d63','xenon':'#753d43','terran':'#345c7b','argon':'#385d8c','boron':'#326a70','teladi':'#626b3f','paranid':'#655184','freesplit':'#83593d','split':'#83593d'}
        for i,r in enumerate(rows):
            x=(i%cols)*tw+5;y=(i//cols)*rh+5;tag='tile'+str(i);owner=r['owner'];col=colors.get(owner,'#35485b');outline='#e7bd79' if r['contested']=='1' else '#56768e'
            c.create_rectangle(x,y,x+tw-10,y+rh-10,fill=col,outline=outline,width=2 if r['contested']=='1' else 1,tags=tag)
            bounded_text(c,x+8,y+10,self.name(r),tw-28,2*th+2,anchor='nw',fill='#e6eff8',font=('Segoe UI',9,'bold'),tags=tag)
            bounded_text(c,x+8,y+14+2*th,faction_name(owner) if owner else 'Owner unknown',tw-28,bh+2,anchor='nw',fill='#e6eff8',font=('Segoe UI',9),tags=tag)
            bounded_text(c,x+8,y+18+2*th+bh,f"{own[r['macro']]} player stn"+(' · contested' if r['contested']=='1' else ''),tw-28,sh+2,anchor='nw',fill='#d7e6f1',font=('Segoe UI',8),tags=tag)
            c.tag_bind(tag,'<Button-1>',lambda e,r=r:self.select_sector(r))
        c.configure(scrollregion=(0,0,width,((len(rows)+cols-1)//cols)*rh))
    def select_sector(self,r):
        from .app import faction_name
        self.sector=r['macro'];counts=Counter()
        for v in self.data['station_counts']:
            if v['sector']==self.sector and (self.full.get() or v['known']):counts[v['owner']]+=v['count']
        names=[s.get('name',s['macro']).strip()+' ('+s['code']+')' for s in self.snapshot['player_stations'] if s.get('sector_macro')==self.sector]
        links=[v for v in self.data.get('gate_links',[]) if self.sector in (v['a'],v['b']) and (self.full.get() or v['known']) and v['a'] in {x['macro'] for x in self.visible_sectors()} and v['b'] in {x['macro'] for x in self.visible_sectors()}]
        self.detail.configure(text=f"{self.name(r)} · {r['macro']} · {r['code']} · {faction_name(r['owner'])} · {'Contested' if r['contested']=='1' else 'No contested flag'}\nRecorded stations: "+', '.join(f'{faction_name(k)} {v}' for k,v in counts.items())+f' · {len(links)} recorded reciprocal gate links\nPlayer: '+(', '.join(names) or 'None'))
    def show_network(self):
        # Schematic local graph, only reciprocal gate links; not a pathfinder.
        from .app import faction_name
        import math
        if not self.sector or not self.data:return
        rows={r['macro']:r for r in self.visible_sectors()};selected=self.sector
        if selected not in rows:return
        if self.network_window is not None:
            try:self.network_window.destroy()
            except tk.TclError:pass
        window=tk.Toplevel(self.app.root);self.network_window=window;window.title('Recorded gate connections');window.geometry('830x500');window.configure(bg='#0e1724')
        ttk.Label(window,text='Reciprocal gate links • schematic layout • travel availability unverified',padding=12).pack(fill='x')
        c=tk.Canvas(window,bg='#18283a',highlightthickness=0);c.pack(fill='both',expand=True,padx=10,pady=10)
        focus=[selected]
        def draw():
            center=focus[0];links=[]
            for r in self.data.get('gate_links',[]):
                if not self.full.get() and not r['known']:continue
                if center==r['a']:other=r['b']
                elif center==r['b']:other=r['a']
                else:continue
                if other in rows:links.append(other)
            neighbors=sorted(set(links));c.delete('all');w=max(300,c.winfo_width());h=max(240,c.winfo_height());cx,cy=w/2,h/2
            tf=tkfont.Font(root=c,font=('Segoe UI',9,'bold'));bf=tkfont.Font(root=c,font=('Segoe UI',9));th=tf.metrics('linespace');nh=2*th+bf.metrics('linespace')+22;nw=max(140,min(230,w/3-10))
            def node(x,y,key):
                tag='node'+key;r=rows[key];label=self.name(r)
                c.create_rectangle(x-nw/2,y-nh/2,x+nw/2,y+nh/2,fill='#294b64' if key!=center else '#246d63',outline='#80d8bc',tags=tag)
                bounded_text(c,x,y-nh/2+7,label,nw-18,2*th+2,anchor='n',justify='center',fill='#e6eff8',font=('Segoe UI',9,'bold'),tags=tag)
                bounded_text(c,x,y-nh/2+12+2*th,faction_name(r['owner']),nw-18,bf.metrics('linespace')+2,anchor='n',fill='#d7e6f1',font=('Segoe UI',9),tags=tag)
                c.tag_bind(tag,'<Button-1>',lambda e,k=key:go(k))
            def go(key):focus[0]=key;draw()
            points=[]
            for i,key in enumerate(neighbors):
                angle=-math.pi/2+2*math.pi*i/max(1,len(neighbors));x=cx+max(0,cx-nw/2-8)*math.cos(angle);y=cy+max(0,cy-nh/2-8)*math.sin(angle);c.create_line(cx,cy,x,y,fill='#7296ae',width=2);points.append((x,y,key))
            node(cx,cy,center)
            for x,y,key in points:node(x,y,key)
            if not neighbors:c.create_text(cx,cy+55,text='No reciprocal links in this filtered snapshot',fill='#9bb1c7')
        c.bind('<Configure>',lambda e:draw());window.after_idle(draw)
    def open_market(self):
        if self.sector:
            self.scope.set(next((k for k,v in self.scope_map.items() if v==self.sector),'All visible sectors'));self.fill_market();self.tabs.select(2)
