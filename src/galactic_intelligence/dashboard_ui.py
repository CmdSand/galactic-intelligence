"""Tk dashboard and navigation, built on the existing workspaces."""
import tkinter as tk
from tkinter import ttk
from .presentation import history_points

BG='#0b1420'; PANEL='#142538'; TEXT='#e6eff8'; MUTED='#9bb1c7'; ACCENT='#80d8bc'; LINE='#294256'

class Sidebar:
    def __init__(self, app, parent):
        self.app=app; self.frame=tk.Frame(parent,bg='#101e2e',width=182);self.frame.pack(side='left',fill='y',padx=(0,12));self.frame.pack_propagate(False);self.buttons={}
        tk.Label(self.frame,text='WORKSPACES',bg='#101e2e',fg=MUTED,font=('Segoe UI',9,'bold'),anchor='w',padx=15,pady=14).pack(fill='x')
    def add(self,page,label,code):
        b=tk.Button(self.frame,text=f'{code}   {label}',anchor='w',font=('Segoe UI',10),relief='flat',bd=0,highlightthickness=0,padx=13,pady=9,bg='#101e2e',fg=TEXT,activebackground='#294b64',activeforeground=TEXT,command=lambda:self.app.tabs.select(page));b.pack(fill='x',padx=5,pady=1);self.buttons[str(page)]=b
    def sync(self,*_):
        active=self.app.tabs.select()
        for page,b in self.buttons.items():b.configure(bg='#294b64' if page==active else '#101e2e',fg=ACCENT if page==active else TEXT)
    def finish(self):
        tk.Label(self.frame,text='LOCAL INTELLIGENCE\nRead-only · offline',justify='left',anchor='w',bg='#101e2e',fg=MUTED,font=('Segoe UI',9),padx=15,pady=12).pack(side='bottom',fill='x');self.app.tabs.bind('<<NotebookTabChanged>>',self.sync,add='+');self.sync()

class CashChart:
    def __init__(self,parent):
        self.points=[];self.positions=[];self.canvas=tk.Canvas(parent,bg=PANEL,highlightthickness=0,height=138);self.canvas.pack(fill='both',expand=True);self.caption=tk.Label(parent,bg=PANEL,fg=MUTED,anchor='w',font=('Segoe UI',9),padx=12,pady=5,text='Sampled cash reserves, not profit.');self.caption.pack(fill='x');self.canvas.bind('<Configure>',lambda _:self.draw());self.canvas.bind('<Motion>',self.hover);self.canvas.bind('<Leave>',lambda _:self.caption.configure(text='Sampled cash reserves, not profit. Reloads may branch.'))
    def render(self,history,s):
        self.points=history_points(history,s);self.draw()
    def draw(self):
        c=self.canvas;c.delete('all');self.positions=[];w=max(1,c.winfo_width());h=max(1,c.winfo_height());
        if not self.points or w<120 or h<70:
            c.create_text(w/2,h/2,text='Import checkpoints to see cash history',fill=MUTED);return
        left=66;right=w-22;top=16;bottom=h-25;ts=[p['time'] for p in self.points];vs=[p['value'] for p in self.points];lo=min(0,min(vs));hi=max(lo+1,max(vs)*1.08);span=max(1,max(ts)-min(ts))
        for f in (0,.5,1):
            y=bottom-f*(bottom-top);c.create_line(left,y,right,y,fill=LINE);c.create_text(left-8,y,text=f'{(lo+f*(hi-lo))/1e6:.1f}m',fill=MUTED,anchor='e',font=('Segoe UI',9))
        last=None
        for p in self.points:
            x=left+(right-left)*(p['time']-min(ts))/span if max(ts)!=min(ts) else (left+right)/2;y=bottom-(p['value']-lo)/(hi-lo)*(bottom-top)
            if last and not p['variant'] and not last[2]['variant']:c.create_line(last[0],last[1],x,y,fill=ACCENT,width=2)
            self.positions.append((x,y,p));last=(x,y,p)
        for x,y,p in self.positions:c.create_oval(x-3,y-3,x+3,y+3,fill=ACCENT if not p['variant'] else '#e7bd79',outline='')
        c.create_text(left,bottom+12,text=f'{int(min(ts)//3600)}h',fill=MUTED,anchor='w',font=('Segoe UI',9));c.create_text(right,bottom+12,text=f'{int(max(ts)//3600)}h',fill=MUTED,anchor='e',font=('Segoe UI',9))
    def hover(self,e):
        if not self.positions:return
        x,y,p=min(self.positions,key=lambda v:(v[0]-e.x)**2+(v[1]-e.y)**2)
        if (x-e.x)**2+(y-e.y)**2<144:self.caption.configure(text=f"Checkpoint #{p['id']} · {int(p['time']//3600)}h {int(p['time']%3600//60):02d}m · {p['value']:,} Cr"+(' · same-time variant' if p['variant'] else ''))

