# Native Qt test lifetime

Run the complete suite with QT_QPA_PLATFORM=offscreen and pytest. No tests or
exception capture are disabled by the fixture in conftest.py.

pytest-qt registers widgets with weak references and queues deleteLater during
teardown. The project fixture keeps each registered Python root alive until the
native DeferredDelete events have run. This also retains Python virtual models
and graphics-item wrappers while native views can still reference them.

The real application keeps its main window alive across QApplication.exec().
The fixture gives the test loop the same ownership boundary and explicitly
drains deferred deletions between tests. It prevents closed windows and queued
events from accumulating in a long-lived QApplication. The workbook worker's
512 MiB resident-memory guard remains enabled and unchanged.

Reference: https://doc.qt.io/qt-6/qcoreapplication.html#processEvents

The original intermittent native exits were not treated as passing tests.
Full-suite runs and native Windows acceptance remain required after changes.
