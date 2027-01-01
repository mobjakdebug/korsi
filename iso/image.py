"""Assemble a local-only Fedora 45 x86-64 UEFI installer without network access."""
import argparse
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
from xml.etree import ElementTree as ET

from image_inputs import (ARCH, DEFAULT_CACHE, HERE, REPO_LOCK, SETTINGS, cached_packages,
                          netinst, parse_lock)
from inputs import FINGERPRINT, RELEASE, check, digest, key, require

VERSION = '0.6.0-dev.3'
EPOCH = 1798329600
LABEL = 'KORSI-45-X86_64'
SERIAL_TITLE = 'Install Korsi on Fedora 45 (serial console)'
PLANNER_TITLE = 'Review disks in Forma (serial install)'
DISK_GUID = '1d6b670b-3eaa-4a6a-a42d-6c6bf1278368'
EFI_GUID = 'c12a7328-f81f-11d2-ba4b-00a0c93ec93b'
NAME = f'korsi-{VERSION}-fedora{RELEASE}-{ARCH}-uefi-lab.iso'
ENV = dict(os.environ, LC_ALL='C', TZ='UTC', SOURCE_DATE_EPOCH=str(EPOCH))
TOOLS = ('rpm', 'rpmkeys', 'rpm2cpio', 'cpio', 'gpg', 'gpgv', 'xorriso', 'createrepo_c',
         'mkfs.fat', 'mmd', 'mcopy')
FEDORA_FILES = ('.discinfo', 'Fedora-Legal-README.txt', 'LICENSE', 'images/install.img',
                 'images/pxeboot/vmlinuz', 'images/pxeboot/initrd.img', 'EFI/BOOT/BOOTX64.EFI',
                 'EFI/BOOT/grubx64.efi', 'EFI/BOOT/mmx64.efi', 'EFI/BOOT/fonts/unicode.pf2')
THEME_FILES = ('menu.txt', 'guide.txt', 'boot.pf2', 'fold.jpg', 'panel.png', 'guide.png',
               *(f'active_{part}.png' for part in 'nw n ne w c e sw s se'.split()),
               *(f'icons/{icon}.png' for icon in ('monitor', 'square', 'book-open', 'power')))
REPORT_QUERY = '%{NAME}\t%{EVR}\t%{ARCH}\t%{SOURCERPM}\t%{LICENSE}\t%{LONGSIZE}\n'
REPORT_FIELDS = ('name.arch', 'evr', 'sourcerpm', 'rpm_license', 'iso_path', 'sha256',
                 'rpm_bytes', 'logical_installed_bytes')


def run(*command, **kwargs):
    return sp.run(command, check=True, env=ENV, **kwargs)


def output(*command, **kwargs):
    return run(*command, stdout=sp.PIPE, text=True, **kwargs).stdout


def rpm_headers(paths, db, query):
    return [line.split('\t') for line in output('rpm', '--dbpath', db, '-qp', '--qf', query,
                                                *paths).splitlines()]


def comparison_query():
    # RPM 6 renamed PAYLOADDIGEST. Unknown tags can yield empty output and exit 0.
    tags = output('rpm', '--querytags').splitlines()
    payload = 'PAYLOADSHA256' if 'PAYLOADSHA256' in tags else 'PAYLOADDIGEST'
    require(payload in tags and 'SHA256HEADER' in tags, 'Missing RPM header or payload digest tag')
    return '%{NAME}\t%{EVR}\t%{ARCH}\t%{SHA256HEADER}\t%{' + payload + '}\n'


