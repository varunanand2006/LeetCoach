"""Run code we didn't write, inside a container that can't reach the network or this computer's files.

    from sandbox import run_jobs
"""
import json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FINETUNE = os.path.dirname(HERE)
# Pinned by digest, so the image can't change underneath the results.
IMAGE = 'python@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f'
WORKERS = 4


def command(seconds):
    mount = lambda src, dst: ['-v', f'{os.path.abspath(src)}:/app/{dst}:ro']
    return ['docker', 'run', '--rm', '-i', '--network', 'none', '--read-only', '--tmpfs', '/tmp:size=64m,noexec',
            '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--user', '65534:65534',
            '--memory', '3g', '--memory-swap', '3g', '--cpus', str(WORKERS), '--pids-limit', '128',
            '-e', f'WORKERS={WORKERS}', '-e', f'SECONDS_PER_JOB={seconds}', '-e', 'PYTHONDONTWRITEBYTECODE=1',
            *mount(os.path.join(HERE, 'worker.py'), 'worker.py'),
            *mount(os.path.join(FINETUNE, 'runcode.py'), 'runcode.py'),
            *mount(os.path.join(FINETUNE, 'limits.py'), 'limits.py'),
            IMAGE, 'python', '-I', '/app/worker.py']


def run_jobs(jobs, timeout=3600, seconds=40):
    """Results in the same order as the jobs."""
    if not jobs:
        return []
    p = subprocess.run(command(seconds), input='\n'.join(map(json.dumps, jobs)).encode(), capture_output=True, timeout=timeout)
    results = [json.loads(l) for l in p.stdout.decode().splitlines()]
    if p.returncode or [r['slug'] for r in results] != [j['slug'] for j in jobs]:
        raise RuntimeError(f'sandbox failed (exit {p.returncode}): {p.stderr.decode(errors="replace")[-500:]}')
    return results
