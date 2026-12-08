# Finding things: search syntax, regular expressions, SPARQL

## Search syntax (website and `q` parameter)

- Words are stemmed: "walking" also finds "walk". Search runs over all languages.
- Several words are OR'd. `AND`, `OR`, `NOT` must be upper-case and are never translated.
- Parentheses group: `(environment OR nature) AND (refurbish OR reuse)`. An unclosed parenthesis gives wrong
  results, not an error.
- `"exact phrase"` in double quotes: word order kept, no stemming, not case sensitive.
- Wildcards: `?` one character, `*` zero or more. A wildcard at the start of a word is ignored. Wildcard terms
  are not stemmed.
- The advanced search adds "search in" one metadata field (title, description, ...), one language or all,
  and a date range on modified, issued or temporal coverage.
- A "geospatial" filter keeps datasets harvested from geocatalogues (tagged through `dct:type`).

Regular expressions: wrap the pattern in slashes, `/pattern/`. Lucene syntax, case sensitive, matched against
whole terms, and the anchors `^` and `$` are not supported.

## SPARQL

Endpoint: `https://data.europa.eu/sparql` (query form at `https://data.europa.eu/data/sparql`).
`edp.py sparql --file q.rq --format csv` runs a query; formats json, csv, tsv, xml, ttl.

How the store is organised:

- Each dataset is in its own named graph. Quality metrics, the controlled vocabularies (data themes, access
  rights, file types, NUTS and more) are in other named graphs. `FROM <graph>` restricts a query to one.
- Catalogue URIs: `http://data.europa.eu/88u/catalogue/{id}`. Dataset URIs:
  `http://data.europa.eu/88u/dataset/{id}`.
- The former EU Open Data Portal is the catalogue `.../catalogue/european-union-open-data-portal`; each EU
  institution or agency is a catalogue linked from it with `dct:hasPart`.

Prefixes used across the store:

```sparql
PREFIX dcat:   <http://www.w3.org/ns/dcat#>
PREFIX dct:    <http://purl.org/dc/terms/>
PREFIX foaf:   <http://xmlns.com/foaf/0.1/>
PREFIX adms:   <http://www.w3.org/ns/adms#>
PREFIX skos:   <http://www.w3.org/2004/02/skos/core#>
PREFIX rdfs:   <http://www.w3.org/2000/01/rdf-schema#>
PREFIX xsd:    <http://www.w3.org/2001/XMLSchema#>
PREFIX vcard:  <http://www.w3.org/2006/vcard/ns#>
PREFIX spdx:   <http://spdx.org/rdf/terms#>
PREFIX prov:   <http://www.w3.org/ns/prov#>
PREFIX locn:   <http://www.w3.org/ns/locn#>
PREFIX gsp:    <http://www.opengis.net/ont/geosparql#>
PREFIX schema: <http://schema.org/>
PREFIX dcatap: <http://data.europa.eu/r5r/>
```

### Queries

Each one below ran on 8 December 2026 unless marked "pattern".

How many catalogues:

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
SELECT (COUNT(?c) AS ?n) WHERE { ?c a dcat:Catalog }
```

Datasets of one catalogue:

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
SELECT (COUNT(?d) AS ?n) WHERE { <http://data.europa.eu/88u/catalogue/agri> dcat:dataset ?d }
```

What changed last in a catalogue, by the portal's own record date (works where the dataset has no
`dct:modified`):

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX dct:  <http://purl.org/dc/terms/>
PREFIX foaf: <http://xmlns.com/foaf/0.1/>
SELECT ?dataset ?recordModified WHERE {
  <http://data.europa.eu/88u/catalogue/agri> dcat:record ?r .
  ?r foaf:primaryTopic ?dataset ; dct:modified ?recordModified .
} ORDER BY DESC(?recordModified) LIMIT 20
```

All catalogues with their parent, country and publisher contact (pattern):

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX dct:  <http://purl.org/dc/terms/>
PREFIX foaf: <http://xmlns.com/foaf/0.1/>
SELECT DISTINCT ?parent ?catalog ?title ?spatial ?homepage WHERE {
  ?catalog a dcat:Catalog .
  OPTIONAL { ?catalog dct:title ?title }
  OPTIONAL { ?parent dct:hasPart ?catalog }
  OPTIONAL { ?catalog dct:spatial ?spatial }
  OPTIONAL { ?catalog dct:publisher/foaf:homepage ?homepage }
}
```

