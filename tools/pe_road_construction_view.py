"""Physical construction preview inside the existing World Inspector."""
from math import cos, pi, sin
import sqlite3
import tkinter as tk
from tkinter import ttk

from pe_road_build import DIRECTORY, MODES, build, publish, read_json
from pe_road_construction import BridgeGenerator, JunctionGenerator, RoadMeshGenerator
from pe_world_view import ACCENT, BG, INK, MUTED, PANEL

LAYERS = ("Generated and existing","Survey and target","Validation","Bridge candidates",
          "T-junction example","Four-way example","Roundabout example","Bridge example")


def examples():
    def ring(points):
        return tuple((x,y,0.) for x,y in points)
    junctions = JunctionGenerator()
    t = junctions.build(ring([(-9,-3),(9,-3),(9,3),(3,3),(3,9),(-3,9),(-3,3),(-9,3)]))
    four = junctions.build(ring([(-9,-3),(-3,-3),(-3,-9),(3,-9),(3,-3),(9,-3),(9,3),
                                 (3,3),(3,9),(-3,9),(-3,3),(-9,3)]))
    circle = lambda r: tuple((r*cos(i*pi/12),r*sin(i*pi/12),0.) for i in range(24))
    roundabout = junctions.ring(circle(12),circle(6))
    rows = RoadMeshGenerator().sections([(-13,0,8),(13,0,8)],6,6)
    floor = junctions.build(ring([(-5,-8),(5,-8),(5,8),(-5,8)]))
    bridge, check = BridgeGenerator().build(rows,envelope=floor.triangles(),span_limit=30,clearance=5,depth=1)
    return {
        "T-junction example":(t,None,"Surveyed socket edges share one triangulated surface"),
        "Four-way example":(four,None,"Four approaches share one grade-checked surface"),
        "Roundabout example":(roundabout,None,"The central island stays open"),
        "Bridge example":(bridge,floor,f'Clearance under the deck envelope · {check["min_clearance"]:.1f} units'),
    }


