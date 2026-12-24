"""Galactic Intelligence desktop viewer. No third-party dependencies."""
import json
import re
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from .parser import SHIP_CLASSES
from .runtime_consent import require_runtime_consent
from .release import VERSION, beta_path  # snapshot parser remains 0.5.0
from .history import History, read_stable, signature, default_path, validate
from .history_ui import HistoryView
from .diagnostic_ui import DiagnosticView
from .strategic_ui import StrategicView
from .adviser_ui import AdviserView
from .reference import load_cache
from .command_ui import CommandView
from .industry_ui import IndustryView
import time
from .dashboard_ui import Sidebar, CashChart
from .setup_ui import SetupView
from .onboarding import documents_roots, path_inside
import sys

BG='#0b1420'; PANEL='#142538'; TEXT='#e6eff8'; MUTED='#9bb1c7'; ACCENT='#80d8bc'; SELECT='#294b64'
WARE_NAMES={'energycells':'Energy Cells','computronicsubstrate':'Computronic Substrate','siliconcarbide':'Silicon Carbide','metallicmicrolattice':'Metallic Microlattice','medicalsupplies':'Medical Supplies','foodrations':'Food Rations','hullparts':'Hull Parts','dronecomponents':'Drone Components','shieldcomponents':'Shield Components','scanningarrays':'Scanning Arrays','quantumtubes':'Quantum Tubes','siliconwafers':'Silicon Wafers','refinedmetals':'Refined Metals','antimattercells':'Antimatter Cells','engineparts':'Engine Parts','smartchips':'Smart Chips','plasmaconductors':'Plasma Conductors','turretcomponents':'Turret Components','advancedcomposites':'Advanced Composites','advancedelectronics':'Advanced Electronics'}
SHIP_NAMES={'ship_ter_l_miner_solid_01_a_macro':'Hokkaido (Mineral)','ship_ter_l_miner_liquid_01_a_macro':'Hokkaido (Gas)','ship_ter_m_miner_solid_01_a_macro':'Bolo (Mineral)','ship_ter_m_miner_liquid_01_a_macro':'Bolo (Gas)','ship_arg_m_miner_solid_01_a_macro':'Drill (Mineral)','ship_arg_m_miner_liquid_01_a_macro':'Sunder (Gas)','ship_bor_m_miner_liquid_01_a_macro':'Porpoise (Gas)','ship_bor_m_miner_solid_01_a_macro':'Porpoise (Mineral)','ship_ter_l_trans_container_01_a_macro':'Okinawa','ship_arg_l_trans_container_03_a_macro':'Incarcatura'}
WARE_NAMES.update({'missilecomponents':'Missile Components','weaponcomponents':'Weapon Components','antimatterconverters':'Antimatter Converters','terranmre':'Terran MRE','spacefuel':'Space Fuel','spaceweed':'Spaceweed','majadust':'Maja Dust','claytronics':'Claytronics','fieldcoils':'Field Coils','superfluidcoolant':'Superfluid Coolant','microchips':'Microchips'})
def ware(w): return WARE_NAMES.get(w,w.replace('_',' ').title())
def credits(n): return f'{int(n):,}'
def number(v): return '—' if v is None else credits(v)
def duration(s): return f'{int(s)//3600}h {int(s)%3600//60:02d}m'
def ship_name(r,refs=None):
    name=r.get('name',''); model=(refs or {}).get('ships',{}).get(r.get('macro')) or SHIP_NAMES.get(r.get('macro'),r.get('macro','Unknown'))
    return name if name and not re.fullmatch(r'\{\d+,\d+\}',name) else model
def faction_name(s): return {'player':'Player faction','terran':'Terran Protectorate','xenon':'Xenon','argon':'Argon Federation','teladi':'Teladi Company','boron':'Kingdom of Boron','antigone':'Antigone Republic','holyorder':'Holy Order','split':'Zyarth Patriarchy','freesplit':'Free Families','paranid':'Godrealm of the Paranid','yaki':'Yaki'}.get(s,s.title())
def balance(r):
    a=r.get('account'); return None if a is None else int(a.get('amount',0))
def failed(r): return any(o.get('failed')=='1' for o in r.get('orders',[]))
def offer_qty(r,w,direction):
    role='buyer' if direction=='buy' else 'seller'
    rows=[o for o in r['offers'] if o.get('ware')==w and o.get(role)==r['id']]
    return sum(int(o.get('amount',0)) for o in rows) if rows else None

def drone_name(m):
    return {'ship_gen_xs_cargodrone_empty_01_a_macro':'Cargo Drone','ship_gen_xs_repairdrone_01_a_macro':'Repair Drone','ship_gen_s_miningdrone_solid_01_a_macro':'Mineral Mining Drone','ship_gen_s_miningdrone_liquid_01_a_macro':'Gas Mining Drone','ship_gen_s_fightingdrone_01_a_macro':'Defence Drone'}.get(m,m)

def clear(tree): tree.delete(*tree.get_children())

