# HTML File Validator

A simple command-line Python program that checks an HTML file against the rules in the assignment. It validates tag nesting with a stack and reports the first error with its line number.

## Run

```bash
python3 main.py test_files/valid_document.html
```

Pass one `.html` file path as the command-line argument. For example, to check a file with mismatched closing tags:

```bash
python3 main.py test_files/mismatched_closing_tag.html
```

## Method

The program reads the source as UTF-8, tokenizes text, tags, comments, and the doctype, then validates the document structure and matching tags with a last-in, first-out stack.
