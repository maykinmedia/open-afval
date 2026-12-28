0.12.0 (2026-12-28)
===================

Breaking changes
================

* [:gh:`98`, :pr:`99`]: API error responses now use the VNG error format
  (``type``, ``code``, ``title``, ``status``, ``detail``, ``instance``, plus
  ``invalidParams`` for validation errors) instead of the default Django REST
  framework format. API clients that parse the body of error responses must be
  adapted.
* [:gh:`94`, :pr:`100`]: Klanten can no longer be searched by BSN in the admin;
  search by name instead.

New features
============

* [:gh:`94`, :pr:`100`]: Make klanten searchable by name in the admin.
* [:gh:`98`, :pr:`99`]: Return a descriptive error (code ``klant_not_found``)
  when no klant exists for the given BSN, document the 400 and 404 responses in
  the API specification, and add Dutch translations for the API error messages.

Bug fixes
=========

* [:gh:`95`, :pr:`103`]: Speed up the klant changelist and search in the admin.
  Includes a migration that replaces the trigram indexes on container ID and
  address and adds one on the klant's name; the indexes are built concurrently,
  without blocking writes.

Maintenance
===========

* [:pr:`102`]: Upgrade Django to 5.2.20.
* [:pr:`97`, :pr:`105`]: Bump Python (opentelemetry, packaging, soupsieve,
  filelock, virtualenv, sqlparse, among others) and npm (cross-spawn, fast-uri,
  follow-redirects, qs, serialize-javascript, websocket-driver, among others)
  dependencies.
* [:pr:`90`], [:pr:`91`], [:pr:`92`], [:pr:`93`], [:pr:`96`], [:pr:`101`]: Bump
  GitHub Actions dependencies (codeql-action, zizmor-action, setup-python,
  setup-django-backend) (Dependabot).


0.11.1 (2026-10-26)
===================

Maintenance
===========

* Bump ``certifi`` to 2026.10.19 to remove the compromised emSign root
  certificates (`GHSA-6q48-6c7w-9gw2`_).
* Bump Python dependencies (djangorestframework, gitpython).
* Bump GitHub Actions dependencies (upload-artifact, download-artifact,
  zizmor-action, codeql-action) (Dependabot).

.. _GHSA-6q48-6c7w-9gw2: https://github.com/advisories/GHSA-6q48-6c7w-9gw2


0.11.0 (2026-10-13)
===================

Breaking changes
================

* [:pr:`80`]: The container's ``afvalType`` is now the waste type description
  taken verbatim from the CSV import's new ``FRACTIEOMSCHRIJVING`` column, instead
  of one of the fixed values ``gft``, ``restafval`` or ``med`` mapped from
  ``FRACTIE_ID``. The ``afval-type`` filter accepts any value and is no longer
  validated against a fixed list; API clients that hard-code the old values must
  derive the available types from the data instead.

New features
============

* [:pr:`75`]: Add ``totaalGewicht`` to the ``klant`` in the afval profiel
  API response, honouring the same filters as the other totals.

Bug fixes
=========

* [:pr:`75`]: Store the lediging weight (``gewicht``) as a decimal with two
  decimal places instead of a float, so summed weights are exact and no
  longer displayed 0.01 too low. Includes a migration that rewrites the
  ``Lediging`` table.
* [:pr:`76`]: Stop displaying the klant's BSN anywhere in the admin (klant
  changelist and change form). Searching klanten by BSN still works.

Maintenance
===========

* [:pr:`73`], [:pr:`74`], [:pr:`77`]: Bump GitHub Actions dependencies
  (codecov-action, zizmor-action, codeql-action) (Dependabot).
* Bump Python (anyio, pyjwt, urllib3, virtualenv, soupsieve) and npm
  (fast-uri, source-map-js, compression, brace-expansion) dependencies.


0.10.0 (2026-09-15)
===================

New features
============

* [:pr:`70`]: Rename ``eigenaar`` to ``klant`` throughout the admin
  (verbose names, templates, and styling).

Bug fixes
=========

* [:pr:`69`]: Speed up klant admin search by rewriting it as EXISTS
  subqueries instead of a joined, distinct filter, so the existing
  trigram indexes are actually used.


0.9.0 (2026-09-14)
==================

New features
============

* [:pr:`55`]: Add year links to the afval profiel admin view, from the
  klant's earliest lediging year through the current year.
* [:pr:`59`]: Add a direct link to the afval profiel view on the eigenaar
  change form, next to the existing object-tools link.
* [:pr:`62`]: Show the container type next to the container ID on the
  eigenaar admin page.
* [:pr:`64`]: Gate the afval profiel view behind its own
  ``view_afval_profiel`` permission instead of piggybacking on
  ``view_klant``.

Bug fixes
=========

* [:pr:`56`]: Show ``gewicht`` with 2 decimals in the afval profiel, so
  totals reconcile with the underlying rows.
* [:pr:`63`]: Use ``DecimalField`` for ``gewicht`` in the API to match
  ``kosten`` and avoid float summation drift.

Maintenance
===========

* [:pr:`54`]: Bump Django REST Framework, virtualenv, GitPython, and npm
  (js-yaml, webpack-dev-server, svgo) dependencies.
