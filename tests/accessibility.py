"""Read Qt Quick focus and announcements on a disposable AT-SPI bus."""
from contextlib import contextmanager, ExitStack
import os
from pathlib import Path
import subprocess as sp
import sys
import time
import warnings

import gi
gi.require_version('Atspi', '2.0')
from gi.repository import Atspi, GLib


@contextmanager
def launch(*args, **options):
    with sp.Popen(args, **options) as child:
        try:
            yield child
        finally:
            if child.poll() is None:
                child.terminate()
            try:
                child.wait(timeout=5)
            except sp.TimeoutExpired:
                child.kill()
                raise


def xdo(*args):
    return sp.check_output(['xdotool', *args], text=True, timeout=10).strip()


def find(parent, name, role):
    for index in range(parent.get_child_count()):
        child = parent.get_child_at_index(index)
        if child:
            if child.get_name() == name and child.get_role() == role:
                return child
            match = find(child, name, role)
            if match:
                return match
    return None


def drain():
    while GLib.MainContext.default().iteration(False):
        pass


def expect(name, role, description='', *, focused=True, checked=None, within=None):
    deadline = time.monotonic() + 6
    last = None
    while time.monotonic() < deadline:
        # Focus can stay put while the checkbox event is still in transit from
        # the nested Wayland display. Wait for the requested state as well.
        drain()
        try:
            item = find(within or Atspi.get_desktop(0), name, role)
            if item:
                states = item.get_state_set()
                last = (item.get_description(), states.contains(Atspi.StateType.FOCUSED),
                        states.contains(Atspi.StateType.CHECKED) if checked is not None else None)
                if last == (description, focused, checked):
                    return item
        except GLib.Error:
            pass  # A transient panel may disappear while its tree is enumerated.
        time.sleep(0.08)
    raise AssertionError((name, role, description, focused, checked, last))


def invoke(item, action):
    # Qt 6.9 implements GetName, but not the replacement GetLocalizedName.
    interface = item.get_action_iface()
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', 'Atspi.Action.get_action_name is deprecated', DeprecationWarning)
        names = [interface.get_action_name(i) for i in range(interface.get_n_actions())]
    assert action in names, (action, names)
    assert interface.do_action(names.index(action))
    drain()


@contextmanager
def registry():
    # A separate bus for assistive tools, distinct from both the host fixture
    # and the nested notification bus. Never use an existing desktop registry.
    with ExitStack() as stack:
        bus = stack.enter_context(launch('dbus-daemon', '--session', '--nofork', '--print-address=1', stdout=sp.PIPE))
        address = bus.stdout.readline().decode().strip()
        assert address.startswith('unix:')
        os.environ['AT_SPI_BUS_ADDRESS'] = address
        stack.callback(os.environ.pop, 'AT_SPI_BUS_ADDRESS')
        stack.enter_context(launch(os.environ.get('KORSI_TEST_ATSPI', '/usr/libexec/at-spi2-registryd')))
        sp.run(['gdbus', 'wait', '--address', address, '--timeout', '6', 'org.a11y.atspi.Registry'], check=True)
        Atspi.init()
        messages = []
        listener = Atspi.EventListener.new(lambda event, *_: messages.append(event.any_data))
        assert listener.register('object:announcement')

        def announced(text, *, absent=False):
            if absent:
                # The caller has waited for the app to process the event.
                # Allow any queued accessibility signals to arrive as well.
                time.sleep(0.25)
                drain()
                assert text not in messages, ('Unexpected announcement', text)
                return
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline:
                drain()
                if messages and messages[-1] == text:
                    messages.clear()
                    return
                time.sleep(0.04)
            raise AssertionError(('Expected announcement', text, messages))

        try:
            yield announced
        finally:
            listener.deregister('object:announcement')
            Atspi.exit()


navigation = 'Up or Down changes page. Right enters the controls. F6 returns here.'


def draft_warning(persistent):
    return ('Apply saves this design for the preview and the Wayland session. Discard restores the last saved design.'
            if persistent else 'Apply keeps this design for the preview session. Discard restores the previous design.')


