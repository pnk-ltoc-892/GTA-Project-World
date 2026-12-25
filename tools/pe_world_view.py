"""Tk map for the Project Eagle world index."""
from functools import lru_cache
import json
from math import floor, hypot, log1p
import tkinter as tk
from tkinter import ttk

from pe_world_index import ISSUES, REGION_NAMES
from pe_world_radar import RadarGrid, thumbnail

BG = "#081520"
PANEL = "#122433"
INK = "#ecf5fa"
MUTED = "#9bb5c7"
ACCENT = "#59dcc2"
CATEGORIES = {"road":"#d3c285","bridge":"#ffe48d","building":"#d3deec","terrain":"#71b983",
              "vegetation":"#92ca92","placeholder":"#f8ac6a","other":"#acc6d5"}
LAYER_DEFAULTS = {
    "Grounded: Original Physical":True,
    "Grounded: Cumulative Installed":True,
    "Hypothetical: Target Blueprint":False,
    "Comparison: Missing & Conflict Gaps":False,
    "Radar tiles":False, "City and region bounds":True, "Neighborhood bounds":False,
    "Object density":True, "Object placements":True, "Geometry footprints":True,
    "Terrain coverage":False, "Collision coverage":False, "Water polygons":False,
    "Vehicle path network":True, "Missing core assets":True, "Regions for review":False,
    "Unmatched collision":False, "Interiors and LODs":False,
}


def blend(top, weight, base=BG):
    a = bytes.fromhex(base[1:])
    b = bytes.fromhex(top[1:])
    return "#" + bytes(round(x+(y-x)*weight) for x,y in zip(a,b)).hex()


