# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.4.2-beta] - 2026-12-14

### Added

- Clientcode & synonym counts of reusable datakey.

## [2.4.1-beta] - 2026-11-30

### Fixed

- Onboarding does not set settings state properly [LVD-429]

## [2.4.0-beta] - 2026-11-26

### Added

- Dublicate input files or delete when not needed
- Install xlsxwriter to preprocess excel files
- Refactored rtc preprocessing
- Preprocessing unit tests
- Third engine option to readme & compose
- Preprocess |'s in gateway [LVD-418]

### Changed

- Remove `set_timer` from drf interface
- Remove old xls support
- Switch typecheck from mypy to ty
- Switched typing framework to ty in code

### Fixed

- Correct order of preprocessing
- Lint keeps failing on pytest folder
- Typing error on querydict

## [2.3.2] - 2026-11-09

### Added

- Time measuring in the gateway
- Settings for the first time loaded state
- Onboarding flag [LVD-220]
- Reusable datakey field & logic
- Reusable datakey encryption
- Reusable datakey to readme
- Reusable datakey to docker-compose
- Datakey build & control on gateway [LVD-325]
- Endpoints for updating a reusable datakey
- Label selection in settings
- Api returns reusable datakey with meta
- Reusable datakey endpoints & improved logic

### Changed

- Uv update packages
- Update readme [LVD-383]
- Hide datakey input when reusable is set
- Replace datakey with reusable when set during job
- Endpoint to update reusable datakey [LVD-352]
- Option only when reusable datakey is set
- Remove data-permission checkbox [LVD-358]
- Model init translation

### Fixed

- Normalize reusable datakey before encryption [LVD-376]
- Dump traceback to stderr on native crashes
- Reusable key not removed when replaced
- Key not replaced or copied when reusable
- .csv -> .bin

## [2.2.0] - 2026-09-11

### Changed

- Exclude datakey from zip

### Fixed

- Readme clearance correction
- Fix makefile

## [2.1.4] - 2026-09-02

### Changed

- Shared workflow location
- Allow blank engine selection in settings
- Update packages

### Fixed

- Input_cols split with spaces mismatch [LVD-344]

## [2.1.3] - 2026-08-07

### Changed

- Simplyfied make & github release

## [2.1.2] - 2026-08-06

### Fixed

- Frozen build still reports stale/-beta version

## [2.1.1] - 2026-08-04

### Changed

- Remove dublicate from changelog

### Fixed

- Version still reports beta after promoting to stable

## [2.1.0] - 2026-08-03

### Added

- Engine selection in api

### Changed

- Update packages
- Update readme

### Fixed

- Consent file disappears after engine run
- Ruff format & double run on workflow

## [2.0.2] - 2026-08-03

### Fixed

- Version file not properly promoted to stable

## [2.0.1] - 2026-07-24

### Changed

- Readme & remove bruno files
- Workflows to use shared workflows
- Gpl license to polyform
- Update packages

### Fixed

- Whitenoise not loaded in frozen env

## [2.0.0] - 2026-07-09

### Added

- Import base project files from old core
- Install django framework
- Install extra django based packages
- Import settings app from old core
- Log settings
- Import old language files
- Import bruno collection from older core
- Import pipelines from core-engine repo
- Import core utils from older engine
- Import older core-engine api
- Engine url in gateway settings
- Install httpx & charset-normalizer
- Csv handler unittests
- Makefile, lint & force LF
- Sanitize uploaded csv files
- Job runner refactor to use the new  engine
- Docker compose deployment stack
- Replace daphne with uvicorn
- Dutch translations extended
- Django added to debug_file handler [LVD-316]
- PolyForm noncommercial license

### Changed

- Initialise commit
- Version & storage control
- Rebuild migrations & add packages
- Update packages
- Translations & log files
- Cleanup pyproject
- Update settings
- Remove old core utils
- Code cleanup in serializers
- Update docstrings
- Move old engine log code to django's handler
- Import old core utils from the engine core
- Change old logger refs
- File_handling cleanup
- Split/refactor file_handling.py
- Relocate validators.py
- Refactor csv_handler into preprocessing app
- Code cleanup
- Ruff check
- Validators cleanup & progress bar refactor
- SSE relay the progress from the engine
- Update docstring
- Code refactor improve naming
- Jobs api view to use the engine
- Remove progress bar from gateway
- Update readme
- Update bruno docs
- Cleanup build script
- Remove latest daphne references
- Use uvicorn in dev, prod & frozen
- Update all packages
- Update version
- Refactored csv handler to fix ruff errors
- Update translations
- Remove frontend trigger
- Update pipelines
- Remove GITHUB_REPO 403/panic error
- Rename backend to api-gateway
- Worflows writes version with double quotes
- Pre release v2.0.0

### Fixed

- Fix import files accidentally converted to .txt
- Fix metrics not properly loaded from engine
- Fix lint error in models
- Minor bugs & m2m hash in settings
- Progress bar did not end on 100%
- Uvicorn not loaded in frozen env
- Uvicorn lifespan not supported by django
- Incorrect python version in test pipeline
- Uploaded files got normalised x2 [LVD-318]
- Skipped_lines.csv gets removed when process
- Fix debug.log overwrites logs in debug
- Skipped_lines file not properly deleted
- Downloads streamed synchronously under ASGI
- Fix pipeline artifact location
