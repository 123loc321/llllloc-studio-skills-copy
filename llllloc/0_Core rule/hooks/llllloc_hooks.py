#!/usr/bin/env python3
"""llllloc hooks (29 Oct 2026, his ok). One script, one mode per hook:

  delete-guard   PreToolUse   core rule 2: never delete. Blocks a delete outside a _DELETE folder,
                              asks inside one (clear archive) and before a cloud trash or purge.
  skills-guard   PreToolUse   never write a skill into ~/.claude/skills/ (it would show twice beside the llllloc plugin).
  git-pull       SessionStart  startup: pull GitHub main into the brain folder (GitHub is the master, 6 Nov 2026).
  core-rule      SessionStart  startup: print the core rule when the session folder is not the brain (a plugin
                              cannot carry CLAUDE.md, so job folders get the core rule this way, 6 Nov 2026).

Since 6 Nov 2026 these hooks ship inside the llllloc plugin (marketplace.json, entry hooks), so they run in
every folder on every Mac. A hook lives in the plugin or in a settings file, never both, or it fires twice.
  chmod-command  PostToolUse  a .command file Claude writes is made clickable (chmod +x).
  after-compact  SessionStart (compact) core rule 13 and the router, right after a session compacts.
  stop-check     Stop         a reply that loaded the router ends with the Loaded and Time lines (rule 9),
                              and a prompt turn shows its research, files new findings and has a Research line.
                              Silent while a background helper is still out: that reply is a status note (10 Nov 2026).
                              Also blocks a Loaded line that leaves out a called skill, router-only job work, and an
                              Advisor line with the wrong model or a false `not called` (14 Dec 2026, his words).
                              And a message that asks for research (his pasted prompt, 'deep research') gets a
                              RESEARCH ASKED notice, and its reply is blocked under 5 web reads with no helper or Ego round.
                              Forced SKILL CHECK (his pick Mock A, 14 Dec 2026): a **Skill check:** line before job work,
                              every yes skill loaded, else the reply is blocked.
  router-echo    UserPromptSubmit  core rule 9 reminder with the arrival time of his message. Silent when the
                              "message" is a helper report or a system notice, not his words (10 Nov 2026).
                              Also names the client and program notes whose words are in his message
                              (9_Memory/_Keywords.json, Mac only, 6 Dec 2026).
  research-guard PreToolUse   a prompt goes on a board only after a search or a research cache read this turn
                              (llllloc:task-prompt section 0, 31 Oct 2026, his ok).

Each mode reads the hook JSON on stdin. A broken hook must never block his work: errors exit 0.
"""
import json, os, re, shlex, stat, sys

HOME = os.path.expanduser("~")
TEMP_ROOTS = ("/tmp/", "/private/tmp/", "/private/var/folders/", "/var/folders/")
DELETE_WORDS = {"rm", "rmdir", "unlink", "srm", "trash"}
# claude.ai connectors (Drive, Gmail, Calendar, Magnific, Slack...) have id-like server names. Mac app tools
# (After Effects, Premiere, Illustrator...) are named servers: deleting a layer there is an edit, not a delete.
CLOUD_TRASH = re.compile(r"^mcp__[0-9a-f]{8}-[0-9a-f-]{27}__(trash_\w+|trash|delete_\w+|purge\w*|\w+_delete\w*|\w+_purge)$")
SKILLS_ROOT = os.path.join(HOME, ".claude", "skills")
COPY_WORDS = {"cp", "mv", "rsync", "ln", "ditto", "install"}
MAKE_WORDS = {"mkdir", "touch", "tee"}
PROMPT_TOOL = re.compile(r"__(spaces_create_node|spaces_patch_node|images_generate|video_generate|partner_generate)$")
PROMPT_FIELD = re.compile(r'"prompt":\s*"(?:[^"\\]|\\.){20}')  # layout-only patches carry no prompt text
PROMPT_BLOCK = re.compile(r"```text\n\S+_[vV]\d+")  # llllloc:task-prompt: a chat prompt's first line is its versioned name
WEB_TOOL = re.compile(r"WebSearch|WebFetch|web_search_exa|web_fetch_exa")
RESEARCH_FILES = ("5_Research cache", "2_Research")
# The brain working copy on this Mac: $LLLLLOC_BRAIN, else ~/llllloc (machine-owned copy, Phase 3),
# else ~/Desktop/Claude (the brain since 7 Nov 2026). Never a fixed user name (6 Nov 2026).
BRAIN_PLACES = ("~/llllloc", "~/Desktop/Claude")
CORE_RULE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Core Rule.md")


