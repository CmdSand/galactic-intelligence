"""Industrial planning workspace; all calculations are local and read-only."""
import tkinter as tk
from tkinter import ttk
from .industry import chain,balance,economics,module_cost,readiness,incident_history
from .reference import blueprint_label,sector_name

def fmt(v):return '—' if v is None else f'{float(v):,.2f}'
def reset(tree):tree.delete(*tree.get_children())
class IndustryView:
    def __init__(self,app,frame):
        self.app=app;self.s=None;self.frame=frame;self.cat={};self.recipes=[];self.rmap={};self.bmap={};self.smap={};self.wmap={}
        top=ttk.Frame(frame);top.pack(fill='x');ttk.Label(top,text='Industrial Empire',font=('Segoe UI',20,'bold')).pack(side='left');ttk.Button(top,text='Import game reference…',command=lambda:app.adviser_view.import_refs()).pack(side='right')
        self.note=ttk.Label(frame,wraplength=1080);self.note.pack(fill='x',pady=5)
        self.tabs=ttk.Notebook(frame);self.tabs.pack(fill='both',expand=True)
        def page(title):f=ttk.Frame(self.tabs,padding=6);self.tabs.add(f,text=title);return f
        def label(p,text):x=ttk.Label(p,text=text,wraplength=1080);x.pack(fill='x',pady=5);return x
        def combo(p,w,values=()):c=ttk.Combobox(p,state='readonly',width=w,values=values);c.pack(side='left',padx=4);return c
        def bar(p):f=ttk.Frame(p);f.pack(fill='x',pady=4);return f
        p=page('Supply chain');b=bar(p);self.recipe=combo(b,45);ttk.Label(b,text='Target modules').pack(side='left');self.n=tk.StringVar(value='1');ttk.Entry(b,textvariable=self.n,width=6).pack(side='left');ttk.Label(b,text='Upstream method').pack(side='left');self.policy=combo(b,13);ttk.Button(b,text='Calculate',command=self.plan).pack(side='left');self.plan_note=label(p,'Select a recipe.');ttk.Button(p,text="Open visual production network",command=self.diagram).pack(anchor="w",pady=(0,6));self.chain_tree=app.make_tree(p,('Ware','Method','Required/h','Modules','Output/h','Surplus/h','Basis'),(170,95,110,75,110,110,180));self.chain_tree.bind('<<TreeviewSelect>>',self.chain_detail);self.chain_evidence=label(p,'Whole modules; shared dependencies aggregated; upstream preferred method then default. Raw or unresolved wares remain external.');self.plan_rows=[]
        p=page('Empire balance');b=bar(p);self.station=combo(b,65);self.station.bind('<<ComboboxSelected>>',lambda _:self.show_balance());self.balance_note=label(p,'');self.bt=app.make_tree(p,('Ware','Nominal output/h','Primary input/h','Partial net/h'),(240,170,170,170));self.bt.bind('<<TreeviewSelect>>',self.balance_detail);self.balance_evidence=label(p,'Select a ware to inspect matched production evidence.');self.balance_data={}
        p=page('Investment');b=bar(p);ttk.Label(b,text='Operating scenario').pack(side='left');self.inv_recipe=combo(b,48);ttk.Label(b,text='Quantity').pack(side='left');self.inv_n=tk.StringVar(value='1');ttk.Entry(b,textvariable=self.inv_n,width=6).pack(side='left');ttk.Button(b,text='Calculate',command=self.invest).pack(side='left');self.inv_note=label(p,'');self.inv_tree=app.make_tree(p,('Reference scenario','Low','Average','High'),(240,140,140,140),height=4)
        b=bar(p);ttk.Label(b,text='Module / hull recipe').pack(side='left');self.build=combo(b,48);ttk.Label(b,text='Build qty').pack(side='left');self.build_n=tk.StringVar(value='1');ttk.Entry(b,textvariable=self.build_n,width=5).pack(side='left');ttk.Button(b,text='Estimate materials',command=self.build_cost).pack(side='left');self.build_note=label(p,'');self.build_tree=app.make_tree(p,('Material','Quantity','Average reference value'),(220,150,220),height=5);label(p,'Reference-price scenarios only; no actual trade prices, workforce, builder fees, blueprint costs, plot, storage, logistics or guaranteed sales. No ROI claim.')
        p=page('Shipyard readiness');b=bar(p);self.kind=combo(b,26,('Fabrication / maintenance','Production','Ship / owned equipment','All candidates'));self.kind.current(0);self.ready_search=tk.StringVar();ttk.Label(b,text='Search:').pack(side='left',padx=(8,0));ttk.Entry(b,textvariable=self.ready_search,width=28).pack(side='left');self.ready_search.trace_add('write',lambda *_:self.show_readiness());self.kind.bind('<<ComboboxSelected>>',lambda _:self.show_readiness());self.ready_note=label(p,'');self.rt=app.make_tree(p,('Category','Name','Blueprint record','Station component match','Reference ID'),(165,220,115,180,280));label(p,'Candidate identifiers only; not a complete build or purchase checklist. A component match is not proof of operational readiness. Ship view includes reference candidates; equipment lists owned IDs only. Hull costs exclude loadout.')
        p=page('Regional opportunities');b=bar(p);self.market_ware=combo(b,50);self.market_ware.bind('<<ComboboxSelected>>',lambda _:self.regional());self.market_note=label(p,'');self.mt=app.make_tree(p,('Sector','Buy units','Sell units','Buy excess','Own stations'),(250,120,120,120,100));label(p,'Discovery-marker scope only. Recorded outstanding offers, not accessible demand; no route, price or profitability ranking. Compare like wares only.')
        p=page('Incident history');b=bar(p);ttk.Button(b,text='Scan archived checkpoints',command=self.scan_incidents).pack(side='left');self.inc_note=label(p,'Scan history to list previous observed absences.');self.it=app.make_tree(p,('Asset ID','Ship','Last sector','Commander','Before → after'),(100,160,200,110,150));label(p,'Derived from adjacent unambiguous checkpoints; same-time variants skipped. Reload branches may cause apparent disappearances; not confirmed destruction.')
    def name(self,w):
        from .app import ware
        return self.app.references.get('wares',{}).get(w,ware(w))
    def render(self,s):
        self.s=s;refs=self.app.references;self.cat=refs.get('catalogue',{});self.recipes=refs.get('recipes',[]);self.rmap={f"{self.name(r['ware'])} · {r['method']} [{r['ware']}]":r for r in self.recipes};self.bmap={f"{blueprint_label(k,refs)} · {b['method']} [{k}]":(k,b['method']) for k,r in self.cat.items() for b in r['builds']};self.note.configure(text=f'{len(self.recipes)} recipe methods · {len(self.cat)} catalogue entries · Local reference version unverified; reimport for construction and price data.');
        for c,values in [(self.recipe,list(self.rmap)),(self.inv_recipe,list(self.rmap)),(self.build,list(self.bmap)),(self.policy,sorted({r['method'] for r in self.recipes}|{'default'}))]:
            old=c.get();c['values']=values;c.set(old if old in values else ('default' if c==self.policy else next(iter(values),'')))
        self.smap={'Entire empire':''};self.smap.update({f"{r['code']} · {r.get('name','')}":r['code'] for r in s['player_stations']});old=self.station.get();self.station['values']=list(self.smap);self.station.set(old if old in self.smap else 'Entire empire')
        d=s.get('strategic') or {};self.wmap={f'{self.name(w)} [{w}]':w for w in sorted({r['ware'] for r in d.get('offers',[]) if r['known'] and r['sector'] in {x['macro'] for x in d.get('sectors',[]) if x['known']}})};old=self.market_ware.get();self.market_ware['values']=list(self.wmap);self.market_ware.set(old if old in self.wmap else next(iter(self.wmap),''));self.plan();self.show_balance();self.invest();self.build_cost();self.show_readiness();self.regional();reset(self.it);self.inc_note.configure(text='Scan archived checkpoints for historical incidents. Active checkpoint changed.')
    def plan(self):
        reset(self.chain_tree);self.plan_rows=[];r=self.rmap.get(self.recipe.get())
        if not r:self.plan_note.configure(text='Import game reference and select a recipe.');return
        try:self.plan_rows=chain(self.recipes,r,int(self.n.get()),self.policy.get());self.plan_root=r
        except (ValueError,RecursionError) as e:self.plan_note.configure(text=str(e));return
        self.plan_note.configure(text=f"{sum(x['modules'] or 0 for x in self.plan_rows):,} total nominal modules · {sum(x['modules'] is None for x in self.plan_rows)} external input types · Greenfield plan, not incremental to existing capacity.")
        for i,x in enumerate(self.plan_rows):self.chain_tree.insert('','end',iid=str(i),values=(self.name(x['ware']),x['method'] or '—',fmt(x['required']),x['modules'] if x['modules'] is not None else '—',fmt(x['output']),fmt(x['surplus']),x['status']))
    def diagram(self):
        from .dashboard_ui import ChainDiagram
        from .presentation import dependency_graph
        from tkinter import messagebox
        if not self.plan_rows:return messagebox.showinfo('Production network','Calculate a valid production plan first.',parent=self.frame)
        try:depths,edges=dependency_graph(self.plan_rows,self.recipes,self.plan_root)
        except ValueError as e:return messagebox.showerror('Production network',str(e),parent=self.frame)
        return ChainDiagram(self.frame,self.plan_rows,depths,edges,self.name)
    def chain_detail(self,*_):
        sel=self.chain_tree.selection()
        if sel:
            r=self.plan_rows[int(sel[0])];self.chain_evidence.configure(text=f"{r['ware']} · {r['method'] or 'external'} · {r['status']}. Upstream demand includes rounded module operation; no workforce/sunlight bonuses.")
    def show_balance(self):
        reset(self.bt);self.balance_data=balance(self.s or {},self.recipes,self.smap.get(self.station.get(),''));d=self.balance_data;self.balance_note.configure(text=f"{len(d['matched'])} matched cycle records (inferred methods), {len(d['unknown'])} unresolved. Partial nominal balance; not stock, mining yield, workforce use, shipbuilding consumption or actual throughput.");self.balance_evidence.configure(text='Unresolved: '+(', '.join(f"{r['station']}:{r['ware'] or r['module']}" for r in d['unknown'][:8]) or 'none among recorded production cycles')+(' …' if len(d['unknown'])>8 else ''))
        self.bt.tag_configure('negative',foreground='#e7bd79');self.bt.tag_configure('positive',foreground='#80d8bc')
        for x in d['rows']:self.bt.insert('','end',iid=x['ware'],values=(self.name(x['ware']),fmt(x['output']),fmt(x['inputs']),fmt(x['net'])),tags=('negative' if x['net']<0 else 'positive' if x['net']>0 else '',))
    def balance_detail(self,*_):
        sel=self.bt.selection()
        if sel:
            w=sel[0];rows=[r for r in self.balance_data['matched'] if r['ware']==w];self.balance_evidence.configure(text=f'{w} · output records: '+('; '.join(f"{r['station']} {r['method']} ({r['state']})" for r in rows[:12]) or 'none matched')+(' …' if len(rows)>12 else '')+'. Input-only wares may be mined or bought.')
    def invest(self):
        reset(self.inv_tree);r=self.rmap.get(self.inv_recipe.get())
        if not r:self.inv_note.configure(text='Import reference data.');return
        try:d=economics(r,int(self.inv_n.get()),self.cat)
        except ValueError as e:self.inv_note.configure(text=str(e));return
        self.inv_note.configure(text='Missing price data: '+', '.join(d['missing']) if d['missing'] else 'Nominal direct-input operating scenario per hour (Cr); low/high margins use opposite input price extremes.')
        if not d['missing']:
            for label,k in [('Output value','revenue'),('Direct input value','cost'),('Gross material margin','margin')]:self.inv_tree.insert('','end',values=(label,*map(fmt,d[k])))
    def build_cost(self):
        reset(self.build_tree);v=self.bmap.get(self.build.get())
        if not v:self.build_note.configure(text='No construction catalogue. Reimport game reference.');return
        try:q,total,missing=module_cost(*v,int(self.build_n.get()),self.cat)
        except ValueError as e:self.build_note.configure(text=str(e));return
        self.build_note.configure(text='Missing prices: '+', '.join(missing) if missing else f'Material value (Cr): {fmt(total[0])} – {fmt(total[2])}; average {fmt(total[1])}. Hull costs exclude equipment.')
        for w,n in q.items():
            p=self.cat.get(w,{}).get('price');self.build_tree.insert('','end',values=(self.name(w),fmt(n),fmt(n*p[1]) if p else '—'))
    def show_readiness(self):
        reset(self.rt);rows=readiness(self.s or {},self.cat);mode=self.kind.get();rows=[r for r in rows if mode=='All candidates' or mode=='Fabrication / maintenance' and r['category'] in ('Construction / fabrication','Maintenance') or mode=='Production' and r['category']=='Production' or mode=='Ship / owned equipment' and r['category'] in ('Ship','Equipment')];rows=[r for r in rows if self.ready_search.get().casefold() in (blueprint_label(r['ware'],self.app.references)+' '+r['ware']).casefold()];self.ready_note.configure(text=f'{len(rows)} candidates · {sum(r["owned"]=="Recorded" for r in rows)} recorded owned · {sum(r["owned"]=="Not recorded" for r in rows)} not recorded (not necessarily purchasable).')
        for r in rows:self.rt.insert('','end',values=(r['category'],blueprint_label(r['ware'],self.app.references),r['owned'],'N/A' if r['category'] in ('Ship','Equipment') else ', '.join(r['installed']) if r['installed'] else 'No match' if self.cat.get(r['ware'],{}).get('components') else 'Unknown',r['ware']))
    def regional(self):
        from .command import overlay
        reset(self.mt);d=(self.s or {}).get('strategic');w=self.wmap.get(self.market_ware.get());self.market_note.configure(text='Regional buy excess for '+self.name(w) if w else 'No selected ware')
        if not d or not w:return
        vis,c=overlay(d,False,w)
        for k in sorted(vis,key=lambda k:-(c[k]['buy']-c[k]['sell'])):
            r=c[k]
            if r['buy'] or r['sell']:self.mt.insert('','end',values=(sector_name(vis[k],self.app.references),f"{r['buy']:,}",f"{r['sell']:,}",f"{r['buy']-r['sell']:,}",r['player_stations']))
    def scan_incidents(self):
        from .app import duration,ship_name
        reset(self.it);
        if not self.s:return
        rows,skipped=incident_history(self.app.history,self.s);self.inc_note.configure(text=f'{len(rows)} observed disappearance events · {skipped} ambiguous intervals skipped · through {duration(self.s["game_seconds"])}')
        for r in rows:self.it.insert('','end',values=(r['code'],ship_name(r,self.app.references),sector_name({'macro':r['sector']},self.app.references),r['commander'],f"#{r['before']} → #{r['after']}"))
