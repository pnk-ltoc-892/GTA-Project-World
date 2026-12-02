"""Before/after controls for the approved site within World Inspector."""
import json
import sqlite3
import tkinter as tk
from tkinter import messagebox,ttk

from pe_prototype import build, stage, upper


class PrototypeView:
    def __init__(self, world):
        self.world = world
        self.report,_,bundle = build(world.workspace,world.index_path)
        self.before = json.loads(bundle["baseline.json"])
        self.scene = json.loads(bundle["scene.json"])
        self.window = tk.Toplevel(world.root)
        self.window.title("Phase 6 Prototype · Anne–Argal South")
        self.window.geometry("635x480")
        self.window.minsize(530,360)
        self.window.bind("<Destroy>",self.close)
        content = ttk.Frame(self.window,padding=14)
        content.pack(fill="both",expand=True)
        row = ttk.Frame(content)
        row.pack(fill="x")
        ttk.Label(row,text="Approved region").pack(side="left",padx=(0,7))
        site = ttk.Combobox(row,state="readonly",values=["Anne–Argal South · RDREG07"],width=28)
        site.current(0)
        site.pack(side="left")
        ttk.Button(row,text="Fit region",command=self.fit).pack(side="left",padx=7)
        visibility = ttk.Frame(content)
        visibility.pack(fill="x",pady=10)
        self.layers = {}
        for layer,shown in (("Baseline",True),("Terrain",True),("Road",True),("Placement",True)):
            option = tk.BooleanVar(value=shown)
            self.layers[layer] = option
            ttk.Checkbutton(visibility,text=layer,variable=option,command=world.schedule).pack(side="left",padx=4)
        actions = ttk.Frame(content)
        actions.pack(fill="x")
        ttk.Button(actions,text="Show before",command=lambda:self.mode(False)).pack(side="left",padx=4)
        ttk.Button(actions,text="Show after",command=lambda:self.mode(True)).pack(side="left",padx=4)
        ttk.Button(actions,text="Stage package",command=self.stage).pack(side="right",padx=4)
        self.detail = tk.Text(content,wrap="word",bg="#122433",fg="#ecf5fa",bd=0,
                              padx=10,pady=10)
        self.detail.pack(fill="both",expand=True,pady=(11,0))
        self.display(self.report["validation"])
        self.fit()

    def close(self,event):
        if event.widget is self.window:
            self.world.prototype_view = None
            self.world.schedule()

    def fit(self):
        self.world.fit(tuple(self.report["site"]["bounds"]))

    def display(self,values):
        self.detail.configure(state="normal")
        self.detail.delete("1.0","end")
        self.detail.insert("end",json.dumps(values,indent=2,ensure_ascii=False))
        self.detail.configure(state="disabled")

    def mode(self,after):
        for layer in ("Terrain","Road","Placement"):
            self.layers[layer].set(after)
        self.world.schedule()

    def stage(self):
        try:
            result = stage(self.world.workspace,self.world.index_path)
            self.display({key:result[key] for key in ("stage","manifest_sha256","validation","affected_files")})
        except (ValueError,OSError,sqlite3.Error) as error:
            messagebox.showerror("Phase 6 prototype",str(error),parent=self.window)

    def draw(self,bounds):
        site = self.report["site"]["bounds"]
        if site[0]>bounds[2] or site[1]>bounds[3] or site[2]<bounds[0] or site[3]<bounds[1]:
            return
        canvas,screen = self.world.canvas,self.world.screen
        tag = ("phase6_prototype",)
        self.world.rectangle(*site,outline="#8ed8ef",dash=(4,4),tags=tag)
        if self.layers["Baseline"].get():
            for part in self.before["placements"]:
                if part["hull"]:
                    self.world.polygon(part["hull"],fill="",outline="#708ca3",tags=tag)
            for _,_,x,y,xx,yy in self.before["navigation"]:
                canvas.create_line(*screen(x,y),*screen(xx,yy),fill="#e6c578",width=2,tags=tag)
            for shot in self.before["observations"]:
                if shot["offset"]==0:
                    x,y = screen(*shot["xyz"][:2])
                    color = "#78d6a5" if shot["collision"] else "#ff9c7d"
                    canvas.create_oval(x-2,y-2,x+2,y+2,fill=color,outline="",tags=tag)
        for layer,color in (("Terrain","#79c199"),("Road","#61a9cf")):
            if self.layers[layer].get():
                surface = self.scene[layer.lower()]
                vertices = surface["vertices"]
                for face in surface["faces"]:
                    if upper(face,vertices)>1e-8:
                        self.world.polygon([vertices[i] for i in face],fill=color,outline="",tags=tag)
        if self.layers["Placement"].get():
            x,y = screen(*self.scene["prop"]["position"][:2])
            canvas.create_polygon(x,y-5,x+5,y,x,y+5,x-5,y,fill="#ffdf87",tags=tag)

    def smoke(self):
        self.window.update()
        self.mode(False)
        self.world.redraw()
        count = len(self.world.canvas.find_withtag("phase6_prototype"))
        assert count>0
        self.mode(True)
        self.world.redraw()
        assert len(self.world.canvas.find_withtag("phase6_prototype"))>count
        assert "round_trip" in self.detail.get("1.0","end")
