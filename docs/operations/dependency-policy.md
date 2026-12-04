# Dependency policy

Rules for adding or changing any Python or npm package. They exist because
AI assistants sometimes suggest package names that do not exist or that an
attacker has registered to match (slopsquatting), and because a dependency
runs with the same access as our own code.

## Before adding a package

- [ ] The exact name exists on PyPI / npm and is the project you meant. Take
      the name from the project's official documentation or repository, never
      from an AI answer or a search snippet alone.
- [ ] It is older than 90 days, has more than one release, and its repository
      is active (recent commits, issues answered).
- [ ] Downloads and maintainers look right: widely used, known maintainers,
      no recent unexplained ownership change.
- [ ] You need it: stdlib or an existing dependency does not already cover it.

## How to add it

- Add it to the spec file (`backend/requirements.txt`,
  `backend/requirements-dev.txt` or `frontend/package.json`) and regenerate the
  lock with the commands in `CLAUDE.md` ("Python runtime & dependency lock").
  Never `pip install` or `npm install <pkg>` ad hoc and commit the result
  without the lock.
- One lock-changing task at a time: the lock files and `package.json` are a
  parallel-session hotspot.
- Commit the spec and the lock together; the `backend-lock` CI job fails when
  they disagree.

## Automated checks

`.github/workflows/security.yml` runs on every push to `main`, every pull
request and weekly (Monday):

- `pip-audit`: audits `backend/requirements.lock` and
  `backend/requirements-dev.lock`.
- `npm-audit`: `npm audit` on `frontend/package-lock.json` (shipped
  dependencies at high, everything at critical).
- `gitleaks`: scans the full git history for committed secrets.

Dependabot (`.github/dependabot.yml`) opens weekly pull requests for npm and
GitHub Actions only; it cannot regenerate the hashed Python lock, so Python
bumps are done by hand, prompted by `pip-audit`.

## Related

- [[Secrets and security]] · [[Testing]]
