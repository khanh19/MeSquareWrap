"""Build MeSquare Repo Wrapped: lowrap's page with a payload computed from the four MeSquare repos.

Run: python3 wrap/gen.py  (writes wrap/index.html)
"""
import base64, collections, datetime as dt, json, os, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, 'wrap')
REPOS = ['MeSquareFE', 'MeSquareBE', 'MeSquareMLEngine', 'MeSquareAssistantBot']
ALIAS = {'Khanh Pham': 'khanh19', 'alyssa carroll': 'alyssafc03'}
BOT = re.compile(r'\[bot\]|dependabot|github-actions|renovate|cursor agent', re.I)
SKIP = re.compile(r'(^|/)(node_modules|\.venv|venv|dist|build|\.expo|ios|android|__pycache__)/|(package-lock\.json|yarn\.lock|bun\.lockb?|pnpm-lock\.yaml|poetry\.lock|uv\.lock|\.min\.js|\.map|\.ipynb|\.csv|\.pkl|\.svg)$')
LANG = {'.py': 'Python', '.ts': 'TypeScript', '.tsx': 'TypeScript', '.js': 'JavaScript', '.jsx': 'JavaScript', '.mjs': 'JavaScript',
        '.go': 'Go', '.sh': 'Shell', '.html': 'HTML', '.css': 'CSS', '.sql': 'SQL', '.swift': 'Swift', '.kt': 'Kotlin'}
TYPES = re.compile(r'^(feat|fix|docs|test|tests|refactor|chore|style|perf|ci|build)\b', re.I)
FUN = re.compile(r'!|\b(lol|oops|finally|wtf|yay|ugh|hopefully|please|pls|whoops|magic|hack)\b|[\U0001F300-\U0001FAFF]', re.I)
NOW = dt.datetime.now().astimezone()


def git(repo, *args):
    return subprocess.run(['git', '-C', os.path.join(ROOT, repo), *args], capture_output=True, text=True, errors='replace', check=True).stdout


def commits(repo):
    out = git(repo, 'log', '--branches', '--remotes', '--no-merges', '-z', '--numstat', '--format=%x1e%H%x1f%aN%x1f%aI%x1f%B%x1f')
    res = []
    for chunk in out.split('\x1e')[1:]:
        h, name, iso, msg, stat = chunk.split('\x1f', 4)
        a = r = files = 0
        paths = []
        for line in stat.strip('\n\0').split('\0'):
            parts = line.strip('\n').split('\t')
            if len(parts) != 3 or not parts[2]:
                continue
            files += 1
            path = repo + '/' + parts[2]
            if parts[0] == '-' or SKIP.search(path):
                continue
            a += int(parts[0]); r += int(parts[1]); paths.append((path, int(parts[0]), int(parts[1])))
        msg = msg.strip()
        res.append(dict(h=h[:9], s=msg.split('\n')[0], m=msg, date=iso[:10], iso=iso, name=ALIAS.get(name, name), raw=name,
                        a=a, r=r, files=files, paths=paths, repo=repo, bot=bool(BOT.search(name))))
    return res


def rec(c):
    return c and {k: c[k] for k in ('h', 's', 'm', 'date', 'name', 'a', 'r', 'files')}


def months_between(start, end, key):
    out, y, m = [], int(start[:4]), int(start[5:7])
    while (y, m) <= (int(end[:4]), int(end[5:7])):
        out.append(f'{y:04d}-{m:02d}' if key == 7 else f'{y:04d}')
        if key == 7:
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        else:
            y += 1
    return list(dict.fromkeys(out))


def series(cs, keys, n):
    agg = {k: [k, 0, 0, 0] for k in keys}
    for c in cs:
        row = agg[c['date'][:n]]; row[1] += 1; row[2] += c['a']; row[3] += c['r']
    return list(agg.values())