class ConstructionView:
    def __init__(self, world):
        self.world = world
        self.report = self.scene = None
        cfg = read_json(world.workspace/"config/road_anne_argal.json")
        self.window = win = tk.Toplevel(world.root)
        win.title("Physical Road Construction | Anne–Argal South")
        win.geometry("1110x820")
        win.minsize(850,605)
        win.configure(bg=BG)
        win.protocol("WM_DELETE_WINDOW",self.close)
        self.mode = tk.StringVar(value="auto")
        self.layer = tk.StringVar(value=LAYERS[0])
        self.crown = tk.StringVar(value=str(cfg["crown"]))
        self.fixtures = examples()
        bar = tk.Frame(win,bg=PANEL,padx=12,pady=10)
        bar.pack(fill="x")
        for label,value,choices,width in (("Corridor",tk.StringVar(value="Anne–Argal South"),("Anne–Argal South",),19),
                                           ("Layer",self.layer,LAYERS,24),("Generation mode",self.mode,MODES,14),
                                           ("Crown height",self.crown,None,10)):
            field = tk.Frame(bar,bg=PANEL)
            field.pack(side="left",padx=(0,11))
            world.label(field,label,9).pack(anchor="w")
            if choices is None:
                entry = ttk.Entry(field,textvariable=value,width=width)
                entry.bind("<Return>",lambda e:self.run())
            else:
                entry = ttk.Combobox(field,textvariable=value,values=choices,width=width,state="readonly")
                if label=="Layer":
                    entry.bind("<<ComboboxSelected>>",lambda e:self.draw())
            entry.pack()
        ttk.Button(bar,text="Regenerate",command=self.run).pack(side="left",padx=4)
        self.export = ttk.Button(bar,text="Stage export",command=lambda:self.run(export=True))
        self.export.pack(side="left",padx=4)
        self.status = world.label(win,"",10,bg=BG,fg=MUTED,padx=14,pady=8)
        self.status.pack(fill="x")
        panes = ttk.PanedWindow(win,orient=tk.HORIZONTAL)
        panes.pack(fill="both",expand=True,padx=10,pady=(0,7))
        self.map = tk.Canvas(panes,bg=BG,highlightthickness=0)
        panes.add(self.map,weight=4)
        right = tk.Frame(panes,bg=PANEL,padx=8,pady=8)
        panes.add(right,weight=2)
        world.label(right,"Asset fit and validation",12,bold=True).pack(fill="x")
        self.details = tk.Text(right,width=35,height=16,bg=PANEL,fg=INK,wrap="word",
                               bd=0,highlightthickness=0,font=("Segoe UI",10))
        scroll = ttk.Scrollbar(right,command=self.details.yview)
        self.details.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        self.details.pack(fill="both",expand=True,pady=(6,0))
        self.profile = tk.Canvas(win,bg=PANEL,height=144,highlightthickness=0)
        self.profile.pack(fill="x",padx=10,pady=(0,10))
        self.map.bind("<Configure>",lambda e:self.draw_map())
        self.profile.bind("<Configure>",lambda e:self.draw_profile())
        self.run()

    def close(self):
        self.world.construction_view = None
        self.window.destroy()

    def run(self, export=False):
        self.status.configure(text="Checking road stations, retained surfaces and collision…",fg=MUTED)
        self.window.update_idletasks()
        try:
            report,scene,bundle = build(self.world.workspace,self.world.index_path,
                                        mode=self.mode.get(),crown=float(self.crown.get()))
            self.report,self.scene = report,scene
            self.export.configure(state="normal" if bundle is not None else "disabled")
            self.draw()
            if export and bundle is not None:
                result = publish(self.world.workspace,report,bundle,DIRECTORY)
                self.status.configure(text="Staged  "+result["manifest_sha256"])
        except (ValueError,OSError,sqlite3.Error) as error:
            self.export.configure(state="disabled")
            self.status.configure(text=str(error),fg="#f6a37f")

    @staticmethod
    def xy(p,bounds,w,h):
        a,b,c,d = bounds
        ratio = min((w-55)/(c-a),(h-65)/(d-b))
        return w/2+(p[0]-(a+c)/2)*ratio,h/2-(p[1]-(b+d)/2)*ratio

    def draw_map(self):
        if not self.scene:
            return
        self.map.delete("all")
        layer = self.layer.get()
        scene = self.scene
        bounds = scene["bounds"] if layer not in self.fixtures else (-17,-14,17,14)
        w,h = max(100,self.map.winfo_width()),max(100,self.map.winfo_height())
        def points(poly):
            return [n for p in poly for n in self.xy(p,bounds,w,h)]
        def polygon(poly,fill="",outline=""):
            self.map.create_polygon(*points(poly),fill=fill,outline=outline)
        def mesh(item,fill):
            for face in item["faces"]:
                polygon([item["vertices"][i] for i in face],fill=fill)
        if layer in self.fixtures:
            upper, lower, legend = self.fixtures[layer]
            if lower:
                mesh({"faces":lower.faces,"vertices":lower.vertices},"#397fa5")
            mesh({"faces":upper.faces,"vertices":upper.vertices},"#55c7b0")
            self.map.create_text(13,14,anchor="nw",fill=INK,text=legend,width=w-24)
            return
        for item in scene["retained"]:
            if item["polygon"]:
                polygon(item["polygon"],outline="#6c8797" if item["role"]=="road" else "#496354")
        for item in scene["water"]:
            polygon(item["polygon"],fill="#3e90ac")
        polygon(scene["terrain"],outline="#819765")
        mesh(scene["original_road"],"#647587")
        if layer!="Survey and target":
            mesh(scene["generated"],"#30a899" if layer!="Validation" else "#56897b")
        self.map.create_line(*points(scene["alignment"]),fill="#e1bc74",dash=(4,4),width=2)
        for edge in scene["approaches"]:
            self.map.create_line(*points(edge),fill="#d2f6e9",width=2)
        legend = {"Bridge candidates":"No indexed crossing in this corridor. Stock candidates appear in the inspector.",
                  "Validation":"Surveyed approaches and both terrain interfaces passed offline checks.",
                  "Survey and target":"Phase 6 road in slate · candidate centerline in gold."}.get(
                      layer,"Generated deck in teal · retained approaches outlined in slate.")
        self.map.create_text(13,14,anchor="nw",fill=INK,text=legend,width=w-24)

    def draw_profile(self):
        if not self.scene:
            return
        self.profile.delete("all")
        samples = [[row[j][2] for row in self.scene["rows"]] for j in (1,2,3)]
        a,b = min(map(min,samples)),max(map(max,samples))
        w = max(145,self.profile.winfo_width())
        self.profile.create_text(14,14,anchor="nw",fill=INK,
                                 text=f"Wheel tracks and centerline   {a:.3f}–{b:.3f} game units · vertical scale exaggerated")
        for curve,color in zip(samples,("#85abd2",ACCENT,"#dda56d")):
            coords = [v for i,z in enumerate(curve) for v in (35+(w-70)*i/(len(curve)-1),123-75*(z-a)/max(.01,b-a))]
            self.profile.create_line(*coords,fill=color,width=2)

    def draw(self):
        if not self.scene:
            return
        r = self.report
        self.status.configure(fg=MUTED,text=
            f'{r["mode"]}   |   {r["profile"]["length"]:.2f} units   |   '
            f'{r["profile"]["max_wheel_track_grade"]*100:.2f}% max longitudinal grade   |   {r["runtime"]}')
        details = [f'{r["target"]["lanes"]} lanes · {r["target"]["class"]}',
                   f'{r["target"]["max_xy_residual"]:.3f} units maximum centerline deviation.',
                   f'{r["protection"]["tested_faces"]:,} retained and terrain faces compared.']
        if self.layer.get()=="Bridge candidates":
            details.append("Registry leads for later surveyed crossings")
            details.extend(f'{a["name"]} · {a["eligibility"]}' for a in r["bridge_candidates"])
        elif self.layer.get() in self.fixtures:
            details.extend(("Synthetic geometry example",self.fixtures[self.layer.get()][2],
                            "This example is outside the staged corridor package."))
        else:
            details.append("Rigid road candidates")
            details.extend(f'{a["name"]} · {a["decision"]}' for a in r["asset_candidates"])
        self.details.configure(state="normal")
        self.details.delete("1.0","end")
        self.details.insert("end","\n\n".join(details))
        self.details.configure(state="disabled")
        self.draw_map()
        self.draw_profile()

    def smoke(self):
        self.window.update()
        if not self.report or not self.report.get("export") or not self.profile.find_all():
            raise ValueError("Construction pilot did not render")
        for layer in LAYERS:
            self.layer.set(layer)
            self.draw()
            if not self.map.find_all():
                raise ValueError(f"Construction layer did not render: {layer}")
        self.mode.set("modular")
        self.run()
        if not self.export.instate(["disabled"]):
            raise ValueError("Unqualified modular result enabled package export")
        self.close()
