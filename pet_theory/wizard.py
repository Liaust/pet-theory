"""Review local setup in a terminal. The caller owns validation and all writes."""

from copy import deepcopy
import os
import re
import select
import shutil
import sys
import termios
import textwrap
import tty

from . import onboarding

HOSTS = [["codex"], ["claude"], ["codex", "claude"]]
HOST_NAMES = ["Codex", "Claude Code", "Both Codex and Claude Code"]
GOALS = {
    "explore": ("Explore a field", "Find a question worth asking."),
    "test": ("Test a hunch", "Try to prove it wrong."),
    "answer": ("Answer a question", "An existing result counts."),
    "discover": ("Forced Novelty", "Seek a new result. A negative report counts too."),
}
HABITS = {
    "kill-darlings": (
        "Kill your darlings",
        "Test your favorite idea where it could fail.",
    ),
    "rabbit-holes": ("Rabbit holes", "Follow a surprise. Leave a route back."),
    "outsider": ("The outsider", "Borrow a method from a neighboring field."),
    "parallel": ("Parallel universes", "Try blind approaches if delegation is on."),
    "reviewer-2": ("Reviewer 2 unleashed", "Seek another adversarial review."),
    "trust-nothing": ("Trust nothing", "Redo key calculations a different way."),
}
ACCESS = ["skip", "ask later", "citation handoff", "selected browser"]
EFFORTS = ["inherit", "low", "medium", "high", "xhigh", "max"]


class _Back(Exception):
    pass


def _interactive():
    size = shutil.get_terminal_size()
    return (
        sys.stdin.isatty()
        and sys.stdout.isatty()
        and os.environ.get("TERM", "") not in ("", "dumb")
        and "NO_COLOR" not in os.environ
        and size.columns >= 56
        and size.lines >= 20
    )


def _key():
    """Read one menu key, restoring line editing even on an interrupt."""
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd, termios.TCSANOW)
        char = os.read(fd, 1)
        if char == b"\x1b":
            if select.select([fd], [], [], 0.1)[0] and os.read(fd, 1) in (b"[", b"O"):
                if select.select([fd], [], [], 0.1)[0]:
                    return {b"A": "k", b"B": "j"}.get(os.read(fd, 1), "?")
            return "b"
        if char in (b"", b"\x03", b"\x04"):
            raise KeyboardInterrupt
        return char.decode("ascii", "replace").lower()
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, saved)


def _line(prompt):
    print(prompt, end="", flush=True)
    if _interactive():
        # Leave queued menu keys on the terminal for _key, even during a paste.
        line = sys.stdin.buffer.raw.readline().decode(sys.stdin.encoding, "replace")
    else:
        line = sys.stdin.readline()
    if not line:
        raise KeyboardInterrupt
    return line.strip()


def _wrapped(text, indent=2):
    width = max(12, min(88, shutil.get_terminal_size().columns - 2))
    clean = "".join(c if c.isprintable() else "?" for c in text)
    return textwrap.fill(
        clean, width, initial_indent=" " * indent, subsequent_indent=" " * (indent + 2)
    )


def _header(title, note, dog):
    if _interactive():
        ink = "\033[1;38;2;20;19;15;48;2;255;80;27m"
        print(
            f"\033[2J\033[H\n  {ink} PET    \033[0m   / \\__       \033[1m{title}\033[0m\n"
            f"  {ink} THEORY \033[0m  (   @\\___    Reviewer 2\n"
            f'             /      O    "{dog}"\n'
            "            /   (__/"
        )
    else:
        print("\n" + _wrapped("PET THEORY  /  " + title))
        print(_wrapped(f'Reviewer 2   "{dog}"'))
    if note:
        print(_wrapped(note))
    print()


