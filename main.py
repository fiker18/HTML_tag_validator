import sys

VOID_TAGS = {"br", "hr", "img", "meta", "link", "input"}
STRUCTURAL = {"html", "head", "body"}

BEFORE_DOCTYPE = 0
BEFORE_HTML = 1
IN_HTML = 2       
HEAD_DONE = 3      
BODY_DONE = 4      
AFTER_HTML = 5

class Stack:
    def __init__(self):
        self.items = []
    def push(self, item, line):
        self.items.append((item, line))
    def pop(self):
        return self.items.pop()
    def peek(self):
        return self.items[-1]
    def size(self):
        return len(self.items)
    def is_empty(self):
        if len(self.items) == 0:
            return True
        else:
            return False

def read_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        print(f"Error: {path} is not valid UTF-8")
        sys.exit(1)
    except OSError:
        print(f"Error: cannot open {path}")
        sys.exit(1)

def tokenize(src):
    tokens = []
    i = 0
    n = len(src)
    line = 1

    while i < n:
        ch = src[i]

        # checks texts
        if ch != "<":
            start = i
            start_line = line
            while i < n and src[i] != "<":
                if src[i] == "\n":
                    line += 1
                i += 1
            tokens.append(("TEXT", src[start:i], start_line))
            continue

        tag_line = line

        # checks comments
        if src.startswith("<!--", i):
            i += 4
            while i < n and not src.startswith("-->", i):
                if src[i] == "\n":
                    line += 1
                i += 1
            if i >= n:
                return tokens, (tag_line, "Unterminated comment")
            i += 3
            tokens.append(("COMMENT", "", tag_line))
            continue

        # checks DOCTYPE 
        if src[i:i + 9].lower() == "<!doctype":
            i += 9
            start = i
            while i < n and src[i] != ">":
                if src[i] == "\n":
                    line += 1
                i += 1
            if i >= n:
                return tokens, (tag_line, "Unterminated doctype")
            content = src[start:i].strip().lower()
            i += 1
            if content != "html":
                return tokens, (tag_line, "Invalid doctype, expected <!DOCTYPE html>")
            tokens.append(("DOCTYPE", "html", tag_line))
            continue

        # checks closing tag
        if i + 1 < n and src[i + 1] == "/":
            i += 2
            start = i
            while i < n and src[i].isalnum():
                i += 1
            name = src[start:i]
            while i < n and src[i] in " \t\r\n":
                if src[i] == "\n":
                    line += 1
                i += 1
            if name == "" or i >= n or src[i] != ">":
                return tokens, (tag_line, "Malformed closing tag")
            i += 1
            tokens.append(("CLOSE_TAG", name.lower(), tag_line))
            continue

        # checks opening tag
        i += 1  
        if i >= n or not src[i].isalpha():
            return tokens, (tag_line, "Stray '<' in text, use &lt; instead")

        start = i
        while i < n and src[i].isalnum():
            i += 1
        name = src[start:i]

        self_closing = False
        quote = None

        while True:
            if i >= n:
                if quote is not None:
                    return tokens, (tag_line, "Unclosed quote in tag")
                return tokens, (tag_line, f"Unterminated tag <{name.lower()}")

            c = src[i]
            if c == "\n":
                line += 1

            if quote is not None:
                if c == quote:
                    quote = None
            elif c == '"' or c == "'":
                quote = c
            elif c == "<":
                return tokens, (tag_line, f"Unterminated tag <{name.lower()}")
            elif c == "/" and i + 1 < n and src[i + 1] == ">":
                self_closing = True
                i += 1
                break
            elif c == ">":
                break
            i += 1

        i += 1  
        kind = "SELF_CLOSING" if self_closing else "OPEN_TAG"
        tokens.append((kind, name.lower(), tag_line))

    return tokens, None

def parse_html_tag(tokens, check_end=True):
    stack = Stack()
    state = BEFORE_DOCTYPE

    for kind, value, line in tokens:

        if kind == "COMMENT":
            continue

        if kind == "TEXT":
            if value.strip() == "":
                continue
            leading = value[:len(value) - len(value.lstrip())]
            text_line = line + leading.count("\n")
            if stack.is_empty() or stack.peek()[0] in ("html", "head"):
                return (text_line, "Text is not allowed here")
            continue

        if kind == "DOCTYPE":
            if state != BEFORE_DOCTYPE:
                return (line, "Duplicate or misplaced <!DOCTYPE html>")
            state = BEFORE_HTML
            continue

        if kind in ("OPEN_TAG", "SELF_CLOSING"):
            name = value

            if state == BEFORE_DOCTYPE:
                return (line, f"Missing <!DOCTYPE html> before <{name}>")

            if state == BEFORE_HTML:
                if name != "html":
                    return (line, f"Expected <html>, found <{name}>")
                if kind == "SELF_CLOSING":
                    return (line, "<html> cannot be self-closing")
                stack.push("html", line)
                state = IN_HTML
                continue

            if state == AFTER_HTML:
                return (line, f"Content <{name}> after </html>")

            if name in STRUCTURAL and stack.size() != 1:
                return (line, f"<{name}> in wrong position")

            if stack.size() == 1:
                if state == IN_HTML:
                    expected = "head"
                elif state == HEAD_DONE:
                    expected = "body"
                else:
                    expected = None
                if expected is None:
                    return (line, f"<html> can only contain <head> and <body>, found <{name}>")
                if name != expected:
                    return (line, f"Expected <{expected}>, found <{name}>")

            if name in VOID_TAGS:
                continue
            if kind == "SELF_CLOSING":
                return (line, f"<{name}/> is not a void element")

            stack.push(name, line)
            continue

        if kind == "CLOSE_TAG":
            name = value

            if name in VOID_TAGS:
                return (line, f"Void element <{name}> must not have a closing tag")
            if stack.is_empty():
                return (line, f"Unexpected </{name}>")

            top_name, top_line = stack.peek()
            if top_name != name:
                return (line, f"Expected </{top_name}>, found </{name}>")
            stack.pop()

            if stack.size() == 1:
                if name == "head":
                    state = HEAD_DONE
                elif name == "body":
                    state = BODY_DONE
            elif stack.is_empty() and name == "html":
                if state != BODY_DONE:
                    return (line, "<html> must contain <head> then <body>")
                state = AFTER_HTML

    if check_end:
        if state == BEFORE_DOCTYPE:
            return (1, "Missing <!DOCTYPE html>")
        if state == BEFORE_HTML:
            return (1, "Missing <html> root")
        if not stack.is_empty():
            top_name, top_line = stack.peek()
            return (top_line, f"Unclosed <{top_name}>")

    return None

def main():
    if len(sys.argv) != 2:
        print("Usage: python main.py <file.html>")
        sys.exit(1)

    src = read_file(sys.argv[1])

    tokens, token_error = tokenize(src)

    error = parse_html_tag(tokens, check_end=(token_error is None))

    if error is None:
        error = token_error

    if error is None:
        print("Valid HTML under the assignment rules")
    else:
        line, message = error
        print(f"Line {line}: {message}")

main()