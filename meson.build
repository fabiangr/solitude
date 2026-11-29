project('solitude', 'Python', 'C',
    version: '1.0.0',
    language: 'c',
)

# Python bindings
py = import('python')

# GTK 4 and libadwaita dependencies
gtk_dep = dependency('gtk4', version: '4.0')
adwaita_dep = dependency('libadwaita', version: '1')

# GSettings schema
gschema_dep = dependency('glib-2.0')

# Resource file
rsrc = 'data/gsrc.gresource.xml'
rsrc_compile = configure_file(
    input: rsrc,
    output: 'gsrc.gresource.xml',
)

# Create the GResource
gtkresource = new_resource('gsrc.gresource', rsrc_compile)

# Install the GSettings schema
gschema_in = 'data/com.example.solitaire.gschema.xml'
gschema_compile = configure_file(
    input: gschema_in,
    output: 'com.example.solitaire.gschema.xml',
)
install_data(
    gschema_compile,
    install_dir: join_paths(get_option('prefix'), 'share', 'glib-2.0', 'schemas'),
    filename: 'com.example.solitaire.gschema.xml',
)

# Create executable
executable = executable(
    'solitude',
    'src/gtk4app/main.py',
    install: true,
    dependencies: [gtk_dep, adwaita_dep, gschema_dep, py],
)

# Associate the .desktop file
data(
    'data/com.example.solitude.desktop',
    install_dir: join_paths(get_option('prefix'), 'share', 'applications'),
    install_filenames: ['com.example.solitude.desktop'],
)

# Install the GResource
data(
    rsrc_compile,
    install_dir: join_paths(get_option('prefix'), 'share', 'glib-2.0', 'resources'),
    install_filenames: ['gsrc.gresource.xml'],
)