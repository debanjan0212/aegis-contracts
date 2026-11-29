# Contributing

1. Branch from `main`: `feature/<what>` or `fix/<what>`. `main` only changes through a pull request.
2. `make install`, `npm ci`, make your change, `make schemas`, `make check`.
3. A change to a shape follows "Change a shape" in the README. If an old message stops loading, it is a breaking change.
4. Open the pull request. The `ci` and `security` checks must be green.

No secrets, real email addresses or real tokens in the repository, in tests either. Tests make their own keys when they run.
