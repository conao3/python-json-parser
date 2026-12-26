# CI execution time

One measured opportunity in .github/workflows/ci.yml. Resolve the Poetry interpreter once with `py=$(poetry env info --executable)` after installation. Run `"$py" -m unittest discover -s tests -v` and `"$py" -m mypy src` in the same shell with fail-fast enabled.

Median paired saving is 0.500031218 execution seconds per job, about 1.00 aggregate runner second across two jobs if both behave like this VM. Parallel jobs can overlap. This estimate excludes queueing, installation and actual analysis. It measures launcher overhead with a no-op and a version query. Confirm on both matrix versions before adoption.

Codex Cloud CPython 3.12.14, active virtualenv with locked dependencies and separate Poetry 2.5.3 on PATH. A uses two Poetry launches. B includes interpreter discovery. One warmup pair precedes five measured pairs.

```text
A_ns        B_ns
1774196478  1153233164
1549552178  1049520960
1644148279  1380548640
1728695474  1039053252
1602758337  1359220677
```

```python
import subprocess,time,statistics
def measure(cmd):
    t=time.perf_counter_ns()
    out=subprocess.check_output(cmd.split())
    return time.perf_counter_ns()-t,out.strip()
def pair():
    a,x=measure("poetry run python -c pass")
    c,_=measure("poetry run mypy --version")
    b,path=measure("poetry env info --executable")
    d,_=measure(path.decode()+" -c pass")
    e,_=measure(path.decode()+" -m mypy --version")
    return a+c,b+d+e
pair()
pairs=[pair() for i in range(5)]
print(pairs,statistics.median(a-b for a,b in pairs))
```

## Workflow checks

The sole workflow tests distinct Python versions 3.11 and 3.14, cancels superseded runs by ref and limits jobs to 15 minutes. Both actions use release tags matching actions.lock. No Nix, Cargo, forced single-job builds, duplicate builds or explicit source compilation. Each job installs Poetry via pipx and dependencies without an explicit cache. Cache restore costs and cold install savings are unmeasured, so caching is excluded from the count. No workflow or lock changes.