class ChainDiagram:
    def __init__(self,parent,rows,depths,edges,name):
        self.window=tk.Toplevel(parent);self.window.title('Galactic Intelligence | Production network');self.window.geometry('1150x740');self.window.configure(bg=BG)
        ttk.Label(self.window,text='Production network',font=('Segoe UI',20,'bold'),padding=(18,14)).pack(anchor='w');ttk.Label(self.window,text='Arrows show inputs → consumers. Each node represents the shared total, not a duplicate factory. Nominal greenfield plan.',wraplength=1050,padding=(18,0,18,10)).pack(anchor='w')
        frame=ttk.Frame(self.window);frame.pack(fill='both',expand=True,padx=18);c=self.canvas=tk.Canvas(frame,bg=BG,highlightthickness=0);sy=ttk.Scrollbar(frame,orient='vertical',command=c.yview);sx=ttk.Scrollbar(frame,orient='horizontal',command=c.xview);c.configure(xscrollcommand=sx.set,yscrollcommand=sy.set);c.grid(row=0,column=0,sticky='nsew');sy.grid(row=0,column=1,sticky='ns');sx.grid(row=1,column=0,sticky='ew');frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1)
        self.detail=ttk.Label(self.window,text='Select a node to inspect exact incoming and outgoing quantities.',wraplength=1050,padding=12);self.detail.pack(fill='x');self.nodes={};self.edges=edges
        layers={};maxdepth=max(depths.values(),default=0)
        for row in rows:layers.setdefault(depths[row['ware']],[]).append(row)
        width=max(1050,max((len(v) for v in layers.values()),default=1)*225+40);height=(maxdepth+1)*130+30;pos={}
        for level,rs in layers.items():
            for i,r in enumerate(rs):pos[r['ware']]=(width*(i+1)/(len(rs)+1),24+(maxdepth-level)*130)
        for child,target,rate in edges:
            x,y=pos[child];a,b=pos[target];c.create_line(x,y+92,x,(y+b)/2+44,a,(y+b)/2+44,a,b,fill='#54768c',width=1.5,arrow='last')
        for i,r in enumerate(rows):
            w=r['ware'];x,y=pos[w];tag='node'+str(i);self.nodes[w]=tag;color='#1d584d' if r['status']=='Target' else '#423925' if r['modules'] is None else PANEL
            c.create_rectangle(x-100,y,x+100,y+92,fill=color,outline='#52738b',width=1,tags=tag);c.create_text(x,y+21,text=name(w),fill=TEXT,font=('Segoe UI',10,'bold'),width=188,justify='center',tags=tag);c.create_text(x,y+56,text=f"{r['modules']:,} module(s) · {float(r['output']):,.2f}/h" if r['modules'] is not None else f"External · {float(r['required']):,.2f}/h",fill=ACCENT if r['modules'] is not None else '#e7bd79',font=('Segoe UI',9),tags=tag);c.create_text(x,y+77,text=f"Required {float(r['required']):,.2f}/h",fill=MUTED,font=('Segoe UI',9),tags=tag)
            def select(e,r=r):
                w=r['ware'];lines=[f"{name(w)} [{w}] · {r['method'] or 'external'} · {r['status']}"]
                lines.extend(f'{name(a)} → {name(b)}: {float(v):,.2f}/h' for a,b,v in edges if w in (a,b));self.detail.configure(text='\n'.join(lines))
            c.tag_bind(tag,'<Button-1>',select)
        c.configure(scrollregion=(0,0,width,height));c.bind('<MouseWheel>',lambda e:c.yview_scroll(-int(e.delta/120),'units'))
