"""Asset catalogue panel for the existing Tk World Inspector."""
import json
import sqlite3
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from pe_asset_registry import CATEGORIES, inspect_profile, save_correction, search_assets, style_reports


class AssetBrowser:
    def __init__(self, world, registry, path):
        self.world, self.registry, self.path = world, registry, path
        self.window = tk.Toplevel(world.root)
        self.window.title("Project Eagle Asset Library")
        self.window.geometry("1130x710")
        self.window.minsize(790, 520)
        self.window.bind("<Destroy>", self.close)
        self.rows = []
        self.key = None
        controls = ttk.Frame(self.window, padding=10)
        controls.pack(fill="x")
        ttk.Label(controls, text="Name or model ID").pack(side="left")
        self.term = ttk.Entry(controls, width=22)
        self.term.pack(side="left", padx=(5,12))
        self.term.bind("<Return>", lambda event: self.search())
        self.category = ttk.Combobox(controls, values=["All categories", *CATEGORIES],
                                     state="readonly", width=15)
        self.category.current(0)
        self.category.pack(side="left")
        self.category.bind("<<ComboboxSelected>>", self.category_changed)
        self.subtype = ttk.Combobox(controls, values=["All subtypes"], state="readonly", width=15)
        self.subtype.current(0)
        self.subtype.pack(side="left", padx=5)
        self.subtype.bind("<<ComboboxSelected>>", lambda event: self.search())
        ttk.Button(controls, text="Search", command=self.search).pack(side="left", padx=5)
        ttk.Button(controls, text="Correct selection", command=self.correct).pack(side="right")
        ttk.Button(controls, text="Show placements", command=self.show_placements).pack(side="right", padx=5)

        body = ttk.Panedwindow(self.window, orient="horizontal")
        body.pack(fill="both", expand=True, padx=10, pady=(0,10))
        left, right = ttk.Frame(body), ttk.Frame(body)
        body.add(left, weight=3)
        body.add(right, weight=4)
        self.results = ttk.Treeview(left, columns=("id", "name", "type", "use"), show="headings")
        for column, title, width in (("id","Model",70),("name","Name",145),("type","Category",120),
                                     ("use","Reuse",78)):
            self.results.heading(column, text=title)
            self.results.column(column, width=width, stretch=column != "id")
        scroll = ttk.Scrollbar(left, command=self.results.yview)
        scroll.pack(side="right",fill="y")
        self.results.configure(yscrollcommand=scroll.set)
        self.results.pack(fill="both", expand=True)
        self.results.bind("<<TreeviewSelect>>", lambda event: self.inspect())

        self.preview = tk.Canvas(right, height=184, bg="#081520", highlightthickness=0)
        self.preview.pack(fill="x")
        self.preview.bind("<Configure>", lambda event: self.inspect())
        bar = ttk.Frame(right)
        bar.pack(fill="x", pady=5)
        self.styles = ttk.Combobox(bar, state="readonly", width=28,
                                   values=["All zones", *(row["key"] for row in style_reports(registry))])
        self.styles.current(0)
        self.styles.pack(side="left")
        self.styles.bind("<<ComboboxSelected>>", lambda event: self.search())
        ttk.Button(bar, text="Zone statistics", command=self.show_style).pack(side="left", padx=8)
        self.details = tk.Text(right, wrap="word", bg="#122433", fg="#ecf5fa", bd=0, padx=10, pady=8)
        detail_scroll = ttk.Scrollbar(right, command=self.details.yview)
        detail_scroll.pack(side="right", fill="y")
        self.details.configure(yscrollcommand=detail_scroll.set)
        self.details.pack(fill="both",expand=True)
        self.search()

    def close(self, event):
        if event.widget is self.window:
            self.registry.close()
            self.world.asset_browser = None

    def category_changed(self, _event):
        self.subtype.configure(values=["All subtypes", *CATEGORIES.get(self.category.get(), ())])
        self.subtype.current(0)
        self.search()

    def style_key(self):
        return self.styles.get() if self.styles.current() > 0 else None

    def search(self):
        self.rows = search_assets(self.registry, self.term.get().strip(),
                                  category=self.category.get() if self.category.current() > 0 else None,
                                  subtype=self.subtype.get() if self.subtype.current() > 0 else None,
                                  style=self.style_key(), limit=200, include_rejected=self.style_key() is None)
        self.results.delete(*self.results.get_children())
        self.key = None
        for row in self.rows:
            self.results.insert("", "end", iid=row["key"], values=(
                row["model_id"],row["name"],f"{row['category']} / {row['subtype']}",row["eligibility"]))
        self.preview.delete("all")
        self.write("Select an asset from the first 200 ranked results." if self.rows else "No assets match.")

    def write(self, text):
        self.details.configure(state="normal")
        self.details.delete("1.0","end")
        self.details.insert("end",text)
        self.details.configure(state="disabled")

    def draw_footprint(self, profile):
        self.preview.delete("all")
        hull = profile["footprint_hull"]
        if not hull or len(hull) < 3:
            self.preview.create_text(12,14,anchor="nw",text="Local footprint unavailable",fill="#9bb5c7")
            return
        x0,y0,_,x1,y1,_ = profile["bounds"]
        width,height = self.preview.winfo_width(),self.preview.winfo_height()
        scale = min(max(1,width-40)/max(x1-x0,1), max(1,height-46)/max(y1-y0,1))
        def point(x, y):
            return (width/2+(x-(x0+x1)/2)*scale, height/2+10-(y-(y0+y1)/2)*scale)
        self.preview.create_polygon(*(v for p in hull for v in point(*p)),fill="#244953",outline="#59dcc2")
        for socket in (profile["road"] or {}).get("sockets") or []:
            x,y = point(*socket["position"][:2])
            dx,dy = socket["direction"]
            self.preview.create_line(x,y,x+14*dx,y-14*dy,fill="#ffe48d",width=2,arrow="last")
        self.preview.create_text(12,10,anchor="nw",text="Model-local XY hull",fill="#9bb5c7")

    def inspect(self):
        selection = self.results.selection()
        if not selection:
            return
        self.key = selection[0]
        profile = inspect_profile(self.registry,self.key)
        self.draw_footprint(profile)
        self.write(json.dumps(profile, indent=2, ensure_ascii=False))

    def show_placements(self):
        if not self.key:
            return
        ids = [row[0] for row in self.registry.execute(
            "SELECT placement_id FROM usage WHERE profile_key=?", (self.key,))]
        self.world.show_asset_placements(ids)

    def show_style(self):
        if self.style_key():
            self.write(json.dumps(style_reports(self.registry,self.style_key()),indent=2))
        else:
            self.write("Choose an authored city or district to inspect its observed use.")

    def correct(self):
        if not self.key:
            return
        profile = inspect_profile(self.registry,self.key)
        initial = json.dumps({"category":profile["category"],"subtype":profile["subtype"],
                              "note":"","sockets":None},separators=(",",":"))
        raw = simpledialog.askstring("Asset correction",
                                     "Review the category and subtype. For road sockets, supply two "
                                     "objects with position, direction and width. Include a note.",
                                     initialvalue=initial, parent=self.window)
        if raw is None:
            return
        try:
            value = json.loads(raw)
            save_correction(self.path,self.world.index_path,self.key,value.get("category"),
                            value.get("subtype"),value.get("sockets"),value.get("note",""))
        except (OSError, sqlite3.Error, ValueError, TypeError, AttributeError) as error:
            messagebox.showerror("Asset correction",str(error),parent=self.window)
            return
        key = self.key
        self.search()
        if self.results.exists(key):
            self.results.selection_set(key)
            self.inspect()

    def smoke(self):
        self.term.insert(0,"arc_bridge")
        self.search()
        anchor = next(row for row in self.rows if row["model_id"] == 21556)
        self.results.selection_set(anchor["key"])
        self.window.update()
        self.inspect()
        self.show_placements()
        assert self.world.selected == 99713
        assert self.preview.find_all() and "21556" in self.details.get("1.0","end")
        assert "city:LC01" in " ".join(self.styles.cget("values"))