def stage_korsi(signed, originals, tree, scratch):
    keys = scratch / 'keys'
    keys.mkdir(mode=0o700)
    signature = ['rpmkeys', '--dbpath', keys]
    public = tree / 'verify/korsi-local.asc'
    shutil.copyfile(signed / 'local-test.asc', public)
    data = output('gpg', '--no-options', '--homedir', keys, '--batch', '--with-colons',
                  '--show-keys', public)
    certs = [line.split(':')[9] for line in data.splitlines() if line.startswith('fpr:')]
    require(len(certs) == 1 and re.fullmatch(r'[0-9A-F]{40}', certs[0]),
            'Expected one disposable Korsi signing key')
    require(certs[0] != FINGERPRINT, 'Expected separate Korsi and Fedora keys')
    run(*signature, '--import', public)
    query = comparison_query()
    copies = [(signed / 'app1.rpm', 'korsi', f'{VERSION.replace("-", "~")}-1.fc{RELEASE}'),
              (signed / 'runtime.rpm', 'korsi-quickshell', f'0.3.2-1.fc{RELEASE}')]
    info = {}
    for original, (file, package, evr) in zip(originals, copies, strict=True):
        path = tree / 'Packages' / package[0] / f'{package}-{evr}.{ARCH}.rpm'
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, path)
        verified = output(*signature, '--define', '_pkgverify_level all', '-Kv', path)
        sig = rf'signature, key (?:ID {certs[0][-8:]}|fingerprint: {certs[0]}): OK$'
        require(re.search(sig, verified, re.I | re.M), f'Missing Korsi signature: {file}')
        # Only the unsigned reference build uses digest-only verification.
        # Compare its header and payload with the verified, signed copy above.
        output(*signature, '--define', '_pkgverify_level digest', '-Kv', original)
        row, base = rpm_headers([path, original], keys, query)
        require(len(row) == 5 and row[:3] == [package, evr, ARCH] and row == base
                and all(re.fullmatch(r'[0-9a-f]{64}', value) for value in row[3:]),
                f'The signed package differs from the expected RPM: {file}')
        info[str(path.relative_to(tree))] = {'unsigned': digest(original), 'signed': digest(path)}
    return certs[0], info


def extract_media(media, tree, *, efi_only=False):
    command = ['xorriso', '-abort_on', 'FAILURE', '-osirrox', 'on', '-indev', media]
    for name in FEDORA_FILES:
        if efi_only and not name.startswith('EFI/BOOT/'):
            continue
        # The lab ISO has read-only directories. If xorriso creates them it
        # restores mode 0555, blocking later extracts and the new GRUB files.
        target = tree / name
        target.parent.mkdir(parents=True, exist_ok=True)
        command += ['-extract', '/' + name, target]
    run(*command)


def stage_fedora(cache, tree):
    plan = parse_lock((cache / REPO_LOCK).read_bytes())
    for source in cached_packages(cache):
        spec = plan[source.name]
        target = tree / spec['location']
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        check(target, spec)
    shutil.copyfile(key(cache, False), tree / 'verify/fedora45.asc')
    # The Fedora netinst runtime has librpm but omits the rpmkeys executable.
    # Use the matching executable from the verified release RPM.
    (rpm,) = (tree / info['location'] for name, info in plan.items()
              if re.fullmatch(r'rpm-[0-9].*\.x86_64\.rpm', name))
    target = tree / 'verify/rpmkeys'
    with target.open('wb') as file, sp.Popen(['rpm2cpio', rpm], env=ENV, stdout=sp.PIPE) as archive:
        try:
            run('cpio', '--quiet', '-i', '--to-stdout', './usr/bin/rpmkeys',
                stdin=archive.stdout, stdout=file)
        finally:
            archive.stdout.close()
        require(archive.wait() == 0 and target.stat().st_size, 'Could not extract Fedora rpmkeys')
    return {spec['location'] for spec in plan.values()}


def package_inventory(tree, packages, db, report):
    """Generate the guest inventory and a host-only report from the same staged RPMs."""
    names = set()
    rows = []
    headers = rpm_headers(packages, db, REPORT_QUERY)
    for path, (name, evr, arch, source, license_, size) in zip(packages, headers, strict=True):
        require(name not in names and arch in (ARCH, 'noarch') and re.fullmatch(r'[A-Za-z0-9_+.-]+', name),
                f'Unexpected package name or architecture: {name}.{arch}')
        require(source.endswith('.src.rpm') and license_ not in ('', '(none)') and size.isdecimal(),
                f'Missing source, license or size for {name}.{arch}')
        names.add(name)
        rows.append((f'{name}.{arch}', evr, source, license_, path.relative_to(tree).as_posix(),
                     digest(path), path.stat().st_size, int(size)))
    rows.sort()
    (tree / 'packages.txt').write_text(''.join(f'{name} {evr}\n' for name, evr, *_ in rows))
    with report.open('x', encoding='utf-8', newline='') as file:
        writer = csv.writer(file, delimiter='\t', lineterminator='\n')
        writer.writerow(REPORT_FIELDS)
        writer.writerows(rows)
    return names


