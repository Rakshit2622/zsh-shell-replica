# ZSH Shell Replica

A custom shell implementation written in Python that replicates core ZSH/POSIX shell functionality from scratch.

## Features

- **Built-in Commands**: `echo`, `cd`, `pwd`, `type`, `exit`, `history`
- **Pipe Support**: Chain commands with `|` (e.g., `ls | grep .py | sort`)
- **Output Redirection**: `>`, `>>`, `1>`, `1>>`, `2>`, `2>>` for stdout/stderr
- **Shell Tokenizer**: Handles single quotes, double quotes, and backslash escaping
- **Tab Autocomplete**: Completes built-in commands, PATH executables, and file/directory paths
- **Command History**: Persistent history with `HISTFILE` support (`-r`, `-w`, `-a` flags)
- **External Command Execution**: Runs any executable found in `PATH`

## Getting Started

### Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) (Python package manager)

### Run

```sh
./your_program.sh
```

Or directly:

```sh
uv run python -m app.main
```

### Usage

```
$ echo hello world
hello world
$ pwd
/Users/you/zsh-shell-replica
$ type echo
echo is a shell builtin
$ ls | grep .py
main.py
$ echo hello > output.txt
$ history 3
1 echo hello world
2 pwd
3 type echo
$ exit
```

## Project Structure

```
├── app/
│   ├── __init__.py
│   └── main.py          # Shell implementation
├── pyproject.toml
├── your_program.sh      # Entry point script
└── README.md
```

## How It Works

The shell runs a REPL (Read-Eval-Print Loop) that:

1. **Reads** input with `readline` (providing tab completion and line editing)
2. **Tokenizes** the input using a custom parser that handles quoting and escaping
3. **Routes** commands to built-in handlers or external executables
4. **Handles** pipes by chaining subprocesses and built-in commands
5. **Redirects** stdout/stderr to files when operators like `>` or `2>` are used
