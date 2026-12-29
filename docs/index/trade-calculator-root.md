# trade-calculator: root folder

<!-- wiki-index:start -->
Back to the [[doc/index/trade-calculator|repo map]].

## files

- `.env.example` -- Defines database path, scraper root, directory paths, printer model, and eBay shipping configuration variables.
- `.gitignore` -- Excludes Python caches, virtual environments, SQLite databases, logs, photos, exports, labels, data files, instances, queue, and task domains.
- `CLAUDE.md` -- It instructs to never expose private routes, never write inventory data, and run tests with pytest.
- `Dockerfile` -- It defines a Python 3.12 container that installs requirements, sets a database path, exposes port 8080, and runs uvicorn.
- `LICENSE` -- It grants MIT license rights to use, copy, modify, merge, publish, distribute, sublicense, and sell the software.
- `README.md` -- A web app for negotiating miniatures trades in real time via WebSocket, with a Warhammer catalog import and private/public deployment modes.
- `fly.toml` -- Configures a Fly.io app named trade-calculator with database mount, HTTP service on port 8080, and 1 shared CPU with 256MB memory.
- `pytest.ini` -- pytest.ini configures testpaths to tests and pythonpath to the current directory.
- `register.js` -- It is an empty module export with comments stating it is a no-op plugin with no task sources.
- `requirements.txt` -- Lists Python package dependencies with minimum version constraints for a web application project.
- `run.sh` -- It runs a Python uvicorn server on port 7462 or 7463 with a private or public database.
- `start.bat` -- It configures host 127.0.0.1 and port 8000, opens that URL in a browser, and launches the uvicorn server using Python.
<!-- wiki-index:end -->
