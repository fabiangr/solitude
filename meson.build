# solitude – Solitaire für GNOME (Python/GTK4 + libadwaita)
project(
  'solitude',
  version: '1.0.0',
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

# Python-Paket (z. B. lib/python3.X/site-packages/solitude)
py.install_sources(
  [
    'src/solitude/__init__.py',
    'src/solitude/main.py',
    'src/solitude/game.py',
    'src/solitude/card_widget.py',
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
  'data/com.example.solitude.gschema.xml',
  install_dir: join_paths(datadir, 'glib-2.0', 'schemas'),
)
gnome.post_install(glib_compile_schemas: true)

# Desktop-Eintrag
install_data(
  'data/com.example.solitude.desktop',
  install_dir: join_paths(datadir, 'applications'),
)

# Unit-Tests (Spielmechanik GTK-frei; UI-Tests überspringen sich ohne Anzeige).
# Jeder Testfall liegt in einer eigenen Datei tests/should_<beschreibung>.py
# und wird vom parallelen Runner auf Worker-Prozesse verteilt. Neue should_*-
# Dateien werden zur Laufzeit erkannt — kein Reconfigure nötig.
test(
  'spielmechanik',
  py,
  args: [meson.project_source_root() / 'tests' / 'run_parallel.py'],
  workdir: meson.project_source_root(),
  env: ['PYTHONPATH=' + meson.project_source_root() / 'src'],
  timeout: 120,
)