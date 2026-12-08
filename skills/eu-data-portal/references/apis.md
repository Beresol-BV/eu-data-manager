# The portal's APIs

Base: `https://data.europa.eu`. Every API publishes an OpenAPI description at its root; read it before using a
parameter this file does not list. Calls marked "live" were run on 8 December 2026.

| API | Root | OpenAPI file | Account |
|---|---|---|---|
| Search (hub-search) | `/api/hub/search/` | `/api/hub/search/openapi.yaml` | no, for reading |
| Registry (hub-repo) | `/api/hub/repo/` | `/api/hub/repo/openapi.yaml` | no for public reads, yes for writes |
| Store (hub-store) | `/api/hub/store/` | see the root page | yes |
| Metadata quality (MQA) | `/api/mqa/cache/` | `/api/mqa/cache/openapi.yaml` | no |
| SHACL validation | `/api/mqa/shacl/` | see the root page | no |
| SPARQL | `/sparql` (form at `/data/sparql`) | SPARQL 1.1 protocol | no |
| Graph store | `/sparql-graph-crud?graph=<dataset URI>` | SPARQL graph store protocol | no for reads |
| Login for service accounts | `/auth/middleware/login/service` | | credentials |
| Use cases export | `/en/export-use-cases` | | no |

Which one to use:

- **Search** for full-text questions, filters, counts and facets. Fast (under a second, live).
- **Registry** for the RDF of one dataset or catalogue exactly as stored, and for every write.
- **SPARQL** for questions about relations (which catalogue holds what, which distributions carry which format,
  record dates). Slow on portal-wide aggregates: a GROUP BY over all high-value datasets answered 504 (live).
  Scope a query to one catalogue or country, or use search facets for counts.

## Search

`GET /api/hub/search/search`

| Parameter | Use |
|---|---|
| `q` | Words. See `search-and-sparql.md` for the syntax. |
| `filter` | One document type: `dataset`, `catalogue`, `dataservice`, `vocabulary`, `resource`. Without it results mix types. |
| `facets` | JSON as a string: `{"catalog":["agri"],"format":["CSV"]}`. Values of one facet are OR'd by default. |
| `facetOperator`, `facetGroupOperator` | `AND` or `OR`, within a facet and between facets. |
| `page`, `limit` | Paging from page 0. |
| `sort` | `field+asc` or `field+desc`, for example `modified+desc`. |
| `minDate`, `maxDate`, `dateType` | ISO date-times; `dateType` is `modified`, `issued` or `temporal`. |
| `includes` | Comma-separated fields to return, for example `id,title.en,modified,catalog.id`. |
| `countOnly` | `true` returns only the count. |
| `bboxMinLon`, `bboxMaxLon`, `bboxMinLat`, `bboxMaxLat` | Bounding box. |
| `dataServices` | `true` keeps datasets with at least one access service. |
| `scroll`, `searchAfter`, `pitId` | Deep paging for full exports; `GET /scroll?scrollId=` continues a scroll. |
| `minScoring`, `maxScoring` | Metadata quality score range. |

Facet names returned for datasets (live): `dataScope`, `is_hvd`, `corporate-body-classification`, `in_series`,
`source_type`, `hvdCategory`, `country`, `catalog`, `superCatalog`, `categories` (the 13 data themes),
`publisher`, `keywords`, `scoring`, `format`, `formatTypes`, `license`, `subject`.

Traps measured live:

- The catalogues of the EU institutions and agencies sit under the parent catalogue
  `european-union-open-data-portal`. Filter them with the `superCatalog` facet. The `catalog` facet with that
  value returns 0, because a dataset's own catalogue is the institution's (`agri`, `estat`, `consil`, ...).
- The parameter `superCatalogue` is deprecated in favour of the facet.
- Country values are lower-case two-letter codes (`be`), theme values upper-case (`AGRI`).
- Many records have no `modified` value. A sort on `modified` or a `minDate` filter silently leaves them out.
  The catalogue record's date (see SPARQL) is the date the portal itself last changed the entry.

Other read routes: `GET /datasets/{id}`, `/catalogues/{id}`, `/dataservices/{id}`, `/datasetseries/{id}`,
`/vocabularies`, `/vocabularies/{vocabulary}`, `/gazetteer/autocomplete`, feeds at
`/{lang}/feeds/datasets.atom` and `.rss`, a sitemap, and CKAN-compatible `/ckan/package_list`,
`/ckan/package_search`, `/ckan/package_show` for tools that speak CKAN.

