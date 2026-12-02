"""World Inspector command-line entry points for logical roads."""
from contextlib import closing
import json

from pe_road_network import (add_intent, add_proposal, baseline, build_roads, features, open_roads, proposal_list,
                             publish, raster_extract, review, target_graph, validate_target)
from pe_world_index import open_index

COMMANDS = {"roads-build","roads-report","roads-validate","roads-raster","roads-propose",
            "roads-intent","roads-review","roads-publish","roads-export","roads-candidates"}


def add_commands(commands):
    build = commands.add_parser("roads-build", help="build the logical road evidence database")
    build.add_argument("--dry-run", action="store_true", help="build and report in memory")
    report = commands.add_parser("roads-report", help="show baseline counts or filtered road evidence")
    report.add_argument("--layer", choices=("physical","footprint","collision","missing","broken","intended","proposed"))
    report.add_argument("--bounds", type=float, nargs=4, metavar=("XMIN","YMIN","XMAX","YMAX"))
    report.add_argument("--limit", type=int, default=100)
    commands.add_parser("roads-validate", help="validate the current draft target graph")
    candidates = commands.add_parser("roads-candidates", help="list ranked proposed connections")
    candidates.add_argument("--limit",type=int,default=50)
    raster = commands.add_parser("roads-raster", help="extract candidate intent from a calibrated radar window")
    raster.add_argument("--bounds", required=True,nargs=4,type=float,metavar=("XMIN","YMIN","XMAX","YMAX"))
    raster.add_argument("--color",nargs=3,type=int,metavar=("R","G","B"))
    raster.add_argument("--save",action="store_true",help="save as low-confidence intended evidence")
    intent = commands.add_parser("roads-intent",help="record or correct a reviewed map line")
    intent.add_argument("--points",required=True,help="JSON triples; use null elevation where unknown")
    intent.add_argument("--source",help="intended source line ID being corrected")
    intent.add_argument("--note",required=True)
    propose = commands.add_parser("roads-propose", help="add a candidate between two numeric FLA4 node addresses")
    propose.add_argument("start",type=int)
    propose.add_argument("end",type=int)
    propose.add_argument("--points",help="JSON array of game XYZ vertices")
    propose.add_argument("--note",required=True)
    decision = commands.add_parser("roads-review", help="record or adjust the review of a proposed connection")
    decision.add_argument("id")
    decision.add_argument("status",choices=("accepted","rejected","pending"))
    decision.add_argument("--note",required=True)
    decision.add_argument("--points",help="JSON array of game XYZ vertices")
    decision.add_argument("--direction",choices=("forward","reverse","both"))
    decision.add_argument("--class",dest="road_class")
    decision.add_argument("--width",type=float)
    approval = commands.add_parser("roads-publish", help="publish an explicitly reviewed logical revision")
    approval.add_argument("--note",required=True)
    approval.add_argument("--exception", action="append", default=[], metavar="REGION=REASON")
    export = commands.add_parser("roads-export", help="export a draft or a published logical graph as JSON")
    selection = export.add_mutually_exclusive_group(required=True)
    selection.add_argument("--draft",action="store_true")
    selection.add_argument("--publication")


def run(args,workspace,index):
    if args.command=="roads-build":
        return build_roads(workspace,index,args.dry_run)
    write = args.command in {"roads-propose","roads-intent","roads-review","roads-publish"} or (
        args.command=="roads-raster" and args.save)
    with open_roads(workspace,index,write=write) as db, closing(open_index(index)) as world:
        if args.command=="roads-report":
            if not args.layer:
                return baseline(db)
            if not 1<=args.limit<=10000:
                raise ValueError("report limit must be 1–10000")
            return list(features(db,[args.layer],args.bounds,args.limit))
        if args.command=="roads-candidates":
            return proposal_list(db,args.limit)
        if args.command=="roads-validate":
            return validate_target(db,world)
        if args.command=="roads-raster":
            return raster_extract(db,world,args.bounds,args.color,args.save)
        if args.command=="roads-intent":
            return add_intent(db,json.loads(args.points),args.note,args.source)
        if args.command=="roads-propose":
            return add_proposal(db,world,args.start,args.end,
                                json.loads(args.points) if args.points else None,args.note)
        if args.command=="roads-review":
            return review(db,world,args.id,args.status,args.note,
                          json.loads(args.points) if args.points else None,
                          args.direction,args.road_class,args.width)
        if args.command=="roads-publish":
            exceptions = {}
            for item in args.exception:
                if "=" not in item:
                    raise ValueError("exceptions must use REGION=REASON")
                key,note = item.split("=",1)
                exceptions[key] = note
            return publish(db,world,args.note,exceptions)
        return target_graph(db,world,args.publication)
