#!/usr/bin/env python3
"""edp: a small command-line client for the European Data Portal (data.europa.eu).

Standard library only. Reading needs no account. Writing needs a service account
for a catalogue you manage, given in the environment (never on the command line):

    EDP_CLIENT_ID, EDP_CLIENT_SECRET   service account of your catalogue
    EDP_TOKEN                          or a ready access token

Every command that changes the portal is a dry run unless --apply is given.

    edp.py search "water quality" --catalogue agri --limit 5
    edp.py count --hvd --country BE
    edp.py dataset eambrosia-eu-geographical-indications-register --format ttl
    edp.py catalogues --query eurostat
    edp.py sparql --file query.rq --format csv
    edp.py validate dataset.ttl
    edp.py quality catalogue agri
    edp.py exists my-catalogue my-dataset-id
    edp.py put my-catalogue my-dataset-id dataset.ttl --apply
    edp.py delete my-catalogue my-dataset-id --apply
    edp.py upload my-catalogue data.csv --apply
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

BASE = os.environ.get("EDP_BASE", "https://data.europa.eu").rstrip("/")
SEARCH = BASE + "/api/hub/search"
REPO = BASE + "/api/hub/repo"
STORE = BASE + "/api/hub/store"
MQA = BASE + "/api/mqa/cache"
SHACL = BASE + "/api/mqa/shacl/validation/report"
SPARQL = BASE + "/sparql"
LOGIN = BASE + "/auth/middleware/login/service"
USER_AGENT = os.environ.get("EDP_USER_AGENT", "eu-data-portal-skill/0.1")
TIMEOUT = int(os.environ.get("EDP_TIMEOUT", "90"))

RDF_TYPES = {
    ".ttl": "text/turtle",
    ".rdf": "application/rdf+xml",
    ".xml": "application/rdf+xml",
    ".jsonld": "application/ld+json",
    ".json": "application/ld+json",
    ".n3": "text/n3",
    ".trig": "application/trig",
    ".nt": "application/n-triples",
}
SPARQL_FORMATS = {
    "json": "application/sparql-results+json",
    "csv": "text/csv",
    "tsv": "text/tab-separated-values",
    "xml": "application/sparql-results+xml",
    "ttl": "text/turtle",
}
DATASET_FORMATS = ("jsonld", "ttl", "rdf", "n3", "nt")


class EdpError(Exception):
    """A request the portal refused or that never reached it."""


def request(method: str, url: str, *, headers: dict | None = None, body: bytes | None = None):
    """Send one request. Returns (status, content type, bytes). Raises EdpError on failure."""
    hdrs = {"User-Agent": USER_AGENT}
    hdrs.update(headers or {})
    req = urllib.request.Request(url, data=body, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.headers.get("Content-Type", ""), resp.read()
    except urllib.error.HTTPError as err:
        text = err.read().decode("utf-8", "replace")[:600]
        raise EdpError(f"{method} {redact(url)} answered {err.code}: {text}") from None
    except (urllib.error.URLError, TimeoutError) as err:
        raise EdpError(f"{method} {redact(url)} did not answer: {err}") from None


def redact(url: str) -> str:
    """A URL safe to print: no query values that could carry a credential."""
    return url.split("?")[0]


def get_json(url: str, params: dict | None = None):
    if params:
        url = url + "?" + urllib.parse.urlencode(params, doseq=True)
    _, _, raw = request("GET", url, headers={"Accept": "application/json"})
    return json.loads(raw)


def token() -> str:
    """The access token for write calls, from the environment. Never printed."""
    ready = os.environ.get("EDP_TOKEN")
    if ready:
        return ready
    cid, secret = os.environ.get("EDP_CLIENT_ID"), os.environ.get("EDP_CLIENT_SECRET")
    if not cid or not secret:
        raise EdpError(
            "writing needs EDP_CLIENT_ID and EDP_CLIENT_SECRET (or EDP_TOKEN) in the environment; "
            "the portal team grants them per catalogue"
        )
    body = json.dumps({"client_id": cid, "client_secret": secret}).encode()
    _, _, raw = request(
        "POST", LOGIN, headers={"Accept": "application/json", "Content-Type": "application/json"}, body=body
    )
    got = json.loads(raw).get("access_token")
    if not got:
        raise EdpError("the login service answered without an access token")
    return got


# ---------------------------------------------------------------- search

def build_facets(args) -> dict:
    facets: dict[str, list] = {}
    if getattr(args, "catalogue", None):
        facets["catalog"] = list(args.catalogue)
    if getattr(args, "super_catalogue", None):
        facets["superCatalog"] = [args.super_catalogue]
    if getattr(args, "country", None):
        facets["country"] = [c.lower() for c in args.country]
    if getattr(args, "theme", None):
        facets["categories"] = [t.upper() for t in args.theme]
    if getattr(args, "format", None) and args.command in ("search", "count"):
        facets["format"] = [f.upper() for f in args.format]
    if getattr(args, "hvd", False):
        facets["is_hvd"] = [True]
    for raw in getattr(args, "facet", None) or []:
        key, _, value = raw.partition("=")
        if not value:
            raise EdpError(f"--facet wants name=value, got {raw!r}")
        facets.setdefault(key, []).append(value)
    return facets


def search_params(args, *, limit: int, page: int = 0) -> dict:
    params: dict = {"filter": args.type, "limit": limit, "page": page}
    if args.query:
        params["q"] = args.query
    facets = build_facets(args)
    if facets:
        params["facets"] = json.dumps(facets, separators=(",", ":"))
    if getattr(args, "since", None):
        params["minDate"] = iso(args.since)
        params["dateType"] = args.date_type
    if getattr(args, "until", None):
        params["maxDate"] = iso(args.until)
        params["dateType"] = args.date_type
    if getattr(args, "sort", None):
        params["sort"] = args.sort
    return params


def iso(day: str) -> str:
    return day if "T" in day else day + "T00:00:00Z"


def pick_title(item: dict) -> str:
    title = item.get("title")
    if isinstance(title, dict):
        return title.get("en") or next(iter(title.values()), "")
    return title or ""


def cmd_search(args) -> int:
    rows, page = [], 0
    total = None
    while len(rows) < args.limit:
        step = min(100, args.limit - len(rows))
        data = get_json(SEARCH + "/search", search_params(args, limit=step, page=page))["result"]
        total = data.get("count", 0)
        got = data.get("results", [])
        rows.extend(got)
        if len(got) < step:
            break
        page += 1
    if args.json:
        print(json.dumps({"count": total, "results": rows}, ensure_ascii=False, indent=1))
        return 0
    print(f"{total} match(es); showing {len(rows)}")
    for item in rows:
        cat = (item.get("catalog") or {}).get("id", "")
        modified = (item.get("modified") or "")[:10] or "no date"
        print(f"- {item.get('id')}  [{cat}]  modified {modified}\n    {pick_title(item)[:140]}")
    return 0


def cmd_count(args) -> int:
    params = search_params(args, limit=0)
    params["countOnly"] = "true"
    print(get_json(SEARCH + "/search", params)["result"]["count"])
    return 0


def cmd_facets(args) -> int:
    data = get_json(SEARCH + "/search", search_params(args, limit=0))["result"]
    for facet in data.get("facets", []):
        if args.name and facet["id"] not in args.name:
            continue
        items = sorted(facet.get("items", []), key=lambda i: -i.get("count", 0))[: args.top]
        print(f"{facet['id']} ({facet.get('title', '')})")
        for i in items:
            print(f"    {i.get('count', 0):>9}  {i.get('id')}  {i.get('title') if isinstance(i.get('title'), str) else ''}")
    return 0


def cmd_catalogues(args) -> int:
    args.type, args.command = "catalogue", "search"
    args.limit = args.limit or 300
    rows, page = [], 0
    while len(rows) < args.limit:
        data = get_json(SEARCH + "/search", search_params(args, limit=100, page=page))["result"]
        got = data.get("results", [])
        rows.extend(got)
        if len(got) < 100:
            break
        page += 1
    for item in rows[: args.limit]:
        country = (item.get("country") or {}).get("id", "")
        print(f"{item.get('id'):<45} {country:<4} {item.get('count', '')!s:>8}  {pick_title(item)[:70]}")
    return 0


# ---------------------------------------------------------------- one dataset

def cmd_dataset(args) -> int:
    if args.format == "search":
        print(json.dumps(get_json(f"{SEARCH}/datasets/{urllib.parse.quote(args.id)}")["result"], ensure_ascii=False, indent=1))
        return 0
    url = f"{REPO}/datasets/{urllib.parse.quote(args.id)}.{args.format}"
    _, _, raw = request("GET", url)
    sys.stdout.write(raw.decode("utf-8", "replace"))
    return 0


def cmd_quality(args) -> int:
    kind = {"catalogue": "catalogues", "dataset": "datasets", "country": "countries", "global": "global"}[args.scope]
    url = f"{MQA}/{kind}" + (f"/{urllib.parse.quote(args.id)}" if args.scope != "global" else "")
    if args.scope != "global" and not args.id:
        raise EdpError(f"quality {args.scope} wants an id")
    if args.violations:
        if args.scope != "catalogue":
            raise EdpError("--violations works for a catalogue")
        url += "/violations"
    print(json.dumps(get_json(url), ensure_ascii=False, indent=1))
    return 0


# ---------------------------------------------------------------- sparql and validation

def cmd_sparql(args) -> int:
    query = open(args.file, encoding="utf-8").read() if args.file else args.query
    if not query:
        raise EdpError("give a query or --file")
    body = urllib.parse.urlencode({"query": query}).encode()
    _, _, raw = request(
        "POST",
        args.endpoint,
        headers={"Accept": SPARQL_FORMATS[args.format], "Content-Type": "application/x-www-form-urlencoded"},
        body=body,
    )
    sys.stdout.write(raw.decode("utf-8", "replace"))
    return 0


def rdf_type(path: str, given: str | None) -> str:
    if given:
        return given
    ext = os.path.splitext(path)[1].lower()
    if ext not in RDF_TYPES:
        raise EdpError(f"cannot tell the RDF format of {path}; pass --content-type")
    return RDF_TYPES[ext]


def count_violations(report: str) -> tuple[bool, int]:
    """Read a Turtle validation report: (conforms, number of results)."""
    conforms = re.search(r"conforms\s+true", report) is not None
    return conforms, report.count("shacl:ValidationResult") + report.count("sh:ValidationResult")


def cmd_validate(args) -> int:
    body = open(args.file, "rb").read()
    url = SHACL + (f"?shapeModel={urllib.parse.quote(args.shapes)}" if args.shapes else "")
    _, _, raw = request(
        "POST", url, headers={"Content-Type": rdf_type(args.file, args.content_type), "Accept": "text/turtle"}, body=body
    )
    report = raw.decode("utf-8", "replace")
    conforms, results = count_violations(report)
    if args.report:
        sys.stdout.write(report)
    print(f"[{'OK' if conforms else 'ERROR'}] conforms: {str(conforms).lower()}, results: {results}", file=sys.stderr)
    return 0 if conforms else 1


# ---------------------------------------------------------------- writing

def origin_url(catalogue: str, dataset_id: str) -> str:
    return f"{REPO}/catalogues/{urllib.parse.quote(catalogue)}/datasets/origin?" + urllib.parse.urlencode(
        {"originalId": dataset_id}
    )


def exists(catalogue: str, dataset_id: str, bearer: str | None = None) -> bool:
    headers = {"Accept": "text/turtle"}
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    try:
        request("GET", origin_url(catalogue, dataset_id), headers=headers)
        return True
    except EdpError as err:
        if " answered 404" in str(err):
            return False
        raise


def cmd_exists(args) -> int:
    found = exists(args.catalogue, args.id)
    print("exists" if found else "not found")
    return 0 if found else 1


def cmd_put(args) -> int:
    body = open(args.file, "rb").read()
    ctype = rdf_type(args.file, args.content_type)
    found = exists(args.catalogue, args.id)
    action = "update" if found else "create"
    if found and args.create_only:
        raise EdpError(f"{args.id} already exists in {args.catalogue}; --create-only refuses to overwrite it")
    if not args.apply:
        print(f"[DRY RUN] would {action} dataset {args.id} in catalogue {args.catalogue} "
              f"from {args.file} ({len(body)} bytes, {ctype}). Add --apply to send it.")
        return 0
    status, _, _ = request(
        "PUT",
        origin_url(args.catalogue, args.id),
        headers={"Content-Type": ctype, "Authorization": "Bearer " + token()},
        body=body,
    )
    print(f"[OK] {action}d {args.id} in {args.catalogue} (HTTP {status}; 201 = created, 204 = updated)")
    return 0


def cmd_delete(args) -> int:
    if not exists(args.catalogue, args.id):
        raise EdpError(f"{args.id} is not public in {args.catalogue}; nothing deleted")
    if not args.apply:
        print(f"[DRY RUN] would DELETE dataset {args.id} from catalogue {args.catalogue}. "
              "This cannot be undone. Add --apply to send it.")
        return 0
    status, _, _ = request("DELETE", origin_url(args.catalogue, args.id), headers={"Authorization": "Bearer " + token()})
    print(f"[OK] deleted {args.id} from {args.catalogue} (HTTP {status})")
    return 0


def multipart(field: str, path: str) -> tuple[bytes, str]:
    boundary = "edp" + uuid.uuid4().hex
    name = os.path.basename(path).replace('"', "")
    ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
    head = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{name}\"\r\n"
        f"Content-Type: {ctype}\r\n\r\n"
    ).encode()
    return head + open(path, "rb").read() + f"\r\n--{boundary}--\r\n".encode(), boundary


def cmd_upload(args) -> int:
    size = os.path.getsize(args.file)
    target = f"{STORE}/data" + (f"/{urllib.parse.quote(args.file_id)}" if args.file_id else "")
    url = target + "?" + urllib.parse.urlencode({"catalog": args.catalogue})
    verb = "PUT" if args.file_id else "POST"
    if not args.apply:
        print(f"[DRY RUN] would {verb} {args.file} ({size} bytes) to the store of catalogue {args.catalogue}. "
              "Add --apply to send it.")
        return 0
    body, boundary = multipart("file", args.file)
    _, _, raw = request(
        verb,
        url,
        headers={
            "Accept": "application/json, text/plain, */*",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "Authorization": "Bearer " + token(),
        },
        body=body,
    )
    print(raw.decode("utf-8", "replace"))
    return 0


# ---------------------------------------------------------------- command line

def add_search_filters(p: argparse.ArgumentParser) -> None:
    p.add_argument("query", nargs="?", default="", help="words; AND, OR, NOT, (), \"exact phrase\", wild* and wi?d")
    p.add_argument("--type", default="dataset", choices=["dataset", "catalogue", "dataservice", "vocabulary", "resource"])
    p.add_argument("--catalogue", action="append", help="catalogue id; repeat for several")
    p.add_argument("--super-catalogue", help="parent catalogue, e.g. european-union-open-data-portal")
    p.add_argument("--country", action="append", help="two-letter country code; repeat for several")
    p.add_argument("--theme", action="append", help="data theme: AGRI ECON EDUC ENER ENVI GOVE HEAL INTR JUST REGI SOCI TECH TRAN")
    p.add_argument("--format", action="append", help="distribution format, e.g. CSV; repeat for several")
    p.add_argument("--hvd", action="store_true", help="high-value datasets only")
    p.add_argument("--facet", action="append", help="any other facet as name=value; repeat for several")
    p.add_argument("--since", help="earliest date, YYYY-MM-DD")
    p.add_argument("--until", help="latest date, YYYY-MM-DD")
    p.add_argument("--date-type", default="modified", choices=["modified", "issued", "temporal"])


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="edp.py", description="European Data Portal client (data.europa.eu)")
    sub = top.add_subparsers(dest="command", required=True)

    p = sub.add_parser("search", help="full-text search of the catalogue")
    add_search_filters(p)
    p.add_argument("--sort", help="e.g. modified+desc, issued+asc, relevance+desc")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--json", action="store_true", help="print the raw records")
    p.set_defaults(run=cmd_search)

    p = sub.add_parser("count", help="how many records match")
    add_search_filters(p)
    p.set_defaults(run=cmd_count)

    p = sub.add_parser("facets", help="the breakdown of a search by catalogue, country, format, ...")
    add_search_filters(p)
    p.add_argument("--name", action="append", help="facet to show; repeat for several (default all)")
    p.add_argument("--top", type=int, default=15)
    p.set_defaults(run=cmd_facets)

    p = sub.add_parser("catalogues", help="list catalogues")
    p.add_argument("--query", default="")
    p.add_argument("--country", action="append")
    p.add_argument("--super-catalogue")
    p.add_argument("--limit", type=int, default=0)
    p.set_defaults(run=cmd_catalogues)

    p = sub.add_parser("dataset", help="one dataset's metadata")
    p.add_argument("id")
    p.add_argument("--format", default="ttl", choices=DATASET_FORMATS + ("search",),
                   help="RDF serialisation, or 'search' for the search index record")
    p.set_defaults(run=cmd_dataset)

    p = sub.add_parser("quality", help="metadata quality scores (MQA)")
    p.add_argument("scope", choices=["global", "country", "catalogue", "dataset"])
    p.add_argument("id", nargs="?")
    p.add_argument("--violations", action="store_true", help="a catalogue's DCAT-AP violations")
    p.set_defaults(run=cmd_quality)

    p = sub.add_parser("sparql", help="run a SPARQL query")
    p.add_argument("query", nargs="?")
    p.add_argument("--file")
    p.add_argument("--format", default="json", choices=sorted(SPARQL_FORMATS))
    p.add_argument("--endpoint", default=SPARQL, help="another SPARQL endpoint, e.g. the Publications Office's Cellar")
    p.set_defaults(run=cmd_sparql)

    p = sub.add_parser("validate", help="check an RDF file against the DCAT-AP shapes")
    p.add_argument("file")
    p.add_argument("--content-type")
    p.add_argument("--shapes", help="shape model name from the validator's API description")
    p.add_argument("--report", action="store_true", help="print the full report")
    p.set_defaults(run=cmd_validate)

    p = sub.add_parser("exists", help="is this dataset id taken in the catalogue?")
    p.add_argument("catalogue")
    p.add_argument("id")
    p.set_defaults(run=cmd_exists)

    p = sub.add_parser("put", help="create or update a dataset (dry run without --apply)")
    p.add_argument("catalogue")
    p.add_argument("id")
    p.add_argument("file")
    p.add_argument("--content-type")
    p.add_argument("--create-only", action="store_true", help="refuse if the id already exists")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(run=cmd_put)

    p = sub.add_parser("delete", help="delete a dataset (dry run without --apply)")
    p.add_argument("catalogue")
    p.add_argument("id")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(run=cmd_delete)

    p = sub.add_parser("upload", help="put a data file in the portal's store (dry run without --apply)")
    p.add_argument("catalogue")
    p.add_argument("file")
    p.add_argument("--file-id", help="replace this stored file instead of adding one")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(run=cmd_upload)
    return top


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return args.run(args)
    except EdpError as err:
        print(f"[ERROR] {err}", file=sys.stderr)
        return 2
    except FileNotFoundError as err:
        print(f"[ERROR] {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
