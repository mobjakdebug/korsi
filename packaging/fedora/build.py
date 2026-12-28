"""Build the local Fedora RPMs offline, or sign copies with a disposable lab key."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile

from buildenv import build_root
from inputs import DEFAULT_CACHE, HERE, PINS, digest, quickshell, require


REPO = HERE.parents[1]
EPOCH = 1798329600


def version():
    import tomllib
    with (REPO / 'core/Cargo.toml').open('rb') as file:
        return tomllib.load(file)['package']['version']


def source_archive():
    src = sp.check_output(['./tools/build.sh', '--source'], cwd=REPO, text=True,
                          env=dict(os.environ, SOURCE_DATE_EPOCH=str(EPOCH))).strip()
    return REPO / src


def vendor_archive(path):
    """Package a directory previously populated by `cargo vendor --locked`."""
    require(path.is_dir() and path.name == 'vendor' and not path.is_symlink(), 'Pass the vendor directory')
    require(all(p.is_dir() and not p.is_symlink() and (p / '.cargo-checksum.json').is_file()
                for p in path.iterdir()), 'Invalid vendored Cargo directory')
    name = f'korsi-crates-{version()}.tar.gz'
    output = REPO / 'build' / name
    output.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, prefix=f'.{name}.', delete=False) as file:
        temp = Path(file.name)
        try:
            with sp.Popen(['tar', '--sort=name', '--format=gnu', '--mtime=@0', '--owner=0', '--group=0',
                           '--numeric-owner', '--mode=a=rX,u+w', '-C', path.parent, '-cf', '-', 'vendor'],
                          stdout=sp.PIPE, env=dict(os.environ, LC_ALL='C')) as archive:
                zipped = sp.run(['gzip', '-n'], stdin=archive.stdout, stdout=file, check=False)
                archive.stdout.close()
                require(archive.wait() == 0 and zipped.returncode == 0, 'Could not package the vendored crates')
            temp.replace(output)
        finally:
            temp.unlink(missing_ok=True)
    print(f'{digest(output)}  {output}', flush=True)


def build(args):
    targets = ['runtime', 'app'] if args.package == 'both' else [args.package]
    files = {}
    if 'app' in targets:
        name = f'korsi-{version()}.tar.gz'
        vendor = args.vendor or (REPO / 'build' / f'korsi-crates-{version()}.tar.gz')
        require(vendor.is_file(), 'Provide the local vendored Cargo archive with --vendor')
        archive = args.source or source_archive()
        require(archive.is_file(), f'Missing Korsi source archive: {archive}')
        files['app'] = (HERE / 'korsi.spec', [(archive, name), (vendor, f'korsi-crates-{version()}.tar.gz')])
    if 'runtime' in targets:
        archive = quickshell(args.cache, False)
        files['runtime'] = (HERE / 'korsi-quickshell.spec', [(archive, archive.name)])
    require(args.jobs > 0, 'Use at least one build job')
    args.out.mkdir(parents=True)
    info = {'fedora': PINS['release'], 'builder_lock': PINS['locks']['builder'],
            'source_date_epoch': EPOCH, 'jobs': args.jobs, 'packages': {}}

    # Each sandbox has a new host directory. Keep its *internal* path fixed:
    # RPM 6 records absolute paths in the SRPM's expanded spec, and Quickshell
    # stores the compiler options (including path maps) for diagnostics.
    with build_root(args.cache) as (work, run):
        for target in targets:
            spec, sources = files[target]
            top = work / target
            (top / 'SOURCES').mkdir(parents=True)
            for path, name in sources:
                shutil.copyfile(path, top / 'SOURCES' / name)
                (top / 'SOURCES' / name).chmod(0o644)
                os.utime(top / 'SOURCES' / name, (EPOCH, EPOCH))
            shutil.copyfile(spec, top / spec.name)
            (top / spec.name).chmod(0o644)
            os.utime(top / spec.name, (EPOCH, EPOCH))
            inside = f'/work/{top.name}'
            macros = {'_topdir': inside, '_buildhost': 'korsi-builder', 'use_source_date_epoch_as_buildtime': 1,
                      '_smp_build_ncpus': args.jobs, 'korsi_test_release': args.app_release}
            command = ['rpmbuild', '-ba', f'{inside}/{spec.name}']
            for macro, val in macros.items():
                command += ['--define', f'{macro} {val}']
            print(f'Building {spec.stem}; {args.out / (target + ".log")}', flush=True)
            with (args.out / f'{target}.log').open('wb') as log:
                run('bash', '-c', 'umask 022; exec "$@"', 'rpmbuild', *command,
                    env={'SOURCE_DATE_EPOCH': EPOCH, 'CARGO_BUILD_JOBS': args.jobs},
                    stdout=log, stderr=sp.STDOUT)
            archives = sorted(top.glob('RPMS/*/*.rpm')) + sorted(top.glob('SRPMS/*.rpm'))
            require(len(archives) == 2, f'Expected one binary and one source RPM for {target}')
            inputs = {name: digest(top / 'SOURCES' / name) for _, name in sources}
            outputs = {}
            for rpm in archives:
                shutil.copyfile(rpm, args.out / rpm.name)
                outputs[rpm.name] = digest(args.out / rpm.name)
                print(f'{outputs[rpm.name]}  {rpm.name}', flush=True)
            info['packages'][target] = {'spec': digest(top / spec.name), 'sources': inputs, 'rpms': outputs}
    (args.out / 'buildinfo.json').write_text(json.dumps(info, sort_keys=True, indent=2) + '\n')


def sign_test(args):
    packages = [(args.runtime, 'runtime.rpm'), (args.first, 'app1.rpm')]
    if args.second:
        packages.append((args.second, 'app2.rpm'))
    if args.previous:
        packages.append((args.previous, 'previous.rpm'))
    args.out.mkdir(parents=True)
    with build_root(args.cache) as (work, run):
        for source, name in packages:
            shutil.copyfile(source, work / name)
        run('bash', '-euo', 'pipefail', '-c', '''
umask 077
export GNUPGHOME=$(mktemp -d /tmp/korsi-key.XXXXXXXX)
trap 'gpgconf --kill all; rm -rf -- "$GNUPGHOME"' EXIT
gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key \
    'Korsi disposable package test <local-test@korsi.invalid>' ed25519 sign 1d
id=$(gpg --batch --with-colons --list-secret-keys | awk -F: '$1=="fpr" {print $10; exit}')
gpg --batch --armor --export "$id" > local-test.asc
mkdir "$GNUPGHOME/db"
verify=(rpmkeys --dbpath "$GNUPGHOME/db" --define '_pkgverify_level all')
"${verify[@]}" --import local-test.asc
entries=('runtime.rpm korsi-quickshell 0.3.2-1.fc45' "app1.rpm korsi $KORSI_EVR-1.fc45")
if [[ -f app2.rpm ]]; then entries+=("app2.rpm korsi $KORSI_EVR-2.fc45"); fi
if [[ -f previous.rpm ]]; then entries+=('previous.rpm korsi 0.4.0~dev.3-1.fc45'); fi
files=()
for entry in "${entries[@]}"; do
    read -r file name release <<< "$entry"
    [[ $(rpm -qp --qf '%{NAME} %{EVR} %{ARCH}' "$file") == "$name $release x86_64" ]]
    if "${verify[@]}" -K "$file"; then exit 1; fi
    files+=("$file")
done
rpmsign --key-id "$id" --addsign "${files[@]}"
"${verify[@]}" -Kv "${files[@]}"
''', env={'KORSI_EVR': version().replace('-', '~')})
        for name in ['local-test.asc', *(name for _, name in packages)]:
            shutil.copyfile(work / name, args.out / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    sub = parser.add_subparsers(dest='command', required=True)
    vendor = sub.add_parser('vendor-archive', help='pack a directory populated by cargo vendor')
    vendor.add_argument('vendor', type=Path)
    rpm = sub.add_parser('rpm', help='build fresh binary and source RPMs without network access')
    rpm.add_argument('package', choices=['runtime', 'app', 'both'])
    rpm.add_argument('out', type=Path, help='new directory for RPMs and build logs')
    rpm.add_argument('--source', type=Path, help='existing Korsi archive, for an independent rebuild')
    rpm.add_argument('--vendor', type=Path, help='existing vendored Cargo archive')
    rpm.add_argument('--app-release', type=int, choices=[1, 2], default=1)
    rpm.add_argument('--jobs', type=int, default=2)
    sign = sub.add_parser('sign-test', help='sign disposable copies for offline testing')
    sign.add_argument('--previous', type=Path, help='include the unsigned 0.4.0-dev.3 release-1 application')
    sign.add_argument('out', type=Path, help='new directory for signed test RPMs')
    for option in ('runtime', 'first'):
        sign.add_argument(option, type=Path)
    sign.add_argument('second', type=Path, nargs='?', help='release-2 RPM for upgrade tests; omit for ISO-only builds')
    args = parser.parse_args()
    require(os.geteuid() != 0, 'Run the build tools as a regular user')
    args.cache = args.cache.resolve()
    if args.command == 'vendor-archive':
        vendor_archive(args.vendor.resolve())
    elif args.command == 'rpm':
        build(args)
    else:
        sign_test(args)


if __name__ == '__main__':
    main()
