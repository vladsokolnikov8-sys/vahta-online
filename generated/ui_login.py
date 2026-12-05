# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'login.ui'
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
from PySide6.QtWidgets import (QApplication, QFrame, QLabel, QLineEdit,
    QPushButton, QSizePolicy, QVBoxLayout, QWidget)

class Ui_LoginWindow(object):
    def setupUi(self, LoginWindow):
        if not LoginWindow.objectName():
            LoginWindow.setObjectName(u"LoginWindow")
        LoginWindow.resize(700, 700)
        LoginWindow.setStyleSheet(u"\n"
"QWidget{background:#F5F5F5;font-family:Arial;color:#111111;}\n"
"QFrame#card{background:#FFF;border:1px solid #CCC;border-radius:10px;}\n"
"QLabel#logo{background:#E8E8E8;border-radius:5px;font-size:12px;font-weight:600;color:#333;}\n"
"QLabel#title{font-size:15px;font-weight:600;color:#111;}\n"
"QLineEdit{background:#FAFAFA;border:1px solid #AAA;border-radius:5px;padding:6px 8px;font-size:12px;color:#111111;}\n"
"QPushButton#btnLogin{background:#222;color:#FFF;border:none;border-radius:6px;font-size:13px;font-weight:600;}\n"
"QPushButton#btnLogin:hover{background:#444;}\n"
"QPushButton#btnForgot{border:none;color:#999;font-size:10px;background:transparent;}\n"
"  ")
        self.root = QVBoxLayout(LoginWindow)
        self.root.setObjectName(u"root")
        self.root.setAlignment(Qt.AlignCenter)
        self.card = QFrame(LoginWindow)
        self.card.setObjectName(u"card")
        self.card.setMinimumSize(QSize(320, 340))
        self.card.setMaximumSize(QSize(320, 340))
        self.cardLay = QVBoxLayout(self.card)
        self.cardLay.setSpacing(6)
        self.cardLay.setObjectName(u"cardLay")
        self.cardLay.setContentsMargins(28, 22, 28, 18)
        self.logo = QLabel(self.card)
        self.logo.setObjectName(u"logo")
        self.logo.setAlignment(Qt.AlignCenter)
        self.logo.setMinimumHeight(28)

        self.cardLay.addWidget(self.logo)

        self.title = QLabel(self.card)
        self.title.setObjectName(u"title")
        self.title.setAlignment(Qt.AlignCenter)

        self.cardLay.addWidget(self.title)

        self.lblLogin = QLabel(self.card)
        self.lblLogin.setObjectName(u"lblLogin")

        self.cardLay.addWidget(self.lblLogin)

        self.editLogin = QLineEdit(self.card)
        self.editLogin.setObjectName(u"editLogin")
        self.editLogin.setMinimumHeight(34)

        self.cardLay.addWidget(self.editLogin)

        self.lblPass = QLabel(self.card)
        self.lblPass.setObjectName(u"lblPass")

        self.cardLay.addWidget(self.lblPass)

        self.editPassword = QLineEdit(self.card)
        self.editPassword.setObjectName(u"editPassword")
        self.editPassword.setEchoMode(QLineEdit.Password)
        self.editPassword.setMinimumHeight(34)

        self.cardLay.addWidget(self.editPassword)

        self.hint = QLabel(self.card)
        self.hint.setObjectName(u"hint")

        self.cardLay.addWidget(self.hint)

        self.btnLogin = QPushButton(self.card)
        self.btnLogin.setObjectName(u"btnLogin")
        self.btnLogin.setMinimumHeight(38)

        self.cardLay.addWidget(self.btnLogin)

        self.btnForgot = QPushButton(self.card)
        self.btnForgot.setObjectName(u"btnForgot")

        self.cardLay.addWidget(self.btnForgot)


        self.root.addWidget(self.card)


        self.retranslateUi(LoginWindow)

        QMetaObject.connectSlotsByName(LoginWindow)
    # setupUi

    def retranslateUi(self, LoginWindow):
        LoginWindow.setWindowTitle(QCoreApplication.translate("LoginWindow", u"\u0412\u0430\u0445\u0442\u0430 \u041e\u043d\u043b\u0430\u0439\u043d \u2014 \u0412\u0445\u043e\u0434", None))
        self.logo.setText(QCoreApplication.translate("LoginWindow", u"\u0412\u0430\u0445\u0442\u0430 \u041e\u043d\u043b\u0430\u0439\u043d", None))
        self.title.setText(QCoreApplication.translate("LoginWindow", u"\u0412\u0445\u043e\u0434 \u0432 \u0441\u0438\u0441\u0442\u0435\u043c\u0443", None))
        self.lblLogin.setText(QCoreApplication.translate("LoginWindow", u"\u041b\u043e\u0433\u0438\u043d", None))
        self.editLogin.setPlaceholderText(QCoreApplication.translate("LoginWindow", u"\u0412\u0432\u0435\u0434\u0438\u0442\u0435 \u043b\u043e\u0433\u0438\u043d", None))
        self.lblPass.setText(QCoreApplication.translate("LoginWindow", u"\u041f\u0430\u0440\u043e\u043b\u044c", None))
        self.editPassword.setPlaceholderText(QCoreApplication.translate("LoginWindow", u"\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022", None))
        self.hint.setText(QCoreApplication.translate("LoginWindow", u"\u0414\u0432\u0443\u0445\u0444\u0430\u043a\u0442\u043e\u0440\u043d\u0430\u044f \u0430\u0443\u0442\u0435\u043d\u0442\u0438\u0444\u0438\u043a\u0430\u0446\u0438\u044f (TOTP)", None))
        self.hint.setStyleSheet(QCoreApplication.translate("LoginWindow", u"font-size:9px;color:#777;", None))
        self.btnLogin.setText(QCoreApplication.translate("LoginWindow", u"\u0412\u043e\u0439\u0442\u0438", None))
        self.btnForgot.setText(QCoreApplication.translate("LoginWindow", u"\u0417\u0430\u0431\u044b\u043b\u0438 \u043f\u0430\u0440\u043e\u043b\u044c? \u00b7 \u041f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430", None))
    # retranslateUi

