"""Tests for edp.py. They never call the network: the one function that does is replaced."""
import argparse
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import tempfile
import unittest
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("edp", ROOT / "skills" / "eu-data-portal" / "scripts" / "edp.py")
edp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(edp)


class FakePortal:
    """Stands in for edp.request and records every call."""

    def __init__(self, answers=None):
        self.calls = []
        self.answers = answers or {}

    def __call__(self, method, url, *, headers=None, body=None):
        self.calls.append((method, url, headers or {}, body))
        for (want_method, fragment), answer in self.answers.items():
            if want_method == method and fragment in url:
                if isinstance(answer, Exception):
                    raise answer
                return answer
        return 200, "application/json", b"{}"


def run(argv, portal, env=None):
    """Run the command line with a fake portal. Returns (exit code, stdout, stderr)."""
    real_request, real_env = edp.request, dict(os.environ)
    edp.request = portal
    for key in ("EDP_TOKEN", "EDP_CLIENT_ID", "EDP_CLIENT_SECRET"):
        os.environ.pop(key, None)
    os.environ.update(env or {})
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = edp.main(argv)
    finally:
        edp.request = real_request
        os.environ.clear()
        os.environ.update(real_env)
    return code, out.getvalue(), err.getvalue()


def turtle_file():
    handle = tempfile.NamedTemporaryFile("w", suffix=".ttl", delete=False)
    handle.write("@prefix dcat: <http://www.w3.org/ns/dcat#> .\n<https://example.org/d/1> a dcat:Dataset .\n")
    handle.close()
    return handle.name


NOT_FOUND = edp.EdpError("GET https://data.europa.eu/x answered 404: not found")


class SearchParameters(unittest.TestCase):
    def args(self, **kw):
        base = dict(command="search", query="", type="dataset", catalogue=None, super_catalogue=None, country=None,
                    theme=None, format=None, hvd=False, facet=None, since=None, until=None, date_type="modified",
                    sort=None)
        base.update(kw)
        return argparse.Namespace(**base)

    def test_facets_are_one_json_object(self):
        params = edp.search_params(self.args(catalogue=["agri"], country=["BE"], theme=["envi"], hvd=True), limit=5)
        self.assertEqual(
            json.loads(params["facets"]),
            {"catalog": ["agri"], "country": ["be"], "categories": ["ENVI"], "is_hvd": [True]},
        )

    def test_parent_catalogue_uses_its_own_facet(self):
        params = edp.search_params(self.args(super_catalogue="european-union-open-data-portal"), limit=1)
        self.assertEqual(json.loads(params["facets"]), {"superCatalog": ["european-union-open-data-portal"]})

    def test_dates_become_iso_and_carry_the_date_type(self):
        params = edp.search_params(self.args(since="2026-12-01", date_type="issued"), limit=1)
        self.assertEqual(params["minDate"], "2026-12-01T00:00:00Z")
        self.assertEqual(params["dateType"], "issued")

    def test_no_filters_means_no_facets_key(self):
        self.assertNotIn("facets", edp.search_params(self.args(), limit=1))

    def test_a_facet_without_a_value_is_refused(self):
        with self.assertRaises(edp.EdpError):
            edp.build_facets(self.args(facet=["hvdCategory"]))


class Reading(unittest.TestCase):
    def test_count_asks_for_the_count_only(self):
        portal = FakePortal({("GET", "/search"): (200, "application/json", b'{"result":{"count":42}}')})
        code, out, _ = run(["count", "water", "--hvd"], portal)
        self.assertEqual((code, out.strip()), (0, "42"))
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(portal.calls[0][1]).query)
        self.assertEqual(query["countOnly"], ["true"])
        self.assertEqual(query["q"], ["water"])

    def test_search_prints_id_catalogue_and_missing_date(self):
        body = json.dumps({"result": {"count": 1, "results": [
            {"id": "abc", "title": {"fr": "Eau", "en": "Water"}, "catalog": {"id": "agri"}}]}}).encode()
        code, out, _ = run(["search", "water"], FakePortal({("GET", "/search"): (200, "application/json", body)}))
        self.assertEqual(code, 0)
        self.assertIn("abc  [agri]  modified no date", out)
        self.assertIn("Water", out)

    def test_dataset_asks_the_registry_for_the_chosen_serialisation(self):
        portal = FakePortal({("GET", "/datasets/"): (200, "text/turtle", b"<a> <b> <c> .")})
        code, out, _ = run(["dataset", "abc", "--format", "nt"], portal)
        self.assertEqual(code, 0)
        self.assertTrue(portal.calls[0][1].endswith("/api/hub/repo/datasets/abc.nt"))

    def test_sparql_posts_the_query_and_accepts_another_endpoint(self):
        portal = FakePortal()
        run(["sparql", "SELECT * WHERE {?s ?p ?o} LIMIT 1", "--format", "csv",
             "--endpoint", "https://example.org/sparql"], portal)
        method, url, headers, body = portal.calls[0]
        self.assertEqual((method, url, headers["Accept"]), ("POST", "https://example.org/sparql", "text/csv"))
        self.assertIn(b"query=SELECT", body)

    def test_a_refused_request_exits_2_with_the_reason(self):
        portal = FakePortal({("GET", "/search"): edp.EdpError("GET x answered 500: boom")})
        code, _, err = run(["count"], portal)
        self.assertEqual(code, 2)
        self.assertIn("answered 500", err)


