"""Export a self-contained, sanitized audit bundle; never includes .env/DSH home."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import zipfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('batch', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((args.batch/'manifest.json').read_text(encoding='utf-8'))
    project_root = Path(__file__).resolve().parents[1]
    experiment = args.batch.resolve().parent.parent.name
    if experiment not in {'phase3', 'phase4', 'phase5', 'phase6'}:
        raise SystemExit('Expected a batch under phase3/runs, phase4/runs, phase5/runs or phase6/runs')
    if not (args.batch/'summary.json').exists():
        raise SystemExit('A complete batch must pass analyze.py before export.')
    # Synthetic absolute paths preserve path-audit semantics after sanitization.
    replacements = [(manifest['workspace_root'], r'W:\workspaces'),
                    (str(Path(__file__).resolve().parents[1]), r'P:\project')]

    def redact(value):
        if isinstance(value, str):
            for source, dest in replacements:
                value = value.replace(source, dest).replace(source.replace('\\', '/'), dest)
                value = value.replace(source.replace('\\', '\\\\'), dest)
            value = re.sub(r'[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s\"\']+', lambda _: r'C:\Users\REDACTED', value, flags=re.I)
            if re.search(r'(?i)(?:sk-[a-z0-9]{20,}|DEEPSEEK_API_KEY\s*=\s*[a-z0-9]{16,})', value):
                raise ValueError('Possible credential in export; refusing to write bundle')
            return value
        if isinstance(value, list):
            return [redact(v) for v in value]
        if isinstance(value, dict):
            return {k: redact(v) for k, v in value.items()}
        return value

    def encode(value):
        return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8')

    members = {}
    for name in ('manifest.json', 'scores.json', 'summary.json'):
        value = redact(json.loads((args.batch/name).read_text(encoding='utf-8')))
        if name == 'manifest.json':
            value['sources'] = {p.replace('\\', '/'): digest for p, digest in value['sources'].items()}
        members[name] = encode(value)
    if (args.batch/'index-comparison.json').exists():
        members['index-comparison.json'] = encode(redact(json.loads((args.batch/'index-comparison.json').read_text(encoding='utf-8'))))
    for source in (args.batch/'sources').rglob('*'):
        if source.is_file():
            # Exact code snapshots preserve their declared hashes; reject if sensitive.
            data = source.read_bytes()
            if redact(data.decode('utf-8')) != data.decode('utf-8'):
                raise ValueError(f'Source snapshot needs manual redaction: {source.name}')
            members[source.relative_to(args.batch).as_posix()] = data
    for source in (Path(__file__).resolve().parents[1]/'phase1/spill-retrieval/test').glob('*.test.mjs'):
        members['sources/phase1/spill-retrieval/test/'+source.name] = source.read_bytes()
    for name in ('phase1/spill-retrieval/pnpm-lock.yaml', 'phase1/profile/package.json', 'phase1/profile/pnpm-workspace.yaml', 'phase0/bin/dsh.cmd'):
        source = Path(__file__).resolve().parents[1]/name
        members['sources/'+name] = source.read_bytes()
    documentation = ['README.md', 'phase3/DEVELOPMENT-NOTES.md', 'phase3/analyze.py',
                     'phase3/test_protocol.py', 'phase3/export.py', 'phase1/spill-retrieval/pnpm-lock.yaml',
                     f'{experiment}/README.md', f'{experiment}/RESULTS.md', f'{experiment}/report.py']
    for optional in ('INCOMPLETE-20261104.md', 'DEVELOPMENT-NOTES.md', 'BY-TASK.md'):
        documentation.append(f'{experiment}/{optional}')
    for name in dict.fromkeys(documentation):
        source = Path(__file__).resolve().parents[1]/name
        if source.exists():
            members['documentation/'+name] = redact(source.read_text(encoding='utf-8')).encode('utf-8')
    for trial in manifest['trials']:
        for arm in manifest['arms']:
            relative = Path(arm)/trial['trial_id']
            directory = args.batch/relative
            for name in ('run.json',):
                members[(relative/name).as_posix()] = encode(redact(json.loads((directory/name).read_text(encoding='utf-8'))))
            for name in ('prompt.txt', 'stderr.txt'):
                members[(relative/name).as_posix()] = redact((directory/name).read_text(encoding='utf-8-sig')).encode('utf-8')
            for name in ('events.ndjson', 'audit.ndjson'):
                rows = [json.loads(line) for line in (directory/name).read_text(encoding='utf-8-sig').splitlines() if line.strip()]
                if name == 'audit.ndjson':
                    # Rehash redacted messages and rewrite references so the de-duplicated
                    # request history remains reconstructable after sanitization.
                    mapping = {}
                    for row in rows:
                        if row['type'] == 'model_request':
                            for entry in row['messages']:
                                old = entry['sha256']
                                if 'message' in entry:
                                    clean = redact(entry['message'])
                                    digest = hashlib.sha256(encode(clean)).hexdigest()
                                    mapping[old] = digest
                                    entry['message'] = clean
                                entry['sha256'] = mapping[old]
                clean = b'\n'.join(encode(redact(row)) for row in rows)+b'\n'
                members[(relative/(name+'.gz')).as_posix()] = gzip.compress(clean, mtime=0)
    members['README.txt'] = (
        'Sanitized experiment bundle. Credentials and local DSH home are excluded.\n'
        'Output paths and usernames are redacted; raw private logs remain on the originating machine.\n'
        'Request-message hashes were recalculated after redaction. Exact source snapshots retain original hashes.\n'
        'The source tree also includes dependency locks, loader support and tests for reproduction; EXPORT-SHA256.json covers all members.\n'
        'Decompress *.ndjson.gz before inspecting complete model/tool trajectories.\n'
        'To rescore: decompress the logs in place, then run python documentation/phase3/analyze.py .\n'
        'That analysis file includes the documented issued-URI ownership fix; sources/ preserves the original frozen analyzer.\n'
        'summary.json is descriptive for this synthetic matrix, not a code-repair benchmark.\n'
        f'Read documentation/{experiment}/README.md for protocol and limitations.\n'
    ).encode()
    hashes = {name: hashlib.sha256(data).hexdigest() for name, data in sorted(members.items())}
    members['EXPORT-SHA256.json'] = encode(hashes)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(members.items()):
            archive.writestr(name, data)
    with zipfile.ZipFile(args.output) as archive:
        assert archive.testzip() is None
        for name, digest in hashes.items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest
    print(f'Exported and verified {len(members)} files: {args.output}')


if __name__ == '__main__':
    main()