TITLES = [  # (title, score(stats), why(stats))
    ('Weekend Warrior', lambda s: s['wkend'] / s['n'], lambda s: f"{s['wkend']} of {s['n']} commits on Saturday or Sunday."),
    ('Night Owl', lambda s: s['night'] / s['n'], lambda s: f"{s['night']} of {s['n']} commits between midnight and 5am."),
    ('Early Bird', lambda s: s['early'] / s['n'], lambda s: f"{s['early']} of {s['n']} commits between 5am and 9am."),
    ('Cross-repo Builder', lambda s: (s['repos'] - 1) / 3, lambda s: f"{s['n']} commits across {s['repos']} repositories."),
    ('The Refactorer', lambda s: s['refactor'] / s['n'], lambda s: f"{s['refactor']} of {s['n']} refactor-style subjects."),
    ('Bug Squasher', lambda s: s['fix'] / s['n'], lambda s: f"{s['fix']} of {s['n']} fix-style subjects."),
    ('Test Pilot', lambda s: s['test'] / s['n'], lambda s: f"{s['test']} of {s['n']} test-style subjects."),
    ('The Cleaner', lambda s: s['r'] / max(1, s['a'] + s['r']), lambda s: f"Deleted {s['r']:,} lines against {s['a']:,} added."),
    ('Heavy Lifter', lambda s: min(1, (s['a'] + s['r']) / s['n'] / 1500), lambda s: f"{(s['a'] + s['r']) // s['n']:,} lines per commit on average."),
    ('Steady Hand', lambda s: 0.01, lambda s: f"{s['n']} commits over {s['days']} active days."),
]


def frame(cs, start, end, own):
    cs = [c for c in cs if start <= c['date'] <= end]
    hs = [c for c in cs if not c['bot']]
    bots = [c for c in cs if c['bot']]
    days = sorted({c['date'] for c in hs})
    D = [dt.date.fromisoformat(d) for d in days]
    streak, ss, run, gap, ge = (1, [days[0], days[0]], 1, 0, None) if days else (0, None, 0, 0, None)
    for i in range(1, len(D)):
        delta = (D[i] - D[i - 1]).days
        run = run + 1 if delta == 1 else 1
        if run > streak:
            streak, ss = run, [days[i - run + 1], days[i]]
        if delta - 1 > gap:
            gap, ge = delta - 1, [days[i - 1], days[i]]
    per_day = collections.Counter(c['date'] for c in hs)
    peak, peakN = per_day.most_common(1)[0] if per_day else (None, 0)
    heat = [[0] * 24 for _ in range(7)]
    for c in hs:
        t = dt.datetime.fromisoformat(c['iso'])
        heat[t.weekday()][t.hour] += 1
    files = {}
    for c in hs:
        for p, a, r in c['paths']:
            f = files.setdefault(p, [p, 0, 0, 0]); f[1] += 1; f[2] += a; f[3] += r
    hot = sorted(files.values(), key=lambda f: -f[1])
    dirs = collections.defaultdict(list)
    for f in hot:
        parts = f[0].split('/')
        dirs[parts[0] + '/' + (parts[1] if len(parts) > 2 else '(root)')].append(f)
    dirs = sorted(([d, sum(f[1] for f in fs), fs[:12]] for d, fs in dirs.items()), key=lambda d: -d[1])[:16]
    types = collections.Counter()
    for c in hs:
        m = TYPES.match(c['s'])
        types[(m.group(1).lower().rstrip('s') if m else 'other')] += 1
    makers = []
    for name in sorted({c['name'] for c in hs}, key=lambda n: -sum(c['name'] == n for c in hs)):
        mine = [c for c in hs if c['name'] == name]
        tm = [dt.datetime.fromisoformat(c['iso']) for c in mine]
        st = dict(n=len(mine), a=sum(c['a'] for c in mine), r=sum(c['r'] for c in mine),
                  wkend=sum(t.weekday() >= 5 for t in tm), night=sum(t.hour < 5 for t in tm), early=sum(5 <= t.hour < 9 for t in tm),
                  repos=len({c['repo'] for c in mine}), days=len({c['date'] for c in mine}),
                  **{k: sum(bool(re.match(k, c['s'], re.I)) for c in mine) for k in ('refactor', 'fix', 'test')})
        makers.append(dict(name=name, aliases=sorted({c['raw'] for c in mine}), n=st['n'], a=st['a'], r=st['r'], own=own.get(name, 0), _st=st))
    used = set()
    for mk in makers:
        t = max((t for t in TITLES if t[0] not in used), key=lambda t: t[1](mk['_st']))
        used.add(t[0]); mk['title'], mk['why'] = t[0], t[2](mk['_st']); del mk['_st']
    by = lambda k: rec(max(hs, key=k)) if hs else None
    real = [c for c in hs if c['m']]
    return dict(start=start, end=end, total=len(cs), n=len(hs), bot=len(bots), botNames=dict(collections.Counter(c['raw'] for c in bots)),
                botA=sum(c['a'] for c in bots), botR=sum(c['r'] for c in bots), a=sum(c['a'] for c in hs), r=sum(c['r'] for c in hs),
                humans=len(makers), days=len(days), streak=streak, gap=gap, ss=ss, ge=ge, peak=peak, peakN=peakN,
                peakMsgs=[rec(c) for c in sorted((c for c in hs if c['date'] == peak), key=lambda c: -(c['a'] + c['r']))[:5]],
                heat=heat, months=series(hs, months_between(start, end, 7), 7), years=series(hs, months_between(start, end, 4), 4),
                makers=makers, hot=hot[:25], dirs=dirs, types=dict(types),
                short=rec(min(real, key=lambda c: len(c['m']))) if real else None, long=rec(max(real, key=lambda c: len(c['m']))) if real else None,
                fun=[rec(c) for c in hs if FUN.search(c['m'])][:5], big=by(lambda c: c['a'] + c['r']), wide=by(lambda c: c['files']),
                tags=[t for t in TAGS if start <= t['date'] <= end])


