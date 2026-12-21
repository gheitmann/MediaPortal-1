# Titan Basic Home Editor (legacy)

`TitanEditor.exe` is a legacy native 32-bit Windows tool used to configure the Titan
Basic Home layout (button slots and latest-media entries).

- It reads and writes `BasicHome.xml`, uses `TitanEditor.ini` for its settings and
  references `BasicHome.Blank.xml` as the blank layout template.
- It has no 64-bit build. It still runs on 64-bit Windows through WoW64 and is not
  required at runtime.
- Keep a backup of `BasicHome.xml` before using the editor; the shipped layout is
  the reference implementation for MediaPortal 1.39.
