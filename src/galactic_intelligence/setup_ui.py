"""Optional first-run setup and help. All imports/monitoring require explicit user action."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import os, sqlite3, tempfile, platform
from contextlib import closing
from datetime import datetime
from .onboarding import discover_games, discover_saves, save_choices
from .release import VERSION

BG='#0b1420'; PANEL='#142538'; MUTED='#9bb1c7'; ACCENT='#80d8bc'
HELP='''START HERE
Import a save (.xml.gz or .xml) or a Galactic Intelligence snapshot JSON. Setup lists detected saves by file modification time; quicksave is recommended for monitoring. Confirm the path before importing. Your game is not modified. Import local game reference data to resolve names, show the map and unlock production planning. Reference data comes from your own installation; unsupported patches may be omitted.

DAILY WORKFLOW
Overview: cash, asset counts and current production records.
Adviser: choose an objective, review recommendations and evidence, and record actions. Make changes in X4 yourself.
History: compare two checkpoints. Resume monitoring to import new versions of one selected save. Monitoring is off after restart. Save history is local; reloads can branch.
Galaxy command: select a map overlay; market buy excess measures positive recorded buys minus sells for the chosen ware, not guaranteed demand. Discovery markers do not mean live sensor coverage.
Industry: nominal recipes and material scenarios, not actual output or profit.

READING THE EVIDENCE
Cash movement is not profit. A failed order flag can reflect waiting, and a ship absent from a later snapshot is not automatically a confirmed loss. Reference rates exclude actual downtime, workforce and other modifiers unless explicitly stated. Older or modified games are not validated.

PRIVACY AND SUPPORT
No automatic upload or mandatory AI. Manual exports may contain campaign details and spoilers. Store them outside the game installation and saves. The history backup also contains private extracted campaign data and actions; do not post it publicly. To restore a backup, close the app, back up the whole local data directory, and replace history.sqlite3 with the backup; keep preferences and reference cache separately. Do not mix databases from unrelated installations. Report reproducible steps, game version, DLC, mod status and redacted errors; never publish raw saves or credentials.

This is an unofficial fan project, not affiliated with, endorsed or supported by Egosoft. Egosoft assumes no technical support or liability (including for damaged saves). Use at your own risk. Names, trademarks and content relating to X4: Foundations belong to Egosoft or their respective owners. This is an unsigned release candidate. Developers can launch with --test-profile for a separate local beta history and preferences; no existing profile is copied. Windows x64 clean-machine and independent campaign testing remain required before public release.'''

def scroll_page(tabs):
    page=ttk.Frame(tabs);canvas=tk.Canvas(page,bg=BG,highlightthickness=0);bar=ttk.Scrollbar(page,orient='vertical',command=canvas.yview);canvas.configure(yscrollcommand=bar.set);bar.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True)
    content=ttk.Frame(canvas,padding=12);win=canvas.create_window(0,0,window=content,anchor='nw')
    content.bind('<Configure>',lambda _:canvas.configure(scrollregion=canvas.bbox('all')));canvas.bind('<Configure>',lambda e:canvas.itemconfigure(win,width=e.width))
    return page,content

class SetupView:
    def __init__(self,app,frame):
        self.app=app;self.frame=frame
        top=ttk.Frame(frame);top.pack(fill='x');ttk.Label(top,text='Welcome to Galactic Intelligence',font=('Segoe UI',20,'bold')).pack(side='left')
        ttk.Label(frame,text='Your empire. Understood.  /  Local, read-only intelligence',foreground=ACCENT).pack(anchor='w',pady=(3,12))
        self.tabs=ttk.Notebook(frame);self.tabs.pack(fill='both',expand=True)
        setup_page,self.setup=scroll_page(self.tabs);settings_page,self.settings=scroll_page(self.tabs);help_page=ttk.Frame(self.tabs,padding=12)
        for page,name in [(setup_page,'Get started'),(settings_page,'Settings & data'),(help_page,'Help & guide')]:self.tabs.add(page,text=name)
        ttk.Label(self.setup,text='Three steps to your first briefing',font=('Segoe UI',15,'bold')).pack(anchor='w')
        ttk.Label(self.setup,text='Detect common X4 locations, choose your own save, then optionally import game reference. Nothing is uploaded or changed in X4.',wraplength=780,foreground=MUTED).pack(anchor='w',pady=(5,8))
        ttk.Button(self.setup,text='Find X4 on this PC',command=self.detect).pack(anchor='w')
        self.detect_note=ttk.Label(self.setup,text='Detection is optional. You can browse manually at any time.',foreground=MUTED,wraplength=780);self.detect_note.pack(anchor='w',pady=4)
        self.save_status,self.saves=self.step('01  Choose a save','Select a save and click Import selected. Quicksave is recommended for monitoring; any supported save works.','Import selected',self.import_save,'Browse…',app.choose)
        self.save_options=[]
        self.save_detail=ttk.Label(self.saves.master.master,text='No save selected. Dates are file modification times, not game time.',foreground=MUTED,wraplength=850,justify='left');self.save_detail.pack(anchor='w',pady=(0,4))
        self.saves.bind('<<ComboboxSelected>>',lambda _:self.show_save_detail())
        self.ref_status,self.games=self.step('02  Import game reference (optional)','Local names, map coordinates and nominal recipes. Select the X4 installation or extracted XML root.','Import selected',self.import_ref,'Browse…',lambda:app.adviser_view.import_refs())
        third=ttk.Frame(self.setup);third.pack(fill='x',pady=7);ttk.Label(third,text='03  Start exploring',font=('Segoe UI',12,'bold')).pack(anchor='w');ttk.Label(third,text='Monitoring is optional and never starts automatically. Configure it in History.',foreground=MUTED,wraplength=780).pack(anchor='w',pady=3);ttk.Button(third,text='Open overview / finish setup',command=self.finish).pack(side='left');ttk.Button(third,text='Open Adviser',command=lambda:self.finish(app.adviser_view.frame)).pack(side='left',padx=6)
        self.info=ttk.Label(self.settings,wraplength=850,justify='left');self.info.pack(anchor='w',pady=(0,12));self.campaign=ttk.Combobox(self.settings,state='readonly',width=55);self.campaign.pack(anchor='w');ttk.Button(self.settings,text='Open latest selected campaign checkpoint',command=self.open_campaign).pack(anchor='w',pady=6)
        for label,fn in [('Open local data folder',self.open_data),('Choose export folder',self.choose_exports),('Back up history database…',self.backup),('Configure quicksave monitoring',lambda:app.tabs.select(app.history_view.frame)),('Copy privacy-safe support summary',self.copy_support)]:ttk.Button(self.settings,text=label,command=fn).pack(anchor='w',pady=4)
        ttk.Label(self.settings,text='Backups contain private campaign data. No deletion or automatic migration is offered in this release candidate.',foreground=MUTED,wraplength=780).pack(anchor='w',pady=8)
        text=tk.Text(help_page,bg=PANEL,fg='#e6eff8',wrap='word',padx=16,pady=12,relief='flat',font=('Segoe UI',11));scroll=ttk.Scrollbar(help_page,command=text.yview);text.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');text.pack(fill='both',expand=True);text.insert('1.0',HELP);text.configure(state='disabled')
        self.refresh()
    def step(self,title,description,action,fn,browse,bfn):
        f=ttk.Frame(self.setup);f.pack(fill='x',pady=6);ttk.Label(f,text=title,font=('Segoe UI',12,'bold')).pack(anchor='w');status=ttk.Label(f,foreground=ACCENT);status.pack(anchor='w');ttk.Label(f,text=description,foreground=MUTED,wraplength=780).pack(anchor='w');row=ttk.Frame(f);row.pack(fill='x',pady=4);combo=ttk.Combobox(row,state='readonly',width=52);combo.pack(side='left',fill='x',expand=True);ttk.Button(row,text=action,command=fn).pack(side='left',padx=4);ttk.Button(row,text=browse,command=bfn).pack(side='left');return status,combo
    def detect(self):
        a=self.app; refs=[a.prefs['reference_dir']] if a.prefs.get('reference_dir') else []; folders=[a.prefs['import_dir']] if a.prefs.get('import_dir') else []
        if a.prefs.get('watch_path'):folders.append(Path(a.prefs['watch_path']).parent)
        games=discover_games(extra=refs);saves=discover_saves(extra=folders)
        self.games['values']=[str(p) for p in games];self.games.set(str(games[0]) if len(games)==1 else '')
        self.save_options=save_choices(saves)
        self.saves['values']=[r.label for r in self.save_options]
        if self.save_options:self.saves.current(0)
        else:self.saves.set('')
        self.show_save_detail()
        self.detect_note.configure(text=f'Found {len(games)} possible game folder(s) and {len(self.save_options)} save file(s). Newest file modification selected for review; nothing imported yet.')
    def selected_save(self):
        index=self.saves.current()
        return self.save_options[index].path if 0<=index<len(self.save_options) else None
    def show_save_detail(self):
        p=self.selected_save()
        self.save_detail.configure(text=f'Selected file: {p}\nDates are local file modification times, not game time. Confirm your intended campaign.' if p else 'No save selected. Browse to a save manually.')
    def import_save(self):
        p=self.selected_save();a=self.app
        if not p:return messagebox.showinfo('Choose save','Select a detected save or browse manually.',parent=self.frame)
        if not p.is_file():return messagebox.showinfo('Save unavailable','The selected file is no longer available. Detect again or browse manually.',parent=self.frame)
        if not a.loading:a.save_preferences(import_dir=str(p.parent));a.load(str(p))
    def import_ref(self):
        p=self.games.get()
        if not p:return messagebox.showinfo('Choose reference','Select a detected game folder or browse manually.',parent=self.frame)
        self.app.adviser_view.import_refs(p)
    def refresh(self):
        a=self.app;self.save_status.configure(text='Ready — checkpoint loaded' if a.snapshot else 'Not yet imported');self.ref_status.configure(text='Reference loaded · version unverified' if a.references.get('wares') else 'Optional · not yet imported')
        rows=a.history.list() if a.history else [];latest={r['campaign']:r for r in rows};self.campaign_map={f"{r['name']} · {guid} · #{r['id']}":r for guid,r in latest.items()};self.campaign['values']=list(self.campaign_map)
        if self.campaign.get() not in self.campaign_map:self.campaign.set(next((k for k,r in self.campaign_map.items() if r['campaign']==a.prefs.get('campaign_guid')),''))
        self.info.configure(text=f"Local data: {a.history.path.parent if a.history else 'Unavailable'}\nCheckpoints: {len(rows)} · Campaigns: {len(latest)}\nReference folder: {a.prefs.get('reference_dir','Not selected')}\nWatch file: {a.prefs.get('watch_path','Not selected')}\nExport folder: {a.prefs.get('export_dir','Default Documents / Galactic Intelligence / Exports')}")
    def finish(self,page=None):
        self.app.save_preferences(setup_seen='1');self.app.tabs.select(page or self.app.overview)
    def open_campaign(self):
        a=self.app;r=self.campaign_map.get(self.campaign.get())
        if not r:return
        if a.loading:return messagebox.showinfo('Import in progress','Wait for the current import to finish.',parent=self.frame)
        if a.watch_path:a.toggle_watch()
        a.history_view.refresh(r['id']);a.render(a.history.get(r['id']),f"Archived checkpoint #{r['id']}")
    def open_data(self):
        if not self.app.history:return
        if os.name=='nt':os.startfile(str(self.app.history.path.parent))
        else:messagebox.showinfo('Local data',str(self.app.history.path.parent),parent=self.frame)
    def choose_exports(self):
        a=self.app;p=filedialog.askdirectory(parent=self.frame,initialdir=a.export_directory())
        if p:
            if not a.safe_export(p):return messagebox.showerror('Export folder','Choose a folder outside game installation and saves.',parent=self.frame)
            a.save_preferences(export_dir=p);self.refresh()
    def copy_support(self):
        a=self.app
        game_version=str((a.snapshot or {}).get('game_version',''))
        if not game_version.isascii() or not game_version.isdigit():game_version='Not available'
        text=f"Galactic Intelligence {VERSION}\nPlatform: {platform.system()} {platform.machine()}\nPython runtime: {platform.python_version()}\nBeta profile: {a.beta}\nPackaged: {bool(getattr(__import__('sys'),'frozen',False))}\nGame version: {game_version}\nHistory available: {a.history is not None}\nReference available: {bool(a.references.get('wares'))}\nMonitoring enabled: {bool(a.watch_path)}"
        a.root.clipboard_clear();a.root.clipboard_append(text);messagebox.showinfo('Support summary','Copied version and status information only. No file paths, campaign names, identifiers or save data.',parent=self.frame)
    def backup(self):
        a=self.app
        if not a.history:return
        p=filedialog.askdirectory(parent=self.frame,title='Choose private backup folder',initialdir=a.export_directory())
        if not p:return
        if not a.safe_export(p):return messagebox.showerror('Backup','Choose a folder outside the game.',parent=self.frame)
        try:
            # SQLite online backup preserves actions and all checkpoints. New unique file only.
            fd,name=tempfile.mkstemp(prefix='GI_history_'+datetime.now().strftime('%Y%m%d_'),suffix='.sqlite3',dir=p);os.close(fd)
            try:
                with closing(sqlite3.connect(name)) as dest:a.history.db.backup(dest)
            except Exception:
                Path(name).unlink(missing_ok=True);raise
            messagebox.showinfo('Private history backup',name,parent=self.frame)
        except (OSError,sqlite3.Error) as e:messagebox.showerror('Backup failed',str(e),parent=self.frame)
