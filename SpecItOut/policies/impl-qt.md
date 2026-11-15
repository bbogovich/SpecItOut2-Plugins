# Cross-platform desktop: Qt

**Language and build.** C++20 with Qt 6 and CMake (`qt_add_executable`); QML for new UI where its
model fits, Widgets for dense desktop tools. Python (PySide6) only when the project chose Python.

**Licensing — check before every new module.** Qt's open-source modules are LGPLv3 and some are GPL
only. Link dynamically, keep the ability to relink, ship the licence notices, and never add a GPL-only
module unless the project itself is GPL (`dependencies`). A commercial licence is a recorded decision.

**Layers.** A core library with no Qt dependency where practical (tested with plain C++ or QtTest);
models (`QAbstractItemModel`) adapt it for views. Signals and slots cross threads only through queued
connections. Warnings are errors; sanitizers run in the test build.