def settings(key):
    role = Atspi.Role
    expect('Settings pages', role.PAGE_TAB_LIST, focused=False)
    expect('System', role.PAGE_TAB, navigation)
    invoke(expect('Accessibility', role.PAGE_TAB, navigation, focused=False), 'Press')
    tab = expect('Accessibility', role.PAGE_TAB, navigation)
    assert tab.get_state_set().contains(Atspi.StateType.SELECTED)
    key('Right')
    contrast = expect('High contrast', role.CHECK_BOX, checked=False)
    invoke(contrast, 'Toggle')
    expect('High contrast', role.CHECK_BOX, checked=True)
    key('space')
    expect('High contrast', role.CHECK_BOX, checked=False)
    key('Tab')
    expect('Reduce motion', role.CHECK_BOX)
    key('Tab')
    expect('Smaller interface', role.PUSH_BUTTON)
    key('Tab')
    expect('100%', role.PUSH_BUTTON, 'Reset to 100%')
    key('F6')
    expect('Accessibility', role.PAGE_TAB, navigation)
    key('Home')
    expect('System', role.PAGE_TAB, navigation)
    key('Escape')


def studio(key, announced, *, persistent):
    role = Atspi.Role
    expect('Lahaf Studio pages', role.PAGE_TAB_LIST, focused=False)
    expect('Appearance', role.PAGE_TAB, navigation)
    key('End')
    key('Up')
    key('Up')
    tab = expect('Profiles', role.PAGE_TAB, navigation)
    assert tab.get_state_set().contains(Atspi.StateType.SELECTED)
    key('Right')
    expect('Save a copy', role.PUSH_BUTTON)
    key('space')
    expect('Design name', role.TEXT, 'Name this snapshot of your draft. Use up to 40 characters, including a letter or number.')
    for letter in 'flow':
        key(letter)
    key('Return')
    error = 'That name is already in use.'
    expect('Design name', role.TEXT, error)
    announced(error)
    key('Escape')
    expect('Save a copy', role.PUSH_BUTTON)
    key('space')
    key('Return')
    announced('Design saved to your library')
    expect('Save a copy', role.PUSH_BUTTON)
    invoke(expect('Remove Design 1', role.PUSH_BUTTON, focused=False), 'Press')
    removal = 'Remove “Design 1” from the library? The active desktop won’t change.'
    expect('Cancel', role.PUSH_BUTTON, removal)
    key('Tab')
    expect('Remove', role.PUSH_BUTTON, removal)
    key('shift+Tab')
    key('space')
    expect('Remove Design 1', role.PUSH_BUTTON)
    key('F6')
    key('Right')
    expect('Save a copy', role.PUSH_BUTTON)
    key('Tab')
    key('space')
    if persistent:
        expect('Local JSON file path', role.TEXT, 'Enter the path to a local .json file. Import previews the design as one undoable edit.')
    else:
        help_text = 'Paste a Korsi JSON profile. Import previews it as one undoable edit.'
        expect('Profile JSON', role.TEXT, help_text)
        xdo('type', 'partial')
        key('Left')
        key('ctrl+2')
        invoke(expect('Session', role.PUSH_BUTTON, focused=False), 'Press')
        invoke(expect('Review in Lahaf Studio', role.PUSH_BUTTON, focused=False), 'Press')
        editor = expect('Profile JSON', role.TEXT, help_text).get_text_iface()
        # Accessible.get_text() is also a deprecated name for get_text_iface.
        restored = (Atspi.Text.get_text(editor, 0, -1), editor.get_caret_offset())
        assert restored == ('partial', 6), restored
    key('Escape')
    expect('Import', role.PUSH_BUTTON)
    key('F6')
    expect('Profiles', role.PAGE_TAB, navigation)
    invoke(expect('Windows', role.PAGE_TAB, navigation, focused=False), 'Press')
    expect('Windows', role.PAGE_TAB, navigation)
    key('Right')
    slider = expect('Window gap', role.SLIDER)
    value = slider.get_value_iface()
    original = value.get_current_value()

    def undo_gap():
        # Key delivery through the nested compositor is asynchronous. A read
        # on the accessibility bus can overtake Ctrl+Z on the input stream.
        key('ctrl+z')
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            drain()
            current = value.get_current_value()
            if current == original:
                return
            time.sleep(0.04)
        raise AssertionError(('Window gap after Undo', original, current))

    assert value.set_current_value(original + 3)
    assert value.get_current_value() == original + 3
    undo_gap()
    invoke(slider, 'Increase')
    assert value.get_current_value() == original + 1
    undo_gap()
    key('F6')
    key('Home')
    key('Right')
    selected = expect('Eclipse', role.RADIO_BUTTON)
    assert selected.get_state_set().contains(Atspi.StateType.CHECKED)
    key('Tab')
    invoke(expect('Porcelain', role.RADIO_BUTTON), 'Toggle')
    assert not selected.get_state_set().contains(Atspi.StateType.CHECKED)
    key('Escape')
    warning = draft_warning(persistent)
    # The preview also has an Apply button in the Studio window underneath.
    dialog = expect('Apply your changes?', role.DIALOG, warning, focused=False)
    expect('Keep editing', role.PUSH_BUTTON, warning, within=dialog)
    if not persistent:
        # The preview keeps Studio alive behind the modal. An action on an
        # already-referenced button must not change the design under review.
        assert not selected.get_state_set().contains(Atspi.StateType.ENABLED)
        invoke(selected, 'Toggle')
        assert not selected.get_state_set().contains(Atspi.StateType.CHECKED)
        expect('Keep editing', role.PUSH_BUTTON, warning, within=dialog)
    key('Tab')
    expect('Discard', role.PUSH_BUTTON, warning, within=dialog)
    key('Tab')
    expect('Apply', role.PUSH_BUTTON, warning, within=dialog)
    key('Escape')
    expect('Appearance', role.PAGE_TAB, navigation)
    key('ctrl+z')