def tags():
    out = []
    for repo in REPOS:
        for line in git(repo, 'for-each-ref', 'refs/tags', '--format=%(refname:short)\t%(creatordate:short)').splitlines():
            name, date = line.split('\t')
            out.append(dict(name=f'{repo} {name}', date=date))
    return sorted(out, key=lambda t: t['date'])


def codebase():
    """Current files at each repo's HEAD: language mix plus blame ownership of a sample of source files."""
    langs, exts, own, sample, lines_total = collections.defaultdict(lambda: [0, 0]), collections.defaultdict(lambda: [0, 0]), collections.Counter(), [], 0
    for repo in REPOS:
        for f in git(repo, 'ls-files').splitlines():
            full = repo + '/' + f
            if SKIP.search(full):
                continue
            try:
                with open(os.path.join(ROOT, repo, f), errors='strict') as fh:
                    n = sum(1 for _ in fh)
            except (UnicodeDecodeError, OSError):
                continue
            ext = os.path.splitext(f)[1] or '(no extension)'
            exts[ext][0] += 1; exts[ext][1] += n
            if ext in LANG:
                langs[LANG[ext]][0] += 1; langs[LANG[ext]][1] += n
                sample.append((repo, f))
    picked = sample[::max(1, len(sample) // 60)][:60]
    for repo, f in picked:
        for line in git(repo, 'blame', '--line-porcelain', '--', f).splitlines():
            if line.startswith('author '):
                name = line[7:]
                own[ALIAS.get(name, name)] += 1; lines_total += 1
    srt = lambda d: sorted(([k, *v] for k, v in d.items()), key=lambda x: (-x[1], -x[2]))
    return srt(langs), srt(exts), len(sample), picked, lines_total, own


OLD_DL = "const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=D.repo+'-'+frame+'-wrapped.png';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)"
NEW_DL = "const name=D.repo+'-'+frame+'-wrapped.png';const say=t=>{b.textContent=t;setTimeout(()=>b.textContent='Download PNG ↓',2500)};(window.claude?window.claude.use('downloads'):Promise.resolve(null)).then(dl=>{if(dl)return dl.save({filename:name,data:blob}).then(()=>say('Saved ✓'),e=>say(e&&e.code==='declined'?'Cancelled':'Download unavailable here'));const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)})"
PRODUCT = 'https://me-square-fe.vercel.app/'
TRY_CSS = '.try{flex:none;padding:8px 14px;border-radius:24px;background:var(--lime,#dbff62);color:#151515!important;font-size:13px;font-weight:700;text-decoration:none;white-space:nowrap;border:0!important}.try:hover{filter:brightness(1.08)}'
TAGS = tags()
ALL = [c for repo in REPOS for c in commits(repo)]
langs, exts, nsrc, picked, sample_lines, own = codebase()
birth = min(c['date'] for c in ALL)
today = NOW.date().isoformat()
payload = dict(
    repo='MeSquare', branch='all branches × 4',
    sha=' / '.join(f"{r} {git(r, 'rev-parse', 'HEAD')[:9]}" for r in REPOS),
    birth=birth, age=(NOW.date() - dt.date.fromisoformat(birth)).days, asof=NOW.isoformat(timespec='seconds'),
    merges=sum(int(git(r, 'rev-list', '--count', '--merges', '--branches', '--remotes')) for r in REPOS),
    langs=langs, extensions=exts, sourceFiles=nsrc, sampleN=len(picked), sampleLines=sample_lines,
    sampleFiles=[f'{r}/{f}' for r, f in picked], botOwn=sum(v for k, v in own.items() if BOT.search(k)),
    all=frame(ALL, birth, today, own),
    year=frame(ALL, (NOW.date() - dt.timedelta(days=365)).isoformat(), today, own),
)

html = open(os.path.join(HERE, 'lowrap-original.html'), encoding='utf-8').read()
html = re.sub(r'(<script id="payload" type="application/json">).*?(</script>)',
              lambda m: m.group(1) + json.dumps(payload, ensure_ascii=True).replace('</', '<\\/') + m.group(2), html, count=1, flags=re.S)
svg = open(os.path.join(ROOT, 'MeSquareFE/assets/images/MeSquaredLogoIcon.svg'), encoding='utf-8').read()
svg = re.sub(r'<metadata>.*?</metadata>', '', svg, flags=re.S).replace('#000000', '#f4f1ea')
logo = 'data:image/svg+xml;base64,' + base64.b64encode(svg.encode()).decode()
html = re.sub(r'data:image/png;base64,[A-Za-z0-9+/=]+', logo, html)
counts = collections.Counter(c['repo'] for c in ALL)
remote = lambda r: re.sub(r'^git@github\.com:', 'https://github.com/', git(r, 'remote', 'get-url', 'origin').strip()).removesuffix('.git')
footer = f'<a class="try" href="{PRODUCT}" target="_blank" rel="noopener">Try MeSquare ↗</a> Repository reports ' + ''.join(f'<a href="{remote(r)}">{r} <small>{counts[r]} commits</small></a>' for r in REPOS) + '</footer>'
html = re.sub(r'Repository reports .*?</footer>', footer, html, count=1, flags=re.S)
orbit = '   /   '.join(['MESQUAREFE', 'MESQUAREBE', 'MESQUAREMLENGINE', 'MESQUAREASSISTANTBOT', "'+w.total+' COMMITS"]) + '   /   '
html = re.sub(r'LOAPP   /   .*?COMMITS   /   </textPath>', lambda m: orbit + '</textPath>', html, count=1, flags=re.S)
for old, new in [('across LoApp, LoAppBackend and LoScraper.', 'across MeSquareFE, MeSquareBE, MeSquareMLEngine and MeSquareAssistantBot.'),
                 ('the three Lô repositories', 'the four MeSquare repositories'), ("['Lô <em>", "['Me² <em>"), ('Lô', 'MeSquare'), ('LÔ', 'MESQUARE'), ("'3 repositories · main'", "'4 repositories · all branches'"), ("'3 repositories'", "'4 repositories'")]:
    assert old in html, old
    html = html.replace(old, new)
assert OLD_DL in html
html = html.replace(OLD_DL, NEW_DL)
assert html.count('</label></header>') == 1
html = html.replace('</label></header>', f'</label><a class="try" href="{PRODUCT}" target="_blank" rel="noopener">Try MeSquare ↗</a></header>', 1)
html = html.replace('</style>', TRY_CSS + '</style>', 1)
assert 'LoApp' not in html and 'LoScraper' not in html
open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8').write(html)
print('commits', len(ALL), 'humans', payload['all']['humans'], 'makers', [(m['name'], m['n'], m['title']) for m in payload['all']['makers']])
