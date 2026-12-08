# Publishing on the portal

There are three ways in. Pick by who owns the catalogue and how many datasets there are.

| Route | For whom | Speed |
|---|---|---|
| Harvesting | An organisation with its own data portal or catalogue | Daily, after a one-off set-up by the portal team |
| Registry API | A provider with write access to a catalogue who publishes from code | Immediate |
| Data Provider Interface (DPI) | A person publishing a few datasets by hand | Immediate |

All three need the portal team to know you: harvesting is requested through the contact form, and write access
to a catalogue is granted per person or per service account.

## The access model

- A provider organisation owns one or more catalogues.
- Each user or service account gets write access to named catalogues. That access covers create, update,
  delete and every other function on every dataset of that catalogue. There are no per-dataset permissions.
- A dataset is `draft` or `public`. A draft is invisible in the website, the APIs and SPARQL, and visible to
  everyone with access to its catalogue. The state can be switched at any time.

## Route 1: harvesting

The portal pulls metadata from your endpoint, daily by default (overnight, on a fixed schedule). It hashes each
dataset on every run and only rewrites the ones whose hash changed, so an unchanged dataset keeps its old
catalogue-record date.

Interfaces it reads, in order of preference:

1. **DCAT-AP over OAI-PMH.** Only the verb `ListRecords` is used. Use the protocol's own error responses.
2. **An RDF dump file** (RDF/XML, N-Triples or Turtle). Split it into pages, for example with Hydra paging.
3. **A SPARQL endpoint** serving DCAT-AP.
4. **A CKAN action API**: only `package_search` (for example `/api/3/action/package_search?rows=50`). For
   legacy systems. Mandatory fields `title` and `notes`; `tags`, `groups` (named after the data themes),
   `publisher`, `contact_point` and `resources` are strongly recommended. The legacy CKAN APIs are not
   supported.
5. **CSW / INSPIRE** for geocatalogues: `GetRecords`, ISO 19139, converted to GeoDCAT-AP (see
   `geospatial.md`).

FTP is not supported. The endpoint should page with offset and limit. Dates must be ISO 8601. If the endpoint
needs a login, say so in the request.

Checklist to answer before asking (the portal team asks for all of it):

1. Country the portal covers.
2. Whether another portal already harvests it (to avoid duplicates).
3. URL of the endpoint.
4. Default language of the metadata.
5. Metadata standard (DCAT-AP, CKAN JSON, INSPIRE).
6. Representation (XML, JSON, an RDF serialisation).
7. Protocol (OAI-PMH recommended, RDF dump, CKAN API, SPARQL endpoint).
8. Whether authentication is required.
9. Whether dates follow ISO 8601 (mandatory).
10. How often to harvest.
11. Times when it must not be harvested.
12. Publisher of the portal: name and email.
13. Homepage of the portal.

Then send the request through the contact form at `https://data.europa.eu/en/contact-us`, issue type "Get
harvested by the European Data Portal", with all thirteen answers.

What the portal does to harvested metadata:

- Maps non-DCAT-AP input to DCAT-AP.
- Machine-translates title and description of datasets and distributions into the official EU languages with
  the Commission's eTranslation service. Translated values carry a language tag such as `fr-t-en-t0-mtec`.
- Scores the metadata (MQA) and shows the result on the dataset page and the dashboard.
- Keeps one portal id per source id. A dataset must keep the same identifier forever, or it is duplicated.

### The register of protected data (ERPD)

Under the Data Governance Act, Member States' single information points (NSIPs) expose metadata about
protected public-sector data, and the portal harvests it into the European Register for Protected Data held
by the Public Sector. Differences from open-data harvesting:

- Harvested weekly.
- Protected data must be separable from open data: a dedicated endpoint, or a filter at the endpoint that
  returns protected data only and open data only.
- Mandatory on the dataset: title, description, publisher (exactly one), access rights (non-public or
  restricted, never public) and at least one distribution.
- Mandatory on each distribution: format (one per distribution), byte size (an estimate is accepted), access
  URL (the page that explains how to request the data) and rights (conditions for re-use).
- The request checklist has three more questions about the NSIP itself.

## Route 2: the registry API

The full flow with the helper script (`scripts/edp.py`), which is a dry run until `--apply`:

```
edp.py validate dataset.ttl                         # DCAT-AP shapes, exit 1 on violations
edp.py exists my-catalogue my-dataset-id            # 404 means the id is free
edp.py put my-catalogue my-dataset-id dataset.ttl --create-only         # dry run: says create or update
edp.py put my-catalogue my-dataset-id dataset.ttl --create-only --apply # sends it
edp.py dataset <portal id> --format ttl             # read back what the portal stored
```

The raw calls are in `apis.md`. Rules that prevent accidents:

- Validate before every PUT. The registry stores what it is given.
- GET before PUT. The same call creates and overwrites.
- A DELETE is final. A dataset that should disappear for a while is set to draft instead.
- The portal assigns its own id to the stored dataset; `originalId` is your key for later updates. Keep it
  stable and keep a record of it.
- The dataset URI inside the RDF is your own identifier, not the portal's.

## Route 3: the Data Provider Interface

Sign in at `https://data.europa.eu/data` with EU Login. The interface appears at the bottom of the page, in
English only. Without access to a catalogue it shows an error: ask the portal team for access.

Menu: Draft Datasets, My Catalogues, User Profile, Logout. On a dataset page: Create Dataset, Edit Dataset,
Delete Dataset, Set to draft, Register DOI.

Creating a dataset is a five-step form:

1. Essential properties: title, description, the catalogue, and the dataset id. The id becomes
   `http://data.europa.eu/88u/dataset/{id}`; lowercase letters, numbers and dashes only; generated from the
   title if left empty.
2. Advised properties.
3. Recommended properties.
4. Distributions, each in four sub-steps. The access URL is either a URL you give or a file you upload. With
   no separate download URL, the download URL is set to the access URL on save.
5. Overview, then "Publish Dataset" (public at once) or "Save as Draft".

The form keeps its state in the browser's local storage. "Publish" stays inactive while a mandatory property
is missing. Vocabulary fields are search-as-you-type dropdowns showing ten values at a time.

## DOIs

A DOI can be registered for a published dataset (not a draft) from the dataset menu or the API. The prefix is
`10.2906` and the suffix is assigned. Beyond the mandatory properties the dataset needs a publisher, a creator
and an issue date with time, or registration fails. One DOI per dataset. Registration is permanent: do it for
finished datasets only. Re-running it after a metadata change updates the DOI's record without a new id.

## Frequent questions

- "Harvested daily, yet my dataset shows an old date": nothing in its metadata changed, so the hash matched.
- "Where is the last update": the catalogue record on the dataset page ("Show more"), or `dcat:CatalogRecord`
  in SPARQL.
- "My URLs are marked not accessible": the checker sends HEAD requests. A server that rejects HEAD, or rate
  limits the checker, fails the check. Support HEAD.