def build_repository(tree, scratch, packages):
    db = scratch / 'rpmdb'
    db.mkdir()
    run('rpmkeys', '--dbpath', db, '--import', tree / 'verify/fedora45.asc',
        tree / 'verify/korsi-local.asc')
    names = package_inventory(tree, packages, db, scratch / 'packages.tsv')

    # Offer one software selection, including if the user reopens the spoke.
    comps = ET.Element('comps')
    group = ET.SubElement(comps, 'group')
    environment = ET.SubElement(comps, 'environment')
    for parent, code, name in ((group, 'korsi-desktop', 'Korsi desktop packages'),
                               (environment, 'korsi-desktop-environment', 'Korsi on Fedora 45')):
        ET.SubElement(parent, 'id').text = code
        ET.SubElement(parent, 'name').text = name
        ET.SubElement(parent, 'description').text = 'Fedora Linux with Niri and Lahaf Studio'
    ET.SubElement(group, 'default').text = 'false'
    ET.SubElement(group, 'uservisible').text = 'false'
    package_list = ET.SubElement(group, 'packagelist')
    for name in sorted(names):
        ET.SubElement(package_list, 'packagereq', type='mandatory').text = name
    ET.SubElement(ET.SubElement(environment, 'grouplist'), 'groupid').text = 'korsi-desktop'
    xml = scratch / 'comps.xml'
    ET.ElementTree(comps).write(xml, encoding='utf-8', xml_declaration=True)
    run('createrepo_c', '--workers=1', '--no-database', '--checksum=sha256',
        '--general-compress-type=gz', f'--revision={EPOCH}', '--set-timestamp-to-revision',
        '-g', xml, tree)


def stage_planner(tree, packages):
    """Optional storage preview. Reuse the verified RPMs already on the image."""
    from guest import PACKAGES

    records = {}
    for path in packages:
        name = path.name.rsplit('-', 2)[0]
        if name in PACKAGES:
            require(name not in records and path.name.endswith('.x86_64.rpm'), f'Unexpected planner package: {name}')
            records[name] = {'path': path.relative_to(tree).as_posix(), 'sha256': digest(path)}
    require(records.keys() == set(PACKAGES), 'Missing planner packages')
    folder = tree / 'planner'
    folder.mkdir()
    (folder / 'runtime.json').write_text(json.dumps(records, sort_keys=True, indent=2) + '\n')
    shutil.copyfile(HERE / 'guest.py', folder / 'guest.py')
    sources = ['planner.qml', 'iso/HostShortcuts.qml', 'iso/InstallBanner.qml', 'iso/InstallPane.qml',
               'iso/InstallFooter.qml', 'iso/InstallWelcome.qml', 'iso/InstallDisks.qml', 'iso/InstallKeyboard.qml',
               'iso/InstallPlan.qml',
               'themes/Catalog.js', 'forma/qmldir', *(f'forma/{p.name}' for p in (HERE.parent / 'forma').glob('*.qml'))]
    for name in sorted(sources):
        source = HERE.parent / name
        require(source.is_file() and not source.is_symlink(), f'Missing planner source: {name}')
        (folder / name).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source, folder / name)
    return {str(p.relative_to(tree)) for p in folder.rglob('*') if p.is_file()}


def kickstart(tree, fedora, private, *, planner=frozenset()):
    checks = sorted(fedora | private | {str(p.relative_to(tree)) for p in (tree / 'repodata').iterdir()}
                    | {'packages.txt', 'verify/fedora45.asc', 'verify/korsi-local.asc', 'verify/rpmkeys'} | planner)
    rows = '\n'.join(f'{digest(tree / name)}  {name}' for name in checks)
    template = (HERE / 'kickstart.ks').read_text()
    for tag, value in (('CHECKSUMS', rows), ('FEDORA_RPMS', ' '.join(sorted(fedora))),
                       ('KORSI_RPMS', ' '.join(sorted(private)))):
        require(template.count(f'@{tag}@') == 1, f'Expected one {tag} marker in Kickstart')
        template = template.replace(f'@{tag}@', value)
    (tree / 'korsi.ks').write_text(template)
    if planner:
        # Both choices verify the exact same media first. Only the separate
        # Forma entry opens the planner before the manual Anaconda summary.
        require('planner/guest.py' in planner and template.count('\n%post ') == 1, 'Missing planner or post script')
        session = (HERE / 'planner.ks').read_text().rstrip()
        (tree / 'forma.ks').write_text(template.replace('\n%post ', f'\n{session}\n\n%post '))


