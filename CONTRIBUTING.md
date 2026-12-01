# Contributing

Thank you for helping. This is a small personal project, so replies may take a while.

1. Read [docs/architecture.md](docs/architecture.md) and [docs/rights-and-provenance.md](docs/rights-and-provenance.md) first.
2. Open an issue describing the problem and how you will know it is fixed.
3. Fork the repository, work on a branch and open a pull request. The maintainer merges.
4. Run `tests\RUN_TESTS.bat` and paste the summary line into the pull request.
5. Run `python tools/privacy_check.py --history` before pushing. To have Git run it for you on every push: `git config core.hooksPath .githooks`.
6. Update the documents that your change affects. Do not describe anything as verified unless you ran it.

Never commit `.blend` files, face measurements of a real person, face scans, or photos of a person.

By contributing you agree that your code is released under the [MIT licence](LICENSE) and anything else under [CC BY-NC 4.0](LICENSE-MODEL.md), as for the rest of the project.
