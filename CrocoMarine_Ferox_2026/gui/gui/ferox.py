# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'draven2_ui.ui'
##
## Created by: Qt User Interface Compiler version 5.15.2
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide2.QtCore import *
from PySide2.QtGui import *
from PySide2.QtWidgets import *

import logo_rc
import ferox_bg_rc

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1676, 1210)
        MainWindow.setStyleSheet(u"\n"
"\n"
"#centralwidget\n"
"{\n"
"border-image:url(:/ferox_bg/ferox_bg.jpg)\n"
"}\n"
"\n"
"")
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.centralwidget.setStyleSheet(u"QLCDNumber\n"
"{\n"
"background-color:transparent;\n"
"color: white;\n"
"}\n"
"QPushButton\n"
"{\n"
"color:rgb(73, 132, 102)\n"
";\n"
"background-color:rgb(20, 113, 157);\n"
"}\n"
"QLabel\n"
"{\n"
"color:rgb(73, 132, 102)\n"
";\n"
"font: 23pt \"JetBrains Mono\";\n"
"background-color: transparent;\n"
"border-radius: 20px;\n"
"}\n"
"QComboBox::drop-down {\n"
"border-radius: 20px;\n"
"}\n"
"QComboBox {\n"
"    border-radius: 20px;\n"
"}\n"
"\n"
"QComboBox::drop-down {\n"
"    border-top-right-radius: 20px;\n"
"    border-bottom-right-radius: 20px;\n"
"}\n"
"")
        self.verticalLayout = QVBoxLayout(self.centralwidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.allStackedWidget = QStackedWidget(self.centralwidget)
        self.allStackedWidget.setObjectName(u"allStackedWidget")
        self.allStackedWidget.setStyleSheet(u"background: transparent;\n"
"")
        self.page = QWidget()
        self.page.setObjectName(u"page")
        self.gridLayout_7 = QGridLayout(self.page)
        self.gridLayout_7.setObjectName(u"gridLayout_7")
        self.floatReturnButton = QPushButton(self.page)
        self.floatReturnButton.setObjectName(u"floatReturnButton")
        self.floatReturnButton.setMinimumSize(QSize(0, 90))
        self.floatReturnButton.setMaximumSize(QSize(390, 16777215))
        self.floatReturnButton.setStyleSheet(u"font: 20pt \"Ubuntu\";")

        self.gridLayout_7.addWidget(self.floatReturnButton, 0, 0, 1, 1)

        self.PressureTimeGraph = QWidget(self.page)
        self.PressureTimeGraph.setObjectName(u"PressureTimeGraph")

        self.gridLayout_7.addWidget(self.PressureTimeGraph, 1, 1, 1, 1)

        self.allStackedWidget.addWidget(self.page)
        self.page_2 = QWidget()
        self.page_2.setObjectName(u"page_2")
        self.gridLayout_2 = QGridLayout(self.page_2)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.debuggingStackedWidget = QStackedWidget(self.page_2)
        self.debuggingStackedWidget.setObjectName(u"debuggingStackedWidget")
        self.debuggingStackedWidget.setMaximumSize(QSize(16777215, 500))
        self.debuggingStackedWidget.setStyleSheet(u"QLabel{\n"
"	font: 63 20pt \"URW Bookman\";}")
        self.page_8 = QWidget()
        self.page_8.setObjectName(u"page_8")
        self.BackCButton = QPushButton(self.page_8)
        self.BackCButton.setObjectName(u"BackCButton")
        self.BackCButton.setGeometry(QRect(10, 0, 101, 41))
        self.BackCButton.setStyleSheet(u"font: 15pt \"Ubuntu\";\n"
"background-color:rgb(181, 195, 199);\n"
"border-radius:20px;\n"
"\n"
"")
        self.frame_2 = QFrame(self.page_8)
        self.frame_2.setObjectName(u"frame_2")
        self.frame_2.setGeometry(QRect(10, 40, 491, 411))
        sizePolicy = QSizePolicy(QSizePolicy.Minimum, QSizePolicy.Minimum)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.frame_2.sizePolicy().hasHeightForWidth())
        self.frame_2.setSizePolicy(sizePolicy)
        self.frame_2.setFrameShape(QFrame.StyledPanel)
        self.frame_2.setFrameShadow(QFrame.Raised)
        self.gridLayout_9 = QGridLayout(self.frame_2)
        self.gridLayout_9.setObjectName(u"gridLayout_9")
        self.bfl_speed = QLCDNumber(self.frame_2)
        self.bfl_speed.setObjectName(u"bfl_speed")

        self.gridLayout_9.addWidget(self.bfl_speed, 1, 2, 1, 1)

        self.tbr_speed = QLCDNumber(self.frame_2)
        self.tbr_speed.setObjectName(u"tbr_speed")

        self.gridLayout_9.addWidget(self.tbr_speed, 2, 8, 1, 1)

        self.label_20 = QLabel(self.frame_2)
        self.label_20.setObjectName(u"label_20")

        self.gridLayout_9.addWidget(self.label_20, 1, 1, 1, 1)

        self.label_12 = QLabel(self.frame_2)
        self.label_12.setObjectName(u"label_12")

        self.gridLayout_9.addWidget(self.label_12, 0, 4, 1, 1)

        self.label_19 = QLabel(self.frame_2)
        self.label_19.setObjectName(u"label_19")

        self.gridLayout_9.addWidget(self.label_19, 3, 1, 1, 1)

        self.bbr_speed = QLCDNumber(self.frame_2)
        self.bbr_speed.setObjectName(u"bbr_speed")

        self.gridLayout_9.addWidget(self.bbr_speed, 3, 8, 1, 1)

        self.label_13 = QLabel(self.frame_2)
        self.label_13.setObjectName(u"label_13")
        self.label_13.setStyleSheet(u"")

        self.gridLayout_9.addWidget(self.label_13, 0, 1, 1, 1)

        self.bbl_speed = QLCDNumber(self.frame_2)
        self.bbl_speed.setObjectName(u"bbl_speed")

        self.gridLayout_9.addWidget(self.bbl_speed, 3, 2, 1, 1)

        self.label_10 = QLabel(self.frame_2)
        self.label_10.setObjectName(u"label_10")

        self.gridLayout_9.addWidget(self.label_10, 2, 1, 1, 1)

        self.horizontalSpacer_6 = QSpacerItem(80, 20, QSizePolicy.Maximum, QSizePolicy.Minimum)

        self.gridLayout_9.addItem(self.horizontalSpacer_6, 2, 10, 1, 1)

        self.tfl_speed = QLCDNumber(self.frame_2)
        self.tfl_speed.setObjectName(u"tfl_speed")
        self.tfl_speed.setMinimumSize(QSize(120, 0))

        self.gridLayout_9.addWidget(self.tfl_speed, 0, 2, 1, 1)

        self.label_21 = QLabel(self.frame_2)
        self.label_21.setObjectName(u"label_21")

        self.gridLayout_9.addWidget(self.label_21, 1, 4, 1, 1)

        self.horizontalSpacer_4 = QSpacerItem(80, 20, QSizePolicy.Maximum, QSizePolicy.Minimum)

        self.gridLayout_9.addItem(self.horizontalSpacer_4, 0, 3, 4, 1)

        self.bfr_speed = QLCDNumber(self.frame_2)
        self.bfr_speed.setObjectName(u"bfr_speed")

        self.gridLayout_9.addWidget(self.bfr_speed, 1, 8, 1, 1)

        self.label_15 = QLabel(self.frame_2)
        self.label_15.setObjectName(u"label_15")

        self.gridLayout_9.addWidget(self.label_15, 3, 4, 1, 1)

        self.label_14 = QLabel(self.frame_2)
        self.label_14.setObjectName(u"label_14")

        self.gridLayout_9.addWidget(self.label_14, 2, 4, 1, 1)

        self.tbl_speed = QLCDNumber(self.frame_2)
        self.tbl_speed.setObjectName(u"tbl_speed")

        self.gridLayout_9.addWidget(self.tbl_speed, 2, 2, 1, 1)

        self.horizontalSpacer_5 = QSpacerItem(80, 20, QSizePolicy.Maximum, QSizePolicy.Minimum)

        self.gridLayout_9.addItem(self.horizontalSpacer_5, 2, 0, 1, 1)

        self.tfr_speed = QLCDNumber(self.frame_2)
        self.tfr_speed.setObjectName(u"tfr_speed")
        self.tfr_speed.setMinimumSize(QSize(120, 0))

        self.gridLayout_9.addWidget(self.tfr_speed, 0, 8, 1, 1)

        self.debuggingStackedWidget.addWidget(self.page_8)
        self.page_10 = QWidget()
        self.page_10.setObjectName(u"page_10")
        self.BackTButton = QPushButton(self.page_10)
        self.BackTButton.setObjectName(u"BackTButton")
        self.BackTButton.setGeometry(QRect(0, 0, 111, 41))
        self.BackTButton.setStyleSheet(u"font: 15pt \"Ubuntu\";\n"
"background-color:rgb(181, 195, 199);\n"
"border-radius:20px;\n"
"\n"
"")
        self.yaw_ki_slider = QSlider(self.page_10)
        self.yaw_ki_slider.setObjectName(u"yaw_ki_slider")
        self.yaw_ki_slider.setGeometry(QRect(210, 120, 311, 16))
        self.yaw_ki_slider.setStyleSheet(u"background-color: rgb(50, 175, 138);")
        self.yaw_ki_slider.setOrientation(Qt.Horizontal)
        self.yaw_kd_slider = QSlider(self.page_10)
        self.yaw_kd_slider.setObjectName(u"yaw_kd_slider")
        self.yaw_kd_slider.setGeometry(QRect(210, 180, 311, 16))
        self.yaw_kd_slider.setStyleSheet(u"background-color: rgb(50, 175, 138);")
        self.yaw_kd_slider.setOrientation(Qt.Horizontal)
        self.yaw_kp_slider = QSlider(self.page_10)
        self.yaw_kp_slider.setObjectName(u"yaw_kp_slider")
        self.yaw_kp_slider.setGeometry(QRect(210, 60, 311, 16))
        self.yaw_kp_slider.setStyleSheet(u"background-color: rgb(50, 175, 138);")
        self.yaw_kp_slider.setOrientation(Qt.Horizontal)
        self.yaw_kp_label = QLabel(self.page_10)
        self.yaw_kp_label.setObjectName(u"yaw_kp_label")
        self.yaw_kp_label.setGeometry(QRect(300, 80, 91, 31))
        self.yaw_kp_label.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.yaw_ki_label = QLabel(self.page_10)
        self.yaw_ki_label.setObjectName(u"yaw_ki_label")
        self.yaw_ki_label.setGeometry(QRect(300, 140, 81, 31))
        self.yaw_ki_label.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.yaw_kd_label = QLabel(self.page_10)
        self.yaw_kd_label.setObjectName(u"yaw_kd_label")
        self.yaw_kd_label.setGeometry(QRect(300, 200, 91, 31))
        self.yaw_kd_label.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.pitch_kp_label = QLabel(self.page_10)
        self.pitch_kp_label.setObjectName(u"pitch_kp_label")
        self.pitch_kp_label.setGeometry(QRect(300, 270, 111, 31))
        self.pitch_kp_label.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.pitch_ki_label = QLabel(self.page_10)
        self.pitch_ki_label.setObjectName(u"pitch_ki_label")
        self.pitch_ki_label.setGeometry(QRect(300, 340, 111, 31))
        self.pitch_ki_label.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.pitch_kd_label = QLabel(self.page_10)
        self.pitch_kd_label.setObjectName(u"pitch_kd_label")
        self.pitch_kd_label.setGeometry(QRect(300, 410, 111, 31))
        self.pitch_kd_label.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.yaw_kp_label_4 = QLabel(self.page_10)
        self.yaw_kp_label_4.setObjectName(u"yaw_kp_label_4")
        self.yaw_kp_label_4.setGeometry(QRect(110, 60, 91, 31))
        self.yaw_kp_label_4.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.yaw_ki_label_4 = QLabel(self.page_10)
        self.yaw_ki_label_4.setObjectName(u"yaw_ki_label_4")
        self.yaw_ki_label_4.setGeometry(QRect(110, 110, 81, 31))
        self.yaw_ki_label_4.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.yaw_kd_label_4 = QLabel(self.page_10)
        self.yaw_kd_label_4.setObjectName(u"yaw_kd_label_4")
        self.yaw_kd_label_4.setGeometry(QRect(120, 170, 91, 31))
        self.yaw_kd_label_4.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.pitch_kp_label_4 = QLabel(self.page_10)
        self.pitch_kp_label_4.setObjectName(u"pitch_kp_label_4")
        self.pitch_kp_label_4.setGeometry(QRect(110, 230, 111, 31))
        self.pitch_kp_label_4.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.pitch_ki_label_4 = QLabel(self.page_10)
        self.pitch_ki_label_4.setObjectName(u"pitch_ki_label_4")
        self.pitch_ki_label_4.setGeometry(QRect(110, 300, 111, 31))
        self.pitch_ki_label_4.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.pitch_kd_label_4 = QLabel(self.page_10)
        self.pitch_kd_label_4.setObjectName(u"pitch_kd_label_4")
        self.pitch_kd_label_4.setGeometry(QRect(110, 370, 111, 31))
        self.pitch_kd_label_4.setStyleSheet(u"font: 63 18pt \"URW Bookman\"")
        self.cancelYaw = QPushButton(self.page_10)
        self.cancelYaw.setObjectName(u"cancelYaw")
        self.cancelYaw.setGeometry(QRect(0, 140, 101, 61))
        self.cancelYaw.setStyleSheet(u"font: 14pt \"Ubuntu\";\n"
"background-color:rgb(181, 195, 199);\n"
"border-radius:20px;\n"
"\n"
"")
        self.cancelPitch = QPushButton(self.page_10)
        self.cancelPitch.setObjectName(u"cancelPitch")
        self.cancelPitch.setGeometry(QRect(0, 210, 101, 61))
        self.cancelPitch.setStyleSheet(u"font: 14pt \"Ubuntu\";\n"
"background-color:rgb(181, 195, 199);\n"
"border-radius:20px;\n"
"\n"
"")
        self.returnYaw = QPushButton(self.page_10)
        self.returnYaw.setObjectName(u"returnYaw")
        self.returnYaw.setGeometry(QRect(0, 280, 101, 61))
        self.returnYaw.setStyleSheet(u"font: 14pt \"Ubuntu\";background-color:rgb(181, 195, 199);\n"
"border-radius:20px;\n"
"")
        self.returnPitch = QPushButton(self.page_10)
        self.returnPitch.setObjectName(u"returnPitch")
        self.returnPitch.setGeometry(QRect(0, 360, 101, 61))
        self.returnPitch.setStyleSheet(u"font: 14pt \"Ubuntu\";\n"
"background-color:rgb(181, 195, 199);\n"
"border-radius:20px;\n"
"\n"
"")
        self.pitch_kp_slider = QSlider(self.page_10)
        self.pitch_kp_slider.setObjectName(u"pitch_kp_slider")
        self.pitch_kp_slider.setGeometry(QRect(210, 240, 311, 16))
        self.pitch_kp_slider.setStyleSheet(u"background-color: rgb(50, 175, 138);")
        self.pitch_kp_slider.setOrientation(Qt.Horizontal)
        self.pitch_ki_slider = QSlider(self.page_10)
        self.pitch_ki_slider.setObjectName(u"pitch_ki_slider")
        self.pitch_ki_slider.setGeometry(QRect(210, 310, 311, 16))
        self.pitch_ki_slider.setStyleSheet(u"background-color: rgb(50, 175, 138);")
        self.pitch_ki_slider.setOrientation(Qt.Horizontal)
        self.pitch_kd_slider = QSlider(self.page_10)
        self.pitch_kd_slider.setObjectName(u"pitch_kd_slider")
        self.pitch_kd_slider.setGeometry(QRect(210, 380, 311, 16))
        self.pitch_kd_slider.setStyleSheet(u"background-color: rgb(50, 175, 138);")
        self.pitch_kd_slider.setOrientation(Qt.Horizontal)
        self.label = QLabel(self.page_10)
        self.label.setObjectName(u"label")
        self.label.setGeometry(QRect(30, 420, 67, 41))
        self.label_2 = QLabel(self.page_10)
        self.label_2.setObjectName(u"label_2")
        self.label_2.setGeometry(QRect(30, 460, 67, 41))
        self.YawLabel = QLabel(self.page_10)
        self.YawLabel.setObjectName(u"YawLabel")
        self.YawLabel.setGeometry(QRect(120, 420, 131, 41))
        self.PitchLabel = QLabel(self.page_10)
        self.PitchLabel.setObjectName(u"PitchLabel")
        self.PitchLabel.setGeometry(QRect(120, 460, 121, 41))
        self.debuggingStackedWidget.addWidget(self.page_10)
        self.page_6 = QWidget()
        self.page_6.setObjectName(u"page_6")
        self.gridLayout_3 = QGridLayout(self.page_6)
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.floatButton = QPushButton(self.page_6)
        self.floatButton.setObjectName(u"floatButton")
        self.floatButton.setMinimumSize(QSize(0, 90))
        self.floatButton.setMaximumSize(QSize(390, 16777215))
        self.floatButton.setStyleSheet(u"font: 75 26pt \"Ubuntu Mono\";\n"
"border:none;\n"
"background-color:rgb(181, 195, 199);\n"
"border:2px solid ;\n"
"border-radius:20px;\n"
"")

        self.gridLayout_3.addWidget(self.floatButton, 1, 1, 1, 1)

        self.RequestFloatAckButton = QPushButton(self.page_6)
        self.RequestFloatAckButton.setObjectName(u"RequestFloatAckButton")
        self.RequestFloatAckButton.setStyleSheet(u"font: 75 26pt \"Ubuntu Mono\";\n"
"border:none;\n"
"background-color:rgb(181, 195, 199);\n"
"border:2px solid ;\n"
"border-radius:20px;\n"
"")

        self.gridLayout_3.addWidget(self.RequestFloatAckButton, 2, 1, 1, 1)

        self.BackFButton = QPushButton(self.page_6)
        self.BackFButton.setObjectName(u"BackFButton")
        self.BackFButton.setMaximumSize(QSize(101, 41))
        self.BackFButton.setStyleSheet(u"font: 15pt \"Ubuntu\";\n"
"background-color:rgb(181, 195, 199);\n"
"border-radius:20px;\n"
"\n"
"")

        self.gridLayout_3.addWidget(self.BackFButton, 0, 0, 1, 1)

        self.debuggingStackedWidget.addWidget(self.page_6)
        self.page_11 = QWidget()
        self.page_11.setObjectName(u"page_11")
        self.gridLayout_5 = QGridLayout(self.page_11)
        self.gridLayout_5.setObjectName(u"gridLayout_5")
        self.thrustersButton = QPushButton(self.page_11)
        self.thrustersButton.setObjectName(u"thrustersButton")
        self.thrustersButton.setMinimumSize(QSize(150, 200))
        self.thrustersButton.setMaximumSize(QSize(140, 200))
        self.thrustersButton.setStyleSheet(u"font: 15pt \"Ubuntu\";\n"
"background-color:rgb(181, 195, 199);\n"
"border-radius:20px;\n"
"\n"
"")

        self.gridLayout_5.addWidget(self.thrustersButton, 1, 1, 1, 1)

        self.controlButton = QPushButton(self.page_11)
        self.controlButton.setObjectName(u"controlButton")
        self.controlButton.setMinimumSize(QSize(150, 200))
        self.controlButton.setMaximumSize(QSize(135, 200))
        self.controlButton.setStyleSheet(u"font: 15pt \"Ubuntu\";background-color:rgb(181, 195, 199);\n"
"border-radius:20px;")

        self.gridLayout_5.addWidget(self.controlButton, 1, 0, 1, 1)

        self.logoLabel = QLabel(self.page_11)
        self.logoLabel.setObjectName(u"logoLabel")
        self.logoLabel.setMinimumSize(QSize(310, 150))
        self.logoLabel.setMaximumSize(QSize(8000, 100))
        self.logoLabel.setStyleSheet(u"image:url(:/logo/logo.png)")

        self.gridLayout_5.addWidget(self.logoLabel, 2, 0, 1, 3)

        self.FloatDebuggingButton = QPushButton(self.page_11)
        self.FloatDebuggingButton.setObjectName(u"FloatDebuggingButton")
        self.FloatDebuggingButton.setMinimumSize(QSize(150, 200))
        self.FloatDebuggingButton.setMaximumSize(QSize(135, 200))
        self.FloatDebuggingButton.setStyleSheet(u"font: 15pt \"Ubuntu\";background-color:rgb(181, 195, 199);\n"
"border-radius:20px;")

        self.gridLayout_5.addWidget(self.FloatDebuggingButton, 1, 2, 1, 1)

        self.label_5 = QLabel(self.page_11)
        self.label_5.setObjectName(u"label_5")
        self.label_5.setStyleSheet(u"font: 63 27pt \"URW Bookman\"")
        self.label_5.setAlignment(Qt.AlignCenter)

        self.gridLayout_5.addWidget(self.label_5, 0, 0, 1, 3)

        self.debuggingStackedWidget.addWidget(self.page_11)

        self.gridLayout_2.addWidget(self.debuggingStackedWidget, 2, 0, 1, 1)

        self.rvizFrame = QFrame(self.page_2)
        self.rvizFrame.setObjectName(u"rvizFrame")
        self.rvizFrame.setMaximumSize(QSize(650, 16777215))
        self.rvizFrame.setFrameShape(QFrame.StyledPanel)
        self.rvizFrame.setFrameShadow(QFrame.Raised)
        self.rviz_widget = QWidget(self.rvizFrame)
        self.rviz_widget.setObjectName(u"rviz_widget")
        self.rviz_widget.setGeometry(QRect(40, 0, 400, 241))
        self.rviz_widget.setMinimumSize(QSize(400, 0))
        self.rviz_widget.setMaximumSize(QSize(500, 500))
        self.rviz_widget.setStyleSheet(u"")

        self.gridLayout_2.addWidget(self.rvizFrame, 0, 0, 1, 1)

        self.groupBox3 = QGroupBox(self.page_2)
        self.groupBox3.setObjectName(u"groupBox3")
        self.groupBox3.setMinimumSize(QSize(0, 380))
        self.groupBox3.setStyleSheet(u"\n"
"font: 10pt \"Ubuntu\";\n"
"border:none;\n"
"\n"
"")
        self.gridLayout = QGridLayout(self.groupBox3)
        self.gridLayout.setObjectName(u"gridLayout")
        self.BLG = QLabel(self.groupBox3)
        self.BLG.setObjectName(u"BLG")
        self.BLG.setMinimumSize(QSize(150, 0))
        self.BLG.setMaximumSize(QSize(135, 200))
        self.BLG.setStyleSheet(u"font: 63 28pt \"URW Bookman\";\n"
"background-color:rgba(181, 195, 199,93);\n"
"")
        self.BLG.setAlignment(Qt.AlignCenter)

        self.gridLayout.addWidget(self.BLG, 1, 0, 1, 1)

        self.MaxSpeedLabel = QLabel(self.groupBox3)
        self.MaxSpeedLabel.setObjectName(u"MaxSpeedLabel")
        self.MaxSpeedLabel.setMinimumSize(QSize(150, 0))
        self.MaxSpeedLabel.setMaximumSize(QSize(16777215, 200))
        self.MaxSpeedLabel.setStyleSheet(u"font: 63 29pt \"URW Bookman\";\n"
"background-color:rgb(181, 195, 199);\n"
"")
        self.MaxSpeedLabel.setAlignment(Qt.AlignCenter)

        self.gridLayout.addWidget(self.MaxSpeedLabel, 0, 2, 1, 2)

        self.MotionDirectionLabel = QLabel(self.groupBox3)
        self.MotionDirectionLabel.setObjectName(u"MotionDirectionLabel")
        self.MotionDirectionLabel.setMinimumSize(QSize(150, 0))
        self.MotionDirectionLabel.setMaximumSize(QSize(16777215, 200))
        self.MotionDirectionLabel.setStyleSheet(u"font: 63 25pt \"URW Bookman\";\n"
"background-color:rgb(181, 195, 199);\n"
"\n"
"\n"
"")
        self.MotionDirectionLabel.setAlignment(Qt.AlignCenter)

        self.gridLayout.addWidget(self.MotionDirectionLabel, 0, 4, 1, 1)

        self.FRG = QLabel(self.groupBox3)
        self.FRG.setObjectName(u"FRG")
        self.FRG.setMinimumSize(QSize(150, 0))
        self.FRG.setMaximumSize(QSize(1355, 200))
        self.FRG.setStyleSheet(u"font: 63 28pt \"URW Bookman\";\n"
"background-color:rgba(181, 195, 199,93);\n"
"")
        self.FRG.setAlignment(Qt.AlignCenter)

        self.gridLayout.addWidget(self.FRG, 0, 0, 1, 1)

        self.ControlLabel = QLabel(self.groupBox3)
        self.ControlLabel.setObjectName(u"ControlLabel")
        self.ControlLabel.setMinimumSize(QSize(150, 0))
        self.ControlLabel.setMaximumSize(QSize(135, 200))
        font = QFont()
        font.setFamily(u"URW Bookman")
        font.setPointSize(28)
        font.setBold(False)
        font.setItalic(False)
        font.setWeight(7)
        self.ControlLabel.setFont(font)
        self.ControlLabel.setStyleSheet(u"font: 63 28pt \"URW Bookman\";\n"
"background-color:rgb(181, 195, 199);\n"
"")
        self.ControlLabel.setAlignment(Qt.AlignCenter)

        self.gridLayout.addWidget(self.ControlLabel, 1, 4, 1, 1)

        self.FLG = QLabel(self.groupBox3)
        self.FLG.setObjectName(u"FLG")
        self.FLG.setMinimumSize(QSize(150, 135))
        self.FLG.setMaximumSize(QSize(16777215, 200))
        self.FLG.setStyleSheet(u"font: 63 28pt \"URW Bookman\";\n"
"background-color:rgba(181, 195, 199,93);\n"
"")
        self.FLG.setAlignment(Qt.AlignCenter)

        self.gridLayout.addWidget(self.FLG, 0, 1, 1, 1)

        self.OperationModeLabel = QLabel(self.groupBox3)
        self.OperationModeLabel.setObjectName(u"OperationModeLabel")
        self.OperationModeLabel.setMinimumSize(QSize(150, 0))
        self.OperationModeLabel.setMaximumSize(QSize(175, 200))
        self.OperationModeLabel.setStyleSheet(u"font: 63 28pt \"URW Bookman\";\n"
"background-color:rgb(181, 195, 199);\n"
"")
        self.OperationModeLabel.setAlignment(Qt.AlignCenter)

        self.gridLayout.addWidget(self.OperationModeLabel, 1, 2, 1, 2)

        self.BRG = QLabel(self.groupBox3)
        self.BRG.setObjectName(u"BRG")
        self.BRG.setMinimumSize(QSize(150, 0))
        self.BRG.setMaximumSize(QSize(16777215, 200))
        self.BRG.setStyleSheet(u"font: 63 28pt \"URW Bookman\";\n"
"background-color:rgba(181, 195, 199,93);\n"
"")
        self.BRG.setAlignment(Qt.AlignCenter)

        self.gridLayout.addWidget(self.BRG, 1, 1, 1, 1)

        self.ControlLabel.raise_()
        self.FRG.raise_()
        self.FLG.raise_()
        self.BRG.raise_()
        self.MaxSpeedLabel.raise_()
        self.OperationModeLabel.raise_()
        self.BLG.raise_()
        self.MotionDirectionLabel.raise_()

        self.gridLayout_2.addWidget(self.groupBox3, 2, 1, 1, 1)

        self.widget_2 = QWidget(self.page_2)
        self.widget_2.setObjectName(u"widget_2")
        self.widget_2.setMinimumSize(QSize(0, 380))
        self.widget_2.setStyleSheet(u"")
        self.label_8 = QLabel(self.widget_2)
        self.label_8.setObjectName(u"label_8")
        self.label_8.setGeometry(QRect(180, 10, 211, 44))
        self.label_8.setStyleSheet(u"font: 63 27pt \"URW Bookman\";\n"
"color:rgb(255, 255, 255);")
        self.label_8.setAlignment(Qt.AlignCenter)
        self.TrialTimerLCD = QLCDNumber(self.widget_2)
        self.TrialTimerLCD.setObjectName(u"TrialTimerLCD")
        self.TrialTimerLCD.setGeometry(QRect(130, 70, 301, 131))
        self.TrialTimerLCD.setStyleSheet(u"color:white;")
        self.stopTrial = QPushButton(self.widget_2)
        self.stopTrial.setObjectName(u"stopTrial")
        self.stopTrial.setGeometry(QRect(230, 200, 141, 41))
        self.stopTrial.setStyleSheet(u"font: 15pt \"Ubuntu\";\n"
"background-color:rgb(181, 195, 199);\n"
"border-radius:20px;\n"
"\n"
"")
        self.startTrial = QPushButton(self.widget_2)
        self.startTrial.setObjectName(u"startTrial")
        self.startTrial.setGeometry(QRect(80, 200, 141, 41))
        self.startTrial.setStyleSheet(u"font: 15pt \"Ubuntu\";\n"
"background-color:rgb(181, 195, 199);\n"
"border-radius:20px;\n"
"\n"
"")
        self.resetTrial = QPushButton(self.widget_2)
        self.resetTrial.setObjectName(u"resetTrial")
        self.resetTrial.setGeometry(QRect(380, 200, 141, 41))
        self.resetTrial.setStyleSheet(u"border-radius:20px;\n"
"font: 15pt \"Ubuntu\";\n"
"background-color:rgb(181, 195, 199);\n"
"\n"
"")
        self.FloatReadyIndicationWidget = QLabel(self.widget_2)
        self.FloatReadyIndicationWidget.setObjectName(u"FloatReadyIndicationWidget")
        self.FloatReadyIndicationWidget.setGeometry(QRect(80, 430, 161, 171))
        self.FloatReadyIndicationWidget.setMinimumSize(QSize(150, 0))
        self.FloatReadyIndicationWidget.setMaximumSize(QSize(16777215, 200))
        self.FloatReadyIndicationWidget.setStyleSheet(u"font: 75 26pt 'Ubuntu Mono';\n"
"background-color: rgb(100, 200, 100);\n"
"border: 2px solid;\n"
"border-radius: 20px;\n"
"padding: 10px;\n"
"")
        self.FloatReadyIndicationWidget.setAlignment(Qt.AlignCenter)
        self.StableFloatConnectionWidget = QLabel(self.widget_2)
        self.StableFloatConnectionWidget.setObjectName(u"StableFloatConnectionWidget")
        self.StableFloatConnectionWidget.setGeometry(QRect(281, 430, 161, 171))
        self.StableFloatConnectionWidget.setMinimumSize(QSize(150, 0))
        self.StableFloatConnectionWidget.setMaximumSize(QSize(16777215, 200))
        self.StableFloatConnectionWidget.setStyleSheet(u"font: 75 20pt 'Ubuntu Mono';\n"
"background-color: rgb(100, 200, 200);\n"
"border: 2px solid;\n"
"border-radius: 20px;\n"
"padding: 10px;\n"
"")
        self.StableFloatConnectionWidget.setAlignment(Qt.AlignCenter)

        self.gridLayout_2.addWidget(self.widget_2, 0, 1, 2, 1)

        self.frame2 = QFrame(self.page_2)
        self.frame2.setObjectName(u"frame2")
        sizePolicy1 = QSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.frame2.sizePolicy().hasHeightForWidth())
        self.frame2.setSizePolicy(sizePolicy1)
        self.frame2.setMinimumSize(QSize(512, 0))
        self.frame2.setFrameShape(QFrame.StyledPanel)
        self.frame2.setFrameShadow(QFrame.Raised)
        self.missionComboBox = QComboBox(self.frame2)
        self.missionComboBox.setObjectName(u"missionComboBox")
        self.missionComboBox.setGeometry(QRect(70, 210, 441, 41))
        sizePolicy2 = QSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        sizePolicy2.setHorizontalStretch(0)
        sizePolicy2.setVerticalStretch(0)
        sizePolicy2.setHeightForWidth(self.missionComboBox.sizePolicy().hasHeightForWidth())
        self.missionComboBox.setSizePolicy(sizePolicy2)
        self.missionComboBox.setMinimumSize(QSize(0, 0))
        self.missionComboBox.setStyleSheet(u" background-color: rgb(255,255,255);\n"
" border-top-left-radius: 20px;\n"
" border-top-right-radius: 20px;\n"
" border-bottom-left-radius: 20px;\n"
" border-bottom-right-radius: 20px;")
        self.missionComboBox.setEditable(False)
        self.missionComboBox.setInsertPolicy(QComboBox.NoInsert)
        self.missionComboBox.setDuplicatesEnabled(False)
        self.missionComboBox.setFrame(True)
        self.label_4 = QLabel(self.frame2)
        self.label_4.setObjectName(u"label_4")
        self.label_4.setGeometry(QRect(160, -10, 261, 71))
        self.label_4.setStyleSheet(u"font: 63 26pt \"URW Bookman\";\n"
"color:rgb(255, 255, 255);")
        self.missionTimerLCD = QLCDNumber(self.frame2)
        self.missionTimerLCD.setObjectName(u"missionTimerLCD")
        self.missionTimerLCD.setGeometry(QRect(140, 60, 301, 131))
        self.missionTimerLCD.setStyleSheet(u"color:white;")

        self.gridLayout_2.addWidget(self.frame2, 0, 2, 1, 1)

        self.MissionStackedWidget = QStackedWidget(self.page_2)
        self.MissionStackedWidget.setObjectName(u"MissionStackedWidget")
        self.MissionStackedWidget.setStyleSheet(u"border:2px solid white;\n"
"border-radius:20px;")
        self.page_4 = QWidget()
        self.page_4.setObjectName(u"page_4")
        self.label_9 = QLabel(self.page_4)
        self.label_9.setObjectName(u"label_9")
        self.label_9.setGeometry(QRect(130, 180, 252, 50))
        self.label_9.setStyleSheet(u"font: 63 28pt \"URW Bookman\";\n"
"border:none;")
        self.label_9.setAlignment(Qt.AlignHCenter|Qt.AlignTop)
        self.label_6 = QLabel(self.page_4)
        self.label_6.setObjectName(u"label_6")
        self.label_6.setGeometry(QRect(140, 40, 248, 49))
        self.label_6.setStyleSheet(u"font: 63 27pt \"URW Bookman\";\n"
"border:none;")
        self.label_6.setAlignment(Qt.AlignCenter)
        self.FloatFullProcessButton = QPushButton(self.page_4)
        self.FloatFullProcessButton.setObjectName(u"FloatFullProcessButton")
        self.FloatFullProcessButton.setGeometry(QRect(70, 330, 390, 90))
        self.FloatFullProcessButton.setMinimumSize(QSize(0, 90))
        self.FloatFullProcessButton.setMaximumSize(QSize(390, 16777215))
        self.FloatFullProcessButton.setStyleSheet(u"font: 75 26pt \"Ubuntu Mono\";\n"
"border:none;\n"
"background-color:rgb(181, 195, 199);\n"
"border:2px solid ;\n"
"border-radius:20px;\n"
"")
        self.MissionStackedWidget.addWidget(self.page_4)
        self.page_12 = QWidget()
        self.page_12.setObjectName(u"page_12")
        self.gridLayout_4 = QGridLayout(self.page_12)
        self.gridLayout_4.setObjectName(u"gridLayout_4")
        self.label_16 = QLabel(self.page_12)
        self.label_16.setObjectName(u"label_16")
        self.label_16.setStyleSheet(u"font: 63 27pt \"URW Bookman\";\n"
"text-align:center;\n"
"border:none;\n"
"")

        self.gridLayout_4.addWidget(self.label_16, 0, 0, 1, 1)

        self.label_18 = QLabel(self.page_12)
        self.label_18.setObjectName(u"label_18")
        self.label_18.setStyleSheet(u"font: 63 28pt \"URW Bookman\";\n"
"border:none;")
        self.label_18.setAlignment(Qt.AlignCenter)

        self.gridLayout_4.addWidget(self.label_18, 1, 0, 1, 1)

        self.depthButton = QPushButton(self.page_12)
        self.depthButton.setObjectName(u"depthButton")
        self.depthButton.setMinimumSize(QSize(0, 90))
        self.depthButton.setMaximumSize(QSize(390, 16777215))
        self.depthButton.setStyleSheet(u"font: 75 26pt \"Ubuntu Mono\";\n"
"border:none;\n"
"background-color:rgb(181, 195, 199);\n"
"border:2px solid ;\n"
"border-radius:20px;\n"
"")

        self.gridLayout_4.addWidget(self.depthButton, 2, 0, 1, 1)

        self.MissionStackedWidget.addWidget(self.page_12)
        self.page_13 = QWidget()
        self.page_13.setObjectName(u"page_13")
        self.label_22 = QLabel(self.page_13)
        self.label_22.setObjectName(u"label_22")
        self.label_22.setGeometry(QRect(120, 20, 323, 49))
        self.label_22.setStyleSheet(u"font: 63 27pt \"URW Bookman\";\n"
"text-align:center;\n"
"border:none;")
        self.label_22.setAlignment(Qt.AlignCenter)
        self.label_17 = QLabel(self.page_13)
        self.label_17.setObjectName(u"label_17")
        self.label_17.setGeometry(QRect(130, 140, 252, 50))
        self.label_17.setStyleSheet(u"font: 63 28pt \"URW Bookman\";\n"
"border:none;")
        self.label_17.setAlignment(Qt.AlignCenter)
        self.temp_label = QLabel(self.page_13)
        self.temp_label.setObjectName(u"temp_label")
        self.temp_label.setGeometry(QRect(170, 220, 191, 37))
        self.temp_label.setStyleSheet(u"background-color:transperant;\n"
"border:none")
        self.temp_label.setTextFormat(Qt.RichText)
        self.temp_label.setAlignment(Qt.AlignCenter)
        self.MissionStackedWidget.addWidget(self.page_13)
        self.page_5 = QWidget()
        self.page_5.setObjectName(u"page_5")
        self.label_7 = QLabel(self.page_5)
        self.label_7.setObjectName(u"label_7")
        self.label_7.setGeometry(QRect(130, 20, 271, 101))
        self.label_7.setStyleSheet(u"font: 63 28pt \"URW Bookman\";\n"
"border:none;")
        self.label_7.setAlignment(Qt.AlignCenter)
        self.MissionStackedWidget.addWidget(self.page_5)

        self.gridLayout_2.addWidget(self.MissionStackedWidget, 1, 2, 2, 1)

        self.allStackedWidget.addWidget(self.page_2)
        self.page_3 = QWidget()
        self.page_3.setObjectName(u"page_3")
        self.gridLayout_6 = QGridLayout(self.page_3)
        self.gridLayout_6.setObjectName(u"gridLayout_6")
        self.depthReturnButton = QPushButton(self.page_3)
        self.depthReturnButton.setObjectName(u"depthReturnButton")
        self.depthReturnButton.setMinimumSize(QSize(0, 90))
        self.depthReturnButton.setMaximumSize(QSize(390, 16777215))
        self.depthReturnButton.setStyleSheet(u"font: 20pt \"Ubuntu\";")

        self.gridLayout_6.addWidget(self.depthReturnButton, 0, 0, 1, 1)

        self.depthGraph = QWidget(self.page_3)
        self.depthGraph.setObjectName(u"depthGraph")

        self.gridLayout_6.addWidget(self.depthGraph, 1, 1, 1, 1)

        self.allStackedWidget.addWidget(self.page_3)

        self.verticalLayout.addWidget(self.allStackedWidget)

        MainWindow.setCentralWidget(self.centralwidget)

        self.retranslateUi(MainWindow)

        self.allStackedWidget.setCurrentIndex(1)
        self.debuggingStackedWidget.setCurrentIndex(3)
        self.MissionStackedWidget.setCurrentIndex(3)


        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"MainWindow", None))
        self.floatReturnButton.setText(QCoreApplication.translate("MainWindow", u"RETURN", None))
        self.BackCButton.setText(QCoreApplication.translate("MainWindow", u"Back", None))
        self.label_20.setText(QCoreApplication.translate("MainWindow", u"BFL", None))
        self.label_12.setText(QCoreApplication.translate("MainWindow", u"TFR", None))
        self.label_19.setText(QCoreApplication.translate("MainWindow", u"BBL", None))
        self.label_13.setText(QCoreApplication.translate("MainWindow", u"TFL", None))
        self.label_10.setText(QCoreApplication.translate("MainWindow", u"TBL", None))
        self.label_21.setText(QCoreApplication.translate("MainWindow", u"BFR", None))
        self.label_15.setText(QCoreApplication.translate("MainWindow", u"BBR", None))
        self.label_14.setText(QCoreApplication.translate("MainWindow", u"TBR", None))
        self.BackTButton.setText(QCoreApplication.translate("MainWindow", u"BACK", None))
        self.yaw_kp_label.setText(QCoreApplication.translate("MainWindow", u"Yaw kp", None))
        self.yaw_ki_label.setText(QCoreApplication.translate("MainWindow", u"Yaw ki", None))
        self.yaw_kd_label.setText(QCoreApplication.translate("MainWindow", u"Yaw kd", None))
        self.pitch_kp_label.setText(QCoreApplication.translate("MainWindow", u"Pitch Kp", None))
        self.pitch_ki_label.setText(QCoreApplication.translate("MainWindow", u"Pitch Ki", None))
        self.pitch_kd_label.setText(QCoreApplication.translate("MainWindow", u"Pitch Kd", None))
        self.yaw_kp_label_4.setText(QCoreApplication.translate("MainWindow", u"Yaw kp", None))
        self.yaw_ki_label_4.setText(QCoreApplication.translate("MainWindow", u"Yaw ki", None))
        self.yaw_kd_label_4.setText(QCoreApplication.translate("MainWindow", u"Yaw kd", None))
        self.pitch_kp_label_4.setText(QCoreApplication.translate("MainWindow", u"Pitch Kp", None))
        self.pitch_ki_label_4.setText(QCoreApplication.translate("MainWindow", u"Pitch Ki", None))
        self.pitch_kd_label_4.setText(QCoreApplication.translate("MainWindow", u"Pitch Kd", None))
        self.cancelYaw.setText(QCoreApplication.translate("MainWindow", u"Cancel Yaw", None))
        self.cancelPitch.setText(QCoreApplication.translate("MainWindow", u"Cancel Pitch", None))
        self.returnYaw.setText(QCoreApplication.translate("MainWindow", u"Return Yaw", None))
        self.returnPitch.setText(QCoreApplication.translate("MainWindow", u"Return Pitch", None))
        self.label.setText(QCoreApplication.translate("MainWindow", u"yaw", None))
        self.label_2.setText(QCoreApplication.translate("MainWindow", u"pitch", None))
        self.YawLabel.setText(QCoreApplication.translate("MainWindow", u"yaw", None))
        self.PitchLabel.setText(QCoreApplication.translate("MainWindow", u"pitch", None))
        self.floatButton.setText(QCoreApplication.translate("MainWindow", u"FLOAT GRAPH", None))
        self.RequestFloatAckButton.setText(QCoreApplication.translate("MainWindow", u"REQUEST FLOAT \n"
" ACKNOWLEDGMENT", None))
        self.BackFButton.setText(QCoreApplication.translate("MainWindow", u"Back", None))
        self.thrustersButton.setText(QCoreApplication.translate("MainWindow", u"Thrusters", None))
        self.controlButton.setText(QCoreApplication.translate("MainWindow", u"Control\n"
" System", None))
        self.logoLabel.setText("")
        self.FloatDebuggingButton.setText(QCoreApplication.translate("MainWindow", u"Float \n"
" Debugging", None))
        self.label_5.setText(QCoreApplication.translate("MainWindow", u"Debugging Area", None))
        self.BLG.setText(QCoreApplication.translate("MainWindow", u"BLG", None))
        self.MaxSpeedLabel.setText(QCoreApplication.translate("MainWindow", u"50", None))
        self.MotionDirectionLabel.setText(QCoreApplication.translate("MainWindow", u"Normal", None))
        self.FRG.setText(QCoreApplication.translate("MainWindow", u"FRG", None))
        self.ControlLabel.setText(QCoreApplication.translate("MainWindow", u"Control", None))
        self.FLG.setText(QCoreApplication.translate("MainWindow", u"FLG", None))
        self.OperationModeLabel.setText(QCoreApplication.translate("MainWindow", u"Manual", None))
        self.BRG.setText(QCoreApplication.translate("MainWindow", u"BRG", None))
        self.label_8.setText(QCoreApplication.translate("MainWindow", u"Time Left", None))
        self.stopTrial.setText(QCoreApplication.translate("MainWindow", u"Pause", None))
        self.startTrial.setText(QCoreApplication.translate("MainWindow", u"Start", None))
        self.resetTrial.setText(QCoreApplication.translate("MainWindow", u"Reset", None))
        self.FloatReadyIndicationWidget.setText(QCoreApplication.translate("MainWindow", u"Float\n"
"Graph\n"
"Ready", None))
        self.StableFloatConnectionWidget.setText(QCoreApplication.translate("MainWindow", u"Stable\n"
"Float\n"
"Connection", None))
        self.missionComboBox.setCurrentText("")
        self.label_4.setText(QCoreApplication.translate("MainWindow", u"Mission Timer", None))
        self.label_9.setText(QCoreApplication.translate("MainWindow", u"Mission Steps", None))
        self.label_6.setText(QCoreApplication.translate("MainWindow", u"Float Mission ", None))
        self.FloatFullProcessButton.setText(QCoreApplication.translate("MainWindow", u"FLOAT GRAPH", None))
        self.label_16.setText(QCoreApplication.translate("MainWindow", u"Number of Sturgeons \n"
"            Task", None))
        self.label_18.setText(QCoreApplication.translate("MainWindow", u"Mission Steps", None))
        self.depthButton.setText(QCoreApplication.translate("MainWindow", u"DEPTH GRAPH", None))
        self.label_22.setText(QCoreApplication.translate("MainWindow", u"Temperature Task", None))
        self.label_17.setText(QCoreApplication.translate("MainWindow", u"Mission Steps", None))
        self.temp_label.setText(QCoreApplication.translate("MainWindow", u"temp", None))
        self.label_7.setText(QCoreApplication.translate("MainWindow", u"Mission Steps", None))
        self.depthReturnButton.setText(QCoreApplication.translate("MainWindow", u"RETURN", None))
    # retranslateUi

