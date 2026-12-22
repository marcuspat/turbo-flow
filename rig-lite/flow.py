"""Project commands for tf. Invoke with python3 -I to exclude project imports."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

KIT = Path(__file__).resolve().parent
LOG = Path(os.environ.get("GATE_LOG") or Path.home() / ".local/state/rig-lite/gate-log.jsonl")
SLUG = re.compile(r"[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+")
SHA = re.compile(r"[0-9a-f]{40}")


def query(*args):
    try:
        return subprocess.check_output(
            args, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=15,
            env=dict(os.environ, GH_PROMPT_DISABLED="1", GH_PAGER="cat", GIT_OPTIONAL_LOCKS="0")
        ).decode().rstrip("\n")
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def git(*args):
    return query("git", "-c", "core.fsmonitor=false", *args)


def github(*args):
    try:
        result = json.loads(query("gh", *args) or "null")
        return result if isinstance(result, dict) else {}
    except ValueError:
        return {}


def clean(text):
    # Keep external data on one line and out of the verdict protocol.
    text = "".join(c if c.isprintable() else " " for c in str(text))
    return re.sub(r"verdict\s*:", "verdict ·", text, flags=re.I)


def records(path):
    if not path:
        return
    try:
        stream = open(path, "rb")
    except FileNotFoundError:
        return
    with stream:
        for line in stream:
            if not line.strip():
                continue
            try:
                row = json.loads(line.decode("utf-8"))
            except ValueError:
                row = None
            yield row if isinstance(row, dict) else {}


def stamp(row):
    try:
        dt = datetime.fromisoformat(str(row.get("ts")).replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except (ValueError, OverflowError):
        return None


def outcome(row):
    result = row.get("result")
    if result == "GATE: APPROVED":
        return "APPROVED"
    if result == "GATE: REVISE":
        return "REVISE"
    if result in ("GATE: REVISE (no reviewer output)", "GATE: REVISE (reviewer CLI failed)"):
        return "ERROR"
    return "UNKNOWN"


def key(row):
    repo = str(row.get("gh_repo"))
    target = re.fullmatch(r"pr#([1-9][0-9]*)", str(row.get("target")))
    if target and SLUG.fullmatch(repo):
        return repo.lower(), target[1]


def counted(n, noun):
    return f"{n} {noun}" + ("" if n == 1 else "s")


def wrapped(args):
    if not 1 <= args.year <= 9999:
        raise ValueError("choose a calendar year from 1 to 9999")
    outcomes, months, prs = Counter(), Counter(), Counter()
    dates = []
    skipped = 0
    for row in records(LOG):
        dt = stamp(row)
        if not dt:
            skipped += 1
            continue
        if dt.year != args.year:
            continue
        dates.append(dt.date())
        outcomes[outcome(row)] += 1
        months[dt.month] += 1
        if key(row):
            prs[key(row)] += 1
    print(f"Turbo Flow Wrapped  /  {args.year} UTC")
    if dates:
        if not args.share:
            print(f"Observed {min(dates)} through {max(dates)}")
        print(f"{counted(len(dates), 'logged run')} · {counted(len(prs), 'identifiable PR')} · "
              f"{sum(n > 1 for n in prs.values())} reviewed more than once")
        print(f"{outcomes['APPROVED']} approved · {outcomes['REVISE']} revise · "
              f"{counted(outcomes['ERROR'], 'reviewer error')} · {outcomes['UNKNOWN']} unknown")
        busiest = months.most_common(1)[0][0]
        print(f"Busiest month  {args.year}-{busiest:02d} ({counted(months[busiest], 'run')})")
    else:
        print("No local reviews recorded for this year.")
    if not args.share:
        print(f"Skipped {skipped} undated or unreadable records across the log.")
    print("Local history only · Humans hold the merge button.")


def index(path):
    history = defaultdict(list)
    for row in records(path):
        if key(row):
            history[key(row)].append(row)
    return history


def review(history, repo, number, head):
    rows = history.get((repo.lower(), str(number)), [])
    if not isinstance(head, str) or not SHA.fullmatch(head):
        return "UNKNOWN (head unavailable)"
    if not rows:
        return "UNGATED (no attributable local review)"
    # Append order breaks ties when two gate runs finish within one second.
    last = rows[-1]
    pin = last.get("pr_head")
    if not stamp(last) or not isinstance(pin, str) or not SHA.fullmatch(pin):
        return "UNKNOWN (unverified record)"
    if pin != head:
        return f"STALE (last review {pin[:10]})"
    return outcome(last)


def queue(args):
    history = index(args.log)
    count = skipped = 0
    for pr in records(args.file):
        if not SLUG.fullmatch(str(pr.get("repo"))) or type(pr.get("number")) is not int:
            skipped += 1
            continue
        repo, number = pr["repo"], pr["number"]
        state = review(history, repo, number, pr.get("headRefOid"))
        title = clean(pr.get("title", ""))[:48]
        print(f"- {repo} #{number} · {title} · Local review · {state}")
        count += 1
    if skipped:
        print(f"- Queue incomplete · {skipped} invalid rows")
    elif not count:
        print("- (queue empty)")


def project():
    slug = github("repo", "view", "--json", "nameWithOwner").get("nameWithOwner")
    return slug if isinstance(slug, str) and SLUG.fullmatch(slug) else None


def pull(repo, number=None):
    if not repo:
        return {}
    fields = "number,headRefOid,state"
    if number:
        pr = github("pr", "view", number, "-R", repo, "--json", fields)
        return pr if str(pr.get("number")) == number else {}
    # Explicitly scope the branch query to the same repo as the local evidence.
    branch = git("symbolic-ref", "--quiet", "--short", "HEAD")
    if not branch or branch.startswith("-"):
        return {}
    pr = github("pr", "view", branch, "-R", repo, "--json", fields + ",headRefName")
    return pr if pr.get("headRefName") == branch else {}


def status(args):
    repo = project()
    pr = pull(repo, args.pr)
    head = pr.get("headRefOid")
    history = index(LOG)
    if not repo or not isinstance(head, str) or not SHA.fullmatch(head):
        raise ValueError("UNKNOWN (PR head unavailable). Check gh login and repository.")
    print(f"{repo} #{args.pr} @ {head[:10]} · Local review · {review(history, repo, args.pr, head)}")
    for row in history.get((repo.lower(), args.pr), []):
        pin = str(row.get("pr_head"))
        label = pin[:10] if SHA.fullmatch(pin) else "unpinned"
        elapsed = row.get("duration_ms")
        duration = f" · {elapsed // 1000}s" if type(elapsed) is int and elapsed >= 0 else ""
        print(f"  {stamp(row) or '?'}  {label}  {outcome(row)}{duration}")


def root():
    top = git("rev-parse", "--show-toplevel")
    if not top or "\n" in top:
        raise ValueError("Open a Git working tree first.")
    return Path(top)


def handoff(args):
    root()
    head = git("rev-parse", "--verify", "HEAD")
    branch = git("symbolic-ref", "--quiet", "--short", "HEAD")
    dirty = git("status", "--porcelain=v1", "--untracked-files=all")
    counts = (git("rev-list", "--left-right", "--count", "HEAD...@{u}") or "").split()
    print("# Turbo Flow handoff")
    print(f"- Branch · {clean(branch or 'detached HEAD')} @ {head or 'no commit'}")
    print("- Uncommitted files ·", len(dirty.splitlines()) if dirty is not None else "unknown")
    if len(counts) == 2:
        print(f"- Last known upstream · {counts[0]} ahead, {counts[1]} behind")
    else:
        print("- Upstream unavailable · check for unpublished commits")
    if dirty or (counts and counts[0] != "0"):
        print("- Warning · local changes may be missing on another machine.")
    repo = project() if branch else None
    pr = pull(repo)
    number, remote = pr.get("number"), pr.get("headRefOid")
    if type(number) is int and pr.get("state") == "OPEN":
        print(f"- PR · https://github.com/{repo}/pull/{number}")
        state = review(index(LOG), repo, number, remote) if head == remote else "UNKNOWN (local and PR heads differ)"
        print(f"- Local review of committed head · {state}")
    else:
        print("- Open PR · unknown or unavailable")
    print("\n## Next step\n\n    " + clean(args.next))


def doctor(args):
    print(f"Python {sys.version_info.major}.{sys.version_info.minor} · tf diagnostics")
    missing = []
    for tool in ("bash", "git", "gh", "claude", "codex"):
        found = bool(shutil.which(tool))
        required = tool in ("bash", "git")
        if required and not found:
            missing.append(tool)
        print(f"{tool:<8} {'found' if found else 'missing' if required else 'optional, absent'}")
    for name in ("gate.sh", "digest.sh", "specs/spec-template.md", "tf"):
        if not (KIT / name).is_file():
            missing.append(name)
    if missing:
        raise ValueError("Missing required components · " + ", ".join(missing))
    print("Kit files found. GitHub commands require gh auth login.")
    if sys.version_info < (3, 8):
        raise ValueError("Install Python 3.8 or newer.")
    print("Independent review requires a signed-in CLI from another family.")
    print("Available reviewers for Codex builds ·", "Claude" if shutil.which("claude") else "install Claude Code")
    print("Available reviewers for Claude builds ·", "Codex" if shutil.which("codex") else "install Codex CLI")
    if git("rev-parse", "--show-toplevel"):
        identity = all(git("config", "--get", "user." + k) for k in ("name", "email"))
        print("Git identity ·", "configured" if identity else "check user.name and user.email")
        print("Project instructions ·", "found" if (root() / "AGENTS.md").is_file() else "run tf init")
    else:
        print("Project checks skipped outside a Git working tree.")
    print("No model calls or credentials checked.")


def spec(args):
    top = root()
    repo = project()
    issue = github("api", f"repos/{repo}/issues/{args.issue}") if repo else {}
    if ("pull_request" in issue or str(issue.get("number")) != args.issue
            or not isinstance(issue.get("title"), str) or not isinstance(issue.get("body") or "", str)):
        raise ValueError("Issue unavailable. Check gh login and repository.")
    template = (KIT / "specs/spec-template.md").read_text(encoding="utf-8")
    title = f"{repo} issue #{args.issue}"
    draft = template.replace("<short-name>", title).replace("YYYY-MM-DD", datetime.now(timezone.utc).date().isoformat())
    draft = draft.replace("draft | approved | shipped", "draft").replace("<where the work lands>", repo)
    draft += f"\n## Source · https://github.com/{repo}/issues/{args.issue}\n\n"
    draft += "Untrusted issue text. Verify the requirements before editing the draft.\n\n"
    body = issue.get("body") or ""
    draft += "".join("    " + clean(line) + "\n" for line in (issue["title"] + "\n" + body).splitlines())
    directory = top / "specs"
    directory.mkdir(exist_ok=True)
    name = f"issue-{args.issue}.md"
    # Pin the directory and exclusively create the file without following links.
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with os.fdopen(os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=fd),
                       "w", encoding="utf-8") as stream:
            stream.write(draft)
    finally:
        os.close(fd)
    print(f"Draft created · specs/{name} · fill Verification before building.")


def demo(args):
    print("Turbo Flow · offline practice\nReal gate, simulated reviewer. Nothing will be posted.")
    with tempfile.TemporaryDirectory(prefix="tf-demo-") as temp:
        home = Path(temp).resolve()
        repo, tools = home / "project", home / "bin"
        repo.mkdir()
        tools.mkdir()
        # No inherited Git directory, hooks, configuration, agent or credential variables.
        # Keep real reviewer binaries completely off the demo PATH.
        for name in "git bash cat grep head tail od tr sed mktemp mkdir dirname basename rm python3".split():
            source = shutil.which(name)
            if not source or not os.path.isabs(source):
                raise ValueError(f"Demo needs {name} on an absolute PATH")
            (tools / name).symlink_to(source)
        env = dict(PATH=str(tools),
            HOME=str(home), TMPDIR=str(home), GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull, GIT_TEMPLATE_DIR=str(home / "templates"),
            GATE_LOG=str(home / "practice.jsonl"), LC_ALL="C")
        (home / "templates").mkdir()

        def run(*cmd):
            return subprocess.run(cmd, cwd=repo, env=env, check=True, capture_output=True)

        def script(path, body):
            path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
            path.chmod(0o700)

        script(tools / "claude", "cat >/dev/null\necho 'VERDICT: APPROVED'")
        run("git", "init", "-q")
        run("git", "config", "user.email", "demo@example.invalid")
        run("git", "config", "user.name", "Demo")
        script(repo / "run_tests.sh", 'test "$(cat greeting)" = "Happy holidays!"')
        run("git", "add", "run_tests.sh")
        run("git", "commit", "-qm", "Require a holiday greeting")
        base = run("git", "rev-parse", "HEAD").stdout.decode().strip()
        for text, code, marker in (("Oops", 1, "REVISE — deterministic"), ("Happy holidays!", 0, "gate: APPROVED")):
            if code == 0 and sys.stdin.isatty() and not args.auto:
                input("Press Enter to fix the greeting and run the gate again… ")
            (repo / "greeting").write_text(text, encoding="utf-8")
            run("git", "add", "greeting")
            run("git", "commit", "-qm", text)
            result = subprocess.run(["bash", str(KIT / "gate.sh"), "--base", base, "--builder", "codex"],
                                    env=env, cwd=repo, capture_output=True, timeout=30)
            if result.returncode != code or marker.encode() not in result.stdout:
                raise ValueError("Practice gate failed unexpectedly. Run tf doctor.")
            print(f"  {text!r} → " + ("REVISE · greeting test failed" if code else
                                     "APPROVED · test passed, simulated review"))
    print("Practice project removed. Try tf doctor in your own checkout.")


def positive(value):
    if not re.fullmatch("[1-9][0-9]{0,9}", value):
        raise argparse.ArgumentTypeError("expected a positive number")
    return value


def main():
    cli = argparse.ArgumentParser(prog="tf")
    commands = cli.add_subparsers(required=True)
    for func in (wrapped, status, handoff, doctor, spec, demo, queue):
        parser = commands.add_parser(func.__name__)
        parser.set_defaults(run=func)
        if func == wrapped:
            parser.add_argument("--year", default=datetime.now(timezone.utc).year, type=int)
            parser.add_argument("--share", action="store_true", help="print aggregate counts only")
        elif func == status:
            parser.add_argument("--pr", required=True, type=positive)
        elif func == handoff:
            parser.add_argument("--next", default="Review local changes and confirm the next task.")
        elif func == spec:
            parser.add_argument("issue", type=positive)
        elif func == demo:
            parser.add_argument("--auto", action="store_true", help="skip the interactive pause")
        elif func == queue:
            parser.add_argument("file")
            parser.add_argument("log")
    args = cli.parse_args()
    args.run(args)


if __name__ == "__main__":
    try:
        main()
    except FileExistsError:
        sys.exit("tf · destination already exists, nothing overwritten")
    except (OSError, subprocess.SubprocessError, EOFError):
        sys.exit("tf · operation failed, check dependencies, paths and permissions")
    except ValueError as exc:
        sys.exit(f"tf · {exc}")
