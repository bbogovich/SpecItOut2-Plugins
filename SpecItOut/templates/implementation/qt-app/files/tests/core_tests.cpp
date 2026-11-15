#include <QtTest>
#include "title.h"

class CoreTests : public QObject {
    Q_OBJECT
private slots:
    void titleNamesTheApp() { QCOMPARE(QString::fromStdString(core::title()), QString("{{name}}")); }
};

QTEST_APPLESS_MAIN(CoreTests)
#include "core_tests.moc"
