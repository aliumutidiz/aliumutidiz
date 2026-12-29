"""Contribution data for one user, from the GitHub GraphQL API (token) or the local gh CLI."""
import json, os, subprocess, urllib.request

QUERY = """query($login:String!){user(login:$login){login contributionsCollection{
contributionCalendar{totalContributions weeks{firstDay contributionDays{date weekday contributionCount}}}
commitContributionsByRepository(maxRepositories:100){contributions{totalCount}
repository{isFork languages(first:6,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}}"""
NOT_CODE = {"HTML", "CSS", "SCSS", "CMake", "Makefile", "Dockerfile", "Batchfile", "PowerShell", "Shell", "Jupyter Notebook"}


def fetch(login):
    token = os.environ.get("GITSTARFALL_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
                                     {"Authorization": f"bearer {token}", "User-Agent": "gitstarfall"})
        raw = json.load(urllib.request.urlopen(req, timeout=30))
    else:
        r = subprocess.run(["gh", "api", "graphql", "-f", "query=" + QUERY, "-f", "login=" + login], capture_output=True, encoding="utf-8")
        if r.returncode: raise SystemExit(r.stderr)
        raw = json.loads(r.stdout)
    if raw.get("errors") or not raw.get("data", {}).get("user"): raise SystemExit(f"GitHub API: {raw.get('errors')}")
    return shape(raw["data"]["user"])


def shape(user):
    c = user["contributionsCollection"]; cal = c["contributionCalendar"]
    days = [dict(date=d["date"], n=d["contributionCount"], col=w, row=d["weekday"])
            for w, wk in enumerate(cal["weeks"]) for d in wk["contributionDays"]]
    # languages by where the commits went this year, not by bytes sitting in repos
    score, color = {}, {}
    for r in c["commitContributionsByRepository"]:
        e = [x for x in r["repository"]["languages"]["edges"] if x["node"]["name"] not in NOT_CODE]
        size = sum(x["size"] for x in e)
        for x in e:
            k = x["node"]["name"]; color[k] = x["node"]["color"] or "#9aa0b4"
            score[k] = score.get(k, 0) + r["contributions"]["totalCount"] * x["size"] / size
    total = sum(score.values()) or 1
    langs = [dict(name=k, share=v / total, color=color[k]) for k, v in sorted(score.items(), key=lambda t: -t[1])]
    return dict(login=user["login"], total=cal["totalContributions"], days=days, langs=langs)


def streaks(days):
    best = run = 0
    for d in days:
        run = run + 1 if d["n"] else 0; best = max(best, run)
    tail = days[:-1] if days and not days[-1]["n"] else days          # today may still be empty
    cur = 0
    for d in reversed(tail):
        if not d["n"]: break
        cur += 1
    return cur, best