def _menu(
    title,
    rows,
    note="",
    *,
    default=0,
    dog="I'll need to see the methods.",
    review=False,
):
    """Numbers work in both modes. Only an explicit y can confirm the review."""
    index = default
    while True:
        rich = _interactive()
        _header(title, note, dog)
        for i, row in enumerate(rows):
            prefix = ">" if i == index else " "
            label = _wrapped(f"{prefix} {i + 1}  {row}", 1)
            if rich and i == index:
                label = f"\033[1;7m{label}\033[0m"
            print(label)
        print()
        if review:
            print(_wrapped("y  Confirm setup and write files"))
        if rich:
            print(
                _wrapped(
                    f"Up/down or j/k   Enter select   1-{len(rows)} choose   b back   q quit"
                ),
                flush=True,
            )
            key = _key()
        else:
            print(_wrapped(f"1-{len(rows)} choose   Enter selects >   b back   q quit"))
            key = _line("  > ").lower()
        if key in ("q", ":q"):
            raise KeyboardInterrupt
        if key in ("b", ":b"):
            raise _Back
        if review and key == "y":
            return None
        if key in ("", "\n", "\r"):
            return index
        if key in ("k", "j"):
            index = (index + (1 if key == "j" else -1)) % len(rows)
        elif key in "123456789" and len(key) == 1 and int(key) <= len(rows):
            return int(key) - 1
        elif not rich:
            print(_wrapped("Choose a listed number or command."))


def _field(
    title, note, current, *, rule=None, error="", dog="I'll need to see the methods."
):
    _header(title, note, dog)
    print(_wrapped(f"Enter keeps [{current or 'ask me later'}]   :b back   :q quit"))
    while True:
        value = _line("  > ") or current
        if value == ":q":
            raise KeyboardInterrupt
        if value == ":b":
            raise _Back
        if (not value or value.isprintable()) and (rule is None or rule(value)):
            return value
        print(_wrapped(error or "Use printable text on one line."))


def _count(title, note, value, *, allow_zero=False):
    def valid(s):
        try:
            return s.isascii() and s.isdigit() and int(s) >= (0 if allow_zero else 1)
        except ValueError:
            return False

    return int(
        _field(
            title,
            note,
            str(value),
            rule=valid,
            error=f"Enter a whole number of at least {0 if allow_zero else 1}.",
        )
    )


def _mark(active):
    return "[x]" if active else "[ ]"


def _panel(title, note, rows, edit, dog):
    while True:
        labels = rows()
        choice = _menu(title, labels + ["Done"], note, default=len(labels), dog=dog)
        if choice == len(labels):
            return
        try:
            edit(choice)
        except _Back:
            pass


def _habits(p):
    def rows():
        return [
            f"{_mark(key in p['options'])} {name}   {hint}"
            for key, (name, hint) in HABITS.items()
        ]

    def toggle(i):
        key = list(HABITS)[i]
        selected = p["options"]
        if key in selected:
            selected.remove(key)
        else:
            selected.append(key)

    _panel(
        "Lab habits",
        "Pick any. These change the investigation within your existing permissions.",
        rows,
        toggle,
        "Unleash me. I dare you.",
    )


def _access(p):
    return {"none": int(p["institution_hint"]), "handoff": 2, "selected": 3}[
        p["browser"]
    ]


def _sources(p):
    def rows():
        return [
            f"{_mark(p['search'])} Public search   OpenAlex, Crossref and Ai2 Asta MCP.",
            f"{_mark(p['downloads'])} Private PDF copies   Limit {p['max_pdfs']}, including attachments.",
            f"{_mark(p['zotero'])} Zotero   Read the material you select.",
            "Institution   " + ACCESS[_access(p)],
        ]

    def edit(i):
        if i in (0, 2):
            key = "search" if i == 0 else "zotero"
            p[key] = not p[key]
        elif i == 1:
            cap = _count(
                "Private PDF copies",
                "Maximum copies across the lab. Use 0 to switch off. Public retrieval also needs search.",
                p["max_pdfs"],
                allow_zero=True,
            )
            p.update(max_pdfs=cap, downloads=bool(cap))
        else:
            level = _menu(
                "Institutional access",
                [
                    "Skip institutional sources.",
                    "Ask when useful. No access granted.",
                    "Hand me the citation. I'll fetch the paper.",
                    "Allow only the browser session I select.",
                ],
                "Handle sign-in yourself. Private copies need separate approval.",
                default=_access(p),
            )
            p.update(
                institution_hint=level != 0,
                institution=level >= 2,
                browser=["none", "none", "handoff", "selected"][level],
            )

    _panel(
        "Sources and access",
        "Keep private search terms local. No account needed.",
        rows,
        edit,
        "I'll fetch. You sign in.",
    )


def _pace(p):
    return {
        "ask": "ask each time",
        "session": "this session",
        "bounded": f"drive up to {p['max_turns']} turns per launch",
    }[p["autonomy"]]


