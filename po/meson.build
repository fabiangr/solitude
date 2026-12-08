# Übersetzungen: erzeugt den Pot-Katalog aus po/POTFILES.in und installiert
# die je Sprache kompilierten Kataloge (LINGUAS) nach <prefix>/share/locale.
# Die Gettext-Domain ist der Projektname ("solitude") und muss mit
# GETTEXT_PACKAGE in src/solitude/i18n.py übereinstimmen.
i18n = import('i18n')
i18n.gettext(
  meson.project_name(),
  args: ['--from-code=UTF-8', '--add-comments=TRANSLATORS:'],
)