Response shape: `{"result": {"count": N, "results": [...], "facets": [...]}}`. A dataset record carries `id`,
`title` and `description` keyed by language (machine translations use tags like `fr-t-en-t0-mtec`),
`catalog`, `country`, `categories`, `keywords`, `distributions`, `modified`, `issued`, `is_hvd`,
`quality_meas`, `translation_meta`.

## Registry

Reads, no account:

- `GET /api/hub/repo/catalogues?valueType=identifiers&limit=N`
- `GET /api/hub/repo/datasets?catalogue={id}&valueType=identifiers&limit=N`
- `GET /api/hub/repo/datasets/{id}` returns JSON-LD; add `.ttl`, `.rdf`, `.n3`, `.nt` or `.jsonld` for another
  serialisation. The same suffixes work on a dataset's page URL.
- `GET /api/hub/repo/datasets/{id}/distributions`, `/distributions/{id}`, `/datasets/{id}/metrics`,
  `/records/{id}`, `/vocabularies`.

The unfiltered `datasets?valueType=identifiers` list timed out after 40 seconds (live). Always pass a catalogue.

Writes, with a token (see below):

| Action | Call |
|---|---|
| Create or update a dataset | `PUT /catalogues/{catalogueId}/datasets/origin?originalId={datasetId}`, body = RDF |
| Does the id exist | `GET` the same URL: 200 exists, 404 free |
| Delete a dataset | `DELETE` the same URL |
| Drafts | `GET/POST /drafts/datasets`, `GET/PUT/DELETE /drafts/datasets/{id}` |
| Publish a draft | `PUT /drafts/datasets/publish/{id}` |
| Set a public dataset back to draft | `PUT /drafts/datasets/hide/{id}` |
| Register a DOI | `PUT /identifiers/datasets/{datasetId}`; check `GET .../eligibility` first |
| Distributions | `POST /datasets/{datasetId}/distributions`, `PUT/DELETE /distributions/{id}` |
| Catalogue metadata | `PUT/DELETE /catalogues/{catalogueId}` (portal administrators) |

Accepted `Content-Type` for RDF bodies: `text/turtle`, `application/rdf+xml`, `application/ld+json`, `text/n3`,
`application/trig`, `application/n-triples`. Success is `201` for a new dataset and `204` for an update or a
delete. The dataset id is yours to choose and is scoped to the catalogue: the same PUT on an existing id
overwrites it, so check first.

## Access control

- People sign in with EU Login. Machines use a service account tied to a catalogue.
- Write access is granted per catalogue by the portal team (OP-DATA-EUROPA-EU@publications.europa.eu, or the
  contact form). Everyone with access to a catalogue can edit all its datasets and drafts.
- Token: `POST /auth/middleware/login/service` with JSON `{"client_id": "...", "client_secret": "..."}` returns
  `{"access_token": "..."}`. Send it as `Authorization: Bearer <token>` to the registry and the store.
- Keep the credentials in the environment or a secret manager. Never in a file under version control, a URL,
  a log line or a chat message.

## Store

For data files hosted on the portal itself (most providers host their own files and only give URLs).

- Add: `POST /api/hub/store/data?catalog={catalogueId}`, multipart form with the file.
- Replace: `PUT /api/hub/store/data/{fileId}?catalog={catalogueId}`.
- Remove: `DELETE /api/hub/store/data/{fileId}?catalog={catalogueId}`.

## Metadata quality

`GET /api/mqa/cache/global`, `/countries`, `/countries/{id}`, `/catalogues`, `/catalogues/{id}`,
`/catalogues/{id}/violations`, `/catalogues/{id}/distributions/reachability`, `/datasets/{id}`,
`/datasets/{id}/distributions`, each with a `/history` variant where the OpenAPI file lists one. Scores come
per dimension: findability, accessibility, interoperability, reusability, contextuality, plus a total.
A dataset without computed metrics answers 404 "No v2 metrics found" (live): that is "not measured", not
"bad".

## SHACL validation

`POST /api/mqa/shacl/validation/report` with the RDF as the body and its `Content-Type`. `Accept` chooses the
report format (`text/turtle`, `application/ld+json`). The report says `conforms true` or lists one result per
violation with the focus node, the property path and a message. Live: a dataset with a title but no
description returned one violation on `dct:description`. A form for people is at
`/mqa/shacl-validator-ui/`.

## Manners

Send a `User-Agent` that names your client. Page with `limit` at most 100. Cache what you read: the catalogue
changes once a day at most. Back off on 429 and 5xx; do not hammer SPARQL with portal-wide aggregates.