def menu_config(with_planner):
    config = (HERE / 'grub.cfg').read_text()
    require(config.count(LABEL) == 5, 'GRUB config does not match the image volume label')
    if with_planner:
        # Keep both original choices. The extra row uses the same kernel,
        # serial console, interactive summary and privacy options.
        serial = [block for block in config.split('\n\n') if block.startswith(f"menuentry '{SERIAL_TITLE}' ")]
        anchor = "menuentry 'Power off'"
        require(len(serial) == 1 and serial[0].endswith('\n}') and serial[0].count(':/korsi.ks ') == 1
                and config.count(anchor) == 1,
                'Expected the serial installer and power off entries')
        entry = serial[0].replace(SERIAL_TITLE, PLANNER_TITLE).replace(':/korsi.ks ', ':/forma.ks ')
        config = config.replace(anchor, f'{entry}\n\n{anchor}')
    return config.encode()


def stage_menu(tree, *, with_planner=False):
    efi = tree / 'EFI/BOOT'
    config = menu_config(with_planner)
    for name in ('grub.cfg', 'BOOT.conf'):
        (efi / name).write_bytes(config)
    (efi / 'theme/icons').mkdir(parents=True)
    for name in THEME_FILES:
        source = HERE / 'theme' / name
        require(source.is_file() and not source.is_symlink(), f'Missing boot menu asset: {name}')
        shutil.copyfile(source, efi / 'theme' / name)
    if with_planner:
        menu = efi / 'theme/menu.txt'
        rows = menu.read_text()
        require(rows.count('item_height = 42') == 1, 'Expected the four-row menu theme')
        menu.write_text(rows.replace('item_height = 42', 'item_height = 34'))
    notices = tree / 'licenses'
    notices.mkdir()
    assets = HERE.parent / 'assets'
    shutil.copyfile(assets / 'fonts/Inter-OFL.txt', notices / 'Inter-OFL.txt')
    shutil.copyfile(assets / 'fonts/Vazirmatn-OFL.txt', notices / 'Vazirmatn-OFL.txt')
    for name in ('LICENSE', 'FEATHER-LICENSE'):
        shutil.copyfile(assets / 'icons/lucide' / name, notices / f'Lucide-{name}')


def build_efi(tree, scratch, *, with_planner=False):
    stage_menu(tree, with_planner=with_planner)
    efi = tree / 'EFI/BOOT'
    fat = scratch / 'efiboot.img'
    with fat.open('wb') as file:
        file.truncate(16 * 1024 * 1024)
    run('mkfs.fat', '--invariant', '-F', '16', '-n', 'KORSI_EFI', '-i', '4b4f5253', fat)
    for name in ('EFI', 'EFI/BOOT', 'EFI/BOOT/fonts', 'EFI/BOOT/theme', 'EFI/BOOT/theme/icons'):
        run('mmd', '-i', fat, '::/' + name)
    for file in sorted(efi.rglob('*')):
        if file.is_file():
            run('mcopy', '-i', fat, file, '::/' + str(file.relative_to(tree)))
    return fat


def write_iso(tree, scratch, destination, *, with_planner=False):
    fat = build_efi(tree, scratch, with_planner=with_planner)
    shutil.copyfile(HERE / 'media.txt', tree / 'KORSI-README.txt')
    date = datetime.fromtimestamp(EPOCH, timezone.utc).strftime('%Y%m%d%H%M%S00')
    run('xorriso', '-as', 'mkisofs', '-quiet', '-V', LABEL, '-r', '-J',
        '-uid', '0', '-gid', '0', '-file-mode', '0444', '-dir-mode', '0555',
        f'--modification-date={date}', '--set_all_file_dates', date,
        '--gpt_disk_guid', DISK_GUID, '-partition_cyl_align', 'off', '-partition_offset', '16',
        '--protective-msdos-label', '-append_partition', '2', EFI_GUID, fat,
        '-appended_part_as_gpt', '--boot-catalog-hide', '-e',
        '--interval:appended_partition_2:all::', '-no-emul-boot', '-o', destination, tree)


