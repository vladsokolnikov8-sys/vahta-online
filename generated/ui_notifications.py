# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'notifications.ui'
##
## Created by: Qt User Interface Compiler version 6.12.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QSizePolicy, QVBoxLayout, QWidget)

class Ui_NotificationsPage(object):
    def setupUi(self, NotificationsPage):
        if not NotificationsPage.objectName():
            NotificationsPage.setObjectName(u"NotificationsPage")
        NotificationsPage.resize(580, 658)
        NotificationsPage.setStyleSheet(u"\n"
"\n"
"QWidget{background:#F0F0F0;font-family:Arial;font-size:11px;color:#111;}\n"
"QLabel#pageTitle{font-size:13px;font-weight:600;color:#111;}\n"
"QFrame[class=\"card\"]{background:#FFF;border:1px solid #DDD;border-radius:8px;}\n"
"QPushButton[class=\"dark\"]{\n"
"  background:#222;color:#FFF;border:none;border-radius:6px;font-weight:600;padding:6px 12px;\n"
"}\n"
"QPushButton[class=\"dark\"]:hover{background:#444;}\n"
"QPushButton[class=\"link\"]{border:none;color:#111;background:transparent;text-align:left;}\n"
"QListWidget{background:#FFF;border:1px solid #DDD;border-radius:8px;font-size:11px;}\n"
"QListWidget::item{padding:8px;border-bottom:1px solid #EEE;}\n"
"QListWidget::item:selected{background:#E8E8E8;color:#111;}\n"
"QLineEdit{background:#FAFAFA;border:1px solid #AAA;border-radius:4px;padding:4px 6px;color:#111;}\n"
"QLabel[class=\"lbl11\"]{font-size:11px;color:#333;background:transparent;border:none;}\n"
"QLabel[class=\"lbl12\"]{font-size:12px;color:#111;background:transparent;border:none;}\n"
""
                        "QLabel[class=\"lbl13\"]{font-size:13px;font-weight:600;color:#111;background:transparent;border:none;}\n"
"QLabel[class=\"lbl14\"]{font-size:14px;font-weight:600;color:#111;background:transparent;border:none;}\n"
"QLabel[class=\"lbl15\"]{font-size:15px;font-weight:600;color:#111;background:transparent;border:none;}\n"
"QLabel[class=\"lbl22\"]{font-size:22px;font-weight:600;color:#111;background:transparent;border:none;}\n"
"QLabel[class=\"chip\"]{background:#F0F0F0;color:#333;border:1px solid #CCC;border-radius:10px;padding:3px 8px;font-size:10px;}\n"
"QLabel[class=\"chip\"]Active{background:#222;color:#FFF;border-radius:10px;padding:3px 8px;font-size:10px;}\n"
"QLabel[class=\"status\"]{background:#E0E0E0;border-radius:8px;font-size:10px;padding:2px;color:#111;}\n"
"QLabel[class=\"status\"]Out{background:#F0F0F0;border:1px solid #CCC;border-radius:8px;font-size:10px;padding:2px;color:#111;}\n"
"QFrame[class=\"hline\"]{background:#EEE;border:none;max-height:1px;min-height:1px;}\n"
"QFrame[class=\"note\"]{backgr"
                        "ound:#F5F5F5;border:1px solid #CCC;border-radius:6px;}\n"
"QFrame[class=\"boxSoft\"]{background:#F5F5F5;border:1px solid #CCC;border-radius:5px;}\n"
"QFrame[class=\"boxMuted\"]{background:#F0F0F0;border:1px solid #DDD;border-radius:5px;}\n"
"QLabel[class=\"avatar\"]{background:#CCC;border-radius:22px;}\n"
"QLabel[class=\"avatar\"]Sm{background:#CCC;border-radius:13px;}\n"
"QLabel[class=\"avatar\"]Lg{background:#CCC;border-radius:32px;}\n"
"\n"
"  ")
        self.layout = QVBoxLayout(NotificationsPage)
        self.layout.setSpacing(6)
        self.layout.setObjectName(u"layout")
        self.layout.setContentsMargins(10, 8, 10, 8)
        self.pageTitle = QLabel(NotificationsPage)
        self.pageTitle.setObjectName(u"pageTitle")

        self.layout.addWidget(self.pageTitle)

        self.listMain = QListWidget(NotificationsPage)
        self.listMain.setObjectName(u"listMain")

        self.layout.addWidget(self.listMain)

        self.btnAction = QPushButton(NotificationsPage)
        self.btnAction.setObjectName(u"btnAction")
        self.btnAction.setMinimumHeight(32)

        self.layout.addWidget(self.btnAction)


        self.retranslateUi(NotificationsPage)

        QMetaObject.connectSlotsByName(NotificationsPage)
    # setupUi

    def retranslateUi(self, NotificationsPage):
        self.pageTitle.setText(QCoreApplication.translate("NotificationsPage", u"\u0423\u0432\u0435\u0434\u043e\u043c\u043b\u0435\u043d\u0438\u044f", None))
        self.btnAction.setText(QCoreApplication.translate("NotificationsPage", u"\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435", None))
        self.btnAction.setStyleSheet(QCoreApplication.translate("NotificationsPage", u"background:#222;color:#FFF;border:none;border-radius:6px;font-weight:600;", None))
        pass
    # retranslateUi