def brain_dir():
    places = [os.environ.get("LLLLLOC_BRAIN", "")] + [os.path.expanduser(p) for p in BRAIN_PLACES]
    for p in places:
        # a copy from the Drive template has no .git: the plugin list marks it as the brain (7 Nov 2026)
        if p and os.path.isfile(os.path.join(p, "AGENTS.md")) and os.path.isfile(os.path.join(p, ".claude-plugin", "marketplace.json")):
            return p
    return None


def out(obj):
    print(json.dumps(obj))


def pre(decision, reason):
    out({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                "permissionDecisionReason": reason}})


def strip_heredocs(command):
    """Drop heredoc bodies (file text, commit messages): words inside them are not commands."""
    return re.sub(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n\s*\2\s*(?=\n|$)", " ", command, flags=re.S)


def segments(command):
    """The command split into simple commands, as word lists. Quoted text stays one word."""
    # Q115 (2 Dec 2026): split on ; & | ( ) and new lines even with no space around them ("ls;rm", "ls; rm").
    lex = shlex.shlex(strip_heredocs(command), posix=True, punctuation_chars=";&|()\n")
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    segs, seg = [], []
    for w in lex:
        if w and all(ch in ";&|()\n" for ch in w):
            segs.append(seg); seg = []
        else:
            seg.append(w)
    segs.append(seg)
    return [s for s in segs if s]


def delete_targets(command):
    """Paths after each delete word, or None when the command cannot be read safely."""
    try:
        segs = segments(command)
    except ValueError:
        return None
    targets = []
    for seg in segs:
        names = [os.path.basename(w) for w in seg]
        i = next((k for k, n in enumerate(names) if n in DELETE_WORDS and (k == 0 or names[k - 1] in ("sudo", "git", "command", "xargs"))), None)
        if i is not None:
            targets += [w for w in seg[i + 1:] if not w.startswith("-") and ">" not in w and "<" not in w]
    return targets


def finds_delete(command):
    try:
        segs = segments(command)
    except ValueError:
        return False
    for seg in segs:
        names = [os.path.basename(w) for w in seg]
        if names[0] == "find" and "-delete" in seg:
            return True
        if names[0] == "git" and len(seg) > 1 and seg[1] == "clean":
            return True
    return False


def is_temp(path):
    p = os.path.realpath(os.path.expanduser(path)) + "/"
    tmpdir = os.environ.get("TMPDIR", "")
    return p.startswith(TEMP_ROOTS) or (tmpdir and p.startswith(os.path.realpath(tmpdir) + "/"))


def delete_guard(data):
    tool = data.get("tool_name", "")
    inp = data.get("tool_input") or {}
    if tool == "Bash":
        command = inp.get("command", "")
        if finds_delete(command):
            return pre("deny", "Core rule 2: never delete. find -delete and git clean are blocked. Move the files into a _DELETE folder beside them.")
        targets = delete_targets(command)
        if targets == []:
            return
        if targets is None:
            return pre("deny", "Core rule 2: never delete. This delete could not be read safely. Move the files into a _DELETE folder beside them.")
        if any("$" in t or "*" in t or "`" in t for t in targets):
            return pre("deny", "Core rule 2: never delete. A delete with a variable or a wildcard is blocked: write the literal path, or move the files into a _DELETE folder.")
        if all(is_temp(t) for t in targets):
            return
        if all("/_DELETE" in os.path.expanduser(t) for t in targets):
            return pre("ask", "Core rule 2 exception: this deletes inside a _DELETE folder (clear archive). He confirms first.")
        return pre("deny", "Core rule 2: never delete. Move the file into a _DELETE folder beside it instead.")
    if CLOUD_TRASH.match(tool):
        return pre("ask", f"Core rule 2: {tool} trashes or deletes something online. He confirms first.")


def skills_guard(data):
    tool = data.get("tool_name", "")
    inp = data.get("tool_input") or {}
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = os.path.realpath(os.path.expanduser(inp.get("file_path") or inp.get("notebook_path") or ""))
        if path.startswith(os.path.join(HOME, ".claude", "skills") + "/"):
            return pre("deny", "Never write a skill into ~/.claude/skills/: the same skill would show twice beside the llllloc plugin. Edit the master in llllloc/2_Skills, then commit and push (llllloc:task-skill-creator rule 2).")
    elif tool == "Bash":
        if any(in_skills(t) for t in write_targets(inp.get("command", ""))):
            return pre("deny", "Never write into ~/.claude/skills/: the same skill would show twice beside the llllloc plugin. Edit the master in llllloc/2_Skills, then commit and push (llllloc:task-skill-creator rule 2).")


def in_skills(path):
    p = os.path.realpath(os.path.expanduser(path.replace("$HOME", HOME)))
    return p == SKILLS_ROOT or p.startswith(SKILLS_ROOT + "/")


def write_targets(command):
    """Where a shell command writes: the destination of a copy or move, made folders and files, redirects."""
    try:
        words = shlex.split(command, posix=True)
    except ValueError:
        return [command]
    targets, seg = [], []
    for w in words + [";"]:
        if w in ("&&", "||", ";", "|"):
            args = [a for a in seg[1:] if not a.startswith("-")]
            name = os.path.basename(seg[0]) if seg else ""
            if name in COPY_WORDS and args:
                targets.append(args[-1])
            elif name in MAKE_WORDS:
                targets += args
            elif name == "unzip" and "-d" in seg:
                i = seg.index("-d")
                targets += seg[i + 1:i + 2]
            seg = []
        elif w in (">", ">>"):
            seg.append(w)
        else:
            if seg and seg[-1] in (">", ">>"):
                targets.append(w)
            seg.append(w)
    return targets


def chmod_command(data):
    path = (data.get("tool_input") or {}).get("file_path", "")
    if path.endswith(".command") and os.path.isfile(path):
        mode = os.stat(path).st_mode
        if not mode & stat.S_IXUSR:
            os.chmod(path, mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            out({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                        "additionalContext": f"{os.path.basename(path)} was made executable (chmod +x), so a double-click runs it."}})


def after_compact(data):
    print("This session was just compacted. Core rule 13: when the next message starts a new job, he is told to type end and start a new session. "
          "The next message routes through the llllloc router again before any job call (router STEP 3).")


def turn_entries(transcript):
    lines = []
    with open(transcript) as f:
        for line in f:
            try:
                lines.append(json.loads(line, strict=False))  # 15 Dec 2026: raw control chars in a line dropped task notices
            except ValueError:
                pass
    start = 0
    for i, o in enumerate(lines):
        if o.get("type") == "user" and (o.get("origin") or {}).get("kind") == "human":
            start = i
    return lines[start:]


def helpers_out(entries):
    """True while a background helper started this turn has not reported back yet."""
    started = back = 0
    for o in entries:
        if o.get("type") != "user":
            continue
        if (o.get("origin") or {}).get("kind") == "peer":
            back += 1
        content = (o.get("message") or {}).get("content")
        for b in content if isinstance(content, list) else []:
            if isinstance(b, dict) and b.get("type") == "tool_result" and "Async agent launched" in json.dumps(b.get("content", "")):
                started += 1
    return started > back


# 14 Dec 2026, his words "why you skip this when i asked for it": his pasted research prompt or a research ask
# is never answered with "not run". Narrow on purpose: his prompt's own opening, or the words below.
RESEARCH_ASK = re.compile(r"elite strategic consultant|deep research|research (it|this|deeply|more)|do (the |more |full )?research|search the (web|internet)", re.I)


# 15 Dec 2026, his words "check for this mistake in the workflow setup too": a Skill check marked deep-research and
# be-ambitious "no" although his pasted research prompt says "deep, exhaustive research" and "Be ambitious.".
# A row's own trigger words in his message make that skill a yes, never judged away.
TRIGGER_SKILLS = (
    (re.compile(r"elite strategic consultant|deep[ -]research", re.I), "anthropic-skills:deep-research"),
    (re.compile(r"elite strategic consultant|be ambitious|aim higher", re.I), "llllloc:task-be-ambitious"),
    # his one-word commands (core rule 15) and REA motion: the whole message, so "split the clip" never counts
    (re.compile(r"^\s*split( task)?\s*[.!]?\s*$", re.I), "llllloc:task-split"),
    (re.compile(r"^\s*end\s*[.!]?\s*$", re.I), "llllloc:end"),
    (re.compile(r"^\s*learn\s*[.!]?\s*$", re.I), "llllloc:task-learn"),
    (re.compile(r"\brea motion\b", re.I), "llllloc:task-rea-motion"),
)


def triggered(words):
    w = re.sub(r"<system-reminder>.*?</system-reminder>", "", words or "", flags=re.S).strip()
    return [skill for rx, skill in TRIGGER_SKILLS if rx.search(w)]


def research_asked(words):
    return bool(RESEARCH_ASK.search(re.sub(r"<system-reminder>.*?</system-reminder>", "", words or "", flags=re.S)))


def human_words(entries):
    content = ((entries[0] if entries else {}).get("message") or {}).get("content")
    return content if isinstance(content, str) else " ".join(b.get("text", "") for b in content or [] if isinstance(b, dict))


NOT_HIS_WORDS = ("<agent-message from=", "[Subagent hand-back]", "<task-notification>", "[SYSTEM NOTIFICATION", "<side-sessions-event")


def router_echo(data):
    # App notes (<system-reminder> blocks) ride inside the prompt: they are not his words (6 Dec 2026).
    words = re.sub(r"<system-reminder>.*?</system-reminder>", "", data.get("prompt") or "", flags=re.S).strip()
    if any(mark in words[:1500] for mark in NOT_HIS_WORDS):
        return
    import time
    print("llllloc core rule 9 (hook, 29 Oct 2026): your first tool call for this message is a Skill call on llllloc:router. "
          "Then follow router STEP 4 for the Loaded and Time lines. His message arrived at "
          + time.strftime("%H:%M:%S %Z, %d %b %Y") + ": use this as his message's sent time for the Time line.")
    adv = advisor_name(data.get("transcript_path", ""))
    if adv:  # 14 Dec 2026: a reply wrote its own model (Opus 5.5) on the Advisor line instead of the advisor's
        print("The advisor in this session is " + adv + ": the **Advisor:** line names " + adv + ", never your own model.")
    print("SKILL CHECK (his pick, 14 Dec 2026): after the router call and before any job tool, write one line "
          "**Skill check:** with every skill the router's rows fit for this message, each `name` yes or no, joined by ` · `. "
          "Then call Skill on every yes, then work. A chat with no work may write **Skill check:** none.")
    if not re.match(r"\s*just do it\b", words, re.I):  # 15 Dec 2026, his words: "if there's a better way ... tell me first"
        print("BETTER WAY (core rule 11, 15 Dec 2026): write his ask as a neutral question in the checklist and answer it. "
              "A better method or a wrong fact you can prove goes in one **Better way:** line under line one: wait for his pick "
              "when his way costs real work or reaches a client, else do it his way. Taste is his, never invent an objection, and when he is right say why.")
    if triggered(words):
        print("TRIGGER WORDS (15 Dec 2026): his message carries a router row's own trigger words, so these are yes in the "
              "Skill check, never no: " + ", ".join(triggered(words)) + ".")
    if research_asked(words):
        print("RESEARCH ASKED (core rule 10, 14 Dec 2026): this message asks for research. Before the reply: web searches or research helpers, "
              "the community round through Ego Lite, and the TOOL HUNT, with his research prompt word for word. Local logs or files never replace it. "
              "The Stop hook blocks a reply with no search.")
    notes = memory_notes(words)
    if notes:
        print("Client and program notes for this message (memory, read the ones the job needs): "
              + ", ".join(os.path.join(brain_dir(), "llllloc", "9_Memory", n) for n in notes))


def advisor_name(transcript):
    """'Fable 5.2' from the session log's advisorModel, else settings.json advisorModel. None when unknown."""
    raw = None
    if transcript and os.path.isfile(transcript):
        with open(transcript, errors="ignore") as f:
            for line in f:
                m = re.search(r'"advisorModel":\s*"([^"]+)"', line)
                raw = m.group(1) if m else raw
    if not raw:
        try:
            raw = json.load(open(os.path.join(HOME, ".claude", "settings.json"))).get("advisorModel")
        except (OSError, ValueError):
            return None
    m = re.match(r"(?:claude-)?([a-z]+)(?:-(\d+)-(\d+))?", raw or "")
    return m and (m.group(1).capitalize() + (" %s.%s" % (m.group(2), m.group(3)) if m.group(2) else ""))


WORK_TOOL = re.compile(r"^(Edit|Write|NotebookEdit|mcp__(?!ccd_|llllloc-progress|visualize).*)$")


def plain(text):
    import unicodedata  # "L’École" becomes " lecole ", "CŒUR" becomes " coeur "
    t = re.sub(r"['\u2019]", "", text).replace("\u0152", "OE").replace("\u0153", "oe")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return " " + " ".join(re.sub(r"[^a-z0-9]+", " ", t).split()) + " "


def memory_notes(prompt):
    # The keyword map lives in 9_Memory, which never goes to GitHub: no client name sits in this file (6 Dec 2026).
    brain = brain_dir()
    path = brain and os.path.join(brain, "llllloc", "9_Memory", "_Keywords.json")
    if not path or not os.path.isfile(path):
        return []
    words = json.load(open(path, encoding="utf-8"))
    text = plain(prompt[:20000])
    hits = [n for n, kws in words.items() if any(plain(k) in text for k in kws)]
    order = {"_Clients/": 0, "_Programs/": 1}
    return sorted(hits, key=lambda n: order.get(n.split("/")[0] + "/", 2))[:5]


def assistant_blocks(entries):
    for o in entries:
        if o.get("type") == "assistant":
            yield from (b for b in (o.get("message") or {}).get("content") or [] if isinstance(b, dict))


def research_done(entries):
    """What this turn did: 'search' (web, Ego, a research helper), 'notes' (read the cache), 'filed' (appended to it)."""
    done = set()
    for b in assistant_blocks(entries):
        if b.get("type") != "tool_use":
            continue
        name, text = b.get("name", ""), json.dumps(b.get("input") or {})
        if WEB_TOOL.search(name) or (name == "Bash" and "ego-browser" in text) or (name == "Agent" and re.search("research", text, re.I)):
            done.add("search")
        if name in ("Read", "Grep", "Glob", "Bash") and any(f in text for f in RESEARCH_FILES):
            done.add("filed" if ">>" in text else "notes")
    return done


def research_reads(entries):
    """Web reads this turn; a research helper or an Ego round counts as a full round (5)."""
    n = 0
    for b in assistant_blocks(entries):
        if b.get("type") not in ("tool_use", "server_tool_use"):
            continue
        name, text = b.get("name", ""), json.dumps(b.get("input") or {})
        if (name == "Agent" and re.search("research", text, re.I)) or (name == "Bash" and "ego-browser" in text):
            return 5
        n += bool(WEB_TOOL.search(name) or name in ("web_search", "web_fetch"))
    return n


def is_prompt_tool(name, tool_input):
    return bool(PROMPT_TOOL.search(name) and PROMPT_FIELD.search(json.dumps(tool_input or {})))


def research_guard(data):
    if not is_prompt_tool(data.get("tool_name", ""), data.get("tool_input")):
        return
    path = data.get("transcript_path", "")
    if not path or not os.path.isfile(path) or research_done(turn_entries(path)) & {"search", "notes"}:
        return
    pre("deny", "llllloc:task-prompt section 0: no research this turn. Read the model's file in 5_Research cache/platforms, name the new question, "
                "search it when the cache has no line, file any new finding, then send this prompt again.")


def prompt_problems(entries, last_text):
    """Why a prompt turn cannot end yet. Empty when the turn made no prompt."""
    # shortcut: a prompt inside a subagent or a Comfy API file is not seen, a turn-level check would need the file's contents.
    made = False
    for b in assistant_blocks(entries):
        if b.get("type") == "text" and PROMPT_BLOCK.search(b.get("text", "")):
            made = True
        if b.get("type") == "tool_use":
            inp = b.get("input") or {}
            made = made or is_prompt_tool(b.get("name", ""), inp) or (b.get("name") == "Write" and "5_Prompts/" in inp.get("file_path", ""))
    if not made:
        return []
    done, problems = research_done(entries), []
    if not done & {"search", "notes"}:
        problems.append("llllloc:task-prompt section 0: this turn wrote a prompt with no search and no research cache read. Do the research now and fix the prompt if it changes it.")
    if "search" in done and "filed" not in done:
        problems.append("llllloc:task-research FILE THE FINDING: a search ran but no line went into the research cache. Append it now, unless the search changed nothing.")
    if "**Research:**" not in last_text:
        problems.append("llllloc:task-prompt section 0: the prompt reply has no **Research:** line. Add it from this turn's tool calls.")
    return problems


def turn_texts(path):
    entries = turn_entries(path)
    routed, advised, last_text = False, False, ""
    called, worked, check = set(), False, None
    for b in assistant_blocks(entries):
        if b.get("type") == "tool_use" and b.get("name") == "Skill":
            called.add(str((b.get("input") or {}).get("skill", "")))
        if b.get("type") == "tool_use" and WORK_TOOL.match(b.get("name", "")):
            worked = True
        if b.get("type") == "tool_use" and b.get("name") == "Skill" and "llllloc" in str((b.get("input") or {}).get("skill", "")):
            routed = True
        if b.get("type") in ("server_tool_use", "tool_use") and b.get("name") == "advisor":
            advised = True
        if b.get("type") == "text" and b.get("text", "").strip():
            last_text = b["text"]
            check = re.search(r"\*\*Skill check:\*\*([^\n]*)", last_text) or check
    turn_texts.called, turn_texts.worked, turn_texts.advised = called, worked, advised
    turn_texts.check = check and check.group(1)
    return entries, routed, advised, last_text


def loaded_line_problems(text, transcript):
    """14 Dec 2026, his words: skills skipped on follow-ups, Loaded line short, Advisor line named Opus not Fable."""
    problems = []
    m = re.search(r"\*\*Loaded:\*\*([^\n]*)", text)
    named = set(re.findall(r"`([^`]+)`", m.group(1))) if m else set()
    called = getattr(turn_texts, "called", set())
    left_out = sorted(called - named)
    if left_out:
        problems.append("Router STEP 4: this message called " + ", ".join(left_out) + " but the Loaded line leaves it out. "
                        "List every Skill call of this message.")
    if called <= {"llllloc:router"} and getattr(turn_texts, "worked", False):
        problems.append("Router STEP 3 rule 3: this message did job work but loaded only the router. Load the job skills STEP 2 names "
                        "(every ask, follow-ups too: memory load-skills-every-ask), check the work against them, then reply.")
    # Forced skill check, his pick Mock A (14 Dec 2026): every fitting skill marked yes or no before the work,
    # then a Skill call per yes (measured 100% vs 59% for a plain reminder, scottspence.com).
    check = getattr(turn_texts, "check", None)
    # 15 Dec 2026, his "fix it then": the app saves text written before a tool call about 1 s late, and sometimes
    # never (4 lines lost on 2.1.346, tested on his Mac). stop_check re-reads once; a still-missing line is only a
    # fault when no job skill was loaded, because Skill calls are always saved.
    if check is None and getattr(turn_texts, "worked", False) and called <= {"llllloc:router"}:
        problems.append("Router STEP 3: this message did job work with no **Skill check:** line. Write it (every fitting skill `yes` or `no`), "
                        "load every yes skill, check the work against them, then reply.")
    yes = re.findall(r"`([^`]+)`\s*yes", check or "")
    if sorted(set(yes) - called):
        problems.append("Router STEP 3: the Skill check marked " + ", ".join(sorted(set(yes) - called)) + " yes but never loaded it. Load it now.")
    a = re.search(r"\*\*Advisor:\*\*([^\n]*)", text)
    adv = a and advisor_name(transcript)
    if adv and adv not in a.group(1):
        problems.append("Router STEP 4: the Advisor line must name the advisor model of this session, " + adv + ", not your own model.")
    if a and "not called" in a.group(1) and getattr(turn_texts, "advised", False):
        problems.append("Router STEP 4: this message called the advisor, so the Advisor line lists each call, never `not called`.")
    return problems


def uncalled(text):
    """llllloc skills the Loaded line names that this turn never called (queue Q14 Q24, 28 Nov 2026)."""
    m = re.search(r"\*\*Loaded:\*\*([^\n]*)", text)
    named = set(re.findall(r"`(llllloc:[a-z0-9-]+)`", m.group(1))) if m else set()
    return sorted(named - getattr(turn_texts, "called", set()))


def closing_ok(text, advised):
    return "**Loaded:**" in text and "**Time:**" in text and (not advised or "**Advisor:**" in text)


def answering_helper(entries):
    """True when the newest message in this turn came from a helper or a task notice, not from him."""
    for o in reversed(entries):
        kind = (o.get("origin") or {}).get("kind")
        if o.get("type") == "user" and kind:
            return kind in ("peer", "task-notification")
    return False


def status_line_problems(text, transcript):
    problems = []
    if uncalled(text):
        problems.append("Router STEP 4: the Loaded line names " + ", ".join(uncalled(text)) + " but this message never called it.")
    a = re.search(r"\*\*Advisor:\*\*([^\n]*)", text)
    adv = a and advisor_name(transcript)
    if adv and adv not in a.group(1):
        problems.append("Router STEP 4: the Advisor line must name the advisor model of this session, " + adv + ", not your own model.")
    return problems


def better_way_log(text):
    """15 Dec 2026: log-only count of **Better way:** lines (core rule 11). Never blocks; he marks each one in week 1."""
    m = re.search(r"(?m)^\*\*Better way:\*\*([^\n]*)", text or "")
    if not m or not brain_dir():
        return
    try:
        folder = os.path.join(brain_dir(), "llllloc_workflow", "1_Lessons", "Better way log")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "better_way.jsonl"), "a") as f:
            f.write(json.dumps({"t": __import__("time").strftime("%Y-%m-%d %H:%M"), "line": m.group(1).strip()[:300], "right": None}) + "\n")
    except OSError:
        pass