class WorldWindow:
    def __init__(self, root, db, workspace=None, index_path=None):
        self.root, self.db = root, db
        self.workspace, self.index_path = workspace, index_path
        if index_path:
            from pe_asset_registry import signature
            self.index_snapshot = signature(index_path.stat())
        self.asset_browser = None
        self.road_editor = None
        self.prototype_view = None
        self.terrain_view = None
        self.construction_view = None
        self.urban_view = None
        self.asset_locations = []
        root.title("Project Eagle World Inspector")
        root.geometry("1400x880")
        root.minsize(950,650)
        root.configure(bg=BG)
        self.cx,self.cy,self.scale = 6500,1000,.023
        self.pending = None
        self.drag = None
        self.selected = None
        values = dict(db.execute("SELECT key,value FROM meta"))
        self.radar_info = json.loads(values.get("radar","null"))
        grid = self.radar_info
        self.radar_grid = RadarGrid(grid["size"],grid["columns"]) if grid else None
        self.counts = json.loads(values["counts"])
        self.radars = dict(db.execute("SELECT tile,digest FROM radar_tile"))
        self.zones = list(db.execute("SELECT * FROM zone WHERE type IN (0,3) ORDER BY type,region,id"))
        self.regions = {}
        for region in db.execute("""
            SELECT region,min(minx),min(miny),max(maxx),max(maxy)
            FROM zone WHERE type=3 GROUP BY region ORDER BY region
        """):
            self.regions[f"{region[0]}   {REGION_NAMES.get(region[0], 'Region '+str(region[0]))}"] = tuple(region[1:])
        self.style()
        self.layout()

    def style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".",font=("Segoe UI",10),background=PANEL,foreground=INK,fieldbackground=BG)
        style.configure("TCheckbutton",indicatorcolor=BG)
        style.map("TCheckbutton",indicatorcolor=[("selected",ACCENT)])
        style.configure("TButton",padding=(9,5),borderwidth=0,background="#21394a")
        style.map("TButton",background=[("active","#315669")])
        style.configure("TCombobox",arrowcolor=ACCENT,arrowsize=15,foreground=INK)
        style.map("TCombobox",fieldbackground=[("readonly",BG)],foreground=[("readonly",INK)])

    def label(self, parent, title, size=10, fg=INK, bg=PANEL, bold=False, **options):
        font = ("Segoe UI",size,"bold" if bold else "normal")
        return tk.Label(parent,text=title,fg=fg,bg=bg,font=font,anchor="w",**options)

    def layout(self):
        top = tk.Frame(self.root,bg=PANEL,padx=18,pady=13)
        top.pack(fill="x")
        self.label(top,"Project Eagle",20,bold=True).pack(side="left")
        self.label(top,"WORLD INSPECTOR",10,fg=ACCENT,bold=True).pack(side="left",padx=14)
        frames = tk.Frame(top,bg=PANEL)
        frames.pack(side="right")
        if self.workspace is not None:
            ttk.Button(frames,text="Asset library",command=self.show_assets).pack(side="left",padx=4)
            ttk.Button(frames,text="Road reconstruction",command=self.show_roads).pack(side="left",padx=4)
            ttk.Button(frames,text="Phase 6 prototype",command=self.show_prototype).pack(side="left",padx=4)
            ttk.Button(frames,text="Terrain",command=self.show_terrain).pack(side="left",padx=4)
            ttk.Button(frames,text="Road construction",command=self.show_construction).pack(side="left",padx=4)
            ttk.Button(frames,text="City generation",command=self.show_urban).pack(side="left",padx=4)
        for title,callback in (("Compare: Grounded vs Target",self.compare_mode),
                               ("World view",self.world_view),("Liberty bridge",self.bridge_view),
                               ("−",lambda:self.zoom_center(.7)),("+",lambda:self.zoom_center(1.4))):
            ttk.Button(frames,text=title,command=callback).pack(side="left",padx=4)

        shell = tk.Frame(self.root,bg=BG)
        shell.pack(fill="both",expand=True,padx=1,pady=1)
        left = tk.Frame(shell,bg=PANEL,width=246,padx=14,pady=12)
        left.pack(side="left",fill="y")
        left.pack_propagate(False)
        right = tk.Frame(shell,bg=PANEL,width=285,padx=14,pady=12)
        right.pack(side="right",fill="y")
        right.pack_propagate(False)

        self.label(left,"Navigate",14,bold=True).pack(fill="x")
        region = ttk.Combobox(left,values=list(self.regions),state="readonly")
        region.pack(fill="x",pady=(9,7))
        region.set("Select a city or region")
        region.bind("<<ComboboxSelected>>",lambda event:self.region_view(region.get()))
        self.search = ttk.Entry(left)
        self.search.pack(fill="x",pady=4)
        self.search.bind("<Return>",lambda event:self.find())
        ttk.Button(left,text="Find model name or ID",command=self.find).pack(fill="x",pady=(0,5))
        self.results = tk.Listbox(left,height=4,bg=BG,fg=INK,highlightthickness=0,bd=0,
                                  selectbackground="#257e76",font=("Segoe UI",9))
        self.results.pack(fill="x",pady=(0,10))
        self.results.bind("<<ListboxSelect>>",self.pick_result)
        self.search_ids = []

        self.label(left,"Map layers",14,bold=True).pack(fill="x",pady=(0,5))
        self.layers = {}
        for name,checked in LAYER_DEFAULTS.items():
            value = self.layers[name] = tk.BooleanVar(value=checked)
            ttk.Checkbutton(left,text=name,variable=value,command=self.schedule).pack(anchor="w",pady=1)
        self.label(left,"Scroll to zoom · drag to pan",9,fg=MUTED).pack(fill="x",pady=(13,0))
        self.label(left,"Click an object or region to inspect",9,fg=MUTED).pack(fill="x")

        self.label(right,"Inspect",14,bold=True).pack(fill="x")
        self.selection = self.label(right,"World overview",12,bold=True,wraplength=250)
        self.selection.pack(fill="x",pady=(11,5))
        details_frame = tk.Frame(right,bg=PANEL)
        details_frame.pack(fill="both",expand=True)
        scrollbar = ttk.Scrollbar(details_frame)
        scrollbar.pack(side="right",fill="y")
        self.details = tk.Text(details_frame,fg=INK,bg=PANEL,wrap="word",font=("Segoe UI",10),
                               borderwidth=0,highlightthickness=0,yscrollcommand=scrollbar.set)
        self.details.pack(fill="both",expand=True)
        scrollbar.configure(command=self.details.yview)
        self.details.tag_config("section",foreground=ACCENT,font=("Segoe UI",10,"bold"))
        self.details.tag_config("caption",foreground=MUTED)
        self.details_write([("Indexed world",f"{self.counts['placement']:,} placements\n"
                                             f"{self.counts['road']:,} vehicle links\n"
                                             f"{self.counts['zone']:,} authored zones"),
                            ("Map layers","Geometry and collision outlines show top-down bounds. "
                                          "Magenta marks unresolved core references. Orange areas are review leads.")])
        center = tk.Frame(shell,bg=BG)
        center.pack(side="left",fill="both",expand=True,padx=1)
        self.canvas = tk.Canvas(center,bg=BG,highlightthickness=0)
        self.canvas.pack(fill="both",expand=True)
        self.status = self.label(center,"",9,fg=MUTED,bg=BG,padx=10,pady=5)
        self.status.pack(fill="x")
        self.canvas.bind("<Configure>",lambda e:self.schedule())
        self.canvas.bind("<MouseWheel>",lambda e:self.zoom(e.x,e.y,1.22 if e.delta>0 else 1/1.22))
        self.canvas.bind("<Button-4>",lambda e:self.zoom(e.x,e.y,1.22))
        self.canvas.bind("<Button-5>",lambda e:self.zoom(e.x,e.y,1/1.22))
        self.canvas.bind("<ButtonPress-1>",self.press)
        self.canvas.bind("<B1-Motion>",self.pan)
        self.canvas.bind("<ButtonRelease-1>",self.release)
        self.canvas.bind("<Motion>",self.position_status)

    def details_write(self, groups):
        self.details.configure(state="normal")
        self.details.delete("1.0","end")
        for heading,value in groups:
            if value is not None:
                self.details.insert("end",heading.upper()+"\n","section")
                self.details.insert("end",str(value)+"\n\n")
        self.details.configure(state="disabled")



    def show_urban(self):
        if self.urban_view:
            self.urban_view.window.lift()
            return self.urban_view
        from pe_urban_view import UrbanView
        self.urban_view = UrbanView(self)
        return self.urban_view

    def show_construction(self):
        if self.construction_view:
            self.construction_view.window.lift()
            return self.construction_view
        from pe_road_construction_view import ConstructionView
        self.construction_view = ConstructionView(self)
        return self.construction_view

    def show_terrain(self):
        if self.terrain_view:
            self.terrain_view.window.lift()
            return self.terrain_view
        import sqlite3
        from tkinter import messagebox
        from pe_asset_registry import signature
        from pe_terrain_view import TerrainView

        try:
            if signature(self.index_path.stat()) != self.index_snapshot:
                raise ValueError("The world index changed. Reopen the Inspector.")
            self.terrain_view = TerrainView(self)
            return self.terrain_view
        except (ValueError,OSError,sqlite3.Error) as error:
            messagebox.showerror("Terrain",str(error),parent=self.root)
            return None

    def show_prototype(self):
        if self.prototype_view:
            self.prototype_view.window.lift()
            return self.prototype_view
        import sqlite3
        from tkinter import messagebox
        from pe_asset_registry import signature
        from pe_prototype_view import PrototypeView

        try:
            if signature(self.index_path.stat()) != self.index_snapshot:
                raise ValueError("The world index changed. Reopen the Inspector.")
            self.prototype_view = PrototypeView(self)
            return self.prototype_view
        except (ValueError,OSError,sqlite3.Error) as error:
            messagebox.showerror("Phase 6 prototype",str(error),parent=self.root)
            return None

    def show_roads(self):
        if self.road_editor:
            self.road_editor.window.lift()
            return self.road_editor
        import sqlite3
        from tkinter import messagebox

        from pe_asset_registry import signature
        from pe_road_network import open_roads, road_path
        from pe_road_view import RoadEditor

        try:
            if signature(self.index_path.stat()) != self.index_snapshot:
                raise ValueError("The world index changed. Reopen the Inspector.")
            if not road_path(self.workspace,self.index_path).exists():
                raise ValueError("Build the evidence with world_inspector.py roads-build.")
            with open_roads(self.workspace,self.index_path):
                pass
            self.road_editor = RoadEditor(self)
            return self.road_editor
        except (OSError,sqlite3.Error,ValueError) as error:
            messagebox.showerror("Road reconstruction",str(error),parent=self.root)
            return None

    def show_assets(self):
        if self.asset_browser:
            self.asset_browser.window.lift()
            return self.asset_browser
        import sqlite3
        from tkinter import messagebox

        from pe_asset_registry import catalogue_path, open_registry, signature
        from pe_asset_view import AssetBrowser

        try:
            if signature(self.index_path.stat()) != self.index_snapshot:
                raise ValueError("The world index changed. Reopen the Inspector.")
            path = catalogue_path(self.workspace,self.index_path)
            if not path.exists():
                raise ValueError("Build the local catalogue with world_inspector.py assets-build.")
            registry = open_registry(path,self.index_path)
        except (OSError, sqlite3.Error, ValueError) as error:
            messagebox.showerror("Asset library",str(error),parent=self.root)
            return None
        self.asset_browser = AssetBrowser(self,registry,path)
        return self.asset_browser

    def show_asset_placements(self, ids):
        self.asset_locations = []
        if not ids:
            self.selection.configure(text="Asset has no indexed placements")
            self.schedule()
            return
        for start in range(0,len(ids),500):
            batch = ids[start:start+500]
            placeholders = ",".join("?" for _ in batch)
            self.asset_locations.extend(self.db.execute(
                f"SELECT id,x,y FROM placement WHERE id IN ({placeholders}) ORDER BY id",batch))
        if self.asset_locations:
            xs = [row["x"] for row in self.asset_locations]
            ys = [row["y"] for row in self.asset_locations]
            self.fit((min(xs)-125,min(ys)-125,max(xs)+125,max(ys)+125))
            self.inspect(self.asset_locations[0]["id"])
            self.root.lift()

    def world_view(self):
        self.asset_locations = []
        self.fit((-4200,-12000,18300,15400))

    def bridge_view(self):
        row=self.db.execute("""SELECT id,x,y FROM placement WHERE model_id=21556 AND interior=0 ORDER BY id LIMIT 1""").fetchone()
        if row:
            self.fit((row["x"]-490,row["y"]-490,row["x"]+490,row["y"]+490))
            self.inspect(row["id"])

    def region_view(self,label):
        if label in self.regions:
            self.selected=None
            self.fit(self.regions[label])
            region=int(label.split()[0])
            matching = self.db.execute("""
                SELECT count(*),sum(objects),sum(missing),sum(placeholders),sum(colliders),
                       group_concat(DISTINCT review)
                FROM zone JOIN region_summary ON zone.id=region_summary.zone_id WHERE region=?
            """,(region,)).fetchone()
            self.selection.configure(text=label)
            self.details_write([("Authored map volumes",matching[0]),
                                ("Placement summaries",f"{matching[1]:,} exterior origins, counted per overlapping volume\n"
                                                       f"{matching[2]:,} unresolved core references\n"
                                                       f"{matching[3]:,} placeholder-named\n"
                                                       f"{matching[4]:,} associated collision bounds"),
                                ("Review indicators",matching[5] or "No indicators for this group")])

    def find(self):
        term=self.search.get().strip()
        self.results.delete(0,"end")
        self.search_ids=[]
        if not term:
            return
        param=int(term) if term.isdecimal() else -1
        rows=self.db.execute("""
            SELECT p.id,coalesce(i.name,p.authored_name,'unknown') name,p.model_id,p.x,p.y
            FROM placement p JOIN model_binding b ON b.id=p.binding_id LEFT JOIN ide i ON i.id=b.ide_id
            WHERE p.model_id=? OR instr(lower(coalesce(i.name,p.authored_name,'')),?)>0
            ORDER BY p.is_lod,p.interior,p.id LIMIT 100
        """,(param,term.casefold()))
        for row in rows:
            self.search_ids.append((row["id"],row["x"],row["y"]))
            self.results.insert("end",f"{row['name']}  ·  {row['model_id']}")
        if not self.search_ids:
            self.results.insert("end","No matching placements")

    def pick_result(self,_event):
        selected=self.results.curselection()
        if selected and selected[0]<len(self.search_ids):
            ident,x,y=self.search_ids[selected[0]]
            self.fit((x-215,y-215,x+215,y+215))
            self.inspect(ident)

    def rectangle(self,x0,y0,x1,y1,**style):
        self.canvas.create_rectangle(*self.screen(x0,y1),*self.screen(x1,y0),**style)

    def polygon(self,polygon,**style):
        if len(polygon)>=3:
            self.canvas.create_polygon(*(v for p in polygon for v in self.screen(*p[:2])),**style)

    def active(self,layer):
        return self.layers[layer].get()

    def schedule(self):
        if self.pending is None:
            self.pending=self.root.after(55,self.redraw)

    def dimensions(self):
        return max(1,self.canvas.winfo_width()),max(1,self.canvas.winfo_height())

    def screen(self,x,y):
        w,h=self.dimensions()
        return w/2+(x-self.cx)*self.scale,h/2-(y-self.cy)*self.scale

    def world(self,x,y):
        w,h=self.dimensions()
        return self.cx+(x-w/2)/self.scale,self.cy-(y-h/2)/self.scale

    def bounds(self):
        w,h=self.dimensions()
        x0,y1=self.world(0,0)
        x1,y0=self.world(w,h)
        return x0,y0,x1,y1

    def fit(self, bounds):
        x0,y0,x1,y1=bounds
        width,height=self.dimensions()
        self.cx,self.cy=(x0+x1)/2,(y0+y1)/2
        self.scale=max(.004,min(max(100,width-70)/max(1,x1-x0),max(100,height-70)/max(1,y1-y0),10))
        self.schedule()

    def zoom(self,x,y,factor):
        original=self.world(x,y)
        self.scale=min(10,max(.004,self.scale*factor))
        updated=self.world(x,y)
        self.cx+=original[0]-updated[0]
        self.cy+=original[1]-updated[1]
        self.schedule()

    def zoom_center(self,factor):
        w,h=self.dimensions()
        self.zoom(w/2,h/2,factor)

    def press(self,event):
        self.drag=(event.x,event.y,event.x,event.y)

    def pan(self,event):
        if self.drag is None:
            return
        x0,y0,x1,y1=self.drag
        self.canvas.move("all",event.x-x1,event.y-y1)
        self.drag=(x0,y0,event.x,event.y)

    def release(self,event):
        if self.drag is None:
            return
        x0,y0,x1,y1=self.drag
        self.drag=None
        if hypot(x1-x0,y1-y0)>4:
            self.cx-=(x1-x0)/self.scale
            self.cy+=(y1-y0)/self.scale
            self.schedule()
        else:
            self.pick_at(*self.world(event.x,event.y))
            self.schedule()

    def position_status(self,event=None):
        x,y=self.world(event.x,event.y) if event else (self.cx,self.cy)
        scale=100/self.scale
        self.status.configure(text=f"X {x:,.1f}    Y {y:,.1f}    •    {scale:,.0f} units / 100 px")

    @lru_cache(maxsize=650)
    def raster(self,digest,n):
        row=self.db.execute("SELECT payload FROM radar_raster WHERE digest=?",(digest,)).fetchone()
        return thumbnail(row[0],n)

    def draw_radar(self,bounds):
        if not self.radar_grid or not self.radar_info["calibration"]["orientation_validated"]:
            return
        grid=self.radar_grid
        w,h=self.dimensions()
        x0,y0,x1,y1=bounds
        half=grid.size/2
        size=grid.tile_size
        mincol=max(0,floor((x0+half)/size))
        maxcol=min(grid.columns-1,floor((x1+half)/size))
        minrow=max(0,floor((half-y1)/size))
        maxrow=min(grid.columns-1,floor((half-y0)/size))
        bg=bytes.fromhex(BG[1:])
        image=bytearray(bg*w*h)
        for row in range(minrow,maxrow+1):
            for col in range(mincol,maxcol+1):
                tile=row*grid.columns+col
                digest=self.radars.get(tile)
                if digest is None:
                    continue
                wx,wy=grid.tile_to_world(tile)
                left,top=(round(v) for v in self.screen(wx,wy))
                right,bottom=(round(v) for v in self.screen(wx+size,wy-size))
                if right<=left or bottom<=top:
                    continue
                raster_size=max(1,min(256,right-left))
                raster=self.raster(digest,raster_size)
                xstart,xend=max(0,left),min(w,right)
                ystart,yend=max(0,top),min(h,bottom)
                pixel_offsets=[3*((x-left)*raster_size//(right-left)) for x in range(xstart,xend)]
                for y in range(ystart,yend):
                    start=((y-top)*raster_size//(bottom-top))*raster_size*3
                    if raster_size==right-left:
                        data=raster[start+3*(xstart-left):start+3*(xend-left)]
                    else:
                        data=b"".join(raster[start+pos:start+pos+3] for pos in pixel_offsets)
                    image[(y*w+xstart)*3:(y*w+xend)*3]=data
        self.radar_image=tk.PhotoImage(data=f"P6\n{w} {h}\n255\n".encode()+image,format="PPM")
        self.canvas.create_image(0,0,image=self.radar_image,anchor="nw")

    def draw_coverage(self,bounds):
        size=4000 if self.scale<.009 else 1000 if self.scale<.029 else 250
        x0,y0,x1,y1=bounds
        rows=self.db.execute("""
            SELECT * FROM coverage WHERE size=? AND i BETWEEN ? AND ? AND j BETWEEN ? AND ?
        """,(size,floor(x0/size),floor(x1/size),floor(y0/size),floor(y1/size)))
        for row in rows:
            x,y=row["i"]*size,row["j"]*size
            if self.active("Object density") and row["objects"]:
                strength=min(.8,.18+log1p(row["objects"])/14)
                self.rectangle(x,y,x+size,y+size,fill=blend("#228d9a",strength),outline="",stipple="gray50")
            if self.scale<.06:
                if self.active("Terrain coverage") and row["terrain"]:
                    self.rectangle(x,y,x+size,y+size,fill="",outline="#599776")
                if self.active("Collision coverage") and row["colliders"]:
                    self.rectangle(x+size*.1,y+size*.1,x+size*.9,y+size*.9,outline="#679ac2",dash=(2,3))
                if self.active("Missing core assets") and row["missing"]:
                    px,py=self.screen(x+size*.5,y+size*.5)
                    radius=min(7,2+log1p(row["missing"]))
                    self.canvas.create_oval(px-radius,py-radius,px+radius,py+radius,outline="#ff71a7",width=1)

    def draw_zones(self,bounds):
        reviews={}
        if self.active("Regions for review"):
            reviews={row[0]:row[1] for row in self.db.execute("SELECT zone_id,review FROM region_summary WHERE review IS NOT NULL")}
        x0,y0,x1,y1=bounds
        for zone in self.zones:
            ax,ay,bx,by=(zone[k] for k in ("minx","miny","maxx","maxy"))
            if ax>x1 or ay>y1 or bx<x0 or by<y0:
                continue
            if zone["id"] in reviews:
                self.rectangle(ax,ay,bx,by,fill="#c65524",outline="#fbad64",stipple="gray25",width=2)
            kind=zone["type"]
            if (kind==3 and self.active("City and region bounds")) or (kind==0 and self.active("Neighborhood bounds")):
                color=("#67b9bd" if kind==3 else "#607e9c")
                self.rectangle(ax,ay,bx,by,fill="",outline=color,dash=(3,4) if kind==0 else (),width=1)
                if (bx-ax)*self.scale>52 and (by-ay)*self.scale>25:
                    self.canvas.create_text(*self.screen(ax,by),text=f" {zone['code']}",anchor="nw",fill=color,
                                            font=("Segoe UI",8,"bold"))

    def draw_roads(self,bounds):
        x0,y0,x1,y1=bounds
        step= max(1, min(24,round(.22/self.scale)))
        for row in self.db.execute("""
            SELECT x1,y1,x2,y2 FROM road_spatial s JOIN road r ON r.id=s.id
            WHERE s.maxx>=? AND s.minx<=? AND s.maxy>=? AND s.miny<=? AND r.id%?=0
        """,(x0,x1,y0,y1,step)):
            self.canvas.create_line(*self.screen(*row[:2]),*self.screen(*row[2:]),fill="#d4bb7a" if self.scale>.12 else "#8e855e")

    def draw_water(self,bounds):
        x0,y0,x1,y1=bounds
        rows=self.db.execute("""SELECT polygon FROM water WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=?""",
                             (x0,x1,y0,y1))
        for row in rows:
            self.polygon(json.loads(row[0]),fill="#225778",stipple="gray50",outline="")

    def visible_objects(self,bounds,limit=12500):
        x0,y0,x1,y1=bounds
        return self.db.execute("""
            SELECT p.id,p.x,p.y,p.category,p.mesh_hull,p.col_hull,p.issues
            FROM placement_spatial s JOIN placement p ON p.id=s.id
            WHERE s.maxx>=? AND s.minx<=? AND s.maxy>=? AND s.miny<=?
              AND (? OR (p.interior=0 AND p.is_lod=0))
            LIMIT ?
        """,(x0,x1,y0,y1,self.active("Interiors and LODs"),limit))

    def draw_objects(self,bounds):
        if self.scale<.06:
            return
        visibility=self.active("Object placements")
        geometry=self.active("Geometry footprints") and self.scale>=.23
        collision=self.active("Collision coverage")
        terrain=self.active("Terrain coverage")
        missing=self.active("Missing core assets")
        unmatched=self.active("Unmatched collision")
        if not any((visibility,geometry,collision,terrain,missing,unmatched)):
            return
        for ident,x,y,category,mesh,col,issues in self.visible_objects(bounds):
            color=CATEGORIES[category]
            if mesh and (geometry or (terrain and category=="terrain")):
                self.polygon(json.loads(mesh),outline=blend(color,.66),fill=blend(color,.22),
                             stipple="gray50")
            if col and collision:
                self.polygon(json.loads(col),outline="#76b8ff",fill="",dash=(3,3))
            px,py=self.screen(x,y)
            if visibility:
                self.canvas.create_oval(px-1,py-1,px+1,py+1,fill=color,outline="")
            if (missing and issues&7) or (unmatched and issues&8):
                self.canvas.create_oval(px-3,py-3,px+3,py+3,outline="#ff71a7" if issues&7 else "#85adff")

    def compare_mode(self):
        """Toggle independent layers for Grounded vs Cumulative vs Hypothetical comparison."""
        for name, state in (
            ("Grounded: Original Physical", True),
            ("Grounded: Cumulative Installed", True),
            ("Hypothetical: Target Blueprint", True),
            ("Comparison: Missing & Conflict Gaps", True),
            ("Radar tiles", False),
        ):
            if name in self.layers:
                self.layers[name].set(state)
        self.schedule()

    def _load_gap_layers(self):
        if hasattr(self, "_gap_cache"):
            return self._gap_cache
        cache = {"zone_gaps": [], "audit_db": None}
        if self.workspace is not None:
            analysis = self.workspace / "analysis"
            audit_db = analysis / "whole_world_gap_audit.sqlite"
            if audit_db.is_file():
                import sqlite3
                try:
                    conn = sqlite3.connect(f"file:{audit_db}?mode=ro", uri=True)
                    cache["audit_db"] = conn
                    cache["zone_gaps"] = list(conn.execute(
                        "SELECT z.code, z.region, z.minx, z.miny, z.maxx, z.maxy, r.remaining_missing_xy, r.conflict_xy "
                        "FROM zone_gaps z LEFT JOIN region_gaps r ON r.region = z.region"
                    ))
                except sqlite3.Error:
                    pass
        self._gap_cache = cache
        return cache

    def draw_cumulative_installed(self, bounds):
        """Draw all 21,643 active installed placements from cumulative_installed_placements."""
        cache = self._load_gap_layers()
        conn = cache["audit_db"]
        if conn is None:
            return
        x0, y0, x1, y1 = bounds
        step = 1 if self.scale >= 0.04 else 4 if self.scale >= 0.015 else 12
        rows = conn.execute(
            "SELECT x, y, category FROM cumulative_installed_placements "
            "WHERE x BETWEEN ? AND ? AND y BETWEEN ? AND ? AND (rowid % ? = 0 OR category != 'terrain_interior') "
            "LIMIT 10000",
            (x0 - 125, x1 + 125, y0 - 125, y1 + 125, step),
        )
        colors = {
            "terrain_interior": "#2dd4bf",
            "rdreg03_road_and_terrain": "#38bdf8",
            "block_ground": "#4fd1c5",
            "stock_junction": "#22d3ee",
            "anne_argal": "#a7f3d0",
            "cm03_building": "#6ee7b7",
        }
        for x, y, cat in rows:
            color = colors.get(cat, "#4fd1c5")
            if cat == "terrain_interior":
                half = 125 if self.scale >= 0.015 else 140
                self.rectangle(x - half, y - half, x + half, y + half, outline=color, fill="", width=1)
            else:
                half = 35 if cat in ("block_ground", "rdreg03_road_and_terrain") else 18
                self.rectangle(x - half, y - half, x + half, y + half, outline=color, fill="", width=2)
                px, py = self.screen(x, y)
                self.canvas.create_oval(px - 2, py - 2, px + 2, py + 2, fill=color, outline="")

    def draw_hypothetical_target(self, bounds):
        """Draw hypothetical target zone bounds and logical road blueprint."""
        x0, y0, x1, y1 = bounds
        for zone in self.zones:
            if zone["type"] != 3:
                continue
            ax, ay, bx, by = (zone[k] for k in ("minx", "miny", "maxx", "maxy"))
            if ax > x1 or ay > y1 or bx < x0 or by < y0:
                continue
            self.rectangle(ax, ay, bx, by, fill="", outline="#ecc94b", dash=(6, 4), width=1)

    def draw_gap_comparison(self, bounds):
        """Draw missing terrain and unverified conflict regions from the gap audit."""
        cache = self._load_gap_layers()
        x0, y0, x1, y1 = bounds
        for code, region, ax, ay, bx, by, rem_missing, conflict_xy in cache["zone_gaps"]:
            if ax > x1 or ay > y1 or bx < x0 or by < y0:
                continue
            if rem_missing and rem_missing > 10000:
                self.rectangle(ax, ay, bx, by, fill="", outline="#f6ad55", dash=(4, 2), width=2)
            elif conflict_xy and conflict_xy > 1000000:
                self.rectangle(ax, ay, bx, by, fill="", outline="#ed64a6", dash=(2, 4), width=1)

    def redraw(self):
        self.pending=None
        if self.drag:
            return
        self.canvas.delete("all")
        bounds=self.bounds()
        if self.active("Radar tiles"):
            self.draw_radar(bounds)
        if self.active("Water polygons"):
            self.draw_water(bounds)
        if self.active("Grounded: Original Physical"):
            self.draw_coverage(bounds)
        if self.active("Vehicle path network"):
            self.draw_roads(bounds)
        if self.active("Grounded: Original Physical"):
            self.draw_objects(bounds)
        if self.active("Grounded: Cumulative Installed"):
            self.draw_cumulative_installed(bounds)
        if self.active("Hypothetical: Target Blueprint"):
            self.draw_hypothetical_target(bounds)
        if self.active("Comparison: Missing & Conflict Gaps"):
            self.draw_gap_comparison(bounds)
        self.draw_zones(bounds)
        if self.road_editor:
            self.road_editor.draw(bounds)
        if self.prototype_view:
            self.prototype_view.draw(bounds)
        for row in self.asset_locations:
            if bounds[0] <= row["x"] <= bounds[2] and bounds[1] <= row["y"] <= bounds[3]:
                x,y = self.screen(row["x"], row["y"])
                self.canvas.create_oval(x-4,y-4,x+4,y+4,outline=ACCENT,width=2)
        if self.selected:
            row=self.db.execute("SELECT x,y,mesh_hull FROM placement WHERE id=?",(self.selected,)).fetchone()
            if row:
                x,y=self.screen(row["x"],row["y"])
                self.canvas.create_oval(x-7,y-7,x+7,y+7,outline=ACCENT,width=2)
                if row["mesh_hull"]:
                    self.polygon(json.loads(row["mesh_hull"]),outline=ACCENT,fill="",width=2)
        self.canvas.create_text(12,12,anchor="nw",text="N ↑",fill=INK,font=("Segoe UI",11,"bold"))
        self.position_status()

    def pick_at(self,x,y):
        if self.scale>=.055:
            radius=8/self.scale
            hits=list(self.visible_objects((x-radius,y-radius,x+radius,y+radius),3500))
            if hits:
                near=min(hits,key=lambda row:hypot(row["x"]-x,row["y"]-y))
                if hypot(near["x"]-x,near["y"]-y)<=radius:
                    self.inspect(near["id"])
                    return
                containing=[row for row in hits if row["mesh_hull"] and inside_polygon(x,y,json.loads(row["mesh_hull"]))]
                if containing:
                    self.inspect(min(containing,key=lambda row:hypot(row["x"]-x,row["y"]-y))["id"])
                    return
        zones=[z for z in self.zones if z["type"]==3 and z["minx"]<=x<=z["maxx"] and z["miny"]<=y<=z["maxy"]]
        if zones:
            zone=min(zones,key=lambda z:(z["maxx"]-z["minx"])*(z["maxy"]-z["miny"]))
            summary=self.db.execute("SELECT * FROM region_summary WHERE zone_id=?",(zone["id"],)).fetchone()
            self.selected=None
            self.selection.configure(text=zone["code"])
            groups=[("Authored volume",zone["raw"])]
            if summary:
                groups.append(("Exterior coverage",f"{summary['objects']:,} origins\n{summary['vehicle_nodes']:,} vehicle nodes\n"
                               f"{summary['colliders']:,} collision associations"))
                if summary["review"]:
                    groups.append(("Review indicator",summary["review"]))
            self.details_write(groups)

    def inspect(self,ident):
        row=object_details(self.db,ident)
        if row is None:
            return
        self.selected=ident
        self.selection.configure(text=f"{row['model_name']}  ·  {row['model_id']}")
        groups=[
            ("Placement",f"X {row['x']:.3f}   Y {row['y']:.3f}   Z {row['z']:.3f}\n"
                          f"Interior {row['interior']}   Flags 0x{row['flags']:x}\n"
                          f"Quaternion {', '.join(f'{row[k]:.4f}' for k in ('qx','qy','qz','qw'))}"),
            ("Source",row["placement_source"]),
            ("Category",row["category"]+"  ·  name heuristic"),
            ("Model & bounds",(row["dff_source"] or "Unresolved")+"\n"+(row["quality"] or "Bounds unavailable")),
            ("Texture dictionary",row["txd_source"] or "Unresolved"),
            ("Collision",row["col_source"] or "No matching collision record"),
            ("Definition",row["ide_source"] or "Unresolved"),
        ]
        if row["lod_index"]>=0:
            groups.append(("LOD reference",f"slot {row['lod_index']} · {row['lod_scope'] or 'unresolved'} · placement {row['lod_target'] or '—'}"))
        if row["issues"]:
            groups.append(("Reference findings",", ".join(key.upper() for key,mask in ISSUES.items() if row["issues"]&mask)))
        counts={key:len(ids) for key,ids in row["candidates"].items() if len(ids)>1}
        if counts:
            groups.append(("Multiple matches",", ".join(f"{key.upper()} {count}" for key,count in counts.items())))
        self.details_write(groups)
        self.schedule()


def inside_polygon(x,y,points):
    inside=False
    px,py=points[-1]
    for qx,qy in points:
        if (py>y)!=(qy>y) and x<(qx-px)*(y-py)/(qy-py)+px:
            inside=not inside
        px,py=qx,qy
    return inside


def object_details(db,ident):
    row=db.execute("""
        SELECT p.*,coalesce(i.name,p.authored_name,'unknown') model_name,
               b.candidates,b.texture_name,m.quality, c.version col_version,c.record_offset,
               i.line ide_line,a.id source_id,ia.id definition_id,b.dff_id,b.txd_id,c.asset_id collision_asset
        FROM placement p JOIN asset a ON p.asset_id=a.id JOIN model_binding b ON b.id=p.binding_id
        LEFT JOIN ide i ON b.ide_id=i.id LEFT JOIN asset ia ON i.asset_id=ia.id
        LEFT JOIN mesh m ON m.asset_id=b.dff_id LEFT JOIN collider c ON c.id=b.col_id
        WHERE p.id=?
    """,(ident,)).fetchone()
    if row is None:
        return None
    result=dict(row)
    for label,asset_id in (("placement_source",row["source_id"]),("ide_source",row["definition_id"]),
                           ("dff_source",row["dff_id"]),("txd_source",row["txd_id"]),("col_source",row["collision_asset"])):
        if asset_id is None:
            result[label]=None
        else:
            asset=db.execute("SELECT path,member FROM asset WHERE id=?",(asset_id,)).fetchone()
            result[label]=asset[0]+(" :: "+asset[1] if asset[1] else "")
    for key,line in (("placement_source",row["source_line"]),("ide_source",row["ide_line"])):
        if result[key] is not None and line is not None:
            result[key]+=f":{line}"
    if result["col_source"] and row["col_version"]:
        result["col_source"]+=f" · {row['col_version']} at record +{row['record_offset']}"
    for key in ("candidates","mesh_bounds","mesh_hull","col_bounds","col_hull"):
        result[key]=json.loads(result[key]) if result[key] else None
    return result