def _work(state):
    p = state["profile"]

    def rows():
        return [
            f"Work limit   {state['limit']} assignments",
            f"{_mark(p['code'])} Run inspected local test code",
            f"{_mark(p['delegate'])} Delegate   {p['max_workers']} simultaneous workers",
            "Autonomy   " + _pace(p),
        ]

    def edit(i):
        if i == 0:
            state["limit"] = _count(
                "Work limit",
                "One assignment reserves one unit, even if interrupted. Choose at least 1.",
                state["limit"],
            )
        elif i == 1:
            p["code"] = not p["code"]
        elif i == 2:
            cap = _count(
                "Allow delegation",
                "Maximum simultaneous workers including helpers. Use 0 to work solo.",
                p["max_workers"],
                allow_zero=True,
            )
            p.update(delegate=bool(cap), max_workers=cap)
        else:
            modes = ["ask", "session", "bounded"]
            mode = modes[
                _menu(
                    "How far can the agent go?",
                    [
                        "Ask before each assignment.",
                        "Continue in this session.",
                        "Allow bounded foreground runs. Set a turn cap.",
                    ],
                    "Nothing starts here. Launching the driver needs separate approval.",
                    default=modes.index(p["autonomy"]),
                )
            ]
            turns = (
                _count(
                    "Turns per launch",
                    "Allow at least one host turn per foreground launch.",
                    p["max_turns"] or 1,
                )
                if mode == "bounded"
                else 0
            )
            p.update(autonomy=mode, drive=bool(turns), max_turns=turns)

    _panel(
        "Work and limits",
        "Set spend, token and time limits in your host. Assignments vary in cost.",
        rows,
        edit,
        "One more test? Ask first.",
    )


def _mapping(p):
    return (
        "essential links"
        if not p["max_papers"]
        else f"{p['mapping']} map of up to {p['max_papers']} papers"
    )


def _output(p):
    return "reader" if p["output"] == "reader" else "reader + LaTeX preprint"


def _reading(p):
    def edit(i):
        if i == 0:
            depths = ["essential", "focused", "comprehensive"]
            index = _menu(
                "Map the evidence",
                [
                    "Essential       Keep ordinary evidence links.",
                    "Focused         Map decisive claims and objections.",
                    "Comprehensive   Trace the full argument in each paper.",
                ],
                "Deeper maps can use many more tokens. Review an estimate before mapping.",
                default=depths.index(p["mapping"]),
                dog="Please cite the exact page.",
            )
            cap = (
                _count(
                    "Mapping limit",
                    "Maximum papers to map across the lab. Choose at least 1.",
                    p["max_papers"] or 1,
                )
                if index
                else 0
            )
            p.update(mapping=depths[index], max_papers=cap)
        else:
            output = _menu(
                "What should I leave you?",
                [
                    "Local reader with the evidence.",
                    "Also prepare a LaTeX preprint when a paper is warranted.",
                ],
                "Nothing is published.",
                default=int(p["output"] == "preprint"),
            )
            p["output"] = "preprint" if output else "reader"

    _panel(
        "Reading and output",
        "Check cost before committing to a deeper map.",
        lambda: ["Evidence   " + _mapping(p), "Delivery   " + _output(p)],
        edit,
        "I read the footnotes too.",
    )


def _reasoning(p):
    roles = list(onboarding.DUTIES)
    presets = list(onboarding.PRESETS)

    def rows():
        return ["Preset   " + p["preset"]] + [
            f"{role.title()}   {spec['model']} / {spec['effort']}"
            for role, spec in onboarding.requested(p).items()
        ]

    def edit(i):
        if i == 0:
            index = _menu(
                "Reasoning preset",
                [
                    f"{name.title()}   {' / '.join(efforts)}"
                    for name, efforts in onboarding.PRESETS.items()
                ],
                "Coordinator / lead / critic / helper. Choosing a preset resets individual overrides.",
                default=presets.index(p["preset"]),
            )
            preset = presets[index]
            p.update(
                preset=preset,
                roles={"coordinator": {"effort": "inherit"}}
                if preset == "custom"
                else {},
            )
            return
        role = roles[i - 1]
        spec = onboarding.requested(p)[role]
        model = _field(
            f"{role.title()} model",
            "Use a model ID your host supports, or inherit. Never enter a key.",
            spec["model"],
            rule=lambda s: len(s) <= 64
            and (
                s == "inherit"
                or any(re.fullmatch(rule, s) for rule in onboarding.MODELS.values())
            ),
            error="Use a Codex or Claude model ID, or inherit.",
        )
        level = _menu(
            f"{role.title()} effort", EFFORTS, default=EFFORTS.index(spec["effort"])
        )
        p["roles"][role] = dict(model=model, effort=EFFORTS[level])

    _panel(
        "Reasoning",
        "Requested model / effort. Your host controls support and cost. Roles alone never grant delegation.",
        rows,
        edit,
        "I call dibs on critic.",
    )