def storage_review():
    # This fixture may only be moved inside the fresh cache created by the
    # test runner. Leave the user's own HOME and XDG directories out of scope.
    cache = Path(os.environ['XDG_CACHE_HOME'])
    assert cache == Path.home() / 'cache' and cache.resolve() == cache
    env = dict(os.environ, CARGO_TARGET_DIR=os.environ['KORSI_TEST_TARGET'])
    if not any((Path(env['CARGO_TARGET_DIR']) / build / 'korsi-core').is_file() for build in ('debug', 'release')):
        print('Storage AT-SPI review skipped: build korsi-core first.')
        return
    path = cache / 'thumbnails/normal' / ('a' * 32 + '.png')
    path.parent.mkdir(parents=True, exist_ok=True)
    data = Path('assets/shadow.png').read_bytes()
    with path.open('xb') as file:
        file.write(data)
    os.utime(path, (1, 1))
    role = Atspi.Role.PUSH_BUTTON

    def press(name):
        invoke(expect(name, role, focused=False), 'Press')

    with launch('./korsi', 'storage', env=env) as window:
        win = xdo('search', '--sync', '--onlyvisible', '--name', '^Korsi Essentials').splitlines()[0]
        xdo('windowfocus', win)
        expect('Storage', Atspi.Role.PAGE_TAB, navigation)
        press('Scan storage')
        press('Review cleanup')
        hold = ('Move thumbnails to recovery? Moving keeps an undo copy in your cache. '
                'No space is freed until you separately confirm deletion.')
        expect('Cancel', role, hold)
        assert path.read_bytes() == data
        xdo('key', 'Tab')
        invoke(expect('Move to recovery', role, hold), 'Press')
        press('Review deletion')
        warning = ('Delete held thumbnails permanently? This cannot be undone. The listed cache files will be deleted. '
                   'Apps can regenerate thumbnails later.')
        expect('Cancel', role, warning)
        expect('Delete permanently', role, warning, focused=False)
        assert not path.exists()
        xdo('key', 'space')
        press('Review restore')
        restore = 'Restore thumbnails? Move these files back. Any new files with the same names will be kept.'
        expect('Cancel', role, restore)
        invoke(expect('Restore files', role, restore, focused=False), 'Press')
        expect('Review cleanup', role, focused=False)
        assert path.read_bytes() == data
        xdo('key', 'ctrl+w')
        assert window.wait(timeout=5) == 0
    print('Storage AT-SPI hold, initial Cancel focus, deletion warning, cancellation and recovery passed.')


