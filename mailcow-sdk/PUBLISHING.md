# Publishing `mailcow-sdk` to PyPI

Release procedure for the SDK. Assumes the package lives in this `mailcow-sdk/`
sub-directory and the repository root already has a `git` history.

---

## 1. One-time setup

### 1.1. Configure Trusted Publisher (recommended)

Use PyPI's [Trusted Publishers](https://docs.pypi.org/trusted-publishers/) feature so the
GitHub Actions workflow can publish without long-lived API tokens.

1. Log in to <https://pypi.org/> and go to **Your projects → mailcow-sdk → Publishing** (or
   create a pending project under **Your account → Publishing** if the project does not
   exist yet).
2. Add a new **GitHub** publisher with:
   - **Owner:** `mauriciobenjamin700`
   - **Repository:** `mailcow-dockerized-learning`
   - **Workflow name:** `publish.yml`
   - **Environment:** `pypi`
3. Repeat on <https://test.pypi.org/> with environment `testpypi`.

### 1.2. Create GitHub environments

In the GitHub repo, go to **Settings → Environments** and create:

- `pypi` (no protection rules required, but adding required reviewers is a good idea).
- `testpypi` (for the manual `workflow_dispatch` runs).

---

## 2. Release checklist

For every release:

1. **Bump version** in two places (must match):
   - `mailcow-sdk/src/mailcow_sdk/__init__.py` → `__version__`
   - `mailcow-sdk/pyproject.toml` → `[project] version`
2. **Update `CHANGELOG.md`** — move entries from `[Unreleased]` to a new
   `[X.Y.Z] - YYYY-MM-DD` block and refresh the compare links at the bottom.
3. **Run the full validation locally**:
   ```bash
   cd mailcow-sdk
   .venv/bin/pip install -e ".[dev]"
   .venv/bin/ruff check src tests
   .venv/bin/ruff format --check src tests
   .venv/bin/mypy src
   .venv/bin/pytest -v
   ```
4. **Build the distribution**:
   ```bash
   rm -rf dist build *.egg-info
   .venv/bin/python -m build
   .venv/bin/twine check dist/*
   ```
5. **(Optional) Smoke-test on TestPyPI**:
   ```bash
   # Manually trigger the publish.yml workflow with workflow_dispatch.
   # Or upload locally:
   .venv/bin/twine upload --repository testpypi dist/*
   pip install --index-url https://test.pypi.org/simple/ mailcow-sdk
   ```
6. **Commit, tag and push**:
   ```bash
   git add mailcow-sdk/
   git commit -m "release(mailcow-sdk): vX.Y.Z"
   git tag mailcow-sdk-vX.Y.Z
   git push origin main --tags
   ```
7. **Watch the workflow** at GitHub → Actions → `Publish to PyPI`.
   The tag push triggers the `publish-pypi` job automatically.
8. **Verify**: `pip install --upgrade mailcow-sdk` and check `mailcow_sdk.__version__`.

---

## 3. Manual fallback (no Trusted Publisher)

If Trusted Publisher is not yet set up:

```bash
cd mailcow-sdk
rm -rf dist build *.egg-info
python -m build
twine check dist/*
twine upload dist/*          # prompts for username (use __token__) and PyPI token
```

Generate the token at <https://pypi.org/manage/account/token/> with **upload** scope
limited to the `mailcow-sdk` project.

---

## 4. Versioning policy

Follows [Semantic Versioning 2.0](https://semver.org/):

- **MAJOR** — incompatible API changes (signature changes, removed exports).
- **MINOR** — backwards-compatible features (new endpoints, new methods).
- **PATCH** — backwards-compatible fixes (bug fixes, doc-only changes).

While the package is `0.x.y` the API surface is allowed to break between minor
versions, but each break must be called out in `CHANGELOG.md` under
`### Breaking`.

---

## 5. Common gotchas

- **`twine check` fails on README rendering** — PyPI uses CommonMark; avoid GitHub-only
  features in `README.md` (e.g. callouts, custom HTML).
- **`py.typed` missing in the wheel** — verify with:
  ```bash
  python -m zipfile -l dist/mailcow_sdk-*.whl | grep py.typed
  ```
  The wheel must contain `mailcow_sdk/py.typed`.
- **Version mismatch between `__init__.py` and `pyproject.toml`** — CI will not catch
  this. Always grep both before tagging.
- **Tag without matching version** — the `publish.yml` workflow trusts the tag; if the
  tag is `mailcow-sdk-v0.2.0` but the wheel contains `0.1.0`, PyPI will reject the upload
  (or worse, publish the wrong file). Bump first, tag second.
