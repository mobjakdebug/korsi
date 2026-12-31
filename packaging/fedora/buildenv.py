"""Prepare an offline Fedora 45 build root from the verified RPM inputs."""
from contextlib import contextmanager
import os
from pathlib import Path
import platform
import shutil
import subprocess as sp
import sys
import tempfile

# The unpacking subprocess uses Python's isolated mode.
if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from inputs import ARCH, HERE, cached_packages, key, require


def unpack(root, packages):
    for package in packages:
        with sp.Popen(['rpm2cpio', package], stdout=sp.PIPE) as convert:
            extract = sp.run(['cpio', '-idmu', '--quiet', '--no-absolute-filenames', '--no-preserve-owner'],
                             cwd=root, stdin=convert.stdout, check=False)
            convert.stdout.close()
            require(convert.wait() == 0 and extract.returncode == 0, f'Cannot extract {package}')


def offline_sandbox():
    require(os.geteuid() != 0 and platform.machine() == ARCH, f'Use a regular user on {ARCH} Linux')
    for tool in ('bwrap', 'cpio', 'rpm2cpio', 'rpmkeys'):
        require(shutil.which(tool), f'Install {tool} to prepare the Fedora build root')
    # Check user namespaces before unpacking several hundred RPMs.
    sandbox = ['bwrap', '--unshare-all', '--unshare-user', '--die-with-parent',
               '--new-session', '--disable-userns']
    sp.run([*sandbox, '--uid', '1000', '--gid', '1000', '--ro-bind', '/', '/',
            '--', '/bin/true'], check=True)
    return sandbox


def extract_root(sandbox, root, locations):
    # The filesystem RPM owns read-only directories like /usr and /var.
    # Extract with DAC override inside the user namespace, with only the
    # disposable destination writable. No host privileges are needed.
    tools_env = {k: os.environ[k] for k in ('PATH', 'LD_LIBRARY_PATH', 'RPM_CONFIGDIR') if k in os.environ}
    # Mount the destination last so a private /dev doesn't hide a root in /dev/shm.
    sp.run([*sandbox, '--uid', '0', '--gid', '0', '--cap-add', 'CAP_DAC_OVERRIDE',
            '--ro-bind', '/', '/', '--dev', '/dev', '--proc', '/proc', '--bind', root, root,
            '--chdir', root, '--', sys.executable, '-IB', HERE / 'buildenv.py', root, *locations],
           env=tools_env, check=True)

    # Fedora creates this symlink in the filesystem RPM's transaction hook.
    # The build root has no package scripts or daemons running in it.
    sbin = root / 'usr/sbin'
    if not sbin.exists() and not sbin.is_symlink():
        parent = sbin.parent
        mode = parent.stat().st_mode & 0o7777
        try:
            parent.chmod(mode | 0o200)
            sbin.symlink_to('bin')
        finally:
            parent.chmod(mode)


@contextmanager
def build_root(cache, target='builder'):
    require(target in ('builder', 'integration'), f'Invalid build root: {target}')
    sandbox = offline_sandbox()
    packages = cached_packages(cache, target)[target]
    with tempfile.TemporaryDirectory(prefix='korsi-rpmbuild-', dir=os.getenv('TMPDIR')) as temp:
        base = Path(temp).resolve()
        root = base / 'root'
        work = base / 'work'
        root.mkdir()
        work.mkdir()
        print(f'Preparing offline {target} root from {len(packages)} Fedora RPMs', flush=True)
        locations = [cache / 'rpms' / name for name in
                     sorted(packages, key=lambda name: (not name.startswith('filesystem-'), name))]
        extract_root(sandbox, root, locations)
        db = root / 'usr/lib/sysimage/rpm'
        db.mkdir(parents=True, exist_ok=True)
        for folder in ('dev', 'proc', 'run', 'tmp', 'var/tmp', 'work', 'rpms'):
            (root / folder).mkdir(exist_ok=True, parents=True)
        for filename, row in (('passwd', 'builder:x:1000:1000:Build user:/tmp:/bin/bash\n'),
                              ('group', 'builder:x:1000:\n')):
            with (root / 'etc' / filename).open('a') as file:
                file.write(row)
        shutil.copyfile(key(cache, False), work / 'fedora45.asc')
        # Expose only the verified closure, including when the cache contains
        # additional RPMS for tests or image construction.
        rpms = base / 'rpms'
        rpms.mkdir()
        for name in packages:
            source = cache / 'rpms' / name
            try:
                os.link(source, rpms / name)
            except OSError:
                shutil.copyfile(source, rpms / name)

        def run(*args, init=False, env=None, **options):
            uid = '0' if init else '1000'
            command = [*sandbox, '--uid', uid, '--gid', uid, '--hostname', 'korsi-fedora-builder', '--clearenv',
                       '--ro-bind', root, '/', '--proc', '/proc', '--dev', '/dev',
                       '--tmpfs', '/run', '--perms', '01777', '--tmpfs', '/tmp',
                       '--perms', '01777', '--tmpfs', '/var/tmp',
                       '--bind', work, '/work', '--chdir', '/work']
            if init:
                command += ['--bind', db, '/usr/lib/sysimage/rpm', '--ro-bind', rpms, '/rpms']
            variables = {'PATH': '/usr/bin:/usr/sbin', 'HOME': '/tmp', 'LC_ALL': 'C.UTF-8', 'TZ': 'UTC',
                         'CARGO_NET_OFFLINE': 'true', **(env or {})}
            for name, val in variables.items():
                command += ['--setenv', name, str(val)]
            return sp.run([*command, '--', *args], check=True, **options)

        # rustc links against Fedora's versioned LLVM in a directory from
        # ld.so.conf.d. Generate its cache without running any RPM triggers or
        # modifying soname links in the extracted filesystem.
        run('ldconfig', '-X', '-C', '/work/ld.so.cache', init=True)
        (work / 'ld.so.cache').replace(root / 'etc/ld.so.cache')
        run('rpmkeys', '--import', '/work/fedora45.asc', init=True)
        # The package files are already extracted. RPM otherwise estimates the
        # payload space against the intentionally read-only sandbox mount.
        try:
            run('rpm', '--define', '_pkgverify_level all', '-i', '--justdb', '--noscripts', '--notriggers',
                '--nosysusers', '--nodeps', '--ignoresize',
                *('/rpms/' + name for name in sorted(packages)), init=True)
        except sp.CalledProcessError:
            raise RuntimeError('Could not register the verified Fedora RPMs in the build root') from None
        yield work, run


if __name__ == '__main__':
    # Executed as an internal subprocess inside the unpacking namespace.
    unpack(sys.argv[1], sys.argv[2:])