def software_review(announced):
    # Essentials just enabled low-data mode. Software should share that
    # preference and explain why the confirmation button is disabled.
    path = Path.home() / 'نمونه.flatpakref'
    data = b'[Flatpak Ref]\nName=org.example.Demo\nUrl=https://example.invalid/repo/\n'
    with path.open('xb') as file:
        file.write(data)
    role = Atspi.Role
    with launch('./korsi', 'software', str(path)) as window:
        win = xdo('search', '--sync', '--onlyvisible', '--name', '^Korsi Software').splitlines()[0]
        xdo('windowfocus', win)
        expect('Software pages', role.PAGE_TAB_LIST, focused=False)
        expect('Install', role.PAGE_TAB, navigation)
        invoke(expect('Review file', role.PUSH_BUTTON, focused=False), 'Press')
        reason = 'Continue to Flatpak · Low-data mode pauses this installer. See Connection.'
        expect('Cancel', role.PUSH_BUTTON, path.name + ' · ' + reason)
        xdo('key', 'Escape')
        expect('Install', role.PAGE_TAB, navigation)
        xdo('key', 'ctrl+l')
        announced('برای نرم‌افزارها و ابزارهای کرسی ذخیره شد.')
        expect('صفحه‌های نرم‌افزارهای کرسی', role.PAGE_TAB_LIST, focused=False)
        invoke(expect('بازبینی فایل', role.PUSH_BUTTON, focused=False), 'Press')
        reason = 'ادامه در فلت‌پک · حالت کم‌مصرف این نصب را متوقف کرده است. بخش اتصال را ببینید.'
        invoke(expect('لغو', role.PUSH_BUTTON, path.name + ' · ' + reason), 'Press')
        expect('نصب', role.PAGE_TAB, 'با بالا و پایین صفحه را عوض کنید. با کلید چپ وارد صفحه شوید و با F6 برگردید.')
        xdo('key', 'ctrl+w')
        assert window.wait(timeout=5) == 0
    assert path.read_bytes() == data
    print('Software AT-SPI shared low-data mode, bilingual Cancel focus, restriction and cancellation passed.')


def essentials(announced):
    role = Atspi.Role
    with launch('./korsi', 'essentials') as window:
        win = xdo('search', '--sync', '--onlyvisible', '--name', '^Korsi Essentials').splitlines()[0]
        xdo('windowfocus', win)
        expect('Essentials pages', role.PAGE_TAB_LIST, focused=False)
        expect('Welcome', role.PAGE_TAB, navigation)
        low = 'Use cached metadata only. Mirror tests and online installs pause. Signed local RPMs still work.'
        invoke(expect('Low-data mode', role.CHECK_BOX, low, focused=False), 'Toggle')
        announced('Saved for Software and Essentials.')
        expect('Low-data mode', role.CHECK_BOX, low, focused=False, checked=True)
        invoke(expect('Mirrors', role.PAGE_TAB, navigation, focused=False), 'Press')
        expect('Mirrors', role.PAGE_TAB, navigation)
        assert not expect('Test mirrors', role.PUSH_BUTTON, focused=False).get_state_set().contains(Atspi.StateType.ENABLED)
        xdo('key', 'Down')
        expect('Apps', role.PAGE_TAB, navigation)
        xdo('key', 'Right', 'Tab', 'Tab')
        search = 'Search apps, languages and packages'
        expect(search, role.TEXT, 'Everyday picks')
        xdo('type', 'foot')
        expect(search, role.TEXT, 'Search results  ·  22')
        announced('Search results  ·  22')
        xdo('key', 'ctrl+l')
        announced('برای نرم‌افزارها و ابزارهای کرسی ذخیره شد.')
        expect('صفحه‌های ابزارهای کرسی', role.PAGE_TAB_LIST, focused=False)
        expect('برنامه‌ها', role.PAGE_TAB, 'با بالا و پایین صفحه را عوض کنید. با کلید چپ وارد صفحه شوید و با F6 برگردید.')
        xdo('key', 'Left', 'Tab', 'Tab')
        expect('جست‌وجوی برنامه، زبان و بسته', role.TEXT, 'نتیجهٔ جست‌وجو  ·  \u2066۲۲\u2069')
        xdo('key', 'ctrl+l')
        announced('Saved for Software and Essentials.')
        xdo('key', 'ctrl+w')
        assert window.wait(timeout=5) == 0
    print('Essentials AT-SPI navigation, low-data mode, catalog counts and Persian controls passed.')
    storage_review()
    software_review(announced)


