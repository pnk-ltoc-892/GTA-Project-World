"""City planning and stock building preview in World Inspector."""
from contextlib import closing
import sqlite3
import tkinter as tk
from tkinter import ttk

from pe_road_geometry import inside
from pe_urban import DIRECTORY, build, city_regions, publish, read_json, survey
from pe_world_index import open_index
from pe_world_view import ACCENT, BG, INK, MUTED, PANEL

LAYERS = ("City survey","Blocks and parcels","Before development","After development","Validation")


class UrbanView:
    def __init__(self, world):
        self.world = world
        self.report = self.scene = self.observed = None
        self.selected = None
        self.locks = set()
        cfg = read_json(world.workspace/"config/urban_cottonmouth.json")
        with closing(open_index(world.index_path)) as db:
            cities = tuple(z["code"] for z in city_regions(db))
        self.window = win = tk.Toplevel(world.root)
        win.title("City Generation | Cottonmouth Calibration")
        win.geometry("1170x760")
        win.minsize(890,600)
        win.configure(bg=BG)
        win.protocol("WM_DELETE_WINDOW",self.close)
        top = tk.Frame(win,bg=PANEL,padx=12,pady=9)
        top.pack(fill="x")
        self.city = tk.StringVar(value=cfg["survey"])
        self.layer = tk.StringVar(value="After development")
        self.style = tk.StringVar(value=cfg["default_style"])
        selected = cfg["styles"][cfg["default_style"]]
        self.seed = tk.StringVar(value=str(cfg["seed"]))
        self.density = tk.StringVar(value=str(selected.get("density",cfg["parcel_defaults"]["density"])))
        self.height = tk.StringVar(value=str(selected.get("max_height",cfg["parcel_defaults"]["max_height"])))
        self.repetition = tk.StringVar(value=str(selected.get("max_repeat",cfg["parcel_defaults"]["max_repeat"])))
        controls = (("City survey",self.city,cities,9),("Layer",self.layer,LAYERS,19),
                    ("District style",self.style,tuple(cfg["styles"]),12),("Seed",self.seed,None,8),
                    ("Density",self.density,None,7),("Height cap",self.height,None,8),
                    ("Repeat cap",self.repetition,None,7))
        for title,value,choices,width in controls:
            frame = tk.Frame(top,bg=PANEL)
            frame.pack(side="left",padx=(0,10))
            world.label(frame,title,9).pack(anchor="w")
            if choices:
                field = ttk.Combobox(frame,textvariable=value,values=choices,width=width,state="readonly")
                callback = {"City survey":self.inspect_city,"District style":self.change_style}.get(title,self.draw)
                field.bind("<<ComboboxSelected>>",lambda e,action=callback:action())
            else:
                field = ttk.Entry(frame,textvariable=value,width=width)
                field.bind("<Return>",lambda e:self.run())
            field.pack()
        buttons = tk.Frame(win,bg=PANEL,padx=10,pady=5)
        buttons.pack(fill="x")
        ttk.Button(buttons,text="Regenerate block",command=self.run).pack(side="left",padx=4)
        ttk.Button(buttons,text="Lock or unlock parcel",command=self.toggle_lock).pack(side="left",padx=4)
        ttk.Button(buttons,text="Stage GTA preview",command=lambda:self.run(export=True)).pack(side="left",padx=4)
        self.status = world.label(win,"",10,fg=MUTED,bg=BG,padx=13,pady=8)
        self.status.pack(fill="x")
        panes = ttk.PanedWindow(win,orient=tk.HORIZONTAL)
        panes.pack(fill="both",expand=True,padx=10,pady=(0,10))
        self.map = tk.Canvas(panes,bg=BG,highlightthickness=0)
        panes.add(self.map,weight=4)
        side = tk.Frame(panes,bg=PANEL,padx=12,pady=8)
        panes.add(side,weight=2)
        world.label(side,"Plan and asset inspection",12,bold=True).pack(fill="x")
        self.details = tk.Text(side,bg=PANEL,fg=INK,wrap="word",bd=0,width=32,
                               highlightthickness=0,font=("Segoe UI",10))
        scroll = ttk.Scrollbar(side,command=self.details.yview)
        self.details.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        self.details.pack(fill="both",expand=True,pady=(8,0))
        self.map.bind("<Configure>",lambda e:self.draw_map())
        self.map.bind("<Button-1>",self.pick)
        self.run()

    def close(self):
        self.world.urban_view = None
        self.window.destroy()

    def change_style(self):
        cfg = read_json(self.world.workspace/"config/urban_cottonmouth.json")
        prefs = {**cfg["parcel_defaults"],**cfg["styles"][self.style.get()]}
        self.density.set(str(prefs["density"]))
        self.height.set(str(prefs["max_height"]))
        self.repetition.set(str(prefs["max_repeat"]))
        self.run()

    def run(self, export=False):
        self.status.configure(text="Checking plots, stock bindings and foundation support…",fg=MUTED)
        self.window.update_idletasks()
        try:
            result = build(self.world.workspace,self.world.index_path,style_name=self.style.get(),
                           seed=int(self.seed.get()),density=float(self.density.get()),
                           height=float(self.height.get()),diversity=int(self.repetition.get()),
                           revision=self.scene,lock=self.locks)
            self.report,self.scene,bundle = result
            if self.observed is None:
                self.observed = self.scene["survey"]
            self.draw()
            if export:
                staged = publish(self.world.workspace,self.report,bundle,DIRECTORY)
                self.status.configure(text="Staged GTA preview   "+staged["manifest_sha256"])
        except (OSError,ValueError,sqlite3.Error) as error:
            self.status.configure(text=str(error),fg="#f7a184")

    def inspect_city(self):
        try:
            self.observed = survey(self.world.workspace,self.world.index_path,self.city.get())
            self.layer.set("City survey")
            self.draw()
        except (OSError,ValueError,sqlite3.Error) as error:
            self.status.configure(text=str(error),fg="#f7a184")

    def toggle_lock(self):
        if self.scene and any(p["parcel"]==self.selected for p in self.scene["placements"]):
            if self.selected in self.locks:
                self.locks.remove(self.selected)
            else:
                self.locks.add(self.selected)
            self.draw()

    def frame(self):
        if self.layer.get()=="City survey":
            return self.observed["bounds"]
        return self.scene["bounds"]

    def point(self,p,reverse=False):
        a,b,c,d = self.frame()
        w,h = max(self.map.winfo_width(),120),max(self.map.winfo_height(),100)
        scale = min((w-60)/(c-a),(h-65)/(d-b))
        if reverse:
            return (p[0]-w/2)/scale+(a+c)/2,(h/2-p[1])/scale+(b+d)/2
        return w/2+(p[0]-(a+c)/2)*scale,h/2-(p[1]-(b+d)/2)*scale

    def polygon(self,poly,fill="",outline=""):
        self.map.create_polygon(*(v for p in poly for v in self.point(p)),fill=fill,outline=outline)

    def draw_map(self):
        if not self.scene or not self.observed:
            return
        self.map.delete("all")
        layer = self.layer.get()
        if layer=="City survey":
            for feature in self.observed["observed_geometry"]:
                if feature["polygon"]:
                    colors = {"road":"#668290","terrain":"#466a57","vegetation":"#466e4d","building":"#ca9f69"}
                    self.polygon(feature["polygon"],outline=colors.get(feature["role"],"#82928e"))
            for item in self.observed["indexed_water"]:
                self.polygon(item["polygon"],fill="#31658b")
            samples = self.observed["surface_samples"]
            if samples:
                for p in samples["samples"]:
                    x,y = self.point(p["xy"])
                    color = {"ground contact":"#6bd0a7","protected road":"#95aebc",
                             "protected placement":"#e7b365","unknown ground":"#e48f7b",
                             "indexed water":"#6db4e1"}[p["status"]]
                    self.map.create_oval(x-2.5,y-2.5,x+2.5,y+2.5,fill=color,outline="")
            legend = "Read-only city survey · verified contacts and protected observations"
        else:
            for e in self.scene["exclusions"]:
                self.polygon(e["polygon"],fill="#435361" if e["role"]=="street" else "#37654d")
            if layer!="Before development":
                for block in self.scene["blocks"]:
                    for remainder in block["residual"]:
                        self.polygon(remainder["polygon"],fill="#213c33")
                    for plot in block["parcels"]:
                        ident = plot["key"]
                        self.polygon(plot["polygon"],fill="#173838",
                                     outline="#f5ba70" if ident in self.locks else "#51b9a2" if
                                     ident!=self.selected else "#d7f7e3")
                        self.polygon(plot["buildable"],outline="#488274")
                        if layer in ("After development","Validation"):
                            for reserve in plot["reservations"]:
                                self.polygon(reserve["polygon"],fill="#37654d")
                        points = [v for p in plot["frontage"] for v in self.point(p)]
                        self.map.create_line(*points,fill="#d2d4a0",width=3)
                    if layer in ("After development","Validation"):
                        for p in self.scene["placements"]:
                            self.polygon(p["footprint"],fill=ACCENT if layer=="After development" else "#88ca84")
            legend = "Calibration coordinates · stock footprints in teal · intentional open space in green"
        self.map.create_text(13,14,anchor="nw",fill=INK,text=legend,width=max(100,self.map.winfo_width()-25))

    def draw(self):
        if not self.scene or not self.observed:
            return
        report = self.report
        if self.layer.get()=="City survey":
            s = self.observed
            self.status.configure(text=f'{s["zone"]["code"]}  |  {s["survey_status"]}',fg=MUTED)
            details = [f'{s["zone"]["objects"]:,} exterior origins in the authored zone',
                       f'{s["path_segments"]:,} path segments and {len(s["indexed_water"])} indexed water polygons in the view']
            footprint_count = sum(s["coverage"].values())
            if len(s["observed_geometry"])<footprint_count:
                details.append(f'Displaying {len(s["observed_geometry"]):,} of {footprint_count:,} indexed footprints.')
            details.extend(f'{key} · {n}' for key,n in (s["surface_samples"] or {}).get("counts",{}).items())
        else:
            self.status.configure(text=f'{report["style"]}   |   {report["parcels"]} parcels   |   '
                                  f'{report["placements"]} placements   |   calibration preview',fg=MUTED)
            details = [f'{self.scene["pattern"]["pattern"].title()} · {report["distinct_assets"]} distinct assets',
                       f'Maximum sampled foundation relief {report["max_contact_relief"]:.3f} game units',
                       f'{len(self.locks)} locked parcels']
            asset = next((p for p in self.scene["placements"] if p["parcel"]==self.selected),None)
            if asset:
                details.extend((f'{asset["name"]} · model {asset["id"]}',
                                f'{asset["ground_samples"]} support probes · setback {asset["setback"]:.2f}',
                                "Facade orientation is a design assumption. Entrances need site review."))
            decision = report["parcel_decisions"].get(self.selected)
            if decision:
                details.extend(f"{a} · {why}" for a,why in decision["alternatives"][:7])
            if not self.selected:
                details.extend(f'{p["name"]} · model {p["id"]}' for p in self.scene["candidates"][:10])
        self.details.configure(state="normal")
        self.details.delete("1.0","end")
        self.details.insert("end","\n\n".join(details))
        self.details.configure(state="disabled")
        self.draw_map()

    def pick(self,event):
        if self.scene and self.layer.get() not in ("City survey","Before development"):
            p = self.point((event.x,event.y),reverse=True)
            self.selected = next((s["key"] for b in self.scene["blocks"] for s in b["parcels"]
                                  if inside(*p,s["polygon"])),None)
            self.draw()

    def smoke(self):
        self.window.update()
        if not self.scene or len(self.scene["placements"])!=3:
            raise ValueError("Urban preview did not place the calibration buildings")
        sample = self.scene["placements"][0]
        self.selected = sample["parcel"]
        self.toggle_lock()
        self.seed.set(str(self.scene["seed"]+1))
        self.run()
        if sample not in self.scene["placements"] or not self.scene["locks"]:
            raise ValueError("Urban preview changed a locked building")
        for layer in LAYERS:
            self.layer.set(layer)
            self.draw()
            if not self.map.find_all():
                raise ValueError(f"Urban layer failed to render: {layer}")
        self.close()
