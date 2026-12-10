# Solitude – Solitaire für GNOME (Python/GTK4 + libadwaita)
#
# Die Paket-Version wird aus src/solitude/app_info.py abgeleitet — dort
# liegt die autoritative App-Identität (APP_ID, APP_NAME, APP_VERSION).
project(
  'solitude',
  version: run_command(
    ['python3', '-c', '''
import re
import sys

source = open(sys.argv[1], encoding="utf-8").read()
match = re.search(r"^APP_VERSION = .([^'\"\\\\]+).$", source, re.MULTILINE)
if not match:
    raise SystemExit('APP_VERSION in app_info.py nicht gefunden')
print(match.group(1))
''', files('src/solitude/app_info.py')],
    check: true,
  ).stdout().strip(),
  meson_version: '>=1.0.0',
)

gnome = import('gnome')
py = import('python').find_installation('python3')

# Systemabhängigkeiten. Die Runtime kommt über PyGObject; die Checks sind
# bewusst weich (required: false), damit der Build auch ohne installierte
# -devel-Pakete durchläuft. Flatpak definiert später die harten Abhängigkeiten.
gtk_dep = dependency('gtk4', version: '>=4.0', required: false)
adwaita_dep = dependency('libadwaita-1', version: '>=1.4', required: false)
glib_dep = dependency('glib-2.0', version: '>=2.66', required: false)
if not gtk_dep.found() or not adwaita_dep.found() or not glib_dep.found()
  message('Hinweis: gtk4/libadwaita/glib pkg-config-Module nicht gefunden – devel-Pakete installieren für vollständige Checks.')
endif

prefix = get_option('prefix')
datadir = join_paths(prefix, get_option('datadir'))

# Python-Paket (z. B. lib/python3.X/site-packages/solitude).
# Jedes Modul aus src/solitude/ muss hier stehen: Was fehlt, fehlt auch in
# der Installation (Meson, Flatpak, Distribution) und die App bricht beim
# Start mit ImportError ab. Die Liste ist deshalb alphabetisch sortiert und
# wird von tests/installation.py auf Vollständigkeit geprüft.
py.install_sources(
  [
    'src/solitude/__init__.py',
    'src/solitude/app_info.py',
    'src/solitude/board_layout.py',
    'src/solitude/board_view.py',
    'src/solitude/card_widget.py',
    'src/solitude/design.py',
    'src/solitude/dev_checkout.py',
    'src/solitude/drag.py',
    'src/solitude/game.py',
    'src/solitude/glide.py',
    'src/solitude/i18n.py',
    'src/solitude/main.py',
    'src/solitude/settings.py',
  ],
  subdir: 'solitude',
)

# Launcher (bin/solitude) – generiert aus dem Template
launcher_conf = configuration_data()
launcher_conf.set('PYTHON', py.full_path())
configure_file(
  input: 'data/solitude-launcher.in',
  output: 'solitude',
  configuration: launcher_conf,
  install: true,
  install_dir: get_option('bindir'),
)

# GSettings-Schema
install_data(
  'data/io.github.fabiangr.solitude.gschema.xml',
  install_dir: join_paths(datadir, 'glib-2.0', 'schemas'),
)
gnome.post_install(glib_compile_schemas: true)

# Desktop-Eintrag
install_data(
  'data/io.github.fabiangr.solitude.desktop',
  install_dir: join_paths(datadir, 'applications'),
)

# AppStream-Metainfo (Software-Center)
install_data(
  'data/io.github.fabiangr.solitude.metainfo.xml',
  install_dir: join_paths(datadir, 'metainfo'),
)

# App-Icon (hicolor — wird vom Desktop-Eintrag und dem Info-Dialog genutzt)
# plus symbolische Variante (HIG: kleine Größen und besondere Kontexte)
install_data(
  'data/icons/hicolor/scalable/apps/io.github.fabiangr.solitude.svg',
  'data/icons/hicolor/scalable/apps/io.github.fabiangr.solitude-symbolic.svg',
  install_dir: join_paths(datadir, 'icons', 'hicolor', 'scalable', 'apps'),
)

# Übersetzungen (gettext): Pot-Katalog aus po/POTFILES.in, kompilierte
# Kataloge nach <prefix>/share/locale. Quellsprache ist Englisch (Fallback);
# weitere Sprachen ergeben sich aus po/LINGUAS.
subdir('po')

# Unit-Tests (Spielmechanik GTK-frei; UI-Tests überspringen sich ohne Anzeige).
# Die Testfälle liegen in thematischen Dateien tests/<thema>.py; die
# Testmethoden tragen das Präfix should_<erwartetes Verhalten> (Konvention:
# run_parallel.TEST_METHOD_PREFIX). Neue Testdateien werden zur Laufzeit
# erkannt — kein Reconfigure nötig.
test(
  'spielmechanik',
  py,
  args: [meson.project_source_root() / 'tests' / 'run_parallel.py'],
  workdir: meson.project_source_root(),
  env: ['PYTHONPATH=' + meson.project_source_root() / 'src'],
  timeout: 120,
)

# Lint mit ruff — sichtbar im PATH oder als Modul der Meson-Python-
# Installation (aktive .venv); sonst wird der Test bewusst übersprungen
# statt zu fehlschlagen. Regeln: ruff.toml.
ruff = find_program('ruff', required: false)
if ruff.found()
  test(
    'lint',
    ruff,
    args: ['check', 'src', 'tests'],
    workdir: meson.project_source_root(),
  )
elif run_command(py, '-m', 'ruff', '--version', check: false).returncode() == 0
  test(
    'lint',
    py,
    args: ['-m', 'ruff', 'check', 'src', 'tests'],
    workdir: meson.project_source_root(),
  )
endif