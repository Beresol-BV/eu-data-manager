# Contributing

Corrections are welcome, most of all when the portal changes and a file here no longer matches it.

- Say what you observed and when: the URL or command, the date, and what came back.
- Reference files are written in our own words from the portal's documentation. Do not paste its text.
- No credentials, tokens or personal data in issues, commits or tests. Tests never call the network.
- `python -m unittest discover -s tests -v` must pass on Python 3.10 and 3.13.
- A command that changes the portal stays a dry run unless `--apply` is given.