class App:
    def __init__(self, root, db_path=None, beta=False):
        self.root=root; self.beta=beta; self.import_sources=set(); self.snapshot=None; self.active_id=None; self.active_label='No checkpoint'; self.references={}; self.result=queue.Queue(); self.loading=False; self.history=None; self.watch_path=None; self.watch_seen=None; self.watch_candidate=None; self.watch_ticks=0; self.watch_failed=None
        root.title(f'Galactic Intelligence {VERSION}' + (' — ISOLATED BETA PROFILE' if beta else ''));  root.geometry('1500x950'); root.minsize(1100,730); root.configure(bg=BG)
        try:
            self.brand_icon=tk.PhotoImage(file=str((Path(sys._MEIPASS) if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent)/'assets'/'galactic_intelligence.png'));root.iconphoto(True,self.brand_icon)
        except tk.TclError:self.brand_icon=None
        style=ttk.Style(); style.theme_use('clam')
        style.configure('.',background=BG,foreground=TEXT,fieldbackground=PANEL,bordercolor='#294256',lightcolor='#294256',darkcolor='#294256',troughcolor=BG,arrowcolor=MUTED,font=('Segoe UI',10))
        for kind in ('Vertical.TScrollbar','Horizontal.TScrollbar'):style.configure(kind,background='#294256',troughcolor=BG,bordercolor=BG,lightcolor='#294256',darkcolor='#294256',arrowsize=13);style.map(kind,background=[('active','#416079')])
        style.configure('TFrame',background=BG); style.configure('TLabel',background=BG,foreground=TEXT)
        style.configure('TCombobox',fieldbackground=PANEL,background=PANEL,foreground=TEXT,arrowcolor=TEXT,selectbackground=SELECT,selectforeground=TEXT)
        style.map('TCombobox',fieldbackground=[('readonly',PANEL),('disabled',BG)],foreground=[('readonly',TEXT),('disabled',MUTED)],selectbackground=[('readonly',PANEL)],selectforeground=[('readonly',TEXT)])
        root.option_add('*TCombobox*Listbox.background',PANEL); root.option_add('*TCombobox*Listbox.foreground',TEXT); root.option_add('*TCombobox*Listbox.selectBackground',SELECT); root.option_add('*TCombobox*Listbox.selectForeground',TEXT)
        style.configure('TCheckbutton',background=BG,foreground=TEXT); style.map('TCheckbutton',background=[('active',BG),('selected',BG)],foreground=[('active',TEXT),('selected',TEXT),('disabled',MUTED)],indicatorcolor=[('selected',SELECT),('!selected',PANEL)])
        style.configure('TButton',background=PANEL,foreground=TEXT,padding=(12,7),borderwidth=0)
        style.map('TButton',background=[('active',SELECT),('disabled','#26313e')],foreground=[('disabled',MUTED)])
        style.configure('TNotebook',background=BG,borderwidth=0); style.layout('Workspace.TNotebook.Tab', []); style.configure('Workspace.TNotebook',borderwidth=0,tabmargins=0); style.configure('TNotebook.Tab',background=PANEL,foreground=MUTED,padding=(12,7),borderwidth=0); style.map('TNotebook.Tab',background=[('selected',SELECT)],foreground=[('selected',TEXT)])
        style.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=TEXT,rowheight=30,borderwidth=0)
        style.map('Treeview',background=[('selected',SELECT)],foreground=[('selected','#ffffff')]); style.configure('Treeview.Heading',background='#22364b',foreground=TEXT,padding=8,borderwidth=0); style.map('Treeview.Heading',background=[('active',SELECT)])
        header=ttk.Frame(root,padding=(18,14)); header.pack(fill='x')
        if self.brand_icon:
            self.header_icon=self.brand_icon.subsample(8);tk.Label(header,image=self.header_icon,bg=BG).pack(side='left',padx=(0,10))
        tk.Label(header,text='GALACTIC INTELLIGENCE',font=('Segoe UI',22,'bold'),bg=BG,fg=TEXT).pack(side='left')
        tk.Label(header,text='   /   COMMUNITY PREVIEW  •  v'+VERSION,font=('Segoe UI',10),bg=BG,fg=MUTED).pack(side='left',anchor='s',pady=7)
        self.open_btn=ttk.Button(header,text='Import save / JSON…',command=self.choose); self.open_btn.pack(side='right')
        self.export_btn=ttk.Button(header,text='Export JSON',command=self.export,state='disabled'); self.export_btn.pack(side='right',padx=8)
        self.active=tk.StringVar(value='Viewing: no checkpoint'); ttk.Label(root,textvariable=self.active,padding=(20,0,20,0),foreground=ACCENT).pack(fill='x')
        self.status=tk.StringVar(value='Ready · import XML or JSON. Local history; no network connection.'); ttk.Label(root,textvariable=self.status,padding=(20,7),foreground=MUTED,wraplength=1150).pack(fill='x')
        ttk.Label(root,text='LOCAL  /  READ ONLY  /  Snapshot evidence, not continuous uptime or profit.',foreground=MUTED,padding=(20,0,20,8)).pack(side='bottom',fill='x')
        body=ttk.Frame(root);body.pack(fill='both',expand=True,padx=16,pady=(0,8));self.sidebar=Sidebar(self,body);self.tabs=ttk.Notebook(body,style='Workspace.TNotebook'); self.tabs.pack(side='left',fill='both',expand=True)
        self.overview=ttk.Frame(self.tabs,padding=12); self.tabs.add(self.overview,text='Overview')
        self.stations=ttk.Frame(self.tabs,padding=8); self.tabs.add(self.stations,text='Stations')
        self.fleet=ttk.Frame(self.tabs,padding=8); self.tabs.add(self.fleet,text='Fleet')
        self.intel=ttk.Frame(self.tabs,padding=8); self.tabs.add(self.intel,text='Faction intelligence')
        self.build_overview(); self.build_stations(); self.build_fleet(); self.build_intel()
        diag_frame=ttk.Frame(self.tabs,padding=12);self.tabs.add(diag_frame,text='Diagnostics');self.diagnostic_view=DiagnosticView(self,diag_frame)
        strategic_frame=ttk.Frame(self.tabs,padding=10);self.tabs.add(strategic_frame,text='Galaxy');self.strategic_view=StrategicView(self,strategic_frame)
        history_frame=ttk.Frame(self.tabs,padding=10); self.tabs.add(history_frame,text='History')
        watch=ttk.Frame(history_frame);watch.pack(fill='x',pady=(0,8))
        self.watch_btn=ttk.Button(watch,text='Watch quicksave…',command=self.toggle_watch); self.watch_btn.pack(side='left')
        ttk.Button(watch,text='Change file…',command=self.choose_watch).pack(side='left',padx=4)
        self.watch_label=ttk.Label(watch,text='Optional · monitor one selected XML save',foreground=MUTED);self.watch_label.pack(side='left',padx=8)
        try:self.history=History(db_path)
        except Exception as e:messagebox.showerror('History unavailable',str(e)+'\nThe save viewer can still be used without archiving.',parent=root)
        self.history_view=HistoryView(self,history_frame)
        self.pref_path=self.history.path.with_name('preferences.json') if self.history else None
        self.prefs={}
        self.references=load_cache(self.pref_path.with_name('reference_names.json') if self.pref_path else None)
        adviser_frame=ttk.Frame(self.tabs,padding=10);self.tabs.insert(self.tabs.index(history_frame),adviser_frame,text='Adviser');self.adviser_view=AdviserView(self,adviser_frame)
        command_frame=ttk.Frame(self.tabs,padding=10);self.tabs.insert(0,command_frame,text='Command');self.command_view=CommandView(self,command_frame)
        industry_frame=ttk.Frame(self.tabs,padding=10);self.tabs.insert(1,industry_frame,text='Industry');self.industry_view=IndustryView(self,industry_frame)
        if self.pref_path:
            try:
                raw=json.loads(self.pref_path.read_text(encoding='utf-8'))
                if isinstance(raw,dict):self.prefs={k:v for k,v in raw.items() if isinstance(v,str)}
            except (OSError,ValueError):pass
        if self.prefs.get('watch_path'):
            self.watch_label.configure(text='Monitoring off · previous location remembered');self.watch_btn.configure(text='Resume monitoring')
        for page,label,code in [(self.overview,'Overview','01'),(command_frame,'Galaxy command','02'),(industry_frame,'Industry','03'),(self.stations,'Stations','04'),(self.fleet,'Fleet','05'),(diag_frame,'Diagnostics','06'),(strategic_frame,'Galaxy intelligence','07'),(self.intel,'Faction records','08'),(adviser_frame,'Adviser','09'),(history_frame,'History','10')]:self.sidebar.add(page,label,code)
        setup_frame=ttk.Frame(self.tabs,padding=10);self.tabs.add(setup_frame,text="Setup & help");self.setup_view=SetupView(self,setup_frame);self.sidebar.add(setup_frame,"Setup & help","11")
        self.sidebar.finish()
        self.tabs.select(self.overview)
        try:self.restore_latest()
        except Exception:
            self.status.set('Archived checkpoint could not be restored. History retained; import a valid save or report the problem.')
            messagebox.showwarning('Checkpoint restore failed','Your history was not deleted. Try importing a valid save, or close and back up the local data before troubleshooting.',parent=root)
        if not self.snapshot and not self.prefs.get("setup_seen"):self.tabs.select(self.setup_view.frame)
        self.tabs.bind("<<NotebookTabChanged>>",lambda _:self.setup_view.refresh() if self.tabs.select()==str(self.setup_view.frame) else None,add="+")
        root.protocol('WM_DELETE_WINDOW',self.close)
        self._watch_job=root.after(3000,self.watch_poll)
        self._poll_job=root.after(100,self.poll)
    def restore_latest(self):
        if not self.history:return
        rows=self.history.list()
        if not rows:return
        campaign=self.prefs.get('campaign_guid')
        if not any(r['campaign']==campaign for r in rows):campaign=max(rows,key=lambda r:r['id'])['campaign']
        row=[r for r in rows if r['campaign']==campaign][-1]
        snapshot=validate(self.history.get(row['id']));self.history_view.refresh(row['id']);self.render(snapshot,f"Restored archived checkpoint #{row['id']}")
    def save_preferences(self,**updates):
        self.prefs.update(updates)
        if self.pref_path:
            try:
                tmp=self.pref_path.with_suffix('.tmp');tmp.write_text(json.dumps(self.prefs,indent=2),encoding='utf-8');tmp.replace(self.pref_path)
            except OSError:pass
    def open_incidents(self):
        self.tabs.select(self.command_view.frame);self.command_view.tabs.select(1)
    def export_directory(self):
        remembered=Path(self.prefs.get('export_dir') or Path.home()/'Documents'/('Galactic Intelligence Beta Test' if self.beta else 'Galactic Intelligence')/'Exports')
        if not self.safe_export(remembered):remembered=Path.home()/'Documents'/('Galactic Intelligence Beta Test' if self.beta else 'Galactic Intelligence')/'Exports'
        try:remembered.mkdir(parents=True,exist_ok=True);return str(remembered)
        except OSError:return str(Path.home())
    def safe_export(self,p):
        roots=list(self.import_sources)
        if self.prefs.get('reference_dir'):roots.append(Path(self.prefs['reference_dir']).resolve())
        if self.prefs.get('watch_path'):roots.append(Path(self.prefs['watch_path']).resolve().parent)
        roots.extend(d/'Egosoft'/'X4' for d in documents_roots())
        if self.history:
            roots.extend([self.history.path,self.history.path.with_name('preferences.json'),self.history.path.with_name('reference_names.json')])
            if self.history.path.parent.name in ('GalacticIntelligence','GalacticIntelligence-BetaTest'):roots.append(self.history.path.parent)
        if self.prefs.get('import_dir') and Path(self.prefs['import_dir']).name.lower()=='save':roots.append(Path(self.prefs['import_dir']))
        return not path_inside(p,roots)
    def remember_export(self,p):
        self.save_preferences(export_dir=str(Path(p).parent))
    def make_tree(self,parent,cols,widths, height=10):
        frame=ttk.Frame(parent); frame.pack(fill='both',expand=True)
        tree=ttk.Treeview(frame,columns=cols,show='headings',height=height)
        vs=ttk.Scrollbar(frame,orient='vertical',command=tree.yview); hs=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview)
        tree.configure(yscrollcommand=vs.set,xscrollcommand=hs.set)
        tree.grid(row=0,column=0,sticky='nsew'); vs.grid(row=0,column=1,sticky='ns'); hs.grid(row=1,column=0,sticky='ew'); frame.columnconfigure(0,weight=1); frame.rowconfigure(0,weight=1)
        for c,w in zip(cols,widths):
            tree.heading(c,text=c,command=lambda k=c,t=tree:self.sort_tree(t,k)); tree.column(c,width=w,minwidth=60,stretch=True)
        return tree
    def sort_tree(self,t,c):
        col=list(t['columns']).index(c)
        def key(i):
            v=str(t.item(i,'values')[col]);
            try:return (0,float(v.replace(',','')))
            except ValueError:return (1,v.casefold())
        rev=getattr(t,'_sort',('',False))==(c,False); t._sort=(c,rev)
        for pos,i in enumerate(sorted(t.get_children(),key=key,reverse=rev)):t.move(i,'',pos)
        for colname in t['columns']:t.heading(colname,text=colname+(' ↓' if rev else ' ↑') if colname==c else colname)
    def build_overview(self):
        self.title=tk.Label(self.overview,text='Awaiting save import',bg=BG,fg=TEXT,font=('Segoe UI',20,'bold'),anchor='w'); self.title.pack(fill='x',pady=(0,5))
        self.meta=ttk.Label(self.overview,text='Open a save to initialise the dashboard.',foreground=MUTED); self.meta.pack(anchor='w',pady=(0,12))
        grid=ttk.Frame(self.overview); grid.pack(fill='x'); self.kpis={}
        for i,(key,label) in enumerate([('cash','PERSONAL TREASURY'),('accounts','STATION ACCOUNTS'),('total','COMBINED CASH'),('stations','OWNED STATIONS'),('fleet','SHIP COMPONENTS'),('failed','SHIPS WITH FAILED FLAG')]):
            card=tk.Frame(grid,bg=PANEL,padx=16,pady=11); card.grid(row=i//3,column=i%3,sticky='nsew',padx=4,pady=4); grid.columnconfigure(i%3,weight=1)
            tk.Label(card,text=label,bg=PANEL,fg=MUTED,font=('Segoe UI',10),anchor='w').pack(fill='x'); val=tk.Label(card,text='—',bg=PANEL,fg=ACCENT,font=('Segoe UI',19,'bold'),anchor='w'); val.pack(fill='x'); self.kpis[key]=val
        banner=ttk.Frame(self.overview);banner.pack(fill='x',pady=(8,0));self.incident_label=ttk.Label(banner,text='Incident centre · awaiting checkpoint',foreground=MUTED);self.incident_label.pack(side='left');ttk.Button(banner,text='View incidents',command=self.open_incidents).pack(side='right')
        chart_header=ttk.Frame(self.overview);chart_header.pack(fill='x',pady=(12,4));ttk.Label(chart_header,text='Cash reserves / recent checkpoints',font=('Segoe UI',13,'bold')).pack(side='left');ttk.Button(chart_header,text='Open history',command=lambda:self.tabs.select(self.history_view.frame)).pack(side='right');chart_frame=tk.Frame(self.overview,bg=PANEL,height=164);chart_frame.pack(fill='x');chart_frame.pack_propagate(False);self.cash_chart=CashChart(chart_frame)
        self.setup=ttk.Frame(self.overview);self.setup.pack(fill='x',pady=6,before=chart_header);ttk.Label(self.setup,text='Setup: import a save and local game reference to unlock all tools.',foreground=MUTED,wraplength=700).pack(side='left');ttk.Button(self.setup,text='Import reference',command=lambda:self.adviser_view.import_refs()).pack(side='right')
        ttk.Label(self.overview,text='Industrial status  /  production-cycle snapshots',font=('Segoe UI',13,'bold'),padding=(0,14,0,6)).pack(anchor='w')
        self.production_tree=self.make_tree(self.overview,('Station','ID','Producing','Recorded cycles','S/M dock components','Pier components'),(410,80,100,125,150,130),8)
        self.production_tree.bind('<Double-1>',self.jump_station)
        ttk.Label(self.overview,text='Double-click a station to inspect its wares. A dock component may still be under construction.',foreground=MUTED,wraplength=1000).pack(anchor='w',pady=6)
    def build_stations(self):
        toolbar=ttk.Frame(self.stations); toolbar.pack(fill='x',pady=(0,6)); ttk.Label(toolbar,text='Filter stations:').pack(side='left'); self.station_filter=tk.StringVar(); ttk.Entry(toolbar,textvariable=self.station_filter,width=42).pack(side='left',padx=8); self.station_filter.trace_add('write',lambda *_:self.fill_stations())
        pane=ttk.Panedwindow(self.stations,orient='vertical'); pane.pack(fill='both',expand=True)
        top=ttk.Frame(pane); bottom=ttk.Frame(pane); pane.add(top,weight=2); pane.add(bottom,weight=3)
        self.station_tree=self.make_tree(top,('ID','Station name','Account Cr','Minimum Cr','Production','Dock / pier'),(85,430,120,120,100,100),7); self.station_tree.bind('<<TreeviewSelect>>',self.show_station)
        self.station_label=ttk.Label(bottom,text='Select a station',font=('Segoe UI',13,'bold')); self.station_label.pack(anchor='w',pady=5)
        self.station_tabs=ttk.Notebook(bottom); self.station_tabs.pack(fill='both',expand=True)
        def tab(name,cols,widths):
            f=ttk.Frame(self.station_tabs); self.station_tabs.add(f,text=name); return self.make_tree(f,cols,widths,7)
        self.wares=tab('Wares & trade',('Ware','Stock','Buy override','Sell override¹','Buy offer','Sell offer','Buy rule ID','Sell rule ID'),(190,100,120,120,100,100,100,100))
        self.cycles=tab('Production',('Ware','Module macro','State','Cycle start','Cycle end'),(180,400,110,140,140))
        self.docks=tab('Modules / plan',('Record','Class','Macro','Construction ref'),(125,150,470,150))
        self.drones=tab('Drones',('Drone','Raw macro','Available','Unavailable'),(180,420,100,100))
        self.reservations=tab('Reservations',('Ware','Amount','Buyer ref','Seller ref','Reserver ref','Flags'),(180,90,120,120,120,250))
        ttk.Label(bottom,text='¹ Raw sell override: zero/missing amount differs from no override. — = no recorded value. Trade rule IDs are raw.',foreground=MUTED,wraplength=1100).pack(anchor='w',pady=4)
    def build_fleet(self):
        bar=ttk.Frame(self.fleet); bar.pack(fill='x',pady=(0,7)); ttk.Label(bar,text='Filter fleet:').pack(side='left'); self.ship_filter=tk.StringVar(); ttk.Entry(bar,textvariable=self.ship_filter,width=35).pack(side='left',padx=8); self.ship_filter.trace_add('write',lambda *_:self.fill_fleet()); self.only_failed=tk.BooleanVar(); ttk.Checkbutton(bar,text='Active failed flags only',variable=self.only_failed,command=self.fill_fleet).pack(side='left')
        self.fleet_tree=self.make_tree(self.fleet,('ID','Ship / macro','Class','Commander','Group','Current orders','Failed'),(85,290,65,105,60,340,75),15); self.fleet_tree.bind('<<TreeviewSelect>>',self.show_ship)
        self.ship_detail=tk.Text(self.fleet,height=8,bg=PANEL,fg=TEXT,insertbackground=TEXT,relief='flat',font=('Consolas',10),wrap='word',padx=10,pady=10); self.ship_detail.pack(fill='x',pady=8); self.ship_detail.configure(state='disabled')
    def build_intel(self):
        ttk.Label(self.intel,text='All factions found in this save — includes civilian ships, raw component counts, potential spoilers.',foreground=MUTED).pack(anchor='w',pady=8)
        self.faction_tree=self.make_tree(self.intel,('Faction','Faction ID','S','M','L','XL','Total ships','Stations'),(220,140,90,90,90,90,120,100),16)
    def choose(self):
        if self.loading:return
        base=Path(self.prefs.get('import_dir') or Path.home()/'Documents'/'Egosoft'/'X4')
        p=filedialog.askopenfilename(title='Open X4 save',initialdir=str(base if base.exists() else Path.home()),filetypes=[('X4 saves / GI snapshots','*.gz *.xml *.json'),('All files','*.*')]);
        if p:self.save_preferences(import_dir=str(Path(p).parent));self.load(p)
    def load(self,p,automatic=False):
        if self.loading:return
        self.import_sources.add(Path(p).resolve()); self.loading=True; self.load_started=time.monotonic(); self.open_btn.configure(state='disabled'); self.status.set('Reading '+Path(p).name+' … Previous view retained until successful.')
        def worker():
            try:self.result.put((True,read_stable(p),p,automatic))
            except Exception as e:
                from .import_checks import explain_error
                self.result.put((False,explain_error(e),p,automatic))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            ok,data,p,automatic=self.result.get_nowait()
            self.loading=False; self.open_btn.configure(state='normal')
            if ok:
                snapshot,sig=data; note='History unavailable'
                if self.history is not None:
                    try:
                        i,created=self.history.add(snapshot);note=f'Checkpoint #{i} '+('archived' if created else 'already in history');self.history_view.refresh(i if created else None);snapshot=self.history.get(i)
                    except Exception as e:
                        note='History write failed: '+str(e);messagebox.showerror('History error',str(e),parent=self.root)
                old_tab=self.tabs.select();self.render(snapshot,note+f" · {time.monotonic()-self.load_started:.1f}s import")
                if (automatic or old_tab==str(self.setup_view.frame)) and old_tab:self.tabs.select(old_tab)
                if self.watch_path and Path(p)==self.watch_path:self.watch_seen=sig;self.watch_failed=None;self.watch_label.configure(text='Watching '+self.watch_path.name+' · last import successful')
            else:
                self.status.set('Import failed. Previous data unchanged. '+data)
                if automatic:
                    self.watch_failed=self.watch_candidate;self.watch_label.configure(text='Watch import failed; next file change will retry. Manual import can retry now.')
                else:messagebox.showerror('Save import failed',data,parent=self.root)
        except queue.Empty:pass
        except Exception:
            self.loading=False;self.open_btn.configure(state='normal')
            self.status.set('Unable to display imported checkpoint. Archive may contain it; reopen a known good checkpoint or import another save.')
            messagebox.showerror('Display failed','The import could not be displayed. The archive may already contain the checkpoint. No game files were changed. Please report the steps using the support summary.',parent=self.root)
        finally:self._poll_job=self.root.after(100,self.poll)
    def toggle_watch(self):
        if self.watch_path:
            self.watch_path=None;self.watch_btn.configure(text='Resume monitoring');self.watch_label.configure(text='Monitoring off · previous location remembered');return
        saved=self.prefs.get('watch_path')
        if saved and Path(saved).is_file():self.start_watch(saved)
        else:self.choose_watch()
    def choose_watch(self):
        last=Path(self.prefs.get('watch_path') or self.prefs.get('import_dir') or Path.home())
        base=last.parent if last.suffix.lower() in ('.xml','.gz') else last
        p=filedialog.askopenfilename(title='Choose a quicksave to monitor',initialdir=str(base if base.is_dir() else Path.home()),initialfile=last.name if last.suffix.lower() in ('.xml','.gz') else '',filetypes=[('X4 XML saves','*.gz *.xml')])
        if p and Path(p).suffix.lower() in ('.gz','.xml'):self.start_watch(p)
    def start_watch(self,p):
        self.save_preferences(watch_path=str(p));self.watch_path=Path(p);self.watch_seen=None;self.watch_candidate=None;self.watch_ticks=0;self.watch_failed=None;self.watch_btn.configure(text='Stop watching');self.watch_label.configure(text='Watching '+self.watch_path.name+' · waiting for a stable file')
    def watch_poll(self):
        if self.watch_path and not self.loading:
            try:
                sig=signature(self.watch_path)
                if sig!=self.watch_candidate:self.watch_candidate=sig;self.watch_ticks=1
                else:self.watch_ticks+=1
                if self.watch_ticks>=3 and sig!=self.watch_seen and sig!=self.watch_failed:self.load(str(self.watch_path),automatic=True)
            except OSError:
                self.watch_candidate=None;self.watch_ticks=0;self.watch_label.configure(text='Watched save temporarily unavailable')
        self._watch_job=self.root.after(3000,self.watch_poll)
    def close(self):
        for job in (self._watch_job,self._poll_job):
            try:self.root.after_cancel(job)
            except tk.TclError:pass
        if self.history:self.history.close()
        self.root.destroy()
    def export(self):
        if self.snapshot is None:return
        if not messagebox.askyesno('Export active snapshot',f'Export {self.active_label} ({duration(self.snapshot["game_seconds"])})? Full raw snapshot may contain spoilers. No automatic upload.'):return
        p=filedialog.asksaveasfilename(title='Export snapshot for ChatGPT',defaultextension='.json',filetypes=[('JSON','*.json')],initialfile='galactic_intelligence_snapshot.json',initialdir=self.export_directory())
        if p:
            if not self.safe_export(p):messagebox.showerror('Export','Choose a folder outside the game installation and saves.');return
            if Path(p).suffix.lower()!='.json': messagebox.showerror('Export','Choose a .json output filename.');return
            try:Path(p).write_text(json.dumps(self.snapshot,indent=2,ensure_ascii=False)+'\n',encoding='utf-8'); self.remember_export(p); self.status.set('Snapshot exported to '+p)
            except OSError as e:messagebox.showerror('Export failed',str(e))
    def render(self,s,note="Snapshot only"):
        match=re.search(r'checkpoint #(\d+)',note,re.I);self.active_id=int(match.group(1)) if match else None;self.active_label=f'checkpoint #{self.active_id}' if self.active_id else 'unarchived snapshot';self.active.set(f'Viewing: {self.active_label} · {duration(s["game_seconds"])} · {s["save_name"]}')
        self.snapshot=s; self.station_map={r['id']:r for r in s['player_stations']}; self.ship_map={r['id']:r for r in s['player_ships']}; cash=s['player_credits']; accounts=sum(balance(r) or 0 for r in s['player_stations']); version=s['game_version']; display=f'{int(version)//100}.{int(version)%100:02d}' if str(version).isdigit() else str(version)
        self.title.configure(text=s['save_name'] or 'Unnamed save'); self.meta.configure(text=f"{s['player_name']}  ·  Game {display}  ·  {duration(s['game_seconds'])}  ·  {s['source_name']}")
        values={'cash':cash,'accounts':accounts,'total':cash+accounts,'stations':s['player_station_count'],'fleet':s['player_ship_component_count'],'failed':sum(failed(r) for r in s['player_ships'])}
        for k,v in values.items():self.kpis[k].configure(text=credits(v)+(' Cr' if k in ('cash','accounts','total') else ''))
        self.cash_chart.render(self.history,s)
        self.kpis['failed'].configure(fg='#e7bd79' if values['failed'] else ACCENT)
        if self.references.get('recipes'):self.setup.pack_forget()
        clear(self.production_tree)
        for r in s['player_stations']:
            if r['production']:
                self.production_tree.insert('', 'end',iid=r['id'],values=(r.get('name',r['macro']).strip(),r['code'],sum(p.get('state')=='producing' for p in r['production']),len(r['production']),sum(m['class']=='dockarea' for m in r['modules']),sum(m['class']=='pier' for m in r['modules'])))
        self.fill_stations(); self.fill_fleet(); clear(self.faction_tree)
        for f,c in sorted(s['faction_component_counts'].items(),key=lambda x:sum(x[1].get(k,0) for k in SHIP_CLASSES),reverse=True):
            self.faction_tree.insert('','end',values=(faction_name(f),f,*[c.get('ship_'+k,0) for k in ('s','m','l','xl')],sum(c.get(k,0) for k in SHIP_CLASSES),c.get('station',0)))
        self.diagnostic_view.render(s);self.strategic_view.render(s);self.adviser_view.render(s);n=self.command_view.render(s);self.industry_view.render(s);self.incident_label.configure(text=f'{n} ship(s) absent since previous checkpoint — cause unverified' if n else 'No missing ships in previous comparison' if n==0 else 'No unambiguous earlier checkpoint',foreground='#e7bd79' if n else MUTED);self.save_preferences(campaign_guid=s['campaign_guid']); self.export_btn.configure(state='normal'); self.status.set('Loaded '+s['source_name']+'  ·  '+('Target version 9.00' if version=='900' else 'Untested game version; verify results')+'  ·  '+note); self.tabs.select(self.overview)
        if hasattr(self,'setup_view'):self.setup_view.refresh()
    def fill_stations(self):
        if not self.snapshot:return
        clear(self.station_tree)
        for r in self.snapshot['player_stations']:
            if self.station_filter.get().casefold() not in (r.get('code','')+' '+r.get('name',r['macro'])).casefold():continue
            a=r['account'] or {}; p=r['production']; docks=sum(m['class']=='dockarea' for m in r['modules']); piers=sum(m['class']=='pier' for m in r['modules']); self.station_tree.insert('','end',iid=r['id'],values=(r['code'],r.get('name',r['macro']).strip(),number(balance(r)),number(a.get('min')),f"{sum(x.get('state')=='producing' for x in p)}/{len(p)}" if p else '—',f'{docks} / {piers}'))
        children=self.station_tree.get_children()
        if children:self.station_tree.selection_set(children[0]); self.show_station()
        else:self.station_label.configure(text='No matching stations'); [clear(t) for t in (self.wares,self.cycles,self.docks,self.drones,self.reservations)]
    def jump_station(self,_):
        selected=self.production_tree.selection()
        if selected:
            self.station_filter.set(''); self.tabs.select(self.stations); self.station_tree.selection_set(selected[0]); self.station_tree.see(selected[0]); self.show_station()
    def show_station(self,*_):
        ids=self.station_tree.selection()
        if not ids:return
        r=self.station_map[ids[0]]; self.station_label.configure(text=f"{r['code']}  /  {r.get('name',r['macro']).strip()}")
        for t in (self.wares,self.cycles,self.docks,self.drones,self.reservations):clear(t)
        keys=set(r['cargo'])|set(r['buy_overrides'])|set(r['sell_overrides'])|{o['ware'] for o in r['offers'] if 'ware' in o}|{w for ws in r['trade_settings'].values() for w in ws}
        for w in sorted(keys,key=ware):
            rule=r['trade_rules'].get(w,{}); self.wares.insert('','end',values=(ware(w),number(r['cargo'].get(w,0)),number(r['buy_overrides'].get(w)),number(r['sell_overrides'].get(w)),number(offer_qty(r,w,'buy')),number(offer_qty(r,w,'sell')),rule.get('buy','—'),rule.get('sell','—')))
        for p in r['production']:self.cycles.insert('','end',values=(ware(p.get('ware') or 'unknown'),p.get('module',''),p.get('state','—'),p.get('start','—'),p.get('end','—')))
        for m in r['modules']:self.docks.insert('','end',values=('Component',m.get('class'),m.get('macro'),m.get('construction','—')))
        for m in r['planned_modules']:self.docks.insert('','end',values=('Plan entry','—',m.get('macro'),m.get('id','—')))
        for d in sorted(set(r['drones_available'])|set(r['drones_unavailable'])):self.drones.insert('','end',values=(drone_name(d),d,r['drones_available'].get(d,0),r['drones_unavailable'].get(d,0)))
        for x in r['reservations']:self.reservations.insert('','end',values=(ware(x.get('ware','')),x.get('amount','—'),x.get('buyer','—'),x.get('seller','—'),x.get('reserver','—'),x.get('flags','—')))
    def fill_fleet(self):
        if not self.snapshot:return
        clear(self.fleet_tree)
        for r in self.snapshot['player_ships']:
            text=' '.join((r.get('code',''),ship_name(r,self.references),r.get('macro',''),r.get('commander_code',''),r.get('commander_name','')))
            if self.ship_filter.get().casefold() not in text.casefold() or self.only_failed.get() and not failed(r):continue
            orders=', '.join(o.get('order','') for o in r['orders']); self.fleet_tree.insert('','end',iid=r['id'],values=(r.get('code',''),ship_name(r,self.references),r['class'].replace('ship_','').upper(),r.get('commander_code','—'),r.get('group') or '—',orders,'Yes' if failed(r) else 'No'))
        ch=self.fleet_tree.get_children()
        if ch:self.fleet_tree.selection_set(ch[0]); self.show_ship()
        else:self.ship_detail.configure(state='normal'); self.ship_detail.delete('1.0','end'); self.ship_detail.configure(state='disabled')
    def show_ship(self,*_):
        ids=self.fleet_tree.selection()
        if not ids:return
        r=self.ship_map[ids[0]]; text=f"{r.get('code')} | {ship_name(r,self.references)}\nModel ID: {r.get('macro','—')}\nCommander: {r.get('commander_name','—')} · Group {r.get('group') or '—'}\nCargo: "+(', '.join(f'{ware(w)} {credits(n)}' for w,n in r['cargo'].items()) or 'None recorded')+'\nAvailable drones: '+(', '.join(f'{drone_name(m)}: {n}' for m,n in r['drones_available'].items()) or 'None recorded')+'\nCurrent orders: '+(', '.join(f"{o.get('order')} ({o.get('state','state unspecified')})" for o in r['orders']) or 'None recorded')+'\nStored failed-order messages (may be historical): '+(' | '.join(o.get('message','Unspecified') for o in r['failed_orders']) or 'None')
        self.ship_detail.configure(state='normal'); self.ship_detail.delete('1.0','end'); self.ship_detail.insert('1.0',text); self.ship_detail.configure(state='disabled')

def main():
    import argparse
    cli=argparse.ArgumentParser(description='Galactic Intelligence')
    cli.add_argument('--test-profile',action='store_true',help='Use separate local beta history and preferences')
    cli.add_argument('save',nargs='?')
    args=cli.parse_args()
    root=tk.Tk()
    profile = beta_path(default_path()) if args.test_profile else default_path()
    if not require_runtime_consent(root, profile.parent):
        root.destroy()
        raise SystemExit(0)
    app=App(root,db_path=profile if args.test_profile else None,beta=args.test_profile)
    if args.save:root.after(100,lambda:app.load(args.save))
    root.mainloop()


if __name__ == '__main__':
    main()
