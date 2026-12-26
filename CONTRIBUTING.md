# Contributing to OpenBench AI

Thank you for contributing to OpenBench AI!

## Principles
1. **Scientific Integrity:** Never fabricate scores, benchmarks, or test results. Clearly label sample/demo runs.
2. **Reproducibility:** Record exact model/dataset revisions, versions, seeds, and metric definitions.
3. **Security First:** Treat external model repos and datasets as untrusted. Never enable `trust_remote_code=True` by default and never commit secrets.

## Workflow
1. Fork `https://github.com/ghouseahmed226-debug/OPEN-BENCH`
2. Create a feature branch (`git checkout -b feat/my-feature`)
3. Add or update unit/integration tests
4. Run `python -m pytest -v tests/`
5. Open a Pull Request describing your change and verification steps
