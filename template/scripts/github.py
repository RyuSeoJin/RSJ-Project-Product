"""다른 저장소의 파일을 GitHub에서 받습니다(로컬에 그 저장소를 받아 둘 필요 없음).

GitHub CLI(`gh`)로 받습니다. 저장소가 비공개라 그 저장소를 볼 수 있는 계정으로 `gh auth login`이 되어 있어야 합니다.
"""
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote


def gh_path():
    """gh 실행 파일. PATH에 없으면 Windows 기본 설치 위치를 봅니다."""
    found = shutil.which('gh')
    if found:
        return found
    default = Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / 'GitHub CLI' / 'gh.exe'
    if default.is_file():
        return str(default)
    raise SystemExit('GitHub CLI(gh)가 없습니다. https://cli.github.com 에서 설치하고 `gh auth login`으로 로그인합니다.')


def _gh(*args):
    r = subprocess.run([gh_path(), *args], capture_output=True)
    if r.returncode != 0:
        message = r.stderr.decode('utf-8', 'replace').strip()
        raise SystemExit(f'gh {" ".join(args[:3])} … 실패: {message}\n'
                         '`gh auth status`로 로그인과 저장소 권한을 확인합니다.')
    return r.stdout


def commit_of(repo, ref):
    """브랜치 · 태그 · 짧은 커밋을 전체 커밋 SHA로."""
    return _gh('api', f'repos/{repo}/commits/{quote(ref, safe="")}', '--jq', '.sha').decode().strip()


def commit_date(repo, sha):
    return _gh('api', f'repos/{repo}/commits/{sha}', '--jq', '.commit.committer.date').decode().strip()


def tree(repo, sha):
    """그 커밋의 파일 경로 목록."""
    data = json.loads(_gh('api', f'repos/{repo}/git/trees/{sha}?recursive=1'))
    return [t['path'] for t in data.get('tree', []) if t.get('type') == 'blob']


def raw(repo, path, ref):
    """그 커밋의 파일 내용(바이트 그대로). 바이너리도 깨지지 않게 base64 JSON으로 받습니다(1MB가 넘으면 blob API)."""
    import base64
    info = json.loads(_gh('api', f'repos/{repo}/contents/{quote(path)}?ref={ref}'))
    if info.get('type') != 'file':
        raise SystemExit(f'{repo}@{ref[:8]} {path}: 파일이 아닙니다')
    content = info.get('content') or ''
    if info.get('encoding') != 'base64' or (not content and info.get('size')):
        content = json.loads(_gh('api', f'repos/{repo}/git/blobs/{info["sha"]}'))['content']
    return base64.b64decode(content)


def snapshot(repo, ref, cache, only=()):
    """그 커밋의 저장소를 cache 아래 임시 폴더에 풀어 둡니다(이미 있으면 다시 받지 않음) → (폴더, 커밋 SHA).

    앱 소스처럼 큰 저장소를 잠깐 읽을 때 씁니다. cache는 git에 올리지 않습니다(.gitignore).
    only에 폴더 접두(예: 'docs/')를 주면 그 아래만 풉니다 — Windows 경로 길이 제한을 피하고 빨라집니다.
    """
    import io
    import tarfile
    sha = commit_of(repo, ref)
    tag = hashlib.sha256('|'.join(only).encode()).hexdigest()[:6] if only else 'all'
    folder = (Path(cache) / (repo.split('/')[-1] + '-' + sha[:8] + '-' + tag)).resolve()
    if (folder / '.complete').is_file():
        return folder, sha
    if folder.exists():
        shutil.rmtree(_long(folder))
    folder.mkdir(parents=True)
    data = _gh('api', f'repos/{repo}/tarball/{sha}')
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tar:
        for m in tar.getmembers():
            parts = m.name.split('/', 1)  # 맨 위 「{owner}-{repo}-{sha}/」 폴더를 뗌
            if not m.isfile() or len(parts) != 2 or (only and not parts[1].startswith(tuple(only))):
                continue  # 폴더 · 링크 · 장치 파일은 만들지 않음
            target = (folder / parts[1]).resolve()
            if not target.is_relative_to(folder):
                raise SystemExit(f'{repo} 받은 파일 경로가 이상합니다: {m.name}')
            os.makedirs(_long(target.parent), exist_ok=True)
            with tar.extractfile(m) as src, open(_long(target), 'wb') as out:
                shutil.copyfileobj(src, out)
    (folder / '.complete').write_text(f'{repo}@{sha}\n', encoding='utf-8')
    return folder, sha


def _long(path):
    """Windows는 경로가 260자를 넘으면 못 씀 — 긴 경로 표기(\\\\?\\)를 붙입니다."""
    return '\\\\?\\' + str(Path(path).resolve()) if os.name == 'nt' else str(path)


def release_download(repo, tag, patterns, folder):
    """Release 첨부 파일을 folder에 받습니다. tag가 None이면 최신(Latest) Release."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    args = ['release', 'download', *([tag] if tag else []), '--repo', repo, '--dir', str(folder), '--clobber']
    for pattern in patterns:
        args += ['--pattern', pattern]
    _gh(*args)
    view = json.loads(_gh('release', 'view', *([tag] if tag else []), '--repo', repo,
                          '--json', 'tagName,targetCommitish,publishedAt'))
    return view
