"""Industrial Intelligence workspace for the Tkinter application."""
import json
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from collections import Counter
from .diagnostics import analyze, SEVERITIES

COLORS={'High':'#ff9a91','Review':'#eac080','Monitor':'#a1c3e2','Improved':'#80d8bc','Info':'#a1c3e2'}

class DiagnosticView:
    def __init__(self,app,frame):
        from .app import BG,PANEL,TEXT,MUTED
        self.app=app; self.data=None; self.previous_note=''; self.frame=frame
        self.heading=ttk.Label(frame,text='Industrial Intelligence',font=('Segoe UI',18,'bold'));self.heading.pack(anchor='w')
        self.context=ttk.Label(frame,text='Import or restore a checkpoint to analyse.',foreground=MUTED,wraplength=1080);self.context.pack(fill='x',pady=(2,8))
        cards=ttk.Frame(frame);cards.pack(fill='x');self.cards={}
        for i,(key,label) in enumerate([('High','HIGH PRIORITY'),('Review','REVIEW'),('Monitor','MONITOR'),('Improved','IMPROVED')]):
            box=tk.Frame(cards,bg=PANEL,padx=12,pady=8);box.grid(row=0,column=i,sticky='nsew',padx=3);cards.columnconfigure(i,weight=1)
            tk.Label(box,text=label,bg=PANEL,fg=MUTED,font=('Segoe UI',9)).pack(anchor='w')
            v=tk.Label(box,text='—',bg=PANEL,fg=COLORS[key],font=('Segoe UI',20,'bold'));v.pack(anchor='w');self.cards[key]=v
        controls=ttk.Frame(frame);controls.pack(fill='x',pady=8)
        ttk.Label(controls,text='Station:').pack(side='left');self.station=ttk.Combobox(controls,state='readonly',width=43,values=['All stations']);self.station.set('All stations');self.station.pack(side='left',padx=5);self.station.bind('<<ComboboxSelected>>',lambda _:self.fill())
        ttk.Label(controls,text='Priority:').pack(side='left',padx=(12,0));self.level=ttk.Combobox(controls,state='readonly',width=13,values=['All',*SEVERITIES]);self.level.set('All');self.level.pack(side='left',padx=5);self.level.bind('<<ComboboxSelected>>',lambda _:self.fill())
        ttk.Button(controls,text='Export findings',command=self.export).pack(side='right')
        self.tabs=ttk.Notebook(frame);self.tabs.pack(fill='both',expand=True)
        self.trees={};self.details={};self.visible={}
        specs=[('findings','Priority findings',('Priority','Station ID','Finding','Basis'),(90,100,510,180)),('coverage','Resource coverage',('Station ID','Ware','Stock','Ref. units/h','Hours','Inbound reserved','If received h','Earlier h'),(90,150,100,115,90,135,115,100)),('logistics','Logistics',('Ship ID','Ship / model','Commander','Assessment','Earlier flag'),(90,245,100,360,100)),('stations','Station health',('Station ID','Station','Producing / cycles','Assigned','Failed flags','S/M clear / build','Pier clear / build'),(90,330,125,90,95,145,140))]
        for key,title,cols,widths in specs:
            f=ttk.Frame(self.tabs,padding=7);self.tabs.add(f,text=title)
            if key=='coverage':ttk.Label(f,text='Reference scenario rates only (4 recipes, X4 9.00). Not live rates; HQ and other unsupported recipes omitted.',foreground=MUTED,wraplength=1050).pack(fill='x',pady=(0,5))
            if key=='logistics':ttk.Label(f,text='Active failed flags only. Likely waiting is an inference, not a proven cause. Earlier flag does not measure duration.',foreground=MUTED,wraplength=1050).pack(fill='x',pady=(0,5))
            if key=='stations':ttk.Label(f,text='Clear = no explicit state flag, not confirmed usable. Build = construction flag. Direct subordinates only.',foreground=MUTED,wraplength=1050).pack(fill='x',pady=(0,5))
            t=app.make_tree(f,cols,widths,5);self.trees[key]=t
            for level,color in COLORS.items():t.tag_configure(level,foreground=color)
            bar=ttk.Frame(f);bar.pack(fill='x',pady=(5,3));ttk.Label(bar,text='Evidence and recommended action',font=('Segoe UI',11,'bold')).pack(side='left');ttk.Button(bar,text='Open selected asset',command=lambda k=key:self.open_asset(k)).pack(side='right')
            detail_frame=ttk.Frame(f);detail_frame.pack(fill='x');detail=tk.Text(detail_frame,height=5,wrap='word',bg=PANEL,fg=TEXT,relief='flat',font=('Segoe UI',10),padx=10,pady=8,state='disabled');detail.pack(side='left',fill='both',expand=True);sb=ttk.Scrollbar(detail_frame,command=detail.yview);sb.pack(side='right',fill='y');detail.configure(yscrollcommand=sb.set);self.details[key]=detail
            t.bind('<<TreeviewSelect>>',lambda _,k=key:self.show(k));t.bind('<Double-1>',lambda _,k=key:self.open_asset(k))
        ttk.Label(frame,text='Read-only rules · Stock snapshots and explicit reservations, not delivered quantities, actual profit or continuous uptime.',foreground=MUTED,wraplength=1050).pack(fill='x',pady=(7,0))
    def render(self,s):
        from .app import duration
        old=None; note='No earlier checkpoint for comparison.'
        if self.app.history:
            rows=[r for r in self.app.history.list(s['campaign_guid']) if r['game_time']<s['game_seconds']]
            if rows:
                last=rows[-1]; peers=[r for r in rows if r['game_time']==last['game_time']]
                if len(peers)==1:old=self.app.history.get(last['id']);note=f"Compared with #{last['id']} at {duration(last['game_time'])}. Reloads may branch history."
                else:note='Earlier game time has multiple variants; automatic comparison withheld.'
        self.data=analyze(s,old);self.previous_note=note
        self.context.configure(text=f"{s['save_name']} · {duration(s['game_seconds'])} | {note}")
        counts=Counter(r['severity'] for r in self.data['findings'])
        for k,v in self.cards.items():v.configure(text=str(counts[k]))
        self.station_map={f"{r['station']} · {r['name']}":r['station'] for r in self.data['stations']}
        values=['All stations',*self.station_map];self.station['values']=values
        if self.station.get() not in values:self.station.set(values[0])
        self.fill()
    def fill(self):
        from .app import clear,ware,ship_name
        if self.data is None:return
        selected=self.station_map.get(self.station.get());level=self.level.get()
        for k,t in self.trees.items():
            clear(t);self.visible[k]={}
            for r in self.data[k]:
                st=r.get('station',r.get('commander',''))
                if selected and st!=selected:continue
                tags=()
                if k=='findings':
                    if level!='All' and r['severity']!=level:continue
                    values=(r['severity'],st or '—',(ware(r['ware'])+r['title'][len(r['ware']):] if r['ware'] and r['title'].startswith(r['ware']+':') else r['title']),r['confidence']);tags=(r['severity'],)
                elif k=='coverage':
                    values=(st,ware(r['ware']),f"{r['stock']:,}",f"{r['rate']:,}",f"{r['hours']:.2f}",f"{r['incoming']:,}",f"{r['after_reserved']:.2f}",f"{r['previous_hours']:.2f}" if r['previous_hours'] is not None else '—');tags=('High' if r['hours']<0.5 else 'Review' if r['hours']<1 else 'Info',)
                elif k=='logistics':
                    values=(r['ship'],ship_name({'macro':r['name']},self.app.references),st or '—',r['status'],'Yes' if r['repeat'] else '—');tags=('Monitor' if r['status'].startswith('Likely') else 'Review',)
                else:
                    values=(st,r['name'],f"{r['producing']}/{r['cycles']}" if r['cycles'] else '—',r['assigned'],r['failed'],f"{r['dock']['unflagged']} / {r['dock']['construction']}",f"{r['pier']['unflagged']} / {r['pier']['construction']}")
                i=t.insert('','end',values=values,tags=tags);self.visible[k][i]=r
            rows=t.get_children()
            if rows:t.selection_set(rows[0])
            self.show(k)
    def row(self,k):
        sel=self.trees[k].selection();return self.visible.get(k,{}).get(sel[0]) if sel else None
    def show(self,k):
        from .app import ware
        r=self.row(k);txt='No matching records.'
        if r:
            if k=='findings':txt=f"{r['title']}  |  {r['station_name'] or 'Empire'}\n{r['evidence']}\nAction: {r['action']}\nBasis: {r['confidence']} · {r['rule']}"
            elif k=='coverage':txt=f"{r['name']} — {ware(r['ware'])}\nStock {r['stock']:,} / reference consumption {r['rate']:,} per hour = {r['hours']:.2f} hours. If all {r['incoming']:,} explicitly addressed inbound reservations arrive: {r['after_reserved']:.2f} hours.\nReference rates from Culture station review, not extracted from save; actual workforce, production and arrivals may differ."
            elif k=='logistics':txt=f"{r['ship']} · {r['name']} · Commander {r['commander'] or 'unresolved'}\n{r['evidence']}\nAction: {r['action']}"
            else:txt=f"{r['name']}\n{r['producing']} producing of {r['cycles']} recorded cycles; {r['assigned']} direct subordinates. Dock state flags: S/M {r['dock']}; pier {r['pier']}.\nReference coverage {'available' if r['coverage_supported'] else 'not available for this station'}; no production records does not imply a fault."
        t=self.details[k];t.configure(state='normal');t.delete('1.0','end');t.insert('1.0',txt);t.configure(state='disabled')
    def open_asset(self,k):
        r=self.row(k)
        if not r:return
        ship=r.get('ship') if k=='logistics' else None
        if ship:
            self.app.ship_filter.set('');self.app.only_failed.set(False);self.app.fill_fleet();m=next((x for x in self.app.snapshot['player_ships'] if x['code']==ship),None)
            if m:self.app.tabs.select(self.app.fleet);self.app.fleet_tree.selection_set(m['id']);self.app.fleet_tree.see(m['id']);self.app.show_ship()
        else:
            m=next((x for x in self.app.snapshot['player_stations'] if x['code']==r.get('station')),None)
            if m:self.app.station_filter.set('');self.app.fill_stations();self.app.tabs.select(self.app.stations);self.app.station_tree.selection_set(m['id']);self.app.station_tree.see(m['id']);self.app.show_station()
    def export(self):
        if self.data is None:return
        path=filedialog.asksaveasfilename(title='Export diagnostic report',defaultextension='.json',filetypes=[('JSON','*.json')],initialfile='galactic_intelligence_diagnostics.json',initialdir=self.app.export_directory())
        if not path:return
        if not self.app.safe_export(path):messagebox.showerror('Export','Choose a folder outside the game installation and saves.');return
        if Path(path).suffix.lower()!='.json':messagebox.showerror('Export','Choose a .json output filename.');return
        from .app import VERSION
        try:
            data={'diagnostics_version':VERSION,'campaign_guid':self.app.snapshot['campaign_guid'],'save_name':self.app.snapshot['save_name'],'game_seconds':self.app.snapshot['game_seconds'],'comparison_note':self.previous_note,**self.data}
            Path(path).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
            self.app.remember_export(path);self.app.status.set('Diagnostic report exported: '+path)
        except OSError as e:messagebox.showerror('Export failed',str(e))
