# Changelog

User-visible changes are recorded here. Dates use YYYY-MM-DD. Entries under Unreleased describe changes on `main` that are not part of a new package release.

## [Unreleased]

## [0.7.0] - 2026-12-25

### Added

- `capture --max-requests N` limits the total number of GET and HEAD requests across a single file or a file set. Combine it with `--max-server-written-bytes` to report both violations after saving the artifact.

### Changed

- The viewer shows HTTP request totals alongside GET and HEAD counts. `capture --help` groups both CI limits and includes an example.

### Fixed

- Run comparison keeps values aligned with their labels on narrow screens. The viewer reports the engine and capture versions from the selected artifact.

## [0.6.0] - 2026-12-03

### Added

- `capture --max-server-written-bytes N` checks an inclusive HTTP response-body byte budget for single files and file sets and retains the artifact when the budget is exceeded.
- Backend CI covers Python 3.10 through 3.15.

## [0.5.0] - 2026-11-22

### Added

- The [DuckDB page-index HTTP lab](docs/duckdb-page-index-lab/README.md) measures point lookups with DuckDB 2.0.0 and 2.0.1 on one indexed file, with wide-scan and index-disabled controls.
- [DataFusion page-index cache lab](docs/datafusion-page-index-lab/README.md): a local reproduction of apache/datafusion#23978 with standalone Rust harnesses pinned to DataFusion 54.0.0 and 54.1.0, two opens of one file through a shared metadata cache, and HTTP reads matched to the page-index regions of the footer. The CLI and UI are unchanged.

## [0.4.0] - 2026-11-12

### Fixed

- Cancellation during input preparation ends the job as cancelled without fabricating a capture. Late session loading preserves locally imported artifacts and their profile metadata.

### Added

- Capture HTTP profiles in CLI and UI: a fixed pre-header response delay and one shared body-write rate across parallel responses and all files, with bounded burst, interruptible waits and the existing execution deadline.
- Artifact v4 records requested/effective profiles, limiter semantics, reservation and successful-write bytes, and bounded request timing components. Comparison and standalone offline viewers show profile differences; v1–v3 remain readable with the profile explicitly unrecorded.
- A bounded [HTTP profile lab](docs/http-profile-lab/README.md) compares prefetch on/off on prepared DuckDB 1.5.6, three alternating repetitions per profile, with independent query and plain HTTP controls.

## [0.3.0] - 2026-11-07

### Added

- Choice of DuckDB 1.5.6 or 2.0.0 for file-set captures (`capture --engine`, UI **Engine**). Each version runs in an isolated environment with its own httpfs, prepared by the explicit `setup --engine` step; captures never install anything.
- Typed `disable_parquet_prefetching` setting (`capture --prefetch default|on|off`, UI **Parquet prefetch**). The engine's read-back value is recorded; an unavailable or unconfirmed request fails the run, and an unreadable default makes the capture incomplete.
- Artifact format v3 records the DuckDB version, environment, prefetch evidence and how requests were correlated. v1 and v2 artifacts open unchanged; new file-set captures are v3. Run comparison shows engine versions, prefetch settings, GET/HEAD, confirmed ranges and server-written bytes.
- [Prefetch lab](docs/prefetch-lab/README.md): four configurations over a fixed file set shaped after duckdb/duckdb#25704, three interleaved cold-client repetitions each, checked against an independent pyarrow control.

### Changed

- The capture worker is a standalone script that needs only DuckDB, so it can run in any engine environment. It pins the httpfs HTTP options after loading the extension and enables HTTP logging before locking the configuration (DuckDB 2.0 requires it).
- DuckDB 2.0 redacts the request ID header in its HTTP log; those requests are paired with the server's records by content and the artifact says so.

## [0.2.0] - 2026-11-02

### Added

- File-set captures: an explicit, bounded [manifest](docs/manifest.md) (`capture --manifest`, `serve --manifest`) reads up to 256 identically structured local files, including Hive-style directories, through the same `input` view.
- Artifact format v2 with a per-file model, per-file and set metrics, file attribution cross-checked between DuckDB logs and the independent server, observed-access states (GET, HEAD only, no observed requests), read options, effective engine settings and per-request phases. v1 artifacts open unchanged.
- Files view with filtering, sorting and per-file inspection; Range lab and Structure work on the selected file.
- Run comparison matches files by content hash and shows read options, engine differences and the limits of comparability.
- Partition-pruning lab: identical Parquet bytes in a flat and a Hive layout, a selective query and a non-selective control, repeated cold-client captures, viewers and a report.
- Multi-file HTTP observer with exact per-file routes, per-request identity checks, and bounded concurrent connections.
- Reproducible NYC TLC case study: three layouts, nine captures, standalone viewers, runtime provenance, and checksums.
- Static interactive lab with layout exploration, linked selection, comparison, and downloadable evidence.
- Manually dispatched workflows for the real-data experiment and GitHub Pages deployment.
- Monthly grouped Dependabot version updates with a 14-day cooldown and one open PR per ecosystem; DuckDB upgrades remain manual.
- Public user and contributor guides, security and conduct policies, issue forms, and a pull request template.
- Shared editor settings, Git attributes, and project-specific ignore rules.

### Changed

- `RangeServer` is now the single-file wrapper of the new `FileSetServer`; v1 capture behavior and artifacts are unchanged. Browser tests use a second server on port 8412.
- Standalone viewers open v2 artifacts directly and keep offline import and comparison.

### Fixed

- Static-lab layout and comparison selections survive refresh and browser history; selecting the current layout returns to Range lab.
- Local analysis navigation preserves an unexecuted SQL draft.
- Report verification and static builds reject SQL that disagrees with the captured workload.

## [0.1.0] - 2026-10-19

Initial release.

- Capture one fully consumed DuckDB SELECT against one local Parquet file through a loopback HTTP endpoint.
- Reconcile native engine logs with independent server observations and map ranges to Parquet row groups, column chunks, and footer regions.
- Inspect requests in Range lab, zoom exact byte intervals, and compare runs and file layouts.
- Export validated JSON captures and standalone HTML viewers with offline imports and comparison.
- Run a deterministic two-layout demo with independent checks of data and query-result equality.
- Bound query execution with cancellation, deadlines, engine memory settings, and worker/listener cleanup.

[0.2.0]: https://github.com/0then0/parquetscope/releases/tag/v0.2.0
[0.1.0]: https://github.com/0then0/parquetscope/releases/tag/v0.1.0

[0.5.0]: https://github.com/0then0/parquetscope/releases/tag/v0.5.0
[0.4.0]: https://github.com/0then0/parquetscope/releases/tag/v0.4.0
[0.6.0]: https://github.com/0then0/parquetscope/releases/tag/v0.6.0
[0.7.0]: https://github.com/0then0/parquetscope/releases/tag/v0.7.0
