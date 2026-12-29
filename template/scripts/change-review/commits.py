"""구현 저장소(앱 · 웹 · 프로그램)에 지난 확인 뒤 들어온 커밋을 GitHub에서 읽습니다 — 변경 검토(`change-review/`)의 입력.

    python3 scripts/change-review/commits.py fetch    # 지난 확인 뒤 커밋과 커밋별 diff를 .cache에 받음(처음이면 지금 최신 커밋을 기준으로만 잡음)
    python3 scripts/change-review/commits.py mark     # 마지막 fetch가 본 데까지를 「확인함」으로 옮김 — 검토 문서를 고친 뒤에 실행
    python3 scripts/change-review/commits.py status   # 저장소별 지난 확인 커밋 · 다른 컴퓨터가 이어받을 때 쓸 명령
    python3 scripts/change-review/commits.py reset [--app 이름] [--to 커밋]
        # 기준을 다시 잡음. --to가 없으면 지금 최신 커밋 · --app이 없으면 apps의 저장소 모두
        # 브랜치 이력이 바뀌어 fetch가 멈췄을 때 · 다른 컴퓨터의 확인 지점을 이어받을 때

받은 파일과 「지난 확인 커밋」은 `.cache/change-review/`에 둡니다(git에 올리지 않음 · 컴퓨터마다 따로).
이 컴퓨터에 기준이 없는데 `change-review/pending.md`에 이미 올린 카드가 있으면, 최신 커밋을 기준으로 잡지 않고 멈춥니다(그 사이 커밋을 놓치지 않게).
fetch는 확인 지점을 옮기지 않습니다. 검토가 중간에 끊겨도 다음 fetch가 같은 커밋을 다시 주게 하려는 것입니다.
저장소 하나를 읽지 못해도 나머지는 읽습니다. 읽지 못한 저장소는 까닭을 알리고 기준을 옮기지 않습니다(모두 읽지 못하면 종료 코드 1).
확인 지점은 저장소와 브랜치마다 따로 둡니다. 저장소와 브랜치가 모두 같은 앱은 한 번만 읽습니다.
GitHub CLI(`gh`) 로그인이 필요합니다(저장소가 비공개).
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import github  # noqa: E402
import project  # noqa: E402

PROJECT = Path(__file__).resolve().parents[2]
CACHE = PROJECT / '.cache' / 'change-review'
STATE = CACHE / 'state.json'
LAST = CACHE / 'last-fetch.json'

# 한 번에 읽는 커밋 수의 위(GitHub 비교 API가 한 번에 주는 수) — 넘으면 오래된 것부터 이만큼만 읽고 다음 실행이 이어서 읽음
LIMIT = 250


def load(path, default):
    """받아 둔 기록. 읽을 수 없으면 무엇을 할지 알리고 멈춥니다."""
    if not path.is_file():
        return default
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        good = isinstance(data, dict) and (path != STATE or all(isinstance(v, dict) and isinstance(v.get('commit'), str) for v in data.values()))
    except ValueError:
        good = False
    if good:
        return data
    name = path.relative_to(PROJECT).as_posix()
    if path == STATE:
        raise SystemExit(f'{name}을 읽을 수 없습니다 — 지난 확인 지점을 적어 둔 파일입니다. 파일을 지우고 `reset`으로 기준을 다시 잡습니다'
                         '(마지막으로 검토한 뒤의 커밋은 다시 나오지 않으므로 사용자에게 알립니다).')
    raise SystemExit(f'{name}을 읽을 수 없습니다 — 파일을 지우고 `fetch`를 다시 실행합니다.')


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def targets():
    """확인할 저장소와 브랜치 — project.json의 apps. 저장소가 빈칸이면 보지 않고, 브랜치가 빈칸이면 그 저장소의 기본 브랜치를 봅니다.
    기본 브랜치를 알 수 없는 저장소는 까닭(`wrong`)을 달아 돌려줍니다."""
    out = {}
    github.gh_path()                            # gh가 없으면 저장소마다 되풀이하지 않고 여기서 멈춤
    for t in project.apps():
        repo = (t.get('repo') or '').strip()
        if not repo:
            continue
        branch, wrong = (t.get('branch') or '').strip(), ''
        if not branch:
            try:
                branch = github._gh('api', f'repos/{repo}', '--jq', '.default_branch').decode().strip()
            except SystemExit as e:
                branch, wrong = '(기본 브랜치)', unread(e)
        name = t.get('app') or repo.split('/')[-1]
        key = f'{repo}#{branch}'
        if key in out:
            out[key]['app'] += ' · ' + name
        else:
            out[key] = {'app': name, 'repo': repo, 'branch': branch, 'key': key, 'wrong': wrong}
    return list(out.values())


def unread(e):
    """GitHub에서 읽지 못한 까닭 한 줄."""
    return f'GitHub에서 읽지 못함 — 기준은 그대로이니 `reset`하지 말고 저장소 이름 · 권한(`gh auth status`) · 네트워크를 본 뒤 `fetch`를 다시 실행({str(e).splitlines()[0]})'


def head_of(target):
    if target['wrong']:
        raise SystemExit(f"[{target['app']}] {target['wrong']}")
    try:
        return github.commit_of(target['repo'], target['branch'])
    except SystemExit as e:
        if 'No commit found' not in str(e):
            raise
        raise SystemExit(f"[{target['app']}] {target['repo']}에 `{target['branch']}` 브랜치가 없습니다 — project.json의 apps에서 branch를 고칩니다(비우면 기본 브랜치).")


def compare(repo, base, head):
    """base 뒤 head까지의 커밋(오래된 것부터 · 많아야 LIMIT개) → (커밋 목록, 전체 수). 이력이 바뀌어 비교할 수 없으면 (None, 0).
    GitHub에서 읽지 못한 것(한도 초과 · 네트워크 · 권한)은 이력이 바뀐 것이 아니므로 SystemExit를 그대로 올립니다."""
    commits, total, page = [], 0, 1
    while len(commits) < LIMIT:
        try:
            data = json.loads(github._gh('api', f'repos/{repo}/compare/{base}...{head}?per_page=100&page={page}'))
        except SystemExit as e:
            if 'HTTP 404' not in str(e):
                raise
            return None, 0  # 지난 확인 커밋이 저장소에 없음 — 강제로 덮어써 사라짐
        if data.get('status') not in ('ahead', 'identical'):
            return None, 0  # diverged · behind — 브랜치를 강제로 덮어썼거나 되돌림
        total = data.get('total_commits', 0)
        batch = data.get('commits', [])
        commits += batch
        if not batch or len(commits) >= total:
            break
        page += 1
    return commits[:LIMIT], total


def commit_detail(repo, sha):
    data = json.loads(github._gh('api', f'repos/{repo}/commits/{sha}'))
    files = [{'path': f['filename'], 'status': f['status'], 'added': f['additions'], 'removed': f['deletions']}
             for f in data.get('files', [])]
    return {
        'sha': sha,
        'date': data['commit']['committer']['date'],
        'title': data['commit']['message'].split('\n')[0],
        'message': data['commit']['message'],
        'url': data['html_url'],
        'merge': len(data.get('parents', [])) > 1,
        'files': files,
    }


def commit_diff(repo, sha):
    """커밋의 diff. GitHub가 너무 크다고 주지 않으면(HTTP 406) None."""
    try:
        return github._gh('api', f'repos/{repo}/commits/{sha}', '-H', 'Accept: application/vnd.github.diff')
    except SystemExit as e:
        if 'HTTP 406' not in str(e):
            raise
        return None


def reviewed_before():
    """변경 검토 대기 문서에 카드나 처리 기록이 있는가 — 전에 어디선가 확인한 적이 있음."""
    path = PROJECT / 'change-review' / 'pending.md'
    return path.is_file() and bool(re.search(r'^\|\s*CHG-\d', path.read_text(encoding='utf-8-sig', errors='replace'), re.M))


def fetch():
    state = load(STATE, {})
    run = CACHE / 'runs' / datetime.now().strftime('%Y%m%d-%H%M%S')
    result = {'run': str(run.relative_to(PROJECT)).replace('\\', '/'), 'fetched': datetime.now().astimezone().isoformat(timespec='seconds'), 'targets': []}
    new_total = 0
    for t in targets():
        base = state.get(t['key'], {}).get('commit')
        entry = {'key': t['key'], 'app': t['app'], 'repo': t['repo'], 'branch': t['branch'], 'from': base, 'to': base, 'commits': []}
        try:
            entry['to'] = head = head_of(t)
        except SystemExit as e:                  # 저장소 하나의 문제로 나머지까지 멈추지 않음
            text = str(e).removeprefix(f"[{t['app']}] ")
            entry['error'] = text if '브랜치가 없습니다' in text or t['wrong'] else unread(e)
            result['targets'].append(entry)
            continue
        if not base and reviewed_before():
            entry['error'] = ('이 컴퓨터에 기준이 없음 — 다른 컴퓨터에서 하던 변경 검토로 보여 멈춤 · 그 컴퓨터의 `status`가 알려 주는 `reset --app … --to …`로 이어받음'
                              '(지난 커밋을 보지 않고 새로 시작하려면 `reset`)')
            entry['to'] = None
        elif not base:
            entry['note'] = '기준 없음 — 지금 최신 커밋을 기준으로 잡음(지난 커밋은 보지 않음)'
        elif base != head:
            try:
                commits, total = compare(t['repo'], base, head)
                details = [commit_detail(t['repo'], c['sha']) for c in commits or []]
                diffs = {d['sha']: commit_diff(t['repo'], d['sha']) for d in details if not d['merge']}  # 병합 커밋은 합쳐진 커밋들이 따로 들어오므로 diff를 받지 않음
            except SystemExit as e:
                entry['error'] = unread(e)
                entry['to'] = base
                result['targets'].append(entry)
                continue
            if commits is None:
                entry['error'] = '지난 확인 커밋에서 이어지지 않음(브랜치 이력이 바뀜) — 사용자에게 알리고 `reset`으로 기준을 다시 잡음'
                entry['to'] = base
            else:
                if total > len(commits):
                    entry['to'] = commits[-1]['sha']
                    entry['note'] = f'커밋 {total}개 중 오래된 {len(commits)}개만 읽음 — 다음 실행이 이어서 읽음'
                folder = run / re.sub(r'[^\w가-힣]+', '-', t['app'].lower())
                for detail in details:
                    if diffs.get(detail['sha']) is not None:
                        folder.mkdir(parents=True, exist_ok=True)
                        path = folder / (detail['sha'][:7] + '.diff')
                        path.write_bytes(diffs[detail['sha']])
                        detail['diff'] = str(path.relative_to(PROJECT)).replace('\\', '/')
                    entry['commits'].append(detail)
                new_total += len([c for c in entry['commits'] if not c['merge']])
        result['targets'].append(entry)
    result['new_commits'] = new_total
    save(LAST, result)
    if new_total:
        save(run / 'summary.json', result)
    prune()
    report(result)
    return 1 if all(e.get('error') for e in result['targets']) else 0


def prune(keep=30):
    """받아 둔 실행 폴더는 최근 keep개만 남깁니다(.cache가 끝없이 불어나지 않게)."""
    import shutil
    runs = sorted(p for p in (CACHE / 'runs').glob('*') if p.is_dir()) if (CACHE / 'runs').is_dir() else []
    for old in runs[:-keep]:
        shutil.rmtree(old, ignore_errors=True)


def report(result):
    stopped = sum(1 for e in result['targets'] if e.get('error'))
    print(f"새 커밋 {result['new_commits']}개" + (f' · 멈춘 저장소 {stopped}개' if stopped else '') + f" · 요약 파일 {LAST.relative_to(PROJECT).as_posix()}")
    for e in result['targets']:
        span = f"{(e['from'] or '없음')[:7]} → {(e['to'] or '없음')[:7]}"
        merges = sum(1 for c in e['commits'] if c['merge'])
        print(f"\n[{e['app']}] {e['repo']} {e['branch']} · {span} · 새 커밋 {len(e['commits']) - merges}개" + (f' · 병합 {merges}개(세지 않음)' if merges else ''))
        for key in ('note', 'error'):
            if e.get(key):
                print(f"  ※ {e[key]}")
        for c in e['commits']:
            kind = '병합' if c['merge'] else f"파일 {len(c['files'])}개"
            print(f"  {c['sha'][:7]} {c['date']} {c['title']} ({kind})")
            if c.get('diff'):
                print(f"           diff {c['diff']}")
            elif not c['merge']:
                print(f"           diff가 너무 커서 받지 못함 — {c['url']}")


def mark():
    last = load(LAST, None)
    if not last:
        raise SystemExit('fetch 기록이 없습니다. 먼저 `fetch`를 실행합니다.')
    state = load(STATE, {})
    for e in last['targets']:
        if e.get('error'):
            print(f"[{e['app']}] 옮기지 않음 — {e['error']}")
            continue
        state[e['key']] = {'branch': e['branch'], 'commit': e['to'], 'marked': datetime.now().astimezone().isoformat(timespec='seconds')}
        print(f"[{e['app']}] 확인함 → {e['to'][:7]}")
    save(STATE, state)
    return 0


def status():
    state = load(STATE, {})
    for t in targets():
        s = state.get(t['key'])
        if t['wrong']:
            print(f"[{t['app']}] {t['repo']} · {t['wrong']}")
            continue
        print(f"[{t['app']}] {t['repo']} {t['branch']} · " + (f"지난 확인 {s['commit'][:7]} · {s.get('marked', '')}" if s else '기준 없음'))
        if s:
            print(f"    다른 컴퓨터가 이어받을 때: python3 scripts/change-review/commits.py reset --app \"{t['app']}\" --to {s['commit'][:12]}")
    return 0


def reset(app='', to=''):
    state, chosen = load(STATE, {}), targets()
    names = ' / '.join(t['app'] for t in chosen)
    if app:
        chosen = [t for t in chosen if app == t['app'] or app in t['app'].split(' · ')]
        if not chosen:
            raise SystemExit(f'project.json의 apps에 `{app}`이(가) 없습니다 — {names} 가운데서 씁니다.')
    if to and len(chosen) > 1:
        raise SystemExit(f'--to는 저장소 하나에만 씁니다 — --app으로 고릅니다: {names}')
    for t in chosen:
        head = head_of(t)
        if to:
            try:
                base = github.commit_of(t['repo'], to)
            except SystemExit as e:
                if 'No commit found' not in str(e):
                    raise
                raise SystemExit(f"[{t['app']}] {t['repo']}에 커밋 `{to}`이(가) 없습니다.")
            if base != head and compare(t['repo'], base, head)[0] is None:
                raise SystemExit(f"[{t['app']}] 커밋 {base[:7]}은(는) `{t['branch']}` 브랜치의 지난 커밋이 아닙니다 — 그 브랜치에 있는 커밋을 적습니다.")
            head = base
        state[t['key']] = {'branch': t['branch'], 'commit': head, 'marked': datetime.now().astimezone().isoformat(timespec='seconds')}
        print(f"[{t['app']}] 기준을 {head[:7]}로 다시 잡음")
    save(STATE, state)
    return 0


def main():
    project.utf8_output()
    ap = project.Parser(description='구현 저장소에 지난 확인 뒤 들어온 커밋을 읽습니다.')
    ap.add_argument('command', choices=['fetch', 'mark', 'status', 'reset'])
    ap.add_argument('--app', default='', help='reset — project.json의 apps에 적은 이름(비우면 모두)')
    ap.add_argument('--to', default='', help='reset — 기준으로 잡을 커밋(비우면 지금 최신 커밋)')
    a = ap.parse_args()
    if (a.app or a.to) and a.command != 'reset':
        ap.error('--app · --to는 reset에만 씁니다')
    if not any(t.get('repo') for t in project.apps()):
        raise SystemExit('project.json의 apps에 바라볼 저장소가 없습니다 — 구현 저장소를 정해 `apps`에 적습니다(모양은 README.md 「project.json에 채우는 값」).')
    wrong = [p for p in project.repo_problems() if 'apps' in p]
    if wrong:
        raise SystemExit('\n'.join('오류  ' + p for p in wrong))
    return reset(a.app.strip(), a.to.strip()) if a.command == 'reset' else {'fetch': fetch, 'mark': mark, 'status': status}[a.command]()


if __name__ == '__main__':
    sys.exit(main())