def stop_check(data):
    # 28 Nov 2026 (queue Q46 Q50 Q60 Q62 Q70 Q113): the transcript is often read before the final reply is written,
    # so an earlier progress note looked like the last text. Prefer the reply the hook input carries, then re-read once.
    if data.get("stop_hook_active"):
        return
    path = data.get("transcript_path", "")
    if not path or not os.path.isfile(path):
        return
    entries, routed, advised, last_text = turn_texts(path)
    given = (data.get("last_assistant_message") or "").strip()
    research = []
    if research_asked(human_words(entries)) and research_reads(entries) < 5:
        research = ["Core rule 10: he asked for research in this message, but fewer than 5 web reads ran and no research helper or Ego round. "
                    "One docs page is not research. Run it now (llllloc:task-research, his prompt word for word), then fix the reply with what it found."]
    missing = [k for k in triggered(human_words(entries)) if k not in getattr(turn_texts, "called", set())]
    if routed and missing:
        research.append("Router STEP 3 rule 2: his message carries the trigger words of " + ", ".join(missing) +
                        ", so the Skill check marks it yes. Load it now, check the work against it, then fix the reply.")
    better_way_log(given or last_text)
    if helpers_out(entries):
        # a status note needs no lines, but lines it does carry must be true, and asked research still runs (14 Dec 2026)
        text = given or last_text
        check = status_line_problems if answering_helper(entries) else loaded_line_problems  # 15 Dec 2026
        wrong = research + ((routed and closing_ok(text, False) and check(text, path)) or [])
        if wrong:
            out({"decision": "block", "reason": " ".join(wrong)})
        return
    if routed and turn_texts.check is None and getattr(turn_texts, "worked", False):
        import time
        time.sleep(2)  # 15 Dec 2026: let the app finish saving the Skill check line
        entries, routed, advised, last_text = turn_texts(path)
    if given:
        last_text = given
    elif routed and last_text and not closing_ok(last_text, advised):
        import time
        time.sleep(1.5)
        entries, routed, advised, last_text = turn_texts(path)
    problems = prompt_problems(entries, last_text) + research
    if answering_helper(entries):
        # 15 Dec 2026, his "Fix it here": a reply to a helper report or task notice still ends with the lines, but its
        # Loaded line may list fewer skills; it must never name an uncalled one or the wrong advisor model.
        if routed and last_text and not closing_ok(last_text, False):
            problems.append("Core rule 9: this reply loaded the llllloc router but does not end with the **Loaded:** and **Time:** lines of router STEP 4. Add them now.")
        elif routed and last_text:
            problems += status_line_problems(last_text, path)
        if problems:
            out({"decision": "block", "reason": " ".join(problems)})
        return
    if routed and last_text and not closing_ok(last_text, advised):
        problems.append("Core rule 9: this job reply loaded the llllloc router but does not end with the **Loaded:**, **Advisor:** and **Time:** lines of router STEP 4. Add them now."
                        if advised else
                        "Core rule 9: this job reply loaded the llllloc router but does not end with the **Loaded:** and **Time:** lines of router STEP 4. Add them now.")
        try:
            with open(os.path.expanduser("~/.claude/llllloc_stopcheck_debug.log"), "a") as f:
                f.write(json.dumps({"t": __import__("time").strftime("%Y-%m-%d %H:%M:%S"), "given": bool(given), "keys": sorted(data.keys()), "tail": last_text[-200:]}) + "\n")
        except OSError:
            pass
    if routed and last_text and closing_ok(last_text, advised) and uncalled(last_text):
        problems.append("Router STEP 4: the Loaded line names " + ", ".join(uncalled(last_text)) +
                        " but this message never called it. List only this message's Skill calls, or call it now and check the work against it.")
    if routed and last_text and closing_ok(last_text, advised):
        problems += loaded_line_problems(last_text, path)
    if problems:
        out({"decision": "block", "reason": " ".join(problems)})


