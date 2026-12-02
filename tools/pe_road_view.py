"""Logical road editor hosted by the World Inspector."""
import json
import sqlite3
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from pe_road_network import (add_intent, add_proposal, baseline, features, latest_decisions,
                             open_roads, proposal, proposal_list, publish, raster_extract, review,
                             target_graph, validate_target)
from pe_road_topology import extent

LAYERS = {
    "Render footprints": ("footprint","#696d77"),
    "Physical road samples": ("physical","#79d4e8"),
    "Collision support": ("collision","#65e7ae"),
    "Vehicle navigation": ("navigation","#d4bb7a"),
    "Intended roads": ("intended","#b7a3ee"),
    "Missing or uncertain coverage": ("missing","#ff9979"),
    "Endpoints and breaks": ("broken","#ffd272"),
    "Proposed connections": ("proposed","#ea9cff"),
    "Target graph": ("target","#64d9c8"),
}
CLASS_COLORS = {
    "intercity_highway":"#66e5b2", "secondary_highway":"#70c6f5", "primary_arterial":"#f6c46d",
    "secondary_urban":"#dbb5ff", "residential":"#dae9f0", "industrial":"#e8a38c",
    "service":"#a6b3bf", "special_crossing_ramp":"#ffe499",
}


class RoadEditor:
    def __init__(self, world):
        self.world = world
        self.window = tk.Toplevel(world.root)
        self.window.title("Project Eagle Road Reconstruction")
        self.window.geometry("920x720")
        self.window.minsize(700,540)
        self.window.bind("<Destroy>",self.close)
        self.selected = None
        self.publication = None

        controls = ttk.Frame(self.window,padding=10)
        controls.pack(fill="x")
        for label,action in (("Add connection",self.manual),("Review selected",self.edit),
                             ("Extract radar",self.extract),("Edit intent",self.intent),("Check connectivity",self.check),
                             ("Publish",self.approve),("Export",self.export)):
            ttk.Button(controls,text=label,command=action).pack(side="left",padx=4)

        shell = ttk.Panedwindow(self.window,orient="horizontal")
        shell.pack(fill="both",expand=True,padx=10,pady=(0,10))
        left,right = ttk.Frame(shell,padding=4),ttk.Frame(shell,padding=4)
        shell.add(left,weight=1)
        shell.add(right,weight=3)
        self.layers = {}
        for label,(name,_) in LAYERS.items():
            value = tk.BooleanVar(value=name in ("physical","proposed"))
            self.layers[name] = value
            ttk.Checkbutton(left,text=label,variable=value,command=world.schedule).pack(anchor="w")
        self.color = ttk.Combobox(left,values=["Layer color","Road hierarchy","Confidence"],state="readonly")
        self.color.current(0)
        self.color.pack(fill="x",pady=8)
        self.color.bind("<<ComboboxSelected>>",lambda _:world.schedule())
        ttk.Label(left,text="Navigation component ID").pack(anchor="w")
        self.component = ttk.Entry(left)
        self.component.pack(fill="x",pady=(0,8))
        self.component.bind("<Return>",lambda _:world.schedule())

        self.results = ttk.Treeview(right,columns=("state","score","start","end"),show="headings",height=9)
        for column,label in (("state","Review"),("score","Score"),("start","Start anchor"),("end","End anchor")):
            self.results.heading(column,text=label)
            self.results.column(column,width=100)
        scroll = ttk.Scrollbar(right,command=self.results.yview)
        scroll.pack(side="right",fill="y")
        self.results.configure(yscrollcommand=scroll.set)
        self.results.pack(fill="x")
        self.results.bind("<<TreeviewSelect>>",self.inspect)
        self.details = tk.Text(right,wrap="word",bg="#122433",fg="#ecf5fa",bd=0,padx=9,pady=9)
        self.details.pack(fill="both",expand=True,pady=(8,0))
        self.refresh()

    def database(self,write=False):
        return open_roads(self.world.workspace,self.world.index_path,write=write)

    def close(self,event):
        if event.widget is self.window:
            self.world.road_editor = None
            self.world.schedule()

    def display(self,value):
        self.details.configure(state="normal")
        self.details.delete("1.0","end")
        self.details.insert("end",json.dumps(value,indent=2,ensure_ascii=False) if not isinstance(value,str) else value)
        self.details.configure(state="disabled")

    def edit_json(self,title,prompt,initial):
        data = simpledialog.askstring(title,prompt,initialvalue=json.dumps(initial,separators=(",",":")),
                                      parent=self.window)
        return json.loads(data) if data is not None else None

    def error(self,error):
        messagebox.showerror("Road reconstruction",str(error),parent=self.window)

    def refresh(self):
        with self.database() as db:
            rows = proposal_list(db,500)
            stats = baseline(db)
            self.decisions = latest_decisions(db)
        self.results.delete(*self.results.get_children())
        for row in rows:
            self.results.insert("","end",iid=row["id"],values=(
                row.get("status","pending"),round(row["score"],2),*row["nodes"]))
        if self.selected and self.results.exists(self.selected):
            self.results.selection_set(self.selected)
        else:
            self.display({"proposals":len(rows),"evidence":stats["counts"],
                          "component_count":stats["component_count"],
                          "hint":"Select a connection to inspect it on the map."})
        self.world.schedule()

    def inspect(self,_event=None):
        if not self.results.selection():
            return
        self.selected = self.results.selection()[0]
        with self.database() as db:
            item = proposal(db,self.selected)
        self.display(item)
        self.world.fit(extent(item["points"],70))

    def edit(self):
        if not self.selected:
            return
        try:
            with self.database() as db:
                item = proposal(db,self.selected)
                choices = list(baseline(db)["hierarchy"]["classes"])
            initial = {"status":item.get("status","pending"),"note":"","direction":item["direction"],
                       "road_class":item["road_class"],"width":item["width"],"points":item["points"]}
            edit = self.edit_json("Review connection","Set status, direction, class, width and a review note. "
                                  "Classes include "+", ".join(choices)+".",initial)
            if edit is None:
                return
            with self.database(write=True) as db:
                review(db,self.world.db,self.selected,edit["status"],edit["note"],edit.get("points"),
                       edit.get("direction"),edit.get("road_class"),edit.get("width"))
            self.refresh()
        except (OSError, sqlite3.Error, ValueError, KeyError,TypeError,AttributeError) as error:
            self.error(error)

    def manual(self):
        try:
            edit = self.edit_json("Add connection","Use numeric FLA4 addresses (tile × 65536 + slot). "
                                  "Provide an evidence note and optional intermediate XYZ vertices.",
                                  {"start":0,"end":0,"points":None,"note":""})
            if edit is None:
                return
            with self.database(write=True) as db:
                item = add_proposal(db,self.world.db,int(edit["start"]),int(edit["end"]),
                                    edit.get("points"),edit["note"])
            self.selected = item["id"]
            self.refresh()
        except (OSError,sqlite3.Error,ValueError,KeyError,TypeError,AttributeError) as error:
            self.error(error)

    def extract(self):
        try:
            edit = self.edit_json("Extract radar intent","Set a small map window. Supply RGB when "
                                  "automatic palette calibration is inconclusive.",
                                  {"bounds":list(self.world.bounds()),"color":None})
            if edit is None:
                return
            with self.database(write=True) as db:
                result = raster_extract(db,self.world.db,edit["bounds"],edit.get("color"),save=True)
            self.display({"method":result["method"],"candidate_lines":len(result["features"])})
            self.layers["intended"].set(True)
            self.world.schedule()
        except (OSError,sqlite3.Error,ValueError,KeyError,TypeError) as error:
            self.error(error)

    def check(self):
        try:
            with self.database() as db:
                self.display(validate_target(db,self.world.db))
        except (OSError,sqlite3.Error,ValueError) as error:
            self.error(error)

    def intent(self):
        try:
            value = self.edit_json("Record intended line","Enter an optional radar line ID, "
                                   "review note and XYZ vertices. Use null for unknown Z.",
                                   {"source":None,"note":"","points":[]})
            if value is not None:
                with self.database(write=True) as db:
                    result = add_intent(db,value["points"],value["note"],value.get("source"))
                self.display(result)
                self.layers["intended"].set(True)
                self.world.schedule()
        except (OSError,sqlite3.Error,ValueError,KeyError,TypeError) as error:
            self.error(error)

    def approve(self):
        try:
            with self.database() as db:
                report = validate_target(db,self.world.db)
            keys = {key:"" for key,row in report["region_connectivity"].items() if row["state"]!="reachable_both_ways"}
            data = self.edit_json("Publish logical revision","Record explicit reasons for intentional isolation. "
                                  "Leave the draft open while links still need review.",{"note":"","exceptions":keys})
            if data is None:
                return
            with self.database(write=True) as db:
                result = publish(db,self.world.db,data["note"],data["exceptions"])
            self.publication = result["publication"]
            self.display(result)
        except (OSError,sqlite3.Error,ValueError,KeyError,TypeError,AttributeError) as error:
            self.error(error)

    def export(self):
        if not self.publication:
            self.display("Publish this reviewed revision before exporting an approved graph. "
                         "The draft export is available through the CLI.")
            return
        try:
            with self.database() as db:
                result = target_graph(db,self.world.db,self.publication)
            path = self.world.workspace/"analysis"/f"road_target_{self.publication}.json"
            with path.open("x",encoding="utf-8") as handle:
                json.dump(result,handle,ensure_ascii=True,allow_nan=False,separators=(",",":"))
            self.display({"publication":self.publication,"exported":str(path)})
        except (OSError,sqlite3.Error,ValueError) as error:
            self.error(error)

    def draw(self,bounds):
        component = self.component.get().strip()
        if self.layers["navigation"].get() or self.layers["target"].get():
            if not component and not self.world.active("Vehicle path network"):
                self.world.draw_roads(bounds)
        layers = [name for name,visible in self.layers.items()
                  if visible.get() and name not in ("navigation","target")]
        if self.layers["target"].get() and "proposed" not in layers:
            layers.append("proposed")
        if not layers and not component:
            return
        colors = {name:color for name,color in LAYERS.values()}
        try:
            with self.database() as db:
                if component.isdecimal():
                    nodes = {row[0] for row in db.execute(
                        "SELECT node FROM road_component WHERE component=?",(int(component),))}
                    if nodes:
                        x0,y0,x1,y1 = bounds
                        for src,x,y,xx,yy in self.world.db.execute("""
                            SELECT src,x1,y1,x2,y2 FROM road_spatial s JOIN road r ON r.id=s.id
                            WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=?
                        """,(x0,x1,y0,y1)):
                            if src in nodes:
                                self.world.canvas.create_line(*self.world.screen(x,y),
                                                              *self.world.screen(xx,yy),fill="#ffd272",
                                                              tags=("logical_roads",))
                drawable = list(features(db,layers,bounds,4800))
                # Edited proposals may leave the original RTree envelope.
                if "proposed" in layers:
                    present = {row["id"] for row in drawable}
                    for key in self.decisions.keys()-present:
                        if key.startswith("proposal:"):
                            item = proposal(db,key)
                            ax,ay,bx,by = extent(item["points"])
                            if ax<=bounds[2] and ay<=bounds[3] and bx>=bounds[0] and by>=bounds[1]:
                                drawable.append({"layer":"proposed",**item})
        except (OSError,sqlite3.Error,ValueError):
            return
        for row in drawable:
            name = row["layer"]
            decision = self.decisions.get(row["id"],{})
            current = {**row,**decision}
            if name=="proposed" and not self.layers[name].get() and decision.get("status")!="accepted":
                continue
            groups = [current.get("component"),*current.get("source_components",[])]
            if component and name in ("broken","missing","proposed") and component not in map(str,groups):
                continue
            color = colors[name]
            if self.color.get()=="Road hierarchy":
                color = CLASS_COLORS.get(current.get("road_class"),"#8796a6")
            elif self.color.get()=="Confidence":
                color = "#65e7ae" if current.get("confidence")=="medium" else "#ceb3ee"
            if decision.get("status")=="accepted" and self.layers["target"].get():
                color = colors["target"]
            if decision.get("status")=="rejected":
                color = "#656879"
            points = current["points"]
            if name=="footprint":
                points = points+[points[0]]
            coordinates = [v for p in points for v in self.world.screen(*p[:2])]
            self.world.canvas.create_line(*coordinates,fill=color,
                                          width=3 if row["id"]==self.selected else 1,
                                          dash=(4,3) if name in ("proposed","intended") else (),
                                          tags=("logical_roads",))

    def smoke(self):
        self.window.update()
        keys = self.results.get_children()
        assert keys
        self.results.selection_set(keys[0])
        self.inspect()
        self.world.redraw()
        assert self.world.canvas.find_withtag("logical_roads")
        self.check()
        assert "region_connectivity" in self.details.get("1.0","end")
