# Releasing to PyPI

Publishing is done by GitHub Actions (`.github/workflows/release.yml`) with **trusted
publishing**: PyPI trusts this repository's workflow, so no API token is created or stored.

**Publishing makes the code public**: the package on PyPI contains the full source, even
while the GitHub repository is private.

## One-time setup (the owner, in a browser; ~10 minutes)

1. Accounts with 2-factor authentication on https://pypi.org and https://test.pypi.org.
2. On each site: *Your account → Publishing → Add a new pending publisher*:
   - PyPI project name: `turkic-mwe`
   - Owner: `Hajorda`, Repository: `turkic-mwe`
   - Workflow name: `release.yml`
   - Environment: `pypi` (on test.pypi.org: `testpypi`)
   A *pending* publisher reserves the name until the first upload creates the project.
3. On GitHub: *repo Settings → Environments*: create `pypi` and `testpypi`. For `pypi`,
   add yourself as a required reviewer, so every real release waits for your click.

## Each release

1. Make sure `main` is green in CI.
2. Set the version in `src/turkic_mwe/_version.py` (e.g. `0.1.0`) and in `CITATION.cff`;
   move the CHANGELOG's *Unreleased* entries under `## [0.1.0] - <date>`. Commit.
3. Optional dry run: *Actions → release → Run workflow* (target `testpypi`), then
   `pip install -i https://test.pypi.org/simple/ turkic-mwe` in a clean environment.
4. Tag and push: `git tag v0.1.0 && git push origin v0.1.0`.
   The workflow checks that the tag equals the package version, runs the tests, builds,
   installs the wheel in a clean environment, then waits for your approval (environment
   `pypi`) and publishes.
5. Check https://pypi.org/project/turkic-mwe/ and `pip install turkic-mwe`.
6. Set `_version.py` to the next dev version (e.g. `0.1.1.dev0`).

A version can never be uploaded twice; if something is wrong, fix it and release
`0.1.1` (a broken version can be *yanked* on PyPI, which hides it from new installs).
