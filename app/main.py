import sys
import os
import subprocess
import readline
from typing import Any


def main():
    HISTFILE = os.environ.get("HISTFILE")
    history_cmds = []
    appended_index = 0
    # ==========================================================
    # Pipe Function ( | )
    # ==========================================================
    def check_pipe(tokens):
        if "|" in tokens:
            return True
        return False
    
    def split_pipeline(tokens):
        pipeline = []
        current = []
        for token in tokens:
            if token == "|":
                if current:
                    pipeline.append(current)
                current = []
            else:
                current.append(token)
        if current:
            pipeline.append(current)
        return pipeline

    def run_pipeline(pipeline):
        prev_data = None
        prev_proc = None

        for i, cmd_tokens in enumerate(pipeline):
            is_last = (i == len(pipeline) - 1)
            cmd = cmd_tokens[0]

            if cmd in commands:
                if prev_proc is not None:
                    prev_proc.stdout.close()
                    prev_proc.wait()
                    prev_proc = None

                stdout, stderr = run_cmds(cmd_tokens)
                if stderr:
                    sys.stderr.write(stderr if stderr.endswith("\n") else stderr + "\n")
                if stdout and not stdout.endswith("\n"):
                    stdout += "\n"

                if is_last:
                    if stdout:
                        sys.stdout.write(stdout)
                    return "", ""
                prev_data = stdout
            else:
                popen_kwargs = {}

                if prev_data is not None:
                    popen_kwargs["stdin"] = subprocess.PIPE
                    popen_kwargs["text"] = True
                elif prev_proc is not None:
                    popen_kwargs["stdin"] = prev_proc.stdout

                if not is_last:
                    popen_kwargs["stdout"] = subprocess.PIPE

                p = subprocess.Popen(cmd_tokens, **popen_kwargs)

                if prev_proc is not None:
                    prev_proc.stdout.close()
                    prev_proc = None

                if prev_data is not None:
                    if is_last:
                        p.communicate(input=prev_data)
                    else:
                        p.stdin.write(prev_data)
                        p.stdin.close()
                    prev_data = None
                elif is_last:
                    p.communicate()

                if not is_last:
                    prev_proc = p

        return "", ""
        
    # ==========================================================
    # Helper: detect output redirection (>, 1>, 2>,>>)
    # ==========================================================
    def check_redirects(tokens):
        stdout_file = None
        stderr_file = None
        append = False
        cleaned_tokens = []

        i = 0
        while i < len(tokens):
            if tokens[i] in (">", "1>", ">>", "1>>") and i + 1 < len(tokens):
                if tokens[i] in (">>", "1>>"):
                    append = True
                stdout_file = tokens[i + 1]
                i += 2
            elif tokens[i] in ("2>", "2>>") and i + 1 < len(tokens):
                if tokens[i] == "2>>":
                    append = True
                stderr_file = tokens[i + 1]
                i += 2
            else:
                cleaned_tokens.append(tokens[i])
                i += 1

        return cleaned_tokens, stdout_file, stderr_file, append

    # ==========================================================
    # Helper: find executable in PATH
    # ==========================================================
    def find_executable(cmd, path_dirs):
        for directory in path_dirs:
            full_path = os.path.join(directory, cmd)
            if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                return full_path
        return None

    def find_executables_starts_with(path_dirs, prefix):
        executables = set()
        for directory in path_dirs:
            if os.path.isdir(directory):
                for item in os.listdir(directory):
                    if item.startswith(prefix):
                        full_path = os.path.join(directory, item)
                        if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                            executables.add(item)
        return executables

    # ==========================================================
    # Helper: shell-style tokenizer
    # Supports quotes and backslashes
    # ==========================================================
    def shell_split(line):
        tokens = []
        current_token = ""
        in_single_quotes = False
        in_double_quotes = False
        backslash = False

        for char in line:
            if not backslash:
                if char == "\\" and not in_single_quotes:
                    backslash = True
                elif char == "'" and not in_double_quotes:
                    in_single_quotes ^= True
                elif char == '"' and not in_single_quotes:
                    in_double_quotes ^= True
                elif char == " " and not in_single_quotes and not in_double_quotes:
                    if current_token:
                        tokens.append(current_token)
                        current_token = ""
                else:
                    current_token += char
            else:
                if in_double_quotes:
                    if char in ["\\", '"']:
                        current_token += char
                    else:
                        current_token += "\\" + char
                else:
                    current_token += char
                backslash = False

        if current_token:
            tokens.append(current_token)

        return tokens

    
    # ==========================================================
    # Built-in commands
    # ==========================================================
    def echo(*args, **kwargs):
        return " ".join(args), ""

    def exit_cmd(*args, **kwargs):
        if HISTFILE:
            history("-a",HISTFILE)
        sys.exit(0)

    def pwd_cmd(*args, **kwargs):
        return os.getcwd(), ""

    def cd_cmd(*args, **kwargs):
        if args:
            if args[0] == "~":
                os.chdir(os.path.expanduser("~"))
                return "", ""
            try:
                os.chdir(args[0])
                return "", ""
            except FileNotFoundError:
                return "", f"cd: {args[0]}: No such file or directory"
        else:
            os.chdir(os.path.expanduser("~"))
            return "", ""

    def type_cmd(*args, **kwargs):
        if args:
            cmd = args[0]
            if cmd in commands:
                return f"{cmd} is a shell builtin", ""
            elif kwargs.get("path"):
                dirs = kwargs["path"]
                if find_executable(cmd, dirs):
                    return f"{cmd} is {find_executable(cmd, dirs)}", ""
            return "", f"{cmd}: not found"
        else:
            return "", f"type: missing argument"

    def history(*args, **kwargs):
        nonlocal appended_index
        end=len(history_cmds)
        n = end
        if args:
            if args[0] == '-r':
                if not args[1]:
                    return "" , "history: Enter a valid file "
                hist_file = args[1]
                with open(hist_file, "r") as f:
                    lines_list = f.read().splitlines()
                    history_cmds.extend(lines_list)
                return "",""
            elif args[0] == '-w':
                if not args[1]:
                    return "" , "history: Enter a valid file "
                hist_file = args[1]
                with open(hist_file,"w") as f:
                    f.writelines(line + '\n' for line in history_cmds)
                return "",""
            elif args[0] == '-a':
                if not args[1]:
                    return "" , "history: Enter a valid file "
                hist_file = args[1]
                with open(hist_file,"a") as f:
                    f.writelines(line + '\n' for line in history_cmds[appended_index:])
                    appended_index = len(history_cmds)
                return "",""
            else:
                try:
                    n = int(args[0])
                except ValueError:
                    return "" , f"history: Enter a valid number"
        start = max(end - n,0)
        stdout = ""
        for i in range(start,end):
            stdout += f"{i+1} {history_cmds[i]}\n"
        return stdout,""

    # ==========================================================
    # External command execution
    # ==========================================================
    def run_exec(executable, *args, **kwargs):
        cmd = os.path.basename(executable)
        result = subprocess.run(
            [cmd] + list(args),
            executable=executable,
            capture_output=True,
            text=True,
        )
        return result.stdout, result.stderr

    # ==========================================================
    # Command dispatcher
    # ==========================================================
    def run_cmds(tokens):
        cmd, *raw_args = tokens

        path = os.environ.get("PATH", "")
        pos_args = []
        kw_args = {"path": path.split(os.pathsep)}

        executable = find_executable(cmd, kw_args["path"])

        for a in raw_args:
            if "=" in a:
                k, v = a.split("=", 1)
                kw_args[k] = v
            else:
                pos_args.append(a)

        if cmd in commands:
            return commands[cmd](*pos_args, **kw_args)
        elif executable:
            return run_exec(executable, *pos_args, **kw_args)
        else:
            return "", f"{cmd}: command not found"

    # ==========================================================
    # Built-in command registry
    # ==========================================================
    commands = {
        "echo": echo,
        "exit": exit_cmd,
        "type": type_cmd,
        "pwd": pwd_cmd,
        "cd": cd_cmd,
        "history": history
    }
    # ==========================================================
    # Read history before startup
    # ==========================================================

    if HISTFILE:
        history("-r",HISTFILE)
        appended_index = len(history_cmds)

    # ==========================================================
    # Helper: autocomplete built-in commands
    # ==========================================================
    def autocomplete_builtin(text, state):

        begidx = readline.get_begidx()

        if begidx == 0:
            if not text:
                return None
            path_dirs = os.environ.get("PATH", "").split(os.pathsep)

            exe_matches = set[Any]()
            for d in path_dirs:
                try:
                    for name in os.listdir(d):
                        if name.startswith(text):
                            full = os.path.join(d, name)
                            if os.path.isfile(full) and os.access(full, os.X_OK):
                                exe_matches.add(name)
                except FileNotFoundError:
                    continue

            builtin_matches = [c for c in commands if c.startswith(text)]

            candidates = sorted(set(builtin_matches) | exe_matches)

            if state == 0 and len(exe_matches) > 1:
                sys.stdout.write("\x07")
                sys.stdout.flush()

            if state < len(candidates):
                if len(candidates) == 1:
                    return candidates[state] + " "
                return candidates[state]
            return None
        else:
            dir_part = os.path.dirname(text)
            prefix = os.path.basename(text)
            search_dir = dir_part if dir_part else "."

            candidates = []
            try:
                for entry in os.listdir(search_dir):
                    if entry.startswith(prefix):
                        path = os.path.join(dir_part, entry) if dir_part else entry
                        if os.path.isdir(os.path.join(search_dir, entry)):
                            candidates.append(path + "/")
                        else:
                            candidates.append(path + " ")
            except (FileNotFoundError, PermissionError):
                pass

            candidates.sort()

            if state == 0 and len(candidates) > 1:
                sys.stdout.write("\x07")
                sys.stdout.flush()

            if state < len(candidates):
                return candidates[state]
            return None


    # ==========================================================
    # Install readline completer and main REPL loop
    # ==========================================================

    # Set the custom completer function
    readline.set_completer(autocomplete_builtin)
    # On most Linux systems:
    readline.parse_and_bind("tab: complete")
    # On macOS (which uses libedit):
    if "libedit" in readline.__doc__:
        readline.parse_and_bind("bind ^I rl_complete")

    # Change word delimiters to allow completion on words with spaces
    readline.set_completer_delims(" \t\n;")

    # Register completer and display hook to show PATH executables on double-TAB
    def _display_matches(substitution, matches, longest_match_length):
        begidx = readline.get_begidx()
        buf = readline.get_line_buffer()

        if begidx == 0:
            path_dirs = os.environ.get("PATH", "").split(os.pathsep)
            exe_matches = []
            for m in matches:
                for d in path_dirs:
                    full = os.path.join(d, m)
                    if os.path.isfile(full) and os.access(full, os.X_OK):
                        exe_matches.append(m)
                        break
            display = sorted(set(exe_matches))
        else:
            display = sorted(set(m.rstrip(" ") for m in matches))

        if display:
            sys.stdout.write("\n")
            sys.stdout.write("  ".join(display) + "\n")
            sys.stdout.write("$ " + buf)
            sys.stdout.flush()

    try:
        readline.set_completion_display_matches_hook(_display_matches)
    except Exception:
        pass

    while True:
        try:
            line = input("$ ")
        except (KeyboardInterrupt, EOFError):
            sys.stdout.write("\n")
            break
        history_cmds.append(line)
        tokens = shell_split(line.strip())
        stdout_file = None
        stderr_file = None
        append = None
        if not tokens:
                continue

        if check_pipe(tokens):
            pipeline = split_pipeline(tokens)
            stdout, stderr = run_pipeline(pipeline)
        else:
            tokens, stdout_file, stderr_file, append = check_redirects(tokens)

            if stdout_file:
                open(stdout_file, "a").close()

            if stderr_file:
                open(stderr_file, "a").close()

            stdout, stderr = run_cmds(tokens)

        if stdout and stdout[-1] != "\n":
            stdout += "\n"
        if stderr and stderr[-1] != "\n":
            stderr += "\n"

        # Handle stdout
        if stdout:
            if stdout_file:
                if append:
                    with open(stdout_file, "a") as f:
                        f.write(stdout)
                else:
                    with open(stdout_file, "w") as f:
                        f.write(stdout)
            else:
                sys.stdout.write(stdout)

        # Handle stderr
        if stderr:
            if stderr_file:
                if append:
                    with open(stderr_file, "a") as f:
                        f.write(stderr)
                else:
                    with open(stderr_file, "w") as f:
                        f.write(stderr)
            else:
                sys.stderr.write(stderr)


if __name__ == "__main__":
    main()
