import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')

import pytest


@pytest.fixture(autouse=True)
def retain_native_widget_roots(request,monkeypatch):
    """Keep Python virtual wrappers alive through pytest-qt's deferred deletion."""
    if "qtbot" not in request.fixturenames:
        yield
        return
    bot=request.getfixturevalue("qtbot");roots=[];register=bot.addWidget
    def retain(widget,*args,**kwargs):
        roots.append(widget)
        return register(widget,*args,**kwargs)
    monkeypatch.setattr(bot,"addWidget",retain)
    yield
    from PySide6.QtCore import QCoreApplication,QEvent
    app=QCoreApplication.instance()
    if app:
        QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
        app.processEvents()
    roots.clear()
