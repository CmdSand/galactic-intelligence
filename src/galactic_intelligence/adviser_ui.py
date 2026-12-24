"""Local strategic briefing, manual action tracker and reference import."""
import json, tkinter as tk, webbrowser
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from .adviser import Actions,briefing,markdown,previous_checkpoint
from .reference import read_reference,MAP_URL
from .strategic_adviser import OBJECTIVES,QUESTIONS,recommendations,ranked,answer,shortlist
from collections import Counter
BG="#0b1420"; PANEL="#142538"; TEXT="#e6eff8"; MUTED="#9bb1c7"; ACCENT="#80d8bc"

class AdviserView:
    def __init__(self,app,frame):
        self.app=app;self.frame=frame;self.data=None;self.rows=[];self.actions=Actions(app.history) if app.history else None
        ttk.Label(frame,text='Strategic Adviser',font=('Segoe UI',19,'bold')).pack(anchor='w')
        self.note=ttk.Label(frame,text='Import a checkpoint first.');self.note.pack(fill='x',pady=6)
        bar=ttk.Frame(frame);bar.pack(fill='x');ttk.Button(bar,text='Export briefing (.md)',command=lambda:self.export(False)).pack(side='left');ttk.Button(bar,text='Export for ChatGPT (.json)',command=lambda:self.export(True)).pack(side='left',padx=4);ttk.Button(bar,text='Import game names…',command=self.import_refs).pack(side='right');ttk.Button(bar,text='Open Veanturverse map',command=lambda:webbrowser.open(MAP_URL)).pack(side='right',padx=4)
        self.include_full_factions=tk.BooleanVar(value=False);ttk.Checkbutton(frame,text='Include full-save faction history in exports (spoilers)',variable=self.include_full_factions).pack(anchor='w',pady=(4,0));self.tabs=ttk.Notebook(frame);self.tabs.pack(fill='both',expand=True,pady=(8,0))
        self.objective=tk.StringVar(value=OBJECTIVES[0]);self.question=tk.StringVar(value=next(iter(QUESTIONS)))
        self.home=ttk.Frame(self.tabs,padding=8);self.tabs.add(self.home,text='Your briefing')
        self.recpage=ttk.Frame(self.tabs,padding=8);self.tabs.add(self.recpage,text='Recommendations')
        self.qpage=ttk.Frame(self.tabs,padding=8);self.tabs.add(self.qpage,text='Guided questions')
        self.home_body=self.scroll_area(self.home);self.rec_body=self.scroll_area(self.recpage)
        qbar=ttk.Frame(self.qpage);qbar.pack(fill='x',pady=(0,8));ttk.Label(qbar,text='Choose a question:').pack(side='left');q=ttk.Combobox(qbar,textvariable=self.question,values=list(QUESTIONS),state='readonly',width=49);q.pack(side='left',padx=8);q.bind('<<ComboboxSelected>>',lambda _:self.render_cards());self.q_body=self.scroll_area(self.qpage)
        report=ttk.Frame(self.tabs,padding=6);self.tabs.add(report,text='Technical details');self.text=tk.Text(report,bg='#18283a',fg='#e6eff8',wrap='word',font=('Segoe UI',11),padx=12,pady=10);scroll=ttk.Scrollbar(report,command=self.text.yview);scroll.pack(side='right',fill='y');self.text.configure(yscrollcommand=scroll.set,state='disabled');self.text.pack(fill='both',expand=True)
        log=ttk.Frame(self.tabs,padding=6);self.tabs.add(log,text='Action plan');self.log=log;bar=ttk.Frame(log);bar.pack(fill='x');ttk.Label(bar,text='Action:').pack(side='left');self.title=tk.StringVar();ttk.Entry(bar,textvariable=self.title,width=42).pack(side='left',padx=4);ttk.Button(bar,text='Record at current checkpoint',command=self.add).pack(side='left')
        bar=ttk.Frame(log);bar.pack(fill='x',pady=5);ttk.Label(bar,text='Station (optional):').pack(side='left');self.station=ttk.Combobox(bar,state='readonly',width=34);self.station.pack(side='left',padx=5);self.station.bind('<<ComboboxSelected>>',lambda _:self.fill_wares());ttk.Label(bar,text='Ware (optional):').pack(side='left');self.ware=ttk.Combobox(bar,state='readonly',width=22);self.ware.pack(side='left',padx=5)
        self.tree=app.make_tree(log,('Action','Baseline #','Station','Ware','Status','Observed comparison'),(260,90,95,120,80,420),10);ttk.Button(log,text='Mark complete / reopen selected',command=self.toggle).pack(anchor='w',pady=6);self.action_summary=ttk.Label(log,text='No actions yet.');self.action_summary.pack(anchor='w');self.action_detail=ttk.Label(log,text='Select an action for its full comparison.',wraplength=780);self.action_detail.pack(fill='x',pady=6);self.tree.bind('<<TreeviewSelect>>',self.show_action)
        ttk.Label(log,text='User-authored notes; no automatic attribution or changes to the game. Select a later checkpoint to assess.',wraplength=1000).pack(anchor='w')
        ttk.Label(frame,text='Offline rules only · No AI service · Manual exports only · Snapshot evidence, not live conditions.',wraplength=1000).pack(side='bottom',fill='x',before=self.tabs,pady=(4,0));self.render_cards()
    def scroll_area(self,parent):
        canvas=tk.Canvas(parent,bg=BG,highlightthickness=0);scroll=ttk.Scrollbar(parent,orient='vertical',command=canvas.yview);scroll.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True);canvas.configure(yscrollcommand=scroll.set)
        body=tk.Frame(canvas,bg=BG);win=canvas.create_window((0,0),window=body,anchor='nw');body.bind('<Configure>',lambda _:canvas.configure(scrollregion=canvas.bbox('all')));canvas.bind('<Configure>',lambda e:canvas.itemconfigure(win,width=e.width));body.canvas=canvas
        def wheel(e):canvas.yview_scroll(-1 if getattr(e,'num',0)==4 or getattr(e,'delta',0)>0 else 1,'units')
        body.wheel=wheel;canvas.bind('<MouseWheel>',wheel);canvas.bind('<Button-4>',wheel);canvas.bind('<Button-5>',wheel)
        return body
    def label(self,parent,text,colour=TEXT,size=11,bold=False,wrap=750,bg=None):
        l=tk.Label(parent,text=text,bg=bg or parent.cget('bg'),fg=colour,font=('Segoe UI',size,'bold' if bold else 'normal'),wraplength=wrap,justify='left',anchor='w');l.pack(fill='x',anchor='w',pady=(0,4));
        if wrap>=700:l.bind('<Configure>',lambda e:l.configure(wraplength=max(80,min(wrap,e.width-8))) if int(l.cget('wraplength'))!=max(80,min(wrap,e.width-8)) else None)
        return l
    def objective_changed(self):
        if self.app.snapshot:self.app.save_preferences(**{'adviser_objective:'+self.app.snapshot['campaign_guid']:self.objective.get()})
        self.render_cards()
    def render_cards(self):
        for p in (self.home_body,self.rec_body,self.q_body):
            for w in p.winfo_children():w.destroy()
            p.canvas.yview_moveto(0)
        if not self.data:
            for p in (self.home_body,self.rec_body,self.q_body):self.label(p,'Import a save to receive advice about your campaign.');
            return
        from .app import duration
        m=self.data['metrics'];c=self.data['comparison'];p=self.home_body
        self.label(p,'Welcome back, Commander.',size=20,bold=True)
        self.label(p,'Choose what you want to achieve. Advice is based on the checkpoint you are viewing.',MUTED)
        objective=ttk.Combobox(p,textvariable=self.objective,values=OBJECTIVES,state='readonly',width=32);objective.pack(anchor='w',pady=(0,12));objective.bind('<<ComboboxSelected>>',lambda _:self.objective_changed())
        strip=tk.Frame(p,bg=BG);strip.pack(fill='x',pady=(0,10))
        for i,(label,value) in enumerate([('Personal treasury',f"{m['cash']:,} Cr"),('Combined cash',f"{m['combined']:,} Cr"),('Owned stations',str(m['stations'])),('Ship records',str(m['ships']))]):
            tile=tk.Frame(strip,bg=PANEL,padx=10,pady=10);tile.grid(row=0,column=i,sticky='nsew',padx=(0,6));strip.columnconfigure(i,weight=1);self.label(tile,label,MUTED,10);self.label(tile,value,ACCENT,15,True)
        self.label(p,'What has changed?',size=14,bold=True)
        if c:
            delta=c['delta'];self.label(p,f"Since the previous comparable save ({c['hours']:.3f} game hours): combined cash {delta['combined']:+,} Cr; ships {delta['ships']:+d}; stations {delta['stations']:+d}. This is cash movement, not profit. Reloads may branch history.")
        else:self.label(p,'No unambiguous earlier checkpoint. Import another save to see changes.',MUTED)
        counts=Counter(r['priority'] for r in self.rows);self.label(p,f"{counts['Check first']} checks to prioritise · {counts['Review']} to review · {counts['Opportunity']} opportunities",ACCENT,12,True)
        coverage=sum(r['coverage_supported'] for r in self.data['diagnostics']['stations']);self.label(p,f'Resource coverage estimates available for {coverage} station(s); unsupported factories are not assessed for shortages.',MUTED,10)
        if not self.data['strategic_available']:self.label(p,'Galaxy and blueprint data unavailable; import a current XML save for market and territorial advice.',MUTED,10)
        self.label(p,'Suggested next steps',size=15,bold=True)
        ordered=ranked(self.rows,self.objective.get())
        tools=tk.Frame(p,bg=BG);tools.pack(fill='x',pady=(0,6));ttk.Button(tools,text='See all recommendations',command=lambda:self.tabs.select(self.recpage)).pack(side='left');ttk.Button(tools,text='Open action plan',command=lambda:self.tabs.select(self.log)).pack(side='left',padx=6)
        self.label(p,'Start with the first suggestion, then make any changes yourself in X4. Use the action plan to compare later saves.',MUTED,10)
        for i,r in enumerate(shortlist(self.rows,self.objective.get()),1):
            panel=tk.Frame(p,bg=PANEL,padx=12,pady=7);panel.pack(fill='x',pady=(0,6));colour={'Check first':'#f18d8d','Review':'#e7bd79','Opportunity':ACCENT,'Monitor':MUTED,'Improved':ACCENT}[r['priority']]
            self.label(panel,f"{i:02d}  ·  {r['priority']}  |  {r['title']}",colour,12,True);self.label(panel,r['asset'],MUTED,10);self.label(panel,r['meaning'],size=10);self.label(panel,'What to do: '+r['action'],size=10)
            ttk.Button(panel,text='Read recommendation',command=lambda x=r:self.open_recommendation(x)).pack(anchor='w')
        if not ordered:self.label(p,'No recommendations under the current rules; this is not proof of health.',MUTED)
        p=self.rec_body;self.label(p,'Recommendations · '+self.objective.get(),size=17,bold=True);self.label(p,'Urgent checks come first, then your chosen objective. Opportunities are investigations, not purchase instructions. Diagnostics cover only supported rules and recipes.',MUTED);self.show_cards(p,ordered)
        p=self.q_body;self.label(p,self.question.get(),size=16,bold=True);self.label(p,'Local guided analysis, not an AI conversation. Results use the same rules as Recommendations.',MUTED)
        if QUESTIONS[self.question.get()]=='capacity':self.label(p,'Do not buy ships based on a failed order alone. Actual delivery throughput is not measured; check these capacity signals and repeat after another save.',ACCENT)
        if QUESTIONS[self.question.get()]=='resources':self.label(p,'Coverage estimates are available only for supported recipes. A low stock snapshot does not prove a sustained shortage.',ACCENT)
        self.show_cards(p,answer(self.rows,self.question.get(),self.objective.get()))
        for p in (self.home_body,self.rec_body,self.q_body):
            def bind(w):
                if w.winfo_class() not in ('TCombobox','TEntry','Entry'):
                    for ev in ('<MouseWheel>','<Button-4>','<Button-5>'):w.bind(ev,p.wheel,add='+')
                for x in w.winfo_children():bind(x)
            bind(p)
    def show_cards(self,parent,rows):
        if parent==self.rec_body:self.card_widgets={}
        if not rows:self.label(parent,'No matching findings under the current rules. This does not establish that everything is healthy.',MUTED);return
        tracked={(a.get('recommendation') or {}).get('key') for a in self.actions.list(self.app.snapshot['campaign_guid']) if a['status']=='Open'} if self.actions and self.app.snapshot else set()
        for r in rows:
            panel=tk.Frame(parent,bg=PANEL,padx=14,pady=10);panel.pack(fill='x',pady=(0,8));
            if parent==self.rec_body:self.card_widgets[r['key']]=panel
            colour={'Check first':'#f18d8d','Review':'#e7bd79','Opportunity':ACCENT,'Monitor':MUTED,'Improved':ACCENT}[r['priority']]
            self.label(panel,r['priority'].upper(),colour,10,True);self.label(panel,r['title'],size=14,bold=True);self.label(panel,r['asset'],MUTED,10);self.label(panel,r['meaning']);self.label(panel,'What to do: '+r['action']);bar=tk.Frame(panel,bg=PANEL);bar.pack(fill='x',pady=4)
            evidence=tk.Frame(panel,bg=PANEL);self.label(evidence,'Basis: '+r['basis']+' · '+self.app.active_label,ACCENT,10,True);self.label(evidence,r['evidence'],MUTED,10)
            btn=ttk.Button(bar,text='Show evidence');btn.configure(command=lambda e=evidence,b=btn:self.toggle_evidence(e,b));btn.pack(side='left');ttk.Button(bar,text={'station':'Inspect station','ship':'Inspect ship','market':'Open regional market','blueprints':'Open shipyard readiness','sector':'Inspect sector','incidents':'Open incident','history':'Open history','logistics':'Open logistics'}.get(r['route'],'Inspect'),command=lambda x=r:self.inspect(x)).pack(side='left',padx=6)
            track=ttk.Button(bar,text='Add to action plan');track.configure(command=lambda x=r,b=track:self.track(x,b));track.pack(side='left');
            if r['key'] in tracked:track.configure(text='In action plan');track.state(['disabled'])
            elif not self.actions or not self.app.active_id:track.state(['disabled'])
    def open_recommendation(self,r):
        self.tabs.select(self.recpage);self.frame.update_idletasks();panel=getattr(self,'card_widgets',{}).get(r['key']);canvas=self.rec_body.canvas
        if panel:canvas.yview_moveto(panel.winfo_y()/max(1,self.rec_body.winfo_height()))
    def toggle_evidence(self,e,b):
        if e.winfo_manager():e.pack_forget();b.configure(text='Show evidence')
        else:e.pack(fill='x',pady=(5,0));b.configure(text='Hide evidence')
    def track(self,r,button):
        if not self.actions or not self.app.active_id:return
        title=r['title']+(' — '+r['asset'] if r['asset'] else '')
        try:
            self.actions.add(self.app.active_id,title,r['station'],r['ware'],r)
            self.refresh_actions();self.render_cards();self.tabs.select(self.log)
        except (ValueError,KeyError) as e:messagebox.showerror('Action',str(e))
    def show_action(self,*_):
        sel=self.tree.selection()
        if sel:
            v=self.tree.item(sel[0])['values'];a=next(x for x in self.actions.list(self.app.snapshot['campaign_guid']) if str(x['id'])==sel[0]);rec=a.get('recommendation') or {};self.action_detail.configure(text=f'{v[0]} · Baseline #{v[1]}\n{v[-1]}'+('\nWhat to do: '+rec['action']+'\nOriginal evidence: '+rec['evidence'] if rec else ''))
    def inspect(self,r):
        a=self.app;route=r['route'];v=a.industry_view
        if route=='station':
            m=next((x for x in a.snapshot['player_stations'] if x['code']==r['station']),None)
            if m:a.station_filter.set('');a.fill_stations();a.tabs.select(a.stations);a.station_tree.selection_set(m['id']);a.station_tree.see(m['id']);a.show_station()
        elif route=='ship':
            m=next((x for x in a.snapshot['player_ships'] if x['code']==r['target']),None)
            if m:a.ship_filter.set('');a.only_failed.set(False);a.fill_fleet();a.tabs.select(a.fleet);a.fleet_tree.selection_set(m['id']);a.fleet_tree.see(m['id']);a.show_ship()
        elif route=='logistics':a.tabs.select(a.diagnostic_view.frame);a.diagnostic_view.tabs.select(2)
        elif route=='incidents':
            a.open_incidents();c=a.command_view
            for i,event in enumerate(c.incidents):
                if event['code']==r['target']:c.it.selection_set(str(i));c.it.see(str(i));c.inc_detail();break
        elif route=='history':a.tabs.select(a.history_view.frame)
        elif route=='blueprints':a.tabs.select(v.frame);v.tabs.select(3);v.kind.set('Fabrication / maintenance');v.ready_search.set('');v.show_readiness()
        elif route=='market':
            a.tabs.select(v.frame);v.tabs.select(4);v.market_ware.set(next((k for k,w in v.wmap.items() if w==r['target']),''));v.regional()
        elif route=='sector':
            c=a.command_view;a.tabs.select(c.frame);c.tabs.select(0);c.full.set(False);c.render(a.snapshot);c.selected=r['target'];c.draw();c.inspect_sector()
    def render(self,s):
        from .app import duration
        previous=previous_checkpoint(self.app.history,s);self.data=briefing(s,previous);self.rows=recommendations(s,self.data,previous,self.app.references);self.objective.set(self.app.prefs.get('adviser_objective:'+s['campaign_guid'],OBJECTIVES[0]));
        if self.objective.get() not in OBJECTIVES:self.objective.set(OBJECTIVES[0])
        self.note.configure(text=f"Viewing {self.app.active_label} · {s['save_name']} · {duration(s['game_seconds'])} · discovery-marker market scope")
        self.text.configure(state='normal');self.text.delete('1.0','end');self.text.tag_configure('heading',font=('Segoe UI',14,'bold'),foreground='#80d8bc',spacing1=9,spacing3=6);self.text.tag_configure('title',font=('Segoe UI',18,'bold'),foreground='#e6eff8',spacing3=8);self.text.tag_configure('review',foreground='#e7bd79');self.text.tag_configure('high',foreground='#f18d8d');self.text.tag_configure('improved',foreground='#80d8bc');
        for line in markdown(self.data).splitlines():
            tag='title' if line.startswith('# ') else 'heading' if line.startswith('## ') else 'review' if line.startswith('- Review |') else 'high' if line.startswith('- High |') else 'improved' if line.startswith('- Improved |') else ''
            self.text.insert('end',line.lstrip('# ')+'\n' if tag in ('title','heading') else line+'\n',tag)
        self.text.configure(state='disabled')
        self.station_map={'— Entire empire —':''};self.station_map.update({r['code']+' · '+r.get('name',r['macro']).strip():r['code'] for r in s['player_stations']});self.station.configure(values=list(self.station_map));self.station.current(0);self.fill_wares();self.refresh_actions();self.render_cards()
    def fill_wares(self):
        from .app import ware
        self.ware_map={'— None —':''};code=self.station_map.get(self.station.get(),'');s=self.app.snapshot
        if s and code:
            st=next(r for r in s['player_stations'] if r['code']==code);self.ware_map.update({ware(w)+' ['+w+']':w for w in sorted(set(st['cargo'])|set(st['buy_overrides'])|set(st['sell_overrides']))})
        self.ware.configure(values=list(self.ware_map));self.ware.current(0)
    def refresh_actions(self):
        from .app import clear,ware
        clear(self.tree);self.action_detail.configure(text='Select an action for its full comparison.');self.action_summary.configure(text='No actions yet.')
        if not self.actions or not self.app.snapshot:return
        s=self.app.snapshot
        actions=self.actions.list(s['campaign_guid']);self.action_summary.configure(text=f'{sum(a["status"]=="Closed" for a in actions)}/{len(actions)} marked complete · completion is user recorded')
        for a in actions:self.tree.insert('','end',iid=str(a['id']),values=(a['title'],a['baseline'],a['station'] or '—',ware(a['ware']) if a['ware'] else '—',a['status'],self.actions.assess(a,s)))
    def add(self):
        if not self.actions or not self.app.active_id:messagebox.showerror('Action','Open an archived checkpoint first.');return
        try:self.actions.add(self.app.active_id,self.title.get(),self.station_map.get(self.station.get(),''),self.ware_map.get(self.ware.get(),''));self.title.set('');self.refresh_actions()
        except (ValueError,KeyError) as e:messagebox.showerror('Action',str(e))
    def toggle(self):
        sel=self.tree.selection()
        if not sel or not self.actions:return
        a=next(x for x in self.actions.list(self.app.snapshot['campaign_guid']) if str(x['id'])==sel[0]);self.actions.status(a['id'],a['campaign'],'Closed' if a['status']=='Open' else 'Open');self.refresh_actions();self.render_cards()
    def export(self,structured):
        if not self.data:return
        ext='.json' if structured else '.md'
        if structured and not messagebox.askyesno('Export intelligence','Export local briefing data for manual sharing? Includes exact station/ship identifiers and campaign metadata. Full-save faction history is optional. Other player records may contain spoilers. No automatic upload.'):return
        p=filedialog.asksaveasfilename(defaultextension=ext,filetypes=[('Intelligence report','*'+ext)],initialfile='GI_briefing_'+str(self.app.active_id or 'unarchived')+ext,initialdir=self.app.export_directory())
        if not p:return
        if not self.app.safe_export(p):messagebox.showerror('Export','Choose a folder outside the game installation and saves.');return
        if Path(p).suffix.lower()!=ext:messagebox.showerror('Export','Use '+ext+' extension.');return
        try:
            data={**self.data,'checkpoint_id':self.app.active_id,'prompt':'Interpret these game snapshots. Cite exact evidence and IDs; distinguish estimates and hypotheses from observations. Do not invent prices, transactions, or routes.'}
            from .command import incidents
            from .app import ship_name
            import copy
            data=copy.deepcopy(data);data['full_save_faction_history_included']=self.include_full_factions.get()
            if data.get('comparison') and not self.include_full_factions.get():data['comparison'].pop('factions',None)
            data['limitations'].append('Market and military summary use discovery markers; player records may still contain spoilers. Full-save faction history '+('included.' if self.include_full_factions.get() else 'omitted.'))
            data['incidents']=incidents(previous_checkpoint(self.app.history,self.app.snapshot),self.app.snapshot)
            shipmap={r['code']:r for r in self.app.snapshot['player_ships']}
            for r in data['diagnostics']['logistics']:
                if r['ship'] in shipmap:
                    asset=shipmap[r['ship']];r['model_id']=asset['macro'];r['display_name']=ship_name(asset,self.app.references)
            data['adviser_objective']=self.objective.get();data['recommendations']=ranked(self.rows,self.objective.get())
            if self.actions:data['actions']=[{**a,'assessment':self.actions.assess(a,self.app.snapshot)} for a in self.actions.list(self.app.snapshot['campaign_guid'])]
            Path(p).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n' if structured else markdown(data),encoding='utf-8');self.app.remember_export(p)
        except OSError as e:messagebox.showerror('Export',str(e))
    def import_refs(self,p=None):
        if not self.app.pref_path:messagebox.showerror('Reference','Local data directory unavailable.');return
        if not p:p=filedialog.askdirectory(title='Select X4 Foundations game folder or extracted XML root',initialdir=self.app.prefs.get('reference_dir') or str(Path.home()))
        if not p:return
        try:
            d=read_reference(p);path=self.app.pref_path.with_name('reference_names.json');tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8');tmp.replace(path);self.app.references=d;self.app.save_preferences(reference_dir=str(p))
            if d.get('recipes') and hasattr(self.app,'setup'):self.app.setup.pack_forget()
            self.app.fill_fleet();self.app.strategic_view.refresh();self.app.command_view.refresh_refs();
            if self.app.snapshot:self.app.diagnostic_view.render(self.app.snapshot);self.app.command_view.render(self.app.snapshot);self.app.history_view.update_comparison();self.app.industry_view.render(self.app.snapshot);self.render(self.app.snapshot)
            if hasattr(self.app,'setup_view'):self.app.setup_view.refresh()
            messagebox.showinfo('Reference',f"Resolved {len(d['sectors'])} sector names, {len(d['wares'])} ware names and {len(d['ships'])} ship model names, {len(d.get('geometry',{}))} sector positions and {len(d.get('recipes',[]))} recipe methods, {len(d.get('catalogue',{}))} catalogue entries. Version not verified; unsupported patches omitted.")
        except Exception as e:messagebox.showerror('Reference',str(e))