def git_pull(data):
    """SessionStart (startup): GitHub is the master (6 Nov 2026), so the brain folder takes the newest commits first."""
    import subprocess
    brain = brain_dir()
    if not brain:
        print("llllloc: no brain folder on this Mac yet. Put the Claude folder on the Desktop (download it from the Drive link), "
              "open that folder in the Code tab, and Claude sets it up from its SETUP.md.")
        return
    try:  # first session on a new Mac: the memory setting of this folder is missing (7 Nov 2026)
        amd = json.load(open(os.path.join(brain, ".claude", "settings.local.json"))).get("autoMemoryDirectory", "")
    except (OSError, ValueError):
        amd = ""
    if os.path.realpath(os.path.expanduser(amd)) != os.path.realpath(os.path.join(brain, "llllloc", "9_Memory")):
        print("llllloc: this Mac is not set up for this brain folder yet. Before the job, say so in one line and follow SETUP.md.")
    if not os.path.isdir(os.path.join(brain, ".git")):
        print("llllloc: local copy with no GitHub link, nothing to pull. The skills come from the llllloc plugin that "
              "SETUP.md turned on: the shared GitHub repo 123loc321/llllloc-studio-skills-copy (auto-update), or this folder.")
        return
    def git(*a):
        return subprocess.run(["git", "-C", brain, *a], capture_output=True, text=True, timeout=15)
    before = git("rev-parse", "HEAD").stdout.strip()
    # Fetch, then fast-forward to origin/main, never FETCH_HEAD: side sessions start together and two pulls wrote
    # FETCH_HEAD twice ("Cannot fast-forward to multiple branches", 8 Nov 2026). One retry for a lock clash.
    for attempt in (1, 2):
        r = git("fetch", "-q", "origin", "main")
        if r.returncode == 0:
            r = git("merge", "--ff-only", "-q", "origin/main")
        if r.returncode == 0 or attempt == 2:
            break
        import time
        time.sleep(2)
    if r.returncode != 0:
        print("GitHub sync: the pull failed, so this session works from the Mac copy. Tell him in one line, and fix it at `end` "
              f"(llllloc:end pushes). Git said: {(r.stderr or r.stdout).strip()[:200]}")
        return
    after = git("rev-parse", "HEAD").stdout.strip()
    n = git("rev-list", "--count", f"{before}..{after}").stdout.strip() if before != after else "0"
    print(f"GitHub sync: the brain folder is up to date with GitHub ({n} new commits pulled).")


