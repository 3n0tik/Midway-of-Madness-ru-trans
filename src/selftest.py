"""Exercise bundled dictionaries and the package lifecycle without Steam or a GUI."""
import tempfile
from pathlib import Path

from scripts.build import SECTION, NAMES
from scripts.package import package, dictionary_status
from scripts.validate import load, validate
from src.runtime import resource_root
from src.localization import compatible
from src.keyvalues import render, parse
from src.subtitles import EN as SUB_EN
from src.gui_actions import run_action

def require(condition, message):
    if not condition:
        raise ValueError(message)

def check():
    root = resource_root()
    en = load(root/'localization/english.json')
    ru = load(root/'localization/translations.json')
    sub = load(root/'localization/subtitles.json')
    checked, errors, _ = validate(en, ru)
    require(checked > 0 and not errors, 'Bundled localization validation failed')
    checked_sub, errors_sub, _ = validate({'subtitles': sub['english']},
                                          {'subtitles': sub['russian']})
    require(checked_sub > 0 and not errors_sub, 'Bundled subtitle validation failed')
    key = next(k for k, v in en[SECTION].items()
               if v.strip() and ru[SECTION].get(k) and ru[SECTION][k] != v
               and compatible(v, ru[SECTION][k]))
    subkey = next(k for k, v in sub['english'].items()
                  if v.strip() and sub['russian'].get(k) and sub['russian'][k] != v
                  and compatible(v, sub['russian'][k]))
    with tempfile.TemporaryDirectory(prefix='midway-selftest-') as tmp:
        home = Path(tmp).resolve()
        source = home/'source'
        source.mkdir()
        (source/NAMES[0]).write_bytes(render({key: en[SECTION][key]}, 'english'))
        (source/NAMES[1]).write_bytes(render({}))
        (source/SUB_EN.rsplit('/', 1)[-1]).write_bytes(
            render({subkey: sub['english'][subkey]}, 'english'))
        output = home/'package'
        manifest = package(source, output, subtitles=True)
        require(len(manifest['resources']) == 2, 'Expected two VPK resources')
        require(parse((output/NAMES[1]).read_bytes())[1][key] == ru[SECTION][key],
                'Bundled translation not applied')
        require(dictionary_status(output)['state'] == 'fresh', 'Dictionary hashes differ')
        def act(action, **kwargs):
            return run_action(action, folder=str(output), home=home, **kwargs)
        summary = act('verify')
        require(summary['verified'] and summary['event']['translated'] == 1
                and summary['subtitles']['translated'] == 1, 'Verification failed')
        require(act('install', dry_run=True)['state'] == 'planned', 'Dry-run failed')
        require(not (home/'MidwayInstallTest').exists(), 'Dry-run wrote files')
        require(act('install')['state'] == 'installed', 'Test install failed')
        require(act('status')['package_matches'], 'Installed package differs')
        require(act('update')['state'] == 'unchanged', 'Unexpected update')
        require(act('remove')['state'] == 'removed', 'Test removal failed')
        require(act('status')['state'] == 'not_installed', 'Test copy still exists')
    return {'event_keys': checked, 'subtitle_keys': checked_sub, 'passed': True}

def selftest():
    try:
        result = check()
        print(result)
        return 0
    except Exception as error:
        # A windowed PyInstaller program has no console; use its exit code.
        if __import__('sys').stderr is not None:
            print(f'Self-test failed: {error}', file=__import__('sys').stderr)
        return 1