Datasets, distributions and services of the EU institutions (pattern; add a LIMIT):

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX dct:  <http://purl.org/dc/terms/>
SELECT ?catalogue ?dataset ?distribution ?service WHERE {
  <http://data.europa.eu/88u/catalogue/european-union-open-data-portal> dct:hasPart ?catalogue .
  ?catalogue dcat:dataset ?dataset .
  ?dataset dcat:distribution ?distribution .
  OPTIONAL { ?distribution dcat:accessService ?service }
} LIMIT 200
```

Datasets of one theme with their keywords (pattern):

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX dct:  <http://purl.org/dc/terms/>
SELECT ?dataset ?title (GROUP_CONCAT(?kw; SEPARATOR=" | ") AS ?keywords) WHERE {
  ?dataset a dcat:Dataset ;
           dcat:theme <http://publications.europa.eu/resource/authority/data-theme/ENVI> ;
           dct:title ?title ; dcat:keyword ?kw .
  FILTER(LANG(?title) = "en")
} GROUP BY ?dataset ?title LIMIT 100
```

Datasets tagged with a EuroVoc concept (pattern; read the concept URI from EuroVoc, never from memory):

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX dct:  <http://purl.org/dc/terms/>
SELECT ?dataset ?title WHERE {
  ?dataset a dcat:Dataset ; dct:title ?title ; dcat:theme|dct:subject <EUROVOC_CONCEPT_URI> .
  FILTER(LANG(?title) = "en")
} LIMIT 100
```

Every date of one dataset: record, dataset, coverage, distributions (pattern):

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX dct:  <http://purl.org/dc/terms/>
PREFIX foaf: <http://xmlns.com/foaf/0.1/>
SELECT ?recIssued ?recModified ?issued ?modified ?start ?end ?frequency WHERE {
  BIND(<http://data.europa.eu/88u/dataset/DATASET_ID> AS ?d)
  ?rec a dcat:CatalogRecord ; foaf:primaryTopic ?d ; dct:issued ?recIssued ; dct:modified ?recModified .
  OPTIONAL { ?d dct:issued ?issued }
  OPTIONAL { ?d dct:modified ?modified }
  OPTIONAL { ?d dct:temporal ?p . ?p dcat:startDate ?start ; dcat:endDate ?end }
  OPTIONAL { ?d dct:accrualPeriodicity ?frequency }
}
```

Distributions of one file type with their access URLs (pattern):

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX dct:  <http://purl.org/dc/terms/>
SELECT ?dataset ?accessURL WHERE {
  ?dataset dcat:distribution ?dist .
  ?dist dct:format <http://publications.europa.eu/resource/authority/file-type/XML> ; dcat:accessURL ?accessURL .
} LIMIT 100
```

Status of a dataset's distributions (completed, deprecated, under development, withdrawn) (pattern):

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX adms: <http://www.w3.org/ns/adms#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
SELECT ?dist ?status WHERE {
  <http://data.europa.eu/88u/dataset/DATASET_ID> dcat:distribution ?dist .
  ?dist adms:status/skos:prefLabel ?status . FILTER(LANG(?status) = "en")
}
```

Publishers of a catalogue (pattern):

```sparql
PREFIX dcat: <http://www.w3.org/ns/dcat#>
PREFIX dct:  <http://purl.org/dc/terms/>
PREFIX foaf: <http://xmlns.com/foaf/0.1/>
SELECT DISTINCT ?publisher ?name WHERE {
  <http://data.europa.eu/88u/catalogue/CATALOGUE_ID> dcat:dataset/dct:publisher ?publisher .
  OPTIONAL { ?publisher foaf:name ?name }
} LIMIT 25
```

### Writing queries that finish

- Start from a catalogue, a country or one dataset. Portal-wide joins with labels and GROUP BY time out
  (a 504 after about a minute, measured).
- For counts and breakdowns use the search API's facets (`edp.py facets`): same numbers, under a second.
- Filter labels by language, and allow untagged literals: `FILTER(LANG(?t) = "" || LANG(?t) = "en")`.
- Titles exist once per language, including machine translations. Without a language filter every row
  multiplies.
- Always `LIMIT` while exploring.

## The portal is a catalogue, not the data

A SPARQL query here answers questions about datasets (who publishes what, in which format, updated when).
The content of a dataset lives at its distribution's URL. Some EU datasets are themselves SPARQL endpoints
run by their owners, for example the Publications Office's Cellar
(`https://publications.europa.eu/webapi/rdf/sparql`) for EU law and publications. `edp.py sparql --endpoint
<url>` sends a query to any of them. Find such endpoints by searching for data services
(`edp.py search --type dataservice`) or distributions whose format is a SPARQL or API type.
