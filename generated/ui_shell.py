# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'shell.ui'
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
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel,
    QPushButton, QSizePolicy, QSpacerItem, QStackedWidget,
    QVBoxLayout, QWidget)

class Ui_AppShell(object):
    def setupUi(self, AppShell):
        if not AppShell.objectName():
            AppShell.setObjectName(u"AppShell")
        AppShell.resize(700, 700)
        AppShell.setStyleSheet(u"\n"
"QWidget{font-family:Arial;color:#111111;}\n"
"QFrame#sidebar{\n"
"  background:#1A1A1A;\n"
"  border:none;\n"
"}\n"
"QLabel#logo{\n"
"  color:#FFF;\n"
"  font-size:13px;\n"
"  font-weight:600;\n"
"  padding:4px 6px;\n"
"  background:transparent;\n"
"}\n"
"QFrame#sidebar QPushButton{\n"
"  background:transparent;\n"
"  color:#AAA;\n"
"  border:none;\n"
"  text-align:left;\n"
"  padding:9px 10px;\n"
"  font-size:12px;\n"
"  border-radius:5px;\n"
"}\n"
"QFrame#sidebar QPushButton:hover{\n"
"  color:#FFF;\n"
"  background:#2A2A2A;\n"
"}\n"
"QFrame#sidebar QPushButton[active=\"true\"]{\n"
"  background:#333;\n"
"  color:#FFF;\n"
"  font-weight:600;\n"
"}\n"
"QFrame#topBar{\n"
"  background:#FFF;\n"
"  border-bottom:1px solid #DDD;\n"
"}\n"
"QLabel#pageTitle{\n"
"  font-size:15px;\n"
"  font-weight:600;\n"
"  color:#111;\n"
"  background:transparent;\n"
"}\n"
"QLabel#userLabel{\n"
"  font-size:11px;\n"
"  color:#555;\n"
"  background:transparent;\n"
"}\n"
"QPushButton#btnReport{\n"
"  background:#222;\n"
"  col"
                        "or:#FFF;\n"
"  border:none;\n"
"  border-radius:6px;\n"
"  font-size:12px;\n"
"  font-weight:600;\n"
"  padding:4px 12px;\n"
"  min-height:26px;\n"
"}\n"
"QPushButton#btnReport:hover{\n"
"  background:#444;\n"
"}\n"
"QWidget#contentArea{\n"
"  background:#F0F0F0;\n"
"}\n"
"   ")
        self.rootLayout = QHBoxLayout(AppShell)
        self.rootLayout.setSpacing(0)
        self.rootLayout.setObjectName(u"rootLayout")
        self.rootLayout.setContentsMargins(0, 0, 0, 0)
        self.sidebar = QFrame(AppShell)
        self.sidebar.setObjectName(u"sidebar")
        self.sidebar.setMinimumSize(QSize(120, 0))
        self.sidebar.setMaximumSize(QSize(120, 16777215))
        self.sideLayout = QVBoxLayout(self.sidebar)
        self.sideLayout.setSpacing(2)
        self.sideLayout.setObjectName(u"sideLayout")
        self.sideLayout.setContentsMargins(8, 14, 8, 14)
        self.logo = QLabel(self.sidebar)
        self.logo.setObjectName(u"logo")

        self.sideLayout.addWidget(self.logo)

        self.logoSpacer = QSpacerItem(20, 8, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        self.sideLayout.addItem(self.logoSpacer)

        self.btnDashboard = QPushButton(self.sidebar)
        self.btnDashboard.setObjectName(u"btnDashboard")
        self.btnDashboard.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btnDashboard.setStyleSheet(u"/* class navBtn applied in code or via property */")

        self.sideLayout.addWidget(self.btnDashboard)

        self.btnShifts = QPushButton(self.sidebar)
        self.btnShifts.setObjectName(u"btnShifts")
        self.btnShifts.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.sideLayout.addWidget(self.btnShifts)

        self.btnWorkers = QPushButton(self.sidebar)
        self.btnWorkers.setObjectName(u"btnWorkers")
        self.btnWorkers.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.sideLayout.addWidget(self.btnWorkers)

        self.btnTickets = QPushButton(self.sidebar)
        self.btnTickets.setObjectName(u"btnTickets")
        self.btnTickets.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.sideLayout.addWidget(self.btnTickets)

        self.btnMed = QPushButton(self.sidebar)
        self.btnMed.setObjectName(u"btnMed")
        self.btnMed.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.sideLayout.addWidget(self.btnMed)

        self.btnNotifications = QPushButton(self.sidebar)
        self.btnNotifications.setObjectName(u"btnNotifications")
        self.btnNotifications.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.sideLayout.addWidget(self.btnNotifications)

        self.btnSchedules = QPushButton(self.sidebar)
        self.btnSchedules.setObjectName(u"btnSchedules")
        self.btnSchedules.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.sideLayout.addWidget(self.btnSchedules)

        self.btnProfile = QPushButton(self.sidebar)
        self.btnProfile.setObjectName(u"btnProfile")
        self.btnProfile.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.sideLayout.addWidget(self.btnProfile)

        self.sideStretch = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.sideLayout.addItem(self.sideStretch)


        self.rootLayout.addWidget(self.sidebar)

        self.contentArea = QWidget(AppShell)
        self.contentArea.setObjectName(u"contentArea")
        self.rightLayout = QVBoxLayout(self.contentArea)
        self.rightLayout.setSpacing(0)
        self.rightLayout.setObjectName(u"rightLayout")
        self.rightLayout.setContentsMargins(0, 0, 0, 0)
        self.topBar = QFrame(self.contentArea)
        self.topBar.setObjectName(u"topBar")
        self.topBar.setMinimumSize(QSize(0, 42))
        self.topBar.setMaximumSize(QSize(16777215, 42))
        self.topLayout = QHBoxLayout(self.topBar)
        self.topLayout.setObjectName(u"topLayout")
        self.topLayout.setContentsMargins(12, 0, 12, 0)
        self.pageTitle = QLabel(self.topBar)
        self.pageTitle.setObjectName(u"pageTitle")

        self.topLayout.addWidget(self.pageTitle)

        self.topStretch = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.topLayout.addItem(self.topStretch)

        self.btnReport = QPushButton(self.topBar)
        self.btnReport.setObjectName(u"btnReport")
        self.btnReport.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.topLayout.addWidget(self.btnReport)

        self.userLabel = QLabel(self.topBar)
        self.userLabel.setObjectName(u"userLabel")

        self.topLayout.addWidget(self.userLabel)


        self.rightLayout.addWidget(self.topBar)

        self.stack = QStackedWidget(self.contentArea)
        self.stack.setObjectName(u"stack")

        self.rightLayout.addWidget(self.stack)


        self.rootLayout.addWidget(self.contentArea)


        self.retranslateUi(AppShell)

        self.stack.setCurrentIndex(-1)


        QMetaObject.connectSlotsByName(AppShell)
    # setupUi

    def retranslateUi(self, AppShell):
        self.logo.setText(QCoreApplication.translate("AppShell", u"\u0412\u0430\u0445\u0442\u0430\n"
"\u041e\u043d\u043b\u0430\u0439\u043d", None))
        self.btnDashboard.setText(QCoreApplication.translate("AppShell", u"\u0414\u0430\u0448\u0431\u043e\u0440\u0434", None))
        self.btnShifts.setText(QCoreApplication.translate("AppShell", u"\u0421\u043c\u0435\u043d\u044b", None))
        self.btnWorkers.setText(QCoreApplication.translate("AppShell", u"\u0412\u0430\u0445\u0442\u043e\u0432\u0438\u043a\u0438", None))
        self.btnTickets.setText(QCoreApplication.translate("AppShell", u"\u0411\u0438\u043b\u0435\u0442\u044b", None))
        self.btnMed.setText(QCoreApplication.translate("AppShell", u"\u041c\u0435\u0434\u043e\u0441\u043c\u043e\u0442\u0440\u044b", None))
        self.btnNotifications.setText(QCoreApplication.translate("AppShell", u"\u0423\u0432\u0435\u0434\u043e\u043c\u043b\u0435\u043d\u0438\u044f", None))
        self.btnSchedules.setText(QCoreApplication.translate("AppShell", u"\u0413\u0440\u0430\u0444\u0438\u043a\u0438", None))
        self.btnProfile.setText(QCoreApplication.translate("AppShell", u"\u041f\u0440\u043e\u0444\u0438\u043b\u044c", None))
        self.pageTitle.setText(QCoreApplication.translate("AppShell", u"\u0414\u0430\u0448\u0431\u043e\u0440\u0434", None))
        self.btnReport.setText(QCoreApplication.translate("AppShell", u"\u041e\u0442\u0447\u0451\u0442 CSV", None))
        self.userLabel.setText(QCoreApplication.translate("AppShell", u"\u0418\u0432\u0430\u043d\u043e\u0432 \u0418.\u0418.", None))
        pass
    # retranslateUi

