from dataparadox.desktop.app import MainWindow,PAGES


def test_native_shell_navigation_and_close(qtbot):
    window=MainWindow();qtbot.addWidget(window);window.show()
    assert window.navigation.count()==10
    for index,(key,_) in enumerate(PAGES):
        window.navigate(key);assert window.stack.currentIndex()==index
    window.close();assert not window.isVisible()
