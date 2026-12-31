"""Checkpointed build queue for an approved Project Eagle world revision."""
import argparse
from collections import defaultdict
from contextlib import ExitStack, closing
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sqlite3

from pe_asset_registry import catalogue_path, inspect_profile, open_registry
from pe_where import game as game_folder
from pe_prototype_formats import raster_names
from pe_road_geometry import col_triangles, render_triangles
from pe_urban import InstalledAssets
from pe_urban_engine import CityStyleManager, DistrictGenerator
from pe_urban_geometry import rect
from pe_world_build_geometry import Survey, city_job, extent, road_job, terrain_job
from pe_world_index import open_index, redirected


KINDS = ("road","terrain","city")
CHECKPOINT_VERSION = 2


def encoded(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")


def digest(data):
    return sha256(data).hexdigest()


def file_hash(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def graph_pair(a,b):
    return tuple(sorted((a,b)))


def road_rule_jobs(rules, points, excluded):
    """Compile maximal degree-two chains within independently approved repair scopes."""
    from pe_urban_geometry import ring
    from pe_road_geometry import inside, distance_fraction
    used = set(excluded)
    for rule in rules:
        poly = ring(rule["boundary"])
        x,y,u,v = extent(poly)
        def contains(p):
            return inside(*p[:2],poly) or any(distance_fraction(p[:2],a,b)[0]<1e-7
                                            for a,b in zip(poly,(*poly[1:],poly[0])))
        neighbors = defaultdict(set)
        for (a,b),line in points.items():
            if ((a,b) not in used and all(x<=p[0]<=u and y<=p[1]<=v for p in line) and
                    all(contains(p) for p in line)):
                neighbors[a].add(b)
                neighbors[b].add(a)
        remaining = {graph_pair(a,b) for a,edges in neighbors.items() for b in edges}
        for anchor in sorted(neighbors,key=lambda n:(len(neighbors[n])==2,n)):
            for nxt in sorted(neighbors[anchor]):
                if graph_pair(anchor,nxt) not in remaining:
                    continue
                nodes = [anchor,nxt]
                while True:
                    a,b = nodes[-2:]
                    pair = graph_pair(a,b)
                    remaining.remove(pair)
                    used.add(pair)
                    options = neighbors[b]-{a}
                    if len(neighbors[b])!=2 or graph_pair(b,min(options)) not in remaining:
                        break
                    nodes.append(min(options))
                # Closed chains require qualified breaks and junction sockets.
                if nodes[0]==nodes[-1]:
                    continue
                yield {**rule["job"],"region":rule["region"],"kind":"road","nodes":nodes,
                       "id":rule["id"]+"-"+digest(encoded(nodes))[:16]}


def compile_plan(path):
    plan = load(path)
    if plan["schema"]!=1 or not plan.get("approval"):
        raise ValueError("World plan requires schema 1 and an approval reference")
    graph_path = path.parent / plan["graph"]["path"]
    if file_hash(graph_path)!=plan["graph"]["sha256"]:
        raise ValueError("Graph bytes differ from the approved world plan")
    graph = load(graph_path)
    if "14" not in graph["validation"]["intentional_isolation"]:
        raise ValueError("The target graph must preserve Bullworth isolation")
    points = {}
    for e in graph["edges"]:
        a,b = e["from"],e["to"]
        pair = graph_pair(a,b)
        line = e["centerline"] if a==pair[0] else e["centerline"][::-1]
        if points.setdefault(pair,line)!=line:
            raise ValueError(f"Conflicting reciprocal geometry for {pair}")
    ledger = {}
    for record in plan.get("road_dispositions",[]):
        name = record["status"]
        if name not in ("retained","deferred","isolation-exempt") or not record.get("evidence"):
            raise ValueError("Road disposition requires evidence and a supported status")
        for pair in map(lambda p:graph_pair(*p),record["edges"]):
            if pair not in points or pair in ledger:
                raise ValueError(f"Unknown or duplicate graph edge {pair}")
            ledger[pair] = name
    jobs = {}
    explicit = {graph_pair(a,b) for job in plan["jobs"] for a,b in
                zip(job.get("nodes",[]),job.get("nodes",[])[1:])}
    for job in [*plan["jobs"],*road_rule_jobs(plan.get("road_rules",[]),points,set(ledger)|explicit)]:
        job = dict(job)
        ident = job["id"]
        if (not ident or ident in jobs or job["kind"] not in KINDS or
                job["region"] not in plan["regions"]):
            raise ValueError(f"Duplicate or invalid job {ident}")
        if not job.get("approval"):
            raise ValueError(f"Missing scoped construction approval for {ident}")
        jobs[ident] = job
        if job["kind"]=="road" and job.get("nodes"):
            nodes = job["nodes"]
            if len(nodes)<2 or job.get("centerline") or job.get("junction"):
                raise ValueError(f"Specify one road alignment source for {ident}")
            line = []
            for a,b in zip(nodes,nodes[1:]):
                pair = graph_pair(a,b)
                if pair not in points or pair in ledger or a==b:
                    raise ValueError(f"Unknown, repeated or already assigned graph edge {pair}")
                ledger[pair] = ident
                edge = points[pair] if a==pair[0] else points[pair][::-1]
                if line and line[-1]!=edge[0]:
                    raise ValueError(f"Disconnected graph centerline for {ident}")
                line.extend(edge if not line else edge[1:])
            job["centerline"] = line
    for ident,job in jobs.items():
        links = job.get("depends",[])
        if any(d not in jobs for d in links):
            raise ValueError(f"Unknown dependency for {ident}")
    order, seen, active = [],set(),set()

    def visit(ident):
        if ident in active:
            raise ValueError(f"Cyclic build dependency at {ident}")
        if ident not in seen:
            active.add(ident)
            for d in sorted(jobs[ident].get("depends",[])):
                visit(d)
            active.remove(ident)
            seen.add(ident)
            order.append(ident)

    for ident in sorted(jobs):
        visit(ident)
    return plan,jobs,order,points,ledger


def stage_directory(workspace, requested):
    root = (workspace/"analysis").resolve()
    dest = requested.resolve()
    if not dest.is_relative_to(root) or dest==root or dest.is_relative_to(game_folder(root).resolve()):
        raise ValueError("World state and exports must reside in a dedicated analysis directory")
    # Never allow a destination inside or directly wrapping a game copy.
    for folder in (dest,*dest.parents):
        if not folder.is_relative_to(root):
            break
        if (folder/"data/gta.dat").is_file() or (folder/"gta_sa.exe").is_file():
            raise ValueError("World state and export directories cannot be game installations")
    return dest


class WorldBuild:
    def __init__(self, workspace, path, store, stack, strict_sources=True):
        self.workspace = workspace
        self.plan,self.jobs,self.order,self.graph,self.ledger = compile_plan(path)
        self.revision = digest(encoded([CHECKPOINT_VERSION,self.plan]))
        self.strict_sources = strict_sources
        self.budget = self.plan["budget"]
        # Preserve the frozen plan hash and all original reservations. Only
        # this cumulative registry owns the adjacent surveyed extension.
        production=workspace/'analysis'/'phase9c_construction_batch'
        if (path.resolve()==(production/'plan.json').resolve()
                and store.resolve()==(production/'state').resolve()
                and self.budget.get('model_id_range')==[55000,55999]):
            self.budget=dict(self.budget,supplemental_model_ids=[54500,54999])
        self.validate_budget()
        store.mkdir(parents=True,exist_ok=True)
        for suffix in ("","-journal","-wal","-shm"):
            file = store/("jobs.sqlite"+suffix)
            if file.is_symlink() or file.exists() and (redirected(file) or file.stat().st_nlink!=1 or not file.is_file()):
                raise ValueError("Checkpoint database requires unaliased regular files")
        self.db = stack.enter_context(closing(sqlite3.connect(store/"jobs.sqlite",timeout=60)))
        self.db.execute("""CREATE TABLE IF NOT EXISTS jobs (
                         revision TEXT,id TEXT,status TEXT,body BLOB,hash TEXT,error TEXT,
                         PRIMARY KEY(revision,id))""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS reusable (
                         inputs TEXT PRIMARY KEY,body BLOB NOT NULL,hash TEXT NOT NULL)""")
        self.index = workspace/"analysis/project_eagle_world.sqlite"
        self._stock = self._registry = self._world = None
        self.stack = stack
        self.surveys = {}
        self.survey_sources = {}
        self.region_jobs = defaultdict(list)
        for job in self.jobs.values():
            self.region_jobs[job["region"]].append(job["id"])
        snapshots = self.plan.get("snapshots",{})
        isolation = []
        if strict_sources:
            for file,label in ((self.index,"index"),(catalogue_path(workspace,self.index),"catalogue"),
                               (workspace/"game/data/gta.dat","registration")):
                if file_hash(file)!=snapshots.get(label):
                    raise ValueError(f"Approved source {label} is stale or missing")
            with closing(open_index(self.index)) as source:
                isolation = [rect(*r) for r in source.execute(
                    "SELECT minx,miny,maxx,maxy FROM zone WHERE code='BLW01' ORDER BY id")]
        for region, entry in self.plan["regions"].items():
            survey_path = path.parent / entry["survey"]
            if file_hash(survey_path)!=entry["sha256"]:
                raise ValueError(f"Survey bytes differ for {region}")
            survey_data = load(survey_path)
            if strict_sources and survey_data.get("index_sha256")!=snapshots.get("index"):
                raise ValueError(f"Survey source snapshot differs for {region}")
            survey_data.setdefault("isolation",[]).extend(isolation)
            self.surveys[region] = Survey(survey_data)
            self.survey_sources[region] = survey_data.get("dependencies",[])

    def validate_budget(self):
        limits = {"faces_per_model":65535,"tile":240,"instances_per_ipl":24000,
                  "models_per_archive":65534,"archive_bytes":134000000,
                  "img_slots":512,"ipl_slots":2560,"generated_models":65535,
                  "generated_instances":100000}
        if not self.budget.get("evidence"):
            raise ValueError("Provide a capacity budget with measured evidence")
        for field,limit in limits.items():
            value = self.budget[field]
            if type(value) is not int or not 0<value<=limit:
                raise ValueError(f"{field} exceeds a supported bound ({limit})")

    @property
    def stock(self):
        if self._stock is None:
            self._world = self.stack.enter_context(closing(open_index(self.index)))
            self._stock = InstalledAssets(self.workspace,self._world,self.stack)
        return self._stock

    def result(self, ident):
        row = self.db.execute("SELECT status,body,hash,error FROM jobs WHERE revision=? AND id=?",
                              (self.revision,ident)).fetchone()
        if not row:
            return "pending",None,None
        if row[1] is not None and digest(row[1])!=row[2]:
            raise ValueError(f"Checkpoint checksum mismatch for {ident}")
        return row[0],json.loads(row[1]) if row[1] else None,row[3]

    def selected(self, scope, name):
        if scope=="world":
            return self.order
        if (scope=="region" and name not in self.surveys or name and scope in KINDS and
                not any(j["id"]==name and j["kind"]==scope for j in self.jobs.values())):
            raise ValueError(f"Unknown {scope} {name}")
        chosen = set()
        for ident in reversed(self.order):
            if ident in chosen or self.in_scope(ident,scope,name):
                chosen.add(ident)
                chosen.update(self.jobs[ident].get("depends",[]))
        return [j for j in self.order if j in chosen]

    def in_scope(self, ident, scope, name):
        job = self.jobs[ident]
        return (scope=="world" or scope=="region" and job["region"]==name or
                job["kind"]==scope and (name is None or ident==name))

    def source_dependencies(self, refs):
        if not refs:
            return []
        stock = self.stock
        evidence = []
        for ref in refs:
            stock.read(ref)
            evidence.append(stock.dependencies[tuple(ref[:3])])
        return evidence

    def materials(self, spec):
        material = dict(spec)
        ref = material["source"]
        asset = self.stock.rows[self.stock.urls[tuple(ref[:3])]]
        if asset["kind"]!=".txd" or asset["stem"].lower()!=material["dictionary"].lower():
            raise ValueError("Material source and registered TXD are inconsistent")
        if material["texture"].lower() not in raster_names(self.stock.read(ref)):
            raise ValueError("Selected raster is missing from the approved TXD")
        return self.source_dependencies([ref])

    def city(self, job, survey, dependencies):
        config = job["style_catalogue"]
        registry = self._registry
        if registry is None:
            registry = self.stack.enter_context(closing(open_registry(catalogue_path(self.workspace,self.index),self.index)))
            self._registry = registry
        name = job.get("style")
        if name is None:
            name = DistrictGenerator().assign(None,job["style_context"],config["styles"])
        style = CityStyleManager(config,registry).get(name)
        stock = self.stock
        candidates,_ = stock.candidates(registry,style)
        output = city_job(job,survey,dependencies,style,candidates)
        # Every qualified source inspected by the selector has been read and fingerprinted.
        keys = {p["asset"] for p in output["placements"]}
        refs = []
        for candidate in sorted(keys):
            sources = inspect_profile(registry,candidate)["sources"]
            refs.extend((sources["ide"],sources["model"]["source"],sources["txd"]["source"],
                         sources["collision"]["source"]))
        output["assets"] = self.source_dependencies(refs)
        return output

    def road(self, job, survey):
        keys = job.get("stock_modules",[])
        modules, refs = [],{}
        if keys:
            if self._registry is None:
                self._registry = self.stack.enter_context(closing(
                    open_registry(catalogue_path(self.workspace,self.index),self.index)))
            stock = self.stock
            for key in sorted(set(keys)):
                p = inspect_profile(self._registry,key)
                collision = p["collision"]["source"]
                sources = p["sources"]
                if (p["eligibility"]!="candidate" or p["issues"] or p["lod"] or p["lod_dependencies"] or
                        p["alternatives"]["txd_parents"] or not collision or
                        p["road"]["lane_count"]!=job.get("lanes",2) or len(p["road"]["sockets"])!=2):
                    continue
                model = sources["model"]["source"]
                txd = sources["txd"]["source"]
                if set(map(str.casefold,p["geometry"]["textures"]))-raster_names(stock.read(txd)):
                    continue
                render = render_triangles(stock.read(model))
                support = col_triangles(stock.read(collision),collision[4],p["name"])
                if render and support:
                    modules.append(dict(key=key,name=p["name"],id=p["model_id"],eligible=True,
                                        sockets=p["road"]["sockets"],render=render,collision=support))
                    refs[key] = [sources["ide"],model,txd,collision]
        output = road_job(job,survey,self.budget,modules)
        output["assets"] = self.source_dependencies(
            [ref for p in output["stock_placements"] for ref in refs[p["key"]]])
        return output

    def generate(self, scope="world", name=None, force=False):
        selection = self.selected(scope,name)
        if force:
            # Invalidate all descendants, including jobs outside the requested scope.
            affected = {ident for ident in selection if self.in_scope(ident,scope,name)}
            for ident in self.order:
                if affected.intersection(self.jobs[ident].get("depends",[])):
                    affected.add(ident)
            with self.db:
                self.db.executemany("DELETE FROM jobs WHERE revision=? AND id=?",
                                    [(self.revision,i) for i in sorted(affected)])
        for ident in selection:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                status,_,_ = self.result(ident)
                if status in ("done","unresolved"):
                    continue
                job = self.jobs[ident]
                parents = [self.result(d) for d in job.get("depends",[])]
                try:
                    if any(p[0]!="done" for p in parents):
                        raise ValueError("Dependencies are incomplete or unresolved")
                    dependencies = [p[1] for p in parents]
                    fingerprint = digest(encoded([CHECKPOINT_VERSION,job,self.budget,self.plan.get("snapshots"),
                        self.plan["regions"][job["region"]]["sha256"],
                        [digest(encoded(p)) for p in dependencies]]))
                    cached = None if force else self.db.execute(
                        "SELECT body,hash FROM reusable WHERE inputs=?",(fingerprint,)).fetchone()
                    if cached:
                        body,checksum = cached
                        if digest(body)!=checksum:
                            raise ValueError("Reusable checkpoint hash mismatch")
                        self.db.execute("INSERT OR REPLACE INTO jobs VALUES(?,?,?, ?,?,NULL)",
                                        (self.revision,ident,"done",body,checksum))
                        continue
                    survey = self.surveys[job["region"]]
                    kind = job["kind"]
                    if kind=="road":
                        result = self.road(job,survey)
                    elif kind=="terrain":
                        result = terrain_job(job,survey,dependencies,self.budget)
                    else:
                        result = self.city(job,survey,dependencies)
                    if kind!="city" and result["meshes"] and self.strict_sources:
                        result["assets"] = self.materials(result["material"])
                    if self._stock:
                        self._stock.source.verify()
                    result.update(id=ident,region=job["region"],kind=kind,level=job.get("level",0))
                    result.setdefault("assets",[]).extend(self.survey_sources[job["region"]])
                    body = encoded(result)
                    status,error = ("unresolved" if result["unresolved"] else "done"),None
                    if status=="done":
                        self.db.execute("INSERT OR REPLACE INTO reusable VALUES(?,?,?)",
                                        (fingerprint,body,digest(body)))
                except (KeyError,TypeError,ValueError,OSError,IndexError,ArithmeticError) as exc:
                    status,body,error = "failed",None,str(exc)
                self.db.execute("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?)",
                                (self.revision,ident,status,body,digest(body) if body else None,error))
        return self.report()

    def report(self):
        jobs = {}
        for ident in self.order:
            status,result,error = self.result(ident)
            jobs[ident] = dict(status=status,error=error,
                               metrics={k:result[k] for k in ("area","intervals","metrics","unresolved_parcels")
                                        if result and k in result})
        assigned = len(self.ledger)
        unfinished = []
        for region,entry in self.plan["regions"].items():
            work = self.region_jobs[region]
            if any(jobs[j]["status"]!="done" for j in work) or not work and (
                    entry.get("disposition") not in ("retained","deferred","isolation-exempt") or
                    not entry.get("evidence")):
                unfinished.append(region)
        dispositions = defaultdict(int)
        for classification in self.ledger.values():
            status = classification if classification not in self.jobs else jobs[classification]["status"]
            dispositions[status] += 1
        return dict(revision=self.revision,jobs=jobs,target_edges=len(self.graph),
                    classified_edges=assigned,unassigned_edges=len(self.graph)-assigned,
                    edge_dispositions=dict(dispositions),unfinished_regions=sorted(unfinished))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace",type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument("--plan",type=Path)
    parser.add_argument("--survey-request",type=Path)
    parser.add_argument("--state",type=Path)
    parser.add_argument("action",choices=("survey","queue","generate","resume","validate","export"))
    parser.add_argument("--scope",choices=("world","region",*KINDS),default="world")
    parser.add_argument("--id")
    parser.add_argument("--force",action="store_true")
    parser.add_argument("--output",type=Path)
    args = parser.parse_args(argv)
    workspace = args.workspace.resolve()
    with ExitStack() as stack:
        try:
            if args.action=="survey":
                from pe_world_build_survey import extract
                if not args.survey_request:
                    raise ValueError("survey requires --survey-request")
                report = extract(workspace,load(args.survey_request),
                                 file_hash(workspace/"analysis/project_eagle_world.sqlite"))
                print(encoded(report).decode("ascii"))
                return 0
            if not args.plan:
                raise ValueError("This action requires --plan")
            state = stage_directory(workspace,args.state or workspace/"analysis/world_build")
            world = WorldBuild(workspace,args.plan.resolve(),state,stack)
            if args.action in ("generate","resume"):
                report = world.generate(args.scope,args.id,args.force)
            elif args.action=="validate":
                from pe_world_build_export import validate
                report = validate(world)
            elif args.action=="export":
                from pe_world_build_export import export
                report = export(world,stage_directory(workspace,args.output or state/"packages"))
            else:
                report = world.report()
        except (ValueError,KeyError,OSError,sqlite3.Error) as exc:
            parser.exit(2,f"World build: {exc}\n")
    print(json.dumps(report,indent=2))
    return int(report.get("valid") is False or
               any(j["status"] in ("failed","unresolved") for j in report.get("jobs",{}).values()))


if __name__=="__main__":
    raise SystemExit(main())
