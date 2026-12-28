"""Runs inside the container. Reads one JSON job per line and writes one JSON result per line.

Every job gets its own process with CPU, memory and time limits, so code that hangs, crashes or
eats memory loses only its own job.
"""
import concurrent.futures, contextlib, io, json, os, random, subprocess, sys

sys.path.insert(0, '/app')
SECONDS = int(os.environ.get('SECONDS_PER_JOB', '40'))
MIN_TESTS = 30
MIN_DIFFERENT = 10  # some problems only allow a small range, such as n <= 20


def norm_for(any_order):
    def norm(v):
        if isinstance(v, float):
            return round(v, 4)
        if isinstance(v, list):
            v = [norm(x) for x in v]
            return sorted(v, key=repr) if any_order else v
        return v
    return norm


def verify(job):
    from limits import broken_limits
    from runcode import run, same, show, signature, submission
    sig = signature(job['snippet'])
    problem = {'norm': norm_for(job.get('anyOrder')), 'inplace': job.get('inplace', False)}

    def fail(why, detail=''):
        return {'ok': False, 'why': why, 'detail': str(detail)[:300]}

    for args, want in job['examples']:
        got = run(job['good'], problem, args, sig)
        if not same(problem, got, ('ok', want)):
            return fail('good solution fails an example', f'{show(args)} gave {got}, want {show(want)}')

    tests = [args for args, _ in job['examples']]
    if job.get('inputs') is not None:
        made = job['inputs']
    else:
        ns, rng = {}, random.Random(job['slug'])
        try:
            exec(compile(job['generator'], '<generator>', 'exec'), ns)
            made = [json.loads(json.dumps(list(ns['generate'](rng)))) for _ in range(job.get('tests', 150))]
        except Exception as e:
            return fail('input generator crashed', f'{type(e).__name__}: {e}')
    names = [n for n, _ in sig[1]]
    valid = [a for a in made if len(a) == len(names) and not broken_limits(job['constraints'], names, a)]
    if len(valid) < MIN_TESTS or len({show(a) for a in valid}) < MIN_DIFFERENT:
        return fail('too few different valid inputs', f'{len(valid)} of {len(made)} were valid')
    tests += valid

    wants = [run(job['good'], problem, a, sig) for a in tests]
    for a, w in zip(tests, wants):
        if w[0] != 'ok':
            return fail('good solution fails a random input', f'{show(a)}: {w}')
    if job.get('slow'):
        agreed = 0
        for a, w in zip(tests, wants):
            got = run(job['slow'], problem, a, sig)
            if got[0] == 'timeout':
                continue
            if not same(problem, got, w):
                return fail('the two solutions disagree', f'{show(a)}: {w} against {got}')
            agreed += 1
        if agreed < len(tests) // 2:
            return fail('slow solution times out too often to check', f'{agreed} of {len(tests)}')

    def judge_code(code):
        try:
            compile(code, '<user>', 'exec')
        except SyntaxError:
            return None
        fails = [(a, w, g) for a, w in zip(tests, wants) if not same(problem, g := run(code, problem, a, sig), w)]
        if not fails:
            return None
        args, want, got = min(fails, key=lambda f: len(show(f[0])))
        return {'failRate': round(len(fails) / len(tests), 3), 'submission': submission(sig, args, want, got)}

    return {'ok': True, 'tests': len(tests), 'bugs': [judge_code(c) for c in job.get('bugs', [])],
            'wrong': judge_code(job['wrong']) if job.get('wrong') else None}


def one():
    """Child process: one job on stdin, one result on the original stdout."""
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (SECONDS, SECONDS))
    resource.setrlimit(resource.RLIMIT_AS, (512 * 2 ** 20,) * 2)
    job = json.loads(sys.stdin.read())
    # Printing from the code under test must not end up in the results.
    real = os.dup(1)
    os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            result = verify(job)
    except BaseException as e:
        result = {'ok': False, 'why': 'crashed', 'detail': f'{type(e).__name__}: {e}'[:300]}
    os.write(real, json.dumps(result).encode())


def outer(line):
    slug = json.loads(line)['slug']
    try:
        p = subprocess.run([sys.executable, '-I', __file__, '--one'], input=line.encode(), capture_output=True,
                           timeout=SECONDS + 5)
        result = json.loads(p.stdout)
    except subprocess.TimeoutExpired:
        result = {'ok': False, 'why': 'took too long', 'detail': ''}
    except ValueError:
        result = {'ok': False, 'why': 'process died', 'detail': f'exit {p.returncode}'}
    return json.dumps({'slug': slug, **result})


if __name__ == '__main__':
    if '--one' in sys.argv:
        one()
    else:
        with concurrent.futures.ThreadPoolExecutor(int(os.environ.get('WORKERS', '4'))) as pool:
            for result in pool.map(outer, (l for l in sys.stdin if l.strip())):
                print(result, flush=True)