def _review(state, installed):
    p = state["profile"]
    habits = (
        ", ".join(HABITS[key][0] for key in p["options"])
        or "Off. Try Rabbit holes or unleash Reviewer 2."
    )
    if "parallel" in p["options"] and not p["delegate"]:
        habits += " (independent runs need delegation)"
    sources = []
    if p["search"]:
        sources.append("public search (OpenAlex, Crossref, Asta MCP)")
    if p["downloads"]:
        sources.append(f"{p['max_pdfs']} private PDFs")
    if p["zotero"]:
        sources.append("selected Zotero")
    if _access(p):
        sources.append("institution " + ACCESS[_access(p)])
    workers = f"{p['max_workers']} workers" if p["delegate"] else "solo"
    code = "inspected tests" if p["code"] else "no code"
    roles = "".join(
        f", {role} {spec['model']}/{spec['effort']}"
        for role, spec in onboarding.requested(p).items()
        if role in p["roles"]
    )
    rows = [
        f"Interest   {state['interest'] or 'Ask in conversation'}",
        f"Objective  {GOALS[p['objective']][0]}",
        f"Lab habits {habits}",
        f"Sources    {', '.join(sources) or 'Local only. All access off.'}",
        f"Work       {state['limit']} assignments, {_pace(p)}, {workers}, {code}",
        f"Reading    {_mapping(p)}, {_output(p)}",
        f"Reasoning  {p['preset']}{roles}",
        f"Folder     {state['programme']}",
    ]
    if not installed:
        rows.append("Host       " + HOST_NAMES[HOSTS.index(state["hosts"])])
    action = (
        "Save these choices in a new lab. No research starts here."
        if state["interest"]
        else "Save suggestions only. Confirm them when you pick a topic."
    )
    return _menu(
        "Review your lab",
        rows,
        f"Choose a row to edit or ask your agent to change it later. {action}",
        dog="At last. A second objection."
        if "reviewer-2" in p["options"]
        else "I read the fine print.",
        review=True,
    )


def collect(defaults: dict, *, installed: bool = False) -> dict:
    """Return a reviewed copy, or raise KeyboardInterrupt without changing defaults."""
    state = deepcopy(defaults)
    p = state["profile"]

    def host():
        choice = _menu(
            "Where shall we work?",
            HOST_NAMES,
            "Install Pet Theory in this project. No new account needed.",
            default=HOSTS.index(state["hosts"]),
            dog="I fetch inconvenient papers.",
        )
        state["hosts"] = HOSTS[choice].copy()

    def interest():
        value = _field(
            "What are you curious about?",
            "Give a field, a hunch or a hard problem with constraints. Type - to decide later with your agent.",
            state["interest"],
            dog="I dig up old objections.",
        )
        state["interest"] = "" if value == "-" else value

    def objective():
        choice = _menu(
            "What should we try?",
            [f"{name:<20}{hint}" for name, hint in GOALS.values()],
            default=list(GOALS).index(p["objective"]),
            dog="What could prove us wrong?",
        )
        p["objective"] = list(GOALS)[choice]

    def folder():
        state["programme"] = _field(
            "New lab folder",
            "Use up to 63 letters, digits, hyphens or underscores. Start with a letter or digit.",
            state["programme"],
            rule=lambda s: re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,62}", s),
            error="Choose a plain folder name in this project.",
        )

    steps = [host, interest, objective]
    editors = [
        interest,
        objective,
        lambda: _habits(p),
        lambda: _sources(p),
        lambda: _work(state),
        lambda: _reading(p),
        lambda: _reasoning(p),
        folder,
        host,
    ]
    start = int(installed)
    step = start
    while True:
        try:
            if step < len(steps):
                steps[step]()
                step += 1
            else:
                choice = _review(state, installed)
                if choice is None:
                    return state
                try:
                    editors[choice]()
                except _Back:
                    pass
        except _Back:
            if step == start:
                raise KeyboardInterrupt from None
            step -= 1