* [:pr:`57`]: Regenerate afval mock data.
* [:pr:`60`]: Add trigram indexes to speed up admin search.
* [:pr:`61`]: Add a composite index for klant+date lookups on lediging.
* [:pr:`65`]: Configure Dependabot to bump GitHub Actions.
* [:pr:`66`]: Bump GitHub Actions dependencies (Dependabot).
* [:pr:`67`]: Address zizmor findings in workflows (pin ``codeql-action``,
  add least-privilege job permissions).


0.8.1 (2026-08-24)
==================

New features
============

* [:pr:`50`]: Expose the afval profiel for an eigenaar in the admin, with an
  addresses/containers overview on the ``Klant`` changelist, search by BSN,
  address, or public container ID, and a detail page grouping ledigingen by
  container location and container.

Maintenance
===========

* [:pr:`51`]: Bump Python dependencies (Dependabot).
* [:pr:`52`]: Bump zizmor to 0.6.2.
* [:pr:`53`]: Bump npm (websocket-driver, postcss, brace-expansion, js-yaml,
  socket.io-parser, fast-uri, http-proxy-middleware, qs, uuid, and
  launch-editor) dependencies.


0.8.0 (2026-07-15)
==================

New features
============

* [:pr:`48`]: Add ``med`` (medisch afval) as a new ``AfvalTypeChoices`` value, mapped
  from the CSV import's ``FRACTIE_ID`` column.

Bug fixes
=========

* [:pr:`42`]: Fix drift between the CSV import's expected column names and the source
  file (``CONTAINERID``, ``FRACTIEID``, ``LEDIGINGID``, ``OBJECTID``, and
  ``SUBJECTID`` renamed to ``CONTAINER_ID``, ``FRACTIE_ID``, ``LEDIGING_ID``,
  ``OBJECT_ID``, and ``SUBJECT_ID`` respectively), which broke CSV imports.

Maintenance
===========

* [:pr:`46`]: Bump Python (idna, soupsieve, pyjwt, cryptography) and npm (fast-uri,
  minimatch, tmp, serialize-javascript, svgo, ws, and others) dependencies
  (Dependabot).
* [:pr:`47`]: Disable OAS linting workflow.


0.7.0 (2026-07-01)
==================

New features
============

* [:pr:`38`]: Add ``publicContainerId`` to the ``AfvalProfiel`` API response, sourced
  from the CSV import's ``CONTAINERID`` column.

Bug fixes
=========

* [:pr:`40`]: Use ``DecimalField`` for ``Lediging.kosten`` instead of a float, avoiding
  floating-point rounding errors in cost aggregation.
* [:pr:`40`]: Warn instead of silently mapping to restafval when the CSV import
  encounters an unknown ``FRACTIEID``.
* [:pr:`40`]: Drop CSV rows missing ``CONTAINERID``, ``OBJECTID``, or ``SUBJECTID``
  before building import mappings, fixing a ``KeyError`` during import.

Maintenance
===========

* [:pr:`38`]: Pin all GitHub Actions to SHA digests and add zizmor for workflow
  security scanning.
* [:pr:`39`]: Bump Django, urllib3, protobuf, GitPython, and Node.js dependencies.


0.6.1 (2026-06-29)
==================

Bug fixes
=========

* [:pr:`36`]: Move ``totaalKosten`` from the top-level ``AfvalProfiel`` response into
  the ``klant`` resource.


0.6.0 (2026-06-29)
==================

Bug fixes
=========

* [:pr:`34`]: Expose ``totaalKosten`` (sum of lediging costs) at the ``AfvalProfiel``
  level, alongside the existing per-container and per-location totals.


0.5.0 (2026-06-25)
==================

New features
============

* [:pr:`30`]: Add ``kosten`` field to the ``Lediging`` model, serializer, admin, and CSV
  import (source column: ``TOTAALKOSTEN_LEDIGING``).
* [:pr:`31`]: Expose total ledigingen cost aggregated per klant, container location, and
  container.

Bug fixes
=========

* [:pr:`27`]: Require SSL session reuse on the FTPS data channel to fix error 522 on
  servers that enforce RFC 4217 session resumption.

Maintenance
===========

* [:pr:`32`]: Add pytest configuration to ``pyproject.toml``.


0.4.0 (2026-06-08)
==================

Bug fixes
=========

* Upgrade ``django-setup-configuration`` to 0.12.0 and configure the required
  setup steps (OIDC and user configuration). Without this, the setup
  configuration management command had no steps to execute, making it
  effectively unusable.


0.3.0 (2026-02-26)
==================

New features
============

* [:gh:`17`, :pr:`18`]: Fetch diftar CSV directly from FTPS server.
* [:gh:`9`]: Implement filters for afval resources (date range, waste type, and
  address for ContainerLocation objects).
* [:gh:`2218`]: Expose CSV import functionality to superusers in admin interface.

Bug fixes
=========

* [:gh:`19`, :pr:`21`]: Use correct mapping for waste type when importing from CSV
  (CONTAINERSOORT replaced with FRACTIEID).


0.2.0 (2026-02-02)
==================

New features
============

- Updated API endpoints and serializers for new model structure
- Switched to Pandas operations for importing data from CSV

Maintenance
============

- Removed Pyright type checking from CI
- Changed ruff line length to 100


0.1.0
=====

*<month, day year>*

* Initial release.