class Validation(unittest.TestCase):
    def test_a_conforming_report_exits_0(self):
        report = b"[ a shacl:ValidationReport ; shacl:conforms  true ] ."
        code, _, err = run(["validate", turtle_file()], FakePortal({("POST", "/validation/report"): (200, "", report)}))
        self.assertEqual(code, 0)
        self.assertIn("conforms: true", err)

    def test_violations_exit_1_and_are_counted(self):
        report = (b"[ a shacl:ValidationReport ; shacl:conforms false ; "
                  b"shacl:result [ a shacl:ValidationResult ] , [ a shacl:ValidationResult ] ] .")
        code, _, err = run(["validate", turtle_file()], FakePortal({("POST", "/validation/report"): (200, "", report)}))
        self.assertEqual(code, 1)
        self.assertIn("results: 2", err)

    def test_the_content_type_follows_the_file_extension(self):
        self.assertEqual(edp.rdf_type("a.rdf", None), "application/rdf+xml")
        self.assertEqual(edp.rdf_type("a.jsonld", None), "application/ld+json")
        with self.assertRaises(edp.EdpError):
            edp.rdf_type("a.txt", None)


class Writing(unittest.TestCase):
    def test_put_without_apply_sends_nothing_but_the_existence_check(self):
        portal = FakePortal({("GET", "/datasets/origin"): NOT_FOUND})
        code, out, _ = run(["put", "cat", "my-id", turtle_file()], portal)
        self.assertEqual(code, 0)
        self.assertIn("[DRY RUN] would create", out)
        self.assertEqual([c[0] for c in portal.calls], ["GET"])

    def test_put_says_update_when_the_id_exists(self):
        code, out, _ = run(["put", "cat", "my-id", turtle_file()], FakePortal())
        self.assertIn("[DRY RUN] would update", out)

    def test_create_only_refuses_an_existing_id_even_with_apply(self):
        portal = FakePortal()
        code, _, err = run(["put", "cat", "my-id", turtle_file(), "--create-only", "--apply"], portal,
                           env={"EDP_TOKEN": "t"})
        self.assertEqual(code, 2)
        self.assertIn("refuses to overwrite", err)
        self.assertNotIn("PUT", [c[0] for c in portal.calls])

    def test_apply_without_credentials_sends_no_write(self):
        portal = FakePortal({("GET", "/datasets/origin"): NOT_FOUND})
        code, _, err = run(["put", "cat", "my-id", turtle_file(), "--apply"], portal)
        self.assertEqual(code, 2)
        self.assertIn("EDP_CLIENT_ID", err)
        self.assertNotIn("PUT", [c[0] for c in portal.calls])

    def test_apply_sends_the_file_with_a_bearer_token_and_never_prints_it(self):
        portal = FakePortal({("GET", "/datasets/origin"): NOT_FOUND, ("PUT", "/datasets/origin"): (201, "", b"")})
        code, out, err = run(["put", "cat", "my id", turtle_file(), "--apply"], portal, env={"EDP_TOKEN": "s3cr3t-value"})
        self.assertEqual(code, 0)
        method, url, headers, body = portal.calls[-1]
        self.assertEqual(method, "PUT")
        self.assertIn("/catalogues/cat/datasets/origin?originalId=my+id", url)
        self.assertEqual(headers["Authorization"], "Bearer s3cr3t-value")
        self.assertEqual(headers["Content-Type"], "text/turtle")
        self.assertIn(b"dcat:Dataset", body)
        self.assertNotIn("s3cr3t-value", out + err)

    def test_a_service_account_is_exchanged_for_a_token(self):
        portal = FakePortal({
            ("GET", "/datasets/origin"): NOT_FOUND,
            ("POST", "/login/service"): (200, "application/json", b'{"access_token":"tok-1"}'),
            ("PUT", "/datasets/origin"): (201, "", b""),
        })
        code, out, err = run(["put", "cat", "x", turtle_file(), "--apply"], portal,
                             env={"EDP_CLIENT_ID": "id-1", "EDP_CLIENT_SECRET": "sec-1"})
        self.assertEqual(code, 0)
        login = [c for c in portal.calls if c[0] == "POST"][0]
        self.assertEqual(json.loads(login[3]), {"client_id": "id-1", "client_secret": "sec-1"})
        self.assertEqual(portal.calls[-1][2]["Authorization"], "Bearer tok-1")
        self.assertNotIn("sec-1", out + err)
        self.assertNotIn("tok-1", out + err)

    def test_delete_is_a_dry_run_without_apply(self):
        portal = FakePortal()
        code, out, _ = run(["delete", "cat", "x"], portal)
        self.assertEqual(code, 0)
        self.assertIn("[DRY RUN] would DELETE", out)
        self.assertNotIn("DELETE", [c[0] for c in portal.calls])

    def test_delete_of_a_missing_dataset_sends_nothing(self):
        portal = FakePortal({("GET", "/datasets/origin"): NOT_FOUND})
        code, _, err = run(["delete", "cat", "x", "--apply"], portal, env={"EDP_TOKEN": "t"})
        self.assertEqual(code, 2)
        self.assertNotIn("DELETE", [c[0] for c in portal.calls])

    def test_upload_is_a_dry_run_without_apply(self):
        portal = FakePortal()
        code, out, _ = run(["upload", "cat", turtle_file()], portal)
        self.assertIn("[DRY RUN] would POST", out)
        self.assertEqual(portal.calls, [])

    def test_error_messages_drop_the_query_string(self):
        self.assertEqual(edp.redact("https://x.eu/a?token=abc"), "https://x.eu/a")


class NothingPersonalInTheRepo(unittest.TestCase):
    def test_no_absolute_home_paths_or_private_names(self):
        home_marker = "/" + "Users" + "/"
        for path in ROOT.rglob("*"):
            if path.is_file() and ".git" not in path.parts and path.suffix in {".md", ".py", ".json", ".yml"}:
                self.assertNotIn(home_marker, path.read_text(encoding="utf-8"), str(path))


if __name__ == "__main__":
    unittest.main()