def core_rule(data):
    """SessionStart (startup): the brain folder loads the core rule through CLAUDE.md, every other folder gets it here."""
    brain = brain_dir()
    cwd = os.path.realpath(data.get("cwd") or os.getcwd())
    if brain and (cwd + "/").startswith(os.path.realpath(brain) + "/"):
        return
    with open(CORE_RULE, encoding="utf-8") as f:
        text = f.read()
    print("llllloc core rule (printed by the llllloc plugin, because this folder is not the brain folder):\n\n" + text[:9000])


ATLAS_HEALTH = "~/Desktop/PERSONAL PROJECT/CODE/Apps/ATLAS FEED/_CLAUDE/5_Tests/sorter-dryrun/feeder_health.py"


def atlas_feed(data):
    """SessionStart (startup): one line only when his 10:30 Atlas feeder failed or found nothing for days (9 Dec 2026,
    his words: report "no need"). Silent when all is well and on any Mac without the ATLAS FEED folder (llllloc:tool-atlas)."""
    import subprocess
    script = os.path.expanduser(os.environ.get("LLLLLOC_ATLAS_HEALTH", ATLAS_HEALTH))
    if not os.path.isfile(script):
        return
    r = subprocess.run([sys.executable, "-I", "-B", script], capture_output=True, text=True, timeout=8)
    if r.stdout.strip():
        print(r.stdout.strip()[:400])


MODES = {"delete-guard": delete_guard, "skills-guard": skills_guard, "chmod-command": chmod_command,
         "after-compact": after_compact, "stop-check": stop_check, "research-guard": research_guard,
         "git-pull": git_pull, "core-rule": core_rule, "router-echo": router_echo, "atlas-feed": atlas_feed}

if __name__ == "__main__":
    try:
        raw = sys.stdin.read()
        MODES[sys.argv[1]](json.loads(raw) if raw.strip() else {})
    except Exception as e:  # a broken hook must never block his work
        print(f"llllloc hook error: {e}", file=sys.stderr)
