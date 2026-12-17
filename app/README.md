# Maestro app

Give work to Claude Code or Codex in your own words, and get it back as an acceptance sheet: each criterion, and the
proof that it is met.

Other coding apps give you a conversation, and the result is the model's own sentence that it is done. In this app, a
criterion is met only when the app itself ran its command or opened its page on the code as it is now and that passed,
or when you looked and said so. A change to the code makes both old again. A second model may raise doubts, but it never
marks anything as met.

## Run it

You need Python 3.9 or later, and Claude Code or Codex on this computer. Proofs that open a page also need Google Chrome,
Edge, Brave, or Chromium. The app shows whether each program is there and signed in, by the program's own status command,
which costs nothing. **Install** and **Sign in** open a Terminal window with the program's official installer or its own
sign-in, so the app never sees a password or a token.

```bash
python3 maestro/app                      # opens it in your browser
python3 maestro/app --port 4400 --no-browser
python3 maestro/app/desktop/build.py     # makes Maestro.app in ~/Applications (macOS 14 or later)
```

The Mac app holds only the window, the menus, and the Dock. The page and the engine stay in this repository, so
`git pull` updates them; when the window itself is older than the repository, the app offers to rebuild it. On other
systems, open the page and install it from the browser as an app. The engine needs macOS or Linux.

The engine listens on this computer only, and answers only the page that holds its key. The key is in
`~/.config/maestro/`, with the app's records of projects and tasks (`MAESTRO_APP_HOME` moves them).

## How a task goes

```text
your words > the agent's plan, as criteria > you agree > it writes > the app proves each criterion > you look > accepted
                                                                ^------ what fails goes back, twice at most
```

- **Talk.** A greeting or a question gets an answer, not a sheet. What you say next may be work: then it gets a sheet,
  and those words become the task's own.
- **Projects.** Each project is a folder with a Maestro template and an optional domain (`domains/`: banking,
  e-commerce, booking). Its rules go into every plan, and the dialog that picks it shows all of them.
- **Proof.** A command criterion is run by the app, with its exit code and output kept. A page criterion is opened at
  three widths, with screenshots taken before and after the work. What needs your eye waits for you.
- **Your notes.** When you mark a criterion as not met and say why, the next plans in that project are told.
- **Several tasks, one folder.** One task writes at a time; the others wait in line and begin by themselves. The app
  keeps the folder before and after each writing turn, so each task shows, takes back, and commits only its own lines.
  A file where two tasks changed the same lines is marked, and left out of the commit unless you tick it.
- **The record.** An accepted task can be saved as one HTML file with its criteria, proofs, and screenshots, to send
  to someone who does not use the app.

The app never pushes, and commits only what you tick, after you accept.

## Limits

- One writer per folder at a time. A whole-folder proof becomes old when another task changes anything.
- The engine uses `fcntl` and process groups, so it does not run on Windows.
- The app uses each tool's own command line with your own sign-in, under each tool's terms. Shipping it to others as a
  product is a separate question of those terms.

## Tests

```bash
python3 -m unittest discover -q -s maestro/app/tests
```

The tests run small stand-ins for Claude and Codex (`tests/stubs/`), never the real tools, so they cost no usage.
A test that needs a browser, IPv6, or macOS skips itself where there is none. `platform/scripts/repo-check.py` runs
them too.

## Design notes

What we took from the apps of 2026: projects and their tasks in a sidebar, the work in the middle, its details on the
right, one box to write in, and ⌘K for everything ([Grok Build agents window](https://docs.grok.com/build/agents-window/agent/agents-window),
[ChatGPT desktop with Codex](https://learn.chatgpt.com/docs/app), [Claude Desktop, Code tab](https://code.claude.com/docs/en/desktop)).
Lists of what needs you, and Claude and Codex side by side, are common in those apps and in others, so they are not
what makes this one different.

What we did differently, and why:

- **The sheet, not the chat.** The criteria and their proofs are the page; the agent's talk is one tab of it.
- **The app proves, models only doubt.** In one study, a second model's review lifted the bugs found from 42.7% to
  56.7% when combined, but 9.4% of its findings were false alarms from its own bias
  ([arXiv 2610.01471](https://arxiv.org/html/2610.01471v1)); in another, Codex reviewing Claude's work caused 13
  regressions for 3 fixes ([arXiv 2607.21656](https://arxiv.org/html/2607.21656v1)). So the cross-check runs only when
  asked, its findings are shown as doubts, and nothing is applied by itself.
- **Whose change is whose.** Many of these apps give each task its own copy of the repository. We keep one folder, so the
  dev server, the logins, and the `.env` stay the same, and we tell the tasks apart by their turns instead.

Ideas for later: pictures and `@file` in the box, push and open a pull request after a commit (with your yes), and a
check for a newer Maestro.
