#include <QApplication>
#include <QLabel>
#include "title.h"

int main(int argc, char *argv[]) {
    QApplication app(argc, argv);
    QLabel label(QString::fromStdString(core::title()));
    label.resize(640, 400);
    label.show();
    return app.exec();
}
