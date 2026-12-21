# Explore a code path

The view is for people who are new to a project. A request comes in through an entry point. The view follows it one step at a time to the data it reads, the output it produces and the tests that reach it. It uses the same graph as research ([What depends on this?](../README.md#what-depends-on-this)), and research never opens the view.

```sh
python3 skills/shinobi/scripts/explore.py entries                  # entry points, or: entries NAME
python3 skills/shinobi/scripts/explore.py outline NODE [--back]    # a path as indented text
python3 skills/shinobi/scripts/explore.py serve                    # the same in a browser
```

Run the commands from the root of the repository, or add `--repo ROOT` once for each repository. NODE is `path::name`, a path or a name, as for `graph`. `serve` prints an address on 127.0.0.1 and keeps running until Ctrl-C. When you install the skill, the scripts are in `~/.claude/skills/shinobi/scripts/`.

## Walkthrough: what happens when I request a run retrospective?

The [run log](../tests/fixtures/retro) is an invented project. `python -m runlog.cli --home FOLDER retro ID` prints what one recorded run did. `make explore-example` copies it into a temporary Git repository and serves the view. `make explore-example ARGS=entries` and `ARGS="outline retro_command"` print the text instead.

**1. Find the entry point.** `entries` puts the command handlers first:

```text
runlog/cli.py::retro_command · handles the `retro` command (`set_defaults(func=...)`)
runlog/cli.py · runs when Python starts this file as a script
runlog/cli.py::main · a function named main; called when Python starts cli.py as a script
```

`main` does not call the handler by name: it runs `args.func(args)`. The outline of `main` shows this line as an unresolved call. The handler is found through the line where the parser registers it.

**2. Follow the handler.** `outline retro_command` lists what each step uses, the lines of each link, and what each step does:

```text
1. runlog/cli.py::retro_command · defined at runlog/cli.py:9-14
   Produces output: prints (`print`) at runlog/cli.py:13
   Entry point: handles the `retro` command (`set_defaults(func=...)`) at runlog/cli.py:23
   The code says: “Print the retrospective of one run.”
  2. runlog/cli.py::retro_command calls runlog/store.py::load_run · runlog/cli.py:11, runlog/cli.py:6 · direct
     Reads data: opens a file to read at runlog/store.py:8
  3. runlog/cli.py::retro_command calls runlog/retro.py::render · runlog/cli.py:12, runlog/cli.py:5 · direct
     The code says: “The lines that the retro command prints.”
```

The path crosses from `cli.py` into `store.py` and `retro.py`. A link names two places: the line where the code uses the name, then the import that brings the name in.

- **Data source:** `load_run` opens the run file at `store.py:8`.
- **Result:** `render` builds the lines, and the handler prints them at `cli.py:13`.
- **Cycle:** `ordered` and `after` call each other. The outline prints the second visit with `↺` and a cycle note, and stops there.

**3. Find the tests.** The end of the outline has two lists, and neither proves that a test runs a step:

```text
- tests/test_retro.py::Retro.test_retro_prints_steps_in_order reaches step 1, runlog/cli.py::retro_command
- tests/test_cli.py:13 in tests/test_cli.py::CommandLine.test_retro_from_the_command_line: done = subprocess.run([...], "retro", "7"], ...)
```

The first test calls the handler, so it has a static path. The second runs the command line in a subprocess, so no link reaches the handler. The view finds it only as a text mention of `"retro"`.

**4. The same path in the browser.** Open the address that `serve` printed:

1. Choose `retro_command` among the entry points, or search for any name.
2. Press **Follow →** next to `load_run`. The path above the step grows by one. A file, a class or a Terraform module also lists what it **Contains**.
3. Press `runlog/store.py:8` to see the lines with the `open` call marked.
4. **Back** returns to the handler. **Show as text** prints the path that you followed.

Edit a file of the repository and use the page again. Its next answer says that the files changed, disables every control and asks you to **Refresh**. A refresh starts a new path, because the links of the old one may be gone.

## What the view says and how far to trust it

- **Roles come from the source.** Reading and writing are taken from the step's own lines. An entry point is often named elsewhere, such as at the line that registers a handler. Each role names its line, except for a Terraform root module, which has none.
  - Entry point: a `__main__` block, what that block calls, a handler given to argparse's `set_defaults` as `func`, `handler`, `callback`, `command`, `cmd` or `action`, a function named `main` (inferred, by its name only), a Terraform folder that no module call uses.
  - Reads data: `open` to read, `json.load`, `input`, `os.getenv`, standard input, a Terraform `data` block.
  - Produces output: `print`, `open` to write, `json.dump`, standard output or error, a Terraform `output` block.
  - `.read_text` and `.write_text` on an object of unknown type count as inferred. Other libraries, such as a database client or an HTTP call, get no role. A step without a role can still read or write.
- **Direct or inferred.** Each link says which. A link after an inferred step says so too. Open ends are listed at their step, and no path goes through them.
- **Tests.** "Tests with a static path" walks backwards from the step through the graph. A test may take another branch than the one you follow, and the graph cannot tell. "Text mentions" are lines of test files that name the step or its command. The search for static paths goes 8 links back and says when it stopped there. A test file that the credential rules refuse is in neither list.
- **Current or not.** The view reads every tracked Python and Terraform file once, at the start and at each Refresh. That takes somewhat longer than one `graph` question, because the view also reads the Python code for roles and compares the files with the commit. Before every answer, the page checks HEAD, the list of tracked files and the size and time of each file read. A change sends the page to "out of date". The outline prints the time it read the files, the commit of each repository, and how many of the files read differ from that commit, unless the repository uses object IDs other than SHA-1.
- **Coverage.** The header counts the files that the view did not read: those that the rules for private files refused, untracked files and other kinds of file. It names the files that no reader supports and those that could not be parsed. The graph's [limits](integration.md#dependency-graph) apply too.

## Safety

- **Same rules as `read`.** The view reads only Git-tracked files and refuses private paths, likely credentials, symlinks and files over 2 MiB. An open end that may name a file that it did not open is hidden, as in `graph`, but a line of a file that it read can mention one. Ignored and untracked files stay out.
- **No code runs.** The view parses the code and never imports or runs it. Git runs with the repository's fsmonitor hook switched off. Nothing is written to disk.
- **Local only.** The server listens on 127.0.0.1 only and needs no network or hosted service. The address holds a random key, and the server checks the `Host` header.
- **The page treats the code as text.** A strict content policy lets the page load only its own script and style. Text from the repository is shown as text and never as markup. Anyone who has the address can read the code that the view shows, so share it with nobody, and stop the server when you are done.