def check():
    with registry() as announced:
        with launch('./korsi', 'desktop') as preview:
            win = xdo('search', '--sync', '--onlyvisible', '--name', '^Korsi Desktop').splitlines()[0]
            # Leave the pointer above the grid. Opening from the keyboard must
            # still select the first application, regardless of pointer position.
            xdo('windowfocus', win, 'mousemove', '--window', win, '740', '495', 'key', 'ctrl+space')
            name = 'Search the desktop'
            expect(name, Atspi.Role.TEXT, 'Lahaf Studio, 1 of 8')
            xdo('key', 'Right')
            expect(name, Atspi.Role.TEXT, 'Korsi Settings, 2 of 8')
            announced('Korsi Settings, 2 of 8')
            xdo('type', 'terminal')
            expect(name, Atspi.Role.TEXT, 'Terminal, 1 of 1')
            announced('Terminal, 1 of 1')
            xdo('key', 'Tab')
            expect('Clear search', Atspi.Role.PUSH_BUTTON)
            xdo('key', 'space')
            expect(name, Atspi.Role.TEXT, 'Lahaf Studio, 1 of 8')
            xdo('type', 'korsinomatch')
            expect(name, Atspi.Role.TEXT, 'No results')
            announced('No results')
            xdo('key', 'Escape')
            xdo('key', 'ctrl+shift+q')
            expect('Quick settings', Atspi.Role.DIALOG, focused=False)
            invoke(expect('Do not disturb', Atspi.Role.CHECK_BOX, 'Off'), 'Toggle')
            quiet = expect('Do not disturb', Atspi.Role.CHECK_BOX, 'Quiet')
            assert quiet.get_state_set().contains(Atspi.StateType.CHECKED)
            xdo('key', 'Escape')
            xdo('key', 'ctrl+space')
            xdo('type', 'notifications')
            invoke(expect('Notifications', Atspi.Role.LIST_ITEM, focused=False), 'Press')
            expect('Notifications', Atspi.Role.DIALOG, focused=False)
            quiet = expect('Do not disturb', Atspi.Role.CHECK_BOX)
            assert quiet.get_state_set().contains(Atspi.StateType.CHECKED)
            xdo('key', 'Escape')
            xdo('key', 'ctrl+shift+s')
            settings(lambda sequence: xdo('key', sequence))
            xdo('key', 'ctrl+shift+s')
            invoke(expect('Accessibility', Atspi.Role.PAGE_TAB, navigation, focused=False), 'Press')
            xdo('key', 'Right')
            contrast = expect('High contrast', Atspi.Role.CHECK_BOX)
            invoke(contrast, 'Toggle')
            xdo('key', 'Escape')
            expect('Keep editing', Atspi.Role.PUSH_BUTTON, draft_warning(False))
            assert not contrast.get_state_set().contains(Atspi.StateType.ENABLED)
            invoke(contrast, 'Toggle')
            assert contrast.get_state_set().contains(Atspi.StateType.CHECKED)
            xdo('key', 'space')
            expect('Accessibility', Atspi.Role.PAGE_TAB, navigation)
            xdo('key', 'ctrl+z')
            xdo('key', 'Escape')
            xdo('key', 'ctrl+comma')
            studio(lambda sequence: xdo('key', sequence), announced, persistent=False)
            invoke(expect('Session', Atspi.Role.PUSH_BUTTON, focused=False), 'Press')
            warning = 'Exiting clears Notes, unsaved changes and temporary designs. Your computer stays on.'
            dialog = expect('Preview session', Atspi.Role.DIALOG, warning, focused=False)
            expect('Cancel', Atspi.Role.PUSH_BUTTON, warning, within=dialog)
            xdo('key', 'Tab')
            invoke(expect('Exit preview', Atspi.Role.PUSH_BUTTON, warning, within=dialog), 'Press')
            assert preview.wait(timeout=5) == 0
        if os.environ.get('KORSI_HOST') == 'qs':
            essentials(announced)
    print('AT-SPI announcements, actions, quiet mode, Settings, Studio controls, profile editors and draft confirmation passed.')


if __name__ == '__main__':
    if os.environ.get('KORSI_TEST_BUS') != '1' or str(Path.home()) != os.getenv('XDG_RUNTIME_DIR'):
        sys.exit('Use tools/services-check.sh --atspi')
    os.environ['DBUS_SYSTEM_BUS_ADDRESS'] = os.environ['DBUS_SESSION_BUS_ADDRESS']
    check()
