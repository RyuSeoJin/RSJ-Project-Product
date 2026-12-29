# -*- coding: utf-8 -*-
"""받기 도구(template/scripts/receive.py) 시험 — python3 -m unittest discover -s tests"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOP = Path(__file__).resolve().parents[1]


class Receive(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.src = self.tmp / 'source'
        shutil.copytree(TOP, self.src, ignore=shutil.ignore_patterns('.git', '__pycache__', 'modules'))
        self.git('init', '-q', '-b', 'main')
        self.commit()
        self.dst = self.tmp / 'demo'
        self.conf = json.loads((self.src / 'template.json').read_text(encoding='utf-8'))
        r = self.run_at(self.src / 'template', 'new', str(self.dst), '--name', '데모', '--repo', 'me/demo-repo')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.src), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', *args], check=True, capture_output=True)

    def commit(self):
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 't')

    def run_at(self, root, *args):
        return subprocess.run([sys.executable, str(root / 'scripts/receive.py'), *args], capture_output=True, text=True, encoding='utf-8')

    def receive(self, *args):
        return self.run_at(self.dst, '--from', str(self.src), *args)

    def write(self, root, rel, text):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')

    def read(self, rel):
        return (self.dst / rel).read_text(encoding='utf-8')

    def shared_files(self):
        return json.loads(self.read('.template.json'))['shared']

    def test_every_pattern_matches_something(self):
        mine = json.loads(self.read('.template.json'))['mine']
        import fnmatch
        for pat in self.conf['mine']:
            self.assertTrue(any(fnmatch.fnmatchcase(r, pat) for r in mine), pat)
        for rel in [*self.conf['fill'], *self.conf['keep']]:
            self.assertTrue((self.dst / rel).is_file(), rel)

    def test_new_fills_names(self):
        self.assertIn('데모', self.read('AGENTS.md').splitlines()[0])
        self.assertEqual(json.loads(self.read('workspace.json'))['repo'], 'https://github.com/me/demo-repo')
        self.assertNotIn('YYYY-MM-DD)', self.read('change-log.md'))
        for rel in self.conf['fill']:
            for word in ('{프로젝트 이름}', '{저장소 이름}', '{틀을 둔 곳}'):
                self.assertNotIn(word, self.read(rel), rel)

    def test_new_refuses_used_folder(self):
        self.assertNotEqual(self.run_at(self.src / 'template', 'new', str(self.dst), '--name', 'x', '--repo', 'a/b').returncode, 0)

    def test_fresh_project_is_up_to_date(self):
        r = self.receive('--check')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('최신', r.stdout)
        self.assertEqual(self.run_at(self.dst, '--local').returncode, 0)

    def test_receives_change_and_keeps_project_files(self):
        self.write(self.dst, 'project.json', '{"mine": 1}')
        self.write(self.src, 'template/rules/added.md', '새 규칙')
        p = self.src / 'template/CLAUDE.md'
        p.write_text(p.read_text(encoding='utf-8') + '\n덧붙임\n', encoding='utf-8')
        self.write(self.src, 'template/project.json', '{"changed": true}')
        self.commit()
        r = self.receive('--check')
        self.assertIn('rules/added.md', r.stdout)
        self.assertFalse((self.dst / 'rules/added.md').exists(), '--check는 고치지 않음')
        r = self.receive()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.read('rules/added.md'), '새 규칙')
        self.assertIn('덧붙임', self.read('CLAUDE.md'))
        self.assertEqual(self.read('project.json'), '{"mine": 1}')
        self.assertIn('project.json', r.stdout, '틀에서 바뀐 프로젝트 것을 알림')

    def test_stops_on_local_edit(self):
        self.write(self.dst, 'CLAUDE.md', '프로젝트에서 고침')
        self.write(self.src, 'template/CLAUDE.md', '틀에서 고침')
        self.commit()
        self.assertEqual(self.run_at(self.dst, '--local').returncode, 1)
        self.assertEqual(self.receive().returncode, 1)
        self.assertEqual(self.read('CLAUDE.md'), '프로젝트에서 고침')
        self.assertEqual(self.receive('--discard-local').returncode, 0)
        self.assertEqual(self.read('CLAUDE.md'), '틀에서 고침')

    def test_dropped_folder_stays_dropped(self):
        self.write(self.src, 'template/rules/part/a.md', '1')
        self.commit()
        self.receive()
        shutil.rmtree(self.dst / 'rules/part')
        self.write(self.src, 'template/rules/part/b.md', '2')
        self.commit()
        r = self.receive()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((self.dst / 'rules/part').exists())
        self.assertFalse((self.dst / 'rules/part').exists())
        self.assertEqual(self.receive('--add', 'rules/part').returncode, 0)
        self.assertEqual(self.read('rules/part/a.md') + self.read('rules/part/b.md'), '12')

    def test_removed_upstream(self):
        self.write(self.src, 'template/rules/old/x.md', '1')
        self.commit()
        self.receive()
        shutil.rmtree(self.src / 'template/rules/old')
        self.commit()
        self.assertEqual(self.receive().returncode, 0)
        self.assertFalse((self.dst / 'rules/old').exists())

    def test_filled_table_survives(self):
        for rel, titles in self.conf['keep'].items():
            text = self.read(rel)
            at = text.index('# ' + titles[0])
            head = text.index('\n|', at) + 1
            end = text.index('\n\n', head)
            row = '| 공지 | `01_notice.md` | NTC |'
            self.write(self.dst, rel, text[:head] + '\n'.join(text[head:end].split('\n')[:2]) + '\n' + row + text[end:])
            self.assertEqual(self.run_at(self.dst, '--local').returncode, 0, '표를 채운 것은 손댄 것이 아님')
            p = self.src / 'template' / rel
            p.write_text(p.read_text(encoding='utf-8') + '\n새 문단\n', encoding='utf-8')
            self.commit()
            r = self.receive()
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn(row, self.read(rel))
            self.assertIn('새 문단', self.read(rel))
            self.assertIn('최신', self.receive('--check').stdout)

    # ── PR 두 방향 — 가짜 gh로 받은 인자만 적어 둠 ──
    def remotes(self):
        """틀과 프로젝트를 원격이 있는 저장소로 만듦."""
        fake = self.tmp / 'bin'
        fake.mkdir()
        (fake / 'gh').write_text('#!/bin/sh\necho "$@" >> "$GH_LOG"\n'
                                 'if [ "$2" = create ]; then [ -n "$GH_FAIL" ] && exit 1; touch "$GH_LOG.opened"; fi\n'
                                 'if [ "$2" = list ]; then case "$*" in *"--state all"*) [ -f "$GH_LOG.opened" ] && echo \'[{"number": 1}]\' && exit 0;; esac; echo "[]"; fi\n'
                                 'exit 0\n', encoding='utf-8')
        (fake / 'gh').chmod(0o755)
        self.log = self.tmp / 'gh.log'
        self.env = {**os.environ, 'PATH': str(fake) + os.pathsep + os.environ['PATH'], 'GH_LOG': str(self.log),
                    **{'GIT_%s_%s' % (a, b): 't@example.invalid' for a in ('AUTHOR', 'COMMITTER') for b in ('NAME', 'EMAIL')}}
        self.env.pop('GITHUB_ACTIONS', None)
        self.up = self.remote(self.src, 'up.git')
        self.g(self.dst, 'init', '-q', '-b', 'main')
        self.g(self.dst, 'add', '-A')
        self.g(self.dst, 'commit', '-q', '-m', 't')
        self.down = self.remote(self.dst, 'down.git')

    def remote(self, work, name):
        bare = self.tmp / name
        subprocess.run(['git', 'clone', '-q', '--bare', str(work), str(bare)], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(work), 'remote', 'add', 'origin', bare.as_uri()], check=True)
        return bare

    def g(self, at, *args):
        return subprocess.run(['git', '-C', str(at), *args], check=True, capture_output=True, text=True, encoding='utf-8', env=self.env).stdout

    def tool(self, *args):
        return subprocess.run([sys.executable, str(self.dst / 'scripts/receive.py'), '--from', self.up.as_uri(), *args],
                              capture_output=True, text=True, encoding='utf-8', env=self.env)

    @unittest.skipIf(os.name == 'nt', '가짜 gh는 셸 스크립트')
    def test_pr_down(self):
        self.remotes()
        self.assertIn('새 판이 없습니다', self.tool('--pr').stdout)
        self.write(self.src, 'template/rules/added.md', '새 규칙')
        self.g(self.src, 'add', '-A')
        self.g(self.src, 'commit', '-q', '-m', 't')
        self.g(self.src, 'push', '-q', 'origin', 'main')
        r = self.tool('--pr')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        branch = 'template/' + self.g(self.src, 'rev-parse', 'HEAD')[:7]
        self.assertEqual(self.g(self.down, 'show', branch + ':rules/added.md'), '새 규칙')
        self.assertFalse((self.dst / 'rules/added.md').exists(), 'main은 그대로')
        self.assertEqual(self.g(self.dst, 'status', '--porcelain'), '')
        self.assertIn(branch, self.log.read_text(encoding='utf-8'))
        self.assertIn('이미 있습니다', self.tool('--pr').stdout, '같은 판으로 PR을 또 열지 않음')

    @unittest.skipIf(os.name == 'nt', '가짜 gh는 셸 스크립트')
    def test_pr_down_opens_again_after_failure(self):
        self.remotes()
        self.write(self.src, 'template/rules/added.md', '새 규칙')
        self.g(self.src, 'add', '-A')
        self.g(self.src, 'commit', '-q', '-m', 't')
        self.g(self.src, 'push', '-q', 'origin', 'main')
        self.env.update(GITHUB_ACTIONS='true', GH_FAIL='1')
        self.assertEqual(self.tool('--pr').returncode, 1, '권한이 꺼져 있으면 실패로 끝남')
        self.assertEqual(self.tool('--pr').returncode, 1, '건너뛰지 않고 다시 실패로 알림')
        self.env.pop('GH_FAIL')
        r = self.tool('--pr')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('다시 엽니다', r.stdout)
        self.assertIn('이미 있습니다', self.tool('--pr').stdout)

    @unittest.skipIf(os.name == 'nt', '가짜 gh는 셸 스크립트')
    def test_pr_up(self):
        self.remotes()
        rule = next(r for r in sorted(self.shared_files()) if r.startswith('rules/') and r.endswith('.md'))
        text = self.read(rule)
        self.write(self.dst, rule, text + '\n써 보고 고친 문장\n')
        p = self.src / 'template' / rule                                     # 그동안 정본도 다른 자리가 바뀜
        p.write_text('정본에서 더한 첫 줄\n' + p.read_text(encoding='utf-8'), encoding='utf-8')
        self.g(self.src, 'commit', '-q', '-am', 't')
        self.g(self.src, 'push', '-q', 'origin', 'main')
        r = self.tool('--send', '규칙 고침', '--why', '까닭')
        self.assertIn('아직 보내지 않았습니다', r.stdout, r.stderr)
        self.assertNotIn('propose/', self.g(self.up, 'branch'))
        r = self.tool('--send', '규칙 고침', '--why', '까닭', '--yes')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        branch = next(b.strip() for b in self.g(self.up, 'branch').splitlines() if 'propose/' in b)
        got = self.g(self.up, 'show', '%s:template/%s' % (branch, rule))
        self.assertIn('써 보고 고친 문장', got)
        self.assertTrue(got.startswith('정본에서 더한 첫 줄'), '정본의 새 내용을 지우지 않음')
        self.assertIn('규칙 고침', self.g(self.up, 'show', branch + ':repo-change-log.md'))
        self.assertIn('pr create', self.log.read_text(encoding='utf-8'))

    @unittest.skipIf(os.name == 'nt', '가짜 gh는 셸 스크립트')
    def test_pr_up_refuses_project_name(self):
        self.remotes()
        self.write(self.dst, 'CLAUDE.md', self.read('CLAUDE.md') + '\ndemo-repo에서만 쓰는 말\n')
        r = self.tool('--send', '고침', '--yes')
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertNotIn('propose/', self.g(self.up, 'branch'))

    def test_refuses_other_template(self):
        conf = {**self.conf, 'name': 'Other-Template'}
        self.write(self.src, 'template.json', json.dumps(conf, ensure_ascii=False))
        self.write(self.src, 'template/CLAUDE.md', '다른 틀')
        self.commit()
        before = self.read('CLAUDE.md')
        for args in (['--check'], [], ['--discard-local']):
            r = self.receive(*args)
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn('나눠 받습니다', r.stderr)
        self.assertEqual(self.read('CLAUDE.md'), before)

    def test_core_update_refreshes_read_gates(self):
        rec = self.src / 'core/.source.json'                                 # 시험 사본에는 modules/가 없음
        data = json.loads(rec.read_text(encoding='utf-8'))
        data['files'] = {k: v for k, v in data['files'].items() if not k.startswith('modules/')}
        rec.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        self.commit()
        center = self.tmp / 'center'
        shutil.copytree(self.src / 'core', center / 'core', ignore=shutil.ignore_patterns('.source.json'))
        p = center / 'core/base/rules/read-gates.md'
        text = p.read_text(encoding='utf-8')
        self.assertIn('| 모든 작업 |', text)
        p.write_text(text.replace('| 모든 작업 |', '| 모든 작업(새 판) |', 1), encoding='utf-8', newline='\n')
        for cmd in (['init', '-q', '-b', 'main'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'commit', '-q', '-m', 't']):
            subprocess.run(['git', '-C', str(center), *cmd], check=True, capture_output=True)
        r = subprocess.run([sys.executable, str(self.src / 'scripts/receive_core.py'), '--from', str(center)], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn('실패했으니', r.stdout)
        self.assertIn('모든 작업(새 판)', (self.src / 'AGENTS.md').read_text(encoding='utf-8'))

    def test_adopts_copied_project(self):
        (self.dst / '.template.json').unlink()
        self.assertEqual(self.receive().returncode, 0, '내용이 같으면 그대로 이어받음')
        (self.dst / '.template.json').unlink()
        self.write(self.dst, 'CLAUDE.md', '다름')
        self.assertEqual(self.receive().returncode, 1)
        self.assertEqual(self.read('CLAUDE.md'), '다름')


if __name__ == '__main__':
    unittest.main()
