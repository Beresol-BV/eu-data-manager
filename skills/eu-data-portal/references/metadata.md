# Metadata: DCAT-AP on the portal

The portal stores metadata, not data. A record describes a dataset and points to files or services that stay
with the publisher (the portal can host files too, through its store). The model is DCAT-AP 3.0; for
high-value datasets DCAT-AP HVD 3.0.1; for geospatial records GeoDCAT-AP.

## The classes

- `dcat:Catalog`: a provider's collection. Lists its datasets with `dcat:dataset` and keeps one
  `dcat:CatalogRecord` per dataset (the record's `dct:modified` is when the portal last changed the entry).
- `dcat:Dataset`: the thing described.
- `dcat:Distribution`: one accessible form of it, a file or a link.
- `dcat:DataService`: an API. A distribution points to it with `dcat:accessService`; the service points back
  with `dcat:servesDataset`.

## The smallest valid dataset

```turtle
@prefix dcat: <http://www.w3.org/ns/dcat#> .
@prefix dct:  <http://purl.org/dc/terms/> .

<https://example.org/dataset/1>
    a dcat:Dataset ;
    dct:title "Example dataset"@en ;
    dct:description "What the data is, how it was made, what it covers."@en ;
    dcat:distribution <https://example.org/dataset/1/csv> .

<https://example.org/dataset/1/csv>
    a dcat:Distribution ;
    dcat:accessURL <https://example.org/files/example.csv> .
```

Title, description and, for a distribution, the access URL are mandatory. That passes validation and scores
badly. A record worth publishing adds the properties below.

## A record worth publishing

| Property | Value |
|---|---|
| `dct:publisher` | A `foaf:Agent` with a name; for EU bodies a corporate-body authority URI |
| `dcat:contactPoint` | A `vcard:Kind` with an email or a URL |
| `dcat:theme` | One or more of the 13 data themes (below) |
| `dcat:keyword` | Free words, per language |
| `dct:issued`, `dct:modified` | Typed literals: `"2026-12-08T00:00:00"^^xsd:dateTime` or `xsd:date` |
| `dct:accrualPeriodicity` | Frequency authority URI (`.../authority/frequency/DAILY`, `IRREG`, ...) |
| `dct:language` | Language authority URI (`.../authority/language/ENG`) |
| `dct:spatial`, `dct:temporal` | Country or place authority URI; a period with `dcat:startDate`, `dcat:endDate` |
| `dct:accessRights` | `.../authority/access-right/PUBLIC`, `RESTRICTED` or `NON_PUBLIC` |
| `dct:identifier` | A literal unique in your catalogue. Never changes |
| `adms:identifier` | A global persistent identifier (DOI and the like), typed |
| `dcat:landingPage` | The page about the dataset at the source |
| On each distribution | `dct:format` (file-type authority URI), `dcat:mediaType` (IANA), `dct:license` (licence authority URI), `dcat:downloadURL`, `dcat:byteSize`, `dct:title`, `adms:status` |

Data themes (`http://publications.europa.eu/resource/authority/data-theme/{CODE}`): AGRI agriculture,
fisheries, forestry and food; ECON economy and finance; EDUC education, culture and sport; ENER energy; ENVI
environment; GOVE government and public sector; HEAL health; INTR international issues; JUST justice, legal
system and public safety; REGI regions and cities; SOCI population and society; TECH science and technology;
TRAN transport.

## Rules the validator and the scorer apply

1. **Controlled vocabularies, by URI.** Themes, formats, languages, licences, frequencies, access rights and
   countries come from the Publications Office authority tables
   (`https://op.europa.eu/en/web/eu-vocabularies/authority-tables`). A free-text "csv" is not a format. Look
   a URI up; do not compose it from memory.
2. **Correct ranges.** A date is a typed literal, a publisher is an agent node, a licence is a resource. A
   string where a resource is expected fails the shapes.
3. **Stable identifiers.** `dct:identifier` unique in the catalogue, the same across harvests. A changed
   identifier creates a duplicate.
4. **Languages.** Tag every literal (`@en`). Title and description of datasets and distributions are machine
   translated by the portal; what you provide in a language is kept over the translation.
5. **Keep it current.** Update `dct:modified` when the data changes and only then.

## Checking metadata

- Shapes: `edp.py validate file.ttl` (or the form at `https://data.europa.eu/mqa/shacl-validator-ui/`). Fix
  every violation before publishing.
- Score: the Metadata Quality Assessment at `https://data.europa.eu/mqa/` rates each dataset and catalogue on
  findability, accessibility, interoperability, reusability and contextuality. `edp.py quality catalogue <id>`
  reads it. Typical losses: no keywords or themes, access URLs that fail a HEAD request, formats and licences
  not from the vocabularies, no contact point, no dates, no byte size.
- Exports of any dataset's metadata: the "Metadata" tab, or add `.rdf`, `.ttl`, `.n3`, `.nt`, `.jsonld` to
  its URL.

## The data behind the metadata

The portal's data quality guidelines (Publications Office, 2022, doi 10.2830/333095) group advice by the FAIR
principles. The short version:

- Findable: describe the data; mark empty values as empty, not as zero or a dash.
- Accessible: no login walls for open data; a download URL that works without a browser.
- Interoperable: ISO 8601 dates, a point as decimal separator and no thousands separator, UTF-8, URIs for
  entities that have them.
- Reusable: a sensible amount of data per file, community standards, no duplicates, stated byte size.
- CSV: one table per file, a header row, a consistent delimiter. XML and JSON: publish the schema. RDF:
  reuse existing vocabularies. APIs: correct status codes and headers, paging, documentation.
- Openness: structured beats unstructured, open formats beat proprietary ones, URIs and links beat both.
- Document changes, deprecate old versions and link versions to each other.
