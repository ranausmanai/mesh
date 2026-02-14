# Contributing to Mesh

Thank you for your interest in contributing to Mesh! This document provides guidelines for contributing.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/yourusername/mesh.git`
3. Install dependencies: `pip install -r requirements.txt`
4. Run tests: `cd tests && python3 run_tests.py`

## Development Setup

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install in development mode
pip install -e .

# Run tests
python3 -m pytest tests/
```

## How to Contribute

### Reporting Bugs

- Check if the bug has already been reported
- Include Python version and OS
- Provide steps to reproduce
- Include error messages and stack traces

### Suggesting Features

- Open an issue with the "feature" label
- Describe the use case
- Explain why existing solutions don't work

### Pull Requests

1. Create a new branch: `git checkout -b feature/my-feature`
2. Make your changes
3. Add tests for new functionality
4. Ensure all tests pass
5. Update documentation
6. Submit pull request

## Code Style

- Follow PEP 8
- Use type hints
- Add docstrings for public functions
- Keep functions focused and small

## Testing

- All new code must have tests
- Maintain >90% code coverage
- Run full test suite before submitting PR

## Commit Messages

- Use present tense: "Add feature" not "Added feature"
- Use imperative mood: "Move cursor to..." not "Moves cursor to..."
- Limit first line to 72 characters
- Reference issues and PRs where appropriate

## Questions?

- Join our [Discord](https://discord.gg/mesh)
- Open a [GitHub Discussion](https://github.com/yourusername/mesh/discussions)

## Code of Conduct

Be respectful, constructive, and inclusive. Harassment or discriminatory behavior will not be tolerated.

Thank you for contributing!