def installer_media(cache, previous):
    if previous is None:
        return netinst(cache)
    # Only reuse the Fedora files from the known lab image made with this
    # exact netinst. Never import its RPMs, keys, boot configuration or repo.
    spec = SETTINGS['previous_media']
    require(spec['netinst'] == SETTINGS['netinst']['sha256'], 'Lab image uses a different netinst')
    check(previous, spec)
    return previous


def preview_media(cache, previous, scratch, *, with_planner=False):
    """Use the full image's EFI builder, without any kernel, installer or packages."""
    media = installer_media(cache, previous)
    tree = scratch / 'iso'
    extract_media(media, tree, efi_only=True)
    preview = scratch / 'menu-only.iso'
    write_iso(tree, scratch, preview, with_planner=with_planner)
    preview.chmod(0o444)
    return preview


def assemble(cache, args):
    for tool in TOOLS:
        require(shutil.which(tool), f'Install {tool} to build the ISO')
    media = installer_media(cache, args.previous_media)
    args.out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(dir=args.out, prefix='.korsi-image-') as work:
        scratch = Path(work).resolve()
        tree = scratch / 'iso'
        (tree / 'verify').mkdir(parents=True)
        extract_media(media, tree)
        fedora = stage_fedora(cache, tree)
        fingerprint, private = stage_korsi(args.signed, (args.app, args.runtime), tree, scratch)
        packages = [tree / name for name in sorted(fedora.union(private))]
        for path in packages:
            os.utime(path, (EPOCH, EPOCH))
        build_repository(tree, scratch, packages)
        planner = stage_planner(tree, packages) if args.with_planner else set()
        kickstart(tree, fedora, set(private), planner=planner)
        pending = scratch / NAME
        write_iso(tree, scratch, pending, with_planner=args.with_planner)
        info = {'fedora': RELEASE, 'architecture': ARCH, 'source_date_epoch': EPOCH,
                'fedora_iso': SETTINGS['netinst']['sha256'], 'fedora_packages': SETTINGS['lock'],
                'korsi_key': fingerprint, 'korsi_packages': private,
                'inventory': digest(tree / 'packages.txt'), 'iso': digest(pending)}
        if args.previous_media:
            info['boot_files_from'] = SETTINGS['previous_media']['sha256']
        if planner:
            info['planner'] = {name: digest(tree / name) for name in sorted(planner)}
        (args.out / 'buildinfo.json').write_text(json.dumps(info, sort_keys=True, indent=2) + '\n')
        shutil.copyfile(tree / 'packages.txt', args.out / 'packages.txt')
        shutil.copyfile(scratch / 'packages.tsv', args.out / 'packages.tsv')
        sums = [f'{info["iso"]}  {NAME}\n']
        for name in ('buildinfo.json', 'packages.txt', 'packages.tsv'):
            sums.append(f'{digest(args.out / name)}  {name}\n')
        (args.out / 'SHA256SUMS').write_text(''.join(sums))
        pending.chmod(0o444)
        pending.replace(args.out / NAME)
    print(f'{info["iso"]}  {args.out / NAME}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--previous-media', type=Path, help='reuse only the Fedora boot files in the pinned 0.4 lab ISO')
    parser.add_argument('--signed', type=Path, required=True, help='output of build.py sign-test')
    parser.add_argument('--app', type=Path, required=True, help='reproduced unsigned app RPM, release 1')
    parser.add_argument('--runtime', type=Path, required=True, help='reproduced unsigned runtime RPM')
    parser.add_argument('--with-planner', action='store_true', help='add the Forma review and serial install boot choice')
    parser.add_argument('out', type=Path, help='new local output directory')
    args = parser.parse_args()
    require(os.geteuid() != 0, 'Build the ISO as a regular user')
    assemble(args.cache.resolve(), args)


if __name__ == '__main__':
    main()
