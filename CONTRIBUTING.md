# contributing

welcome to contribute to the prompt-buffer experiment project!

we welcome contributions from everyone. here are the guidelines we ask you to follow:

## development workflow

### 1. fork the repository

create your own fork of the repository:

```bash
# clone your fork
git clone https://github.com/<your-username>/prompt-buffer-experiment.git
cd prompt-buffer-experiment
```

### 2. create a branch

create a branch for your feature or bug fix:

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix-name
```

### 3. make your changes

follow the project structure and coding conventions:

- keep changes focused and atomic
- write clear, concise commit messages
- add tests for new functionality
- update documentation as needed

### 4. test your changes

run the test suite before submitting:

```bash
# run all tests
pytest

# optional: run linter
flake8 .
# or
pylint backend/
```

### 5. commit your changes

follow the commit message format:

```
type: brief description of change

 longer description if needed
```

types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`

### 6. push and create a pull request

```bash
# push to your fork
git push origin feature/your-feature-name

# create a pull request on github
```

## coding standards

### python style

- follow [pep 8](https://peps.python.org/pep-0008/) style guidelines
- use type hints where applicable
- keep functions focused and modular
- use meaningful variable and function names

### documentation

- add docstrings to all public functions and classes
- update this README when adding new features
- include usage examples where helpful

### testing

- write unit tests for new functionality
- aim for good test coverage
- test edge cases and error conditions

## reporting issues

when reporting issues, please include:

- a clear description of the problem
- steps to reproduce
- expected behavior
- actual behavior
- any relevant error messages or logs
- your environment (python version, os, dependencies)

## questions?

feel free to open an issue for any questions about contributing!

## code of conduct

be respectful and inclusive. we aim to create a welcoming environment for all contributors.
