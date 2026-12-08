# Geospatial data on the portal

## Two kinds of catalogue

- **Geocatalogues** describe spatial datasets and services in ISO 19139 (INSPIRE), with extent, coordinate
  reference system, resolution and service endpoints, and expose them through a CSW interface.
- **Open data catalogues** describe everything, in DCAT-AP, with the general discovery fields.

The same dataset may be in both. The portal harvests both. Records from a geocatalogue are converted to
GeoDCAT-AP on the way in ("geoharvesting", over CSW `GetRecords`), including the high-value dataset elements,
and are tagged as geospatial through `dct:type`, which is what the website's geospatial filter reads.

Common formats: GeoJSON, GML, Shapefile, GeoPackage, CSV with coordinates, GeoTIFF. Common services: WMS for
map images, WFS and OGC API Features for vector features, WCS for coverages.

## What the map preview needs

The dataset page shows a "Preview" action on a distribution when it is a WMS, an OGC API Features endpoint or
GeoJSON. The viewer loads 100 features at a time from an OGC API Features server, lists a WMS's layers with
their legend, and can show some real-time sources (certain FIWARE Context Broker themes), refreshed every 60
seconds. A broken or unreachable source URL is the provider's to fix.

CSV distributions get a tabular and chart preview instead.

## Describing an OGC API Features service

As of September 2026 there is no official rule, so this is the pragmatic pattern the portal's manual
recommends; a draft good practice for INSPIRE data services was under review at the time.

In GeoDCAT-AP (3.1.0), model the landing page as an API, not as a file:

- the distribution has `dcat:accessURL` = the landing page, `dct:format` =
  `http://publications.europa.eu/resource/authority/file-type/OGCFEAT`, and `dcat:accessService` pointing to a
  `dcat:DataService`;
- the data service has `dcat:endpointURL` = the landing page, `dcat:endpointDescription` = its OpenAPI
  document, `dct:conformsTo` = the OGC API conformance class IRIs it implements,
  `geodcatap:serviceProtocol` = the INSPIRE protocol value for OGC API Features
  (`http://www.opengis.net/def/interface/ogcapi-features`) and `geodcatap:serviceType` = the INSPIRE spatial
  data service type (download), and `dcat:servesDataset` back to the dataset.

The `geodcatap` prefix is `http://data.europa.eu/930/`.

In ISO 19139, inside `gmd:transferOptions` / `gmd:CI_OnlineResource`:

- `gmd:linkage` = the landing page URL,
- `gmd:protocol` = a `gmx:Anchor` whose link is `http://www.opengis.net/def/interface/ogcapi-features`,
- `gmd:function` = `download`.

The geoharvester maps online resources whose function is download, offline access or order to distributions.
When a named OGC service protocol is present it adds the access service even if the function is missing. With
neither a function nor a recognised protocol, the link may not become a distribution and the preview button
does not appear.

## High-value datasets in a geocatalogue

See `hvd.md`: two anchor keywords, one for the regulation and one for the category.

## Technical documentation of the components

All on gitlab.com/dataeuropa: `geo-harvesting` (the harvester and how its output differs from the reference
XSL transformation), `geoviewer/deu-geoviewer` (the viewer) and `geoviewer/deu-geoviewer-proxy`.
