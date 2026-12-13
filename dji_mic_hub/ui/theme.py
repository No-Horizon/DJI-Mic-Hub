"""Modern, restrained dark/light Qt theme."""

DARK_QSS = r"""
QMainWindow { background-color: #10151D; color: #E8EEF6; }
QWidget#Root, QStackedWidget, QWidget#ScrollPage, QWidget#ScrollContent,
QScrollArea, QAbstractScrollArea::viewport { background-color: #10151D; color: #E8EEF6; }
QWidget { color: #E8EEF6; font-family: "Segoe UI Variable", "Segoe UI", "Ubuntu", "Cantarell", "Noto Sans", sans-serif; font-size: 10pt; }
QFrame#Header { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #151F2E, stop:1 #111923); border-bottom: 1px solid #29384D; }
QLabel#ConnectionBadge { color: #63E5A7; background: #12392F; border: 1px solid #1A6A51; border-radius: 9px; padding: 5px 8px; font-size: 8pt; font-weight: 800; }
QLabel#ConnectionBadgeOffline { color: #B5C4D3; background: #263344; border: 1px solid #405469; border-radius: 9px; padding: 5px 8px; font-size: 8pt; font-weight: 750; }
QPushButton#RecordAction { background: #7A2733; color: #FFF2F3; border: 1px solid #A33D4A; border-radius: 9px; padding: 8px 12px; font-weight: 750; }
QPushButton#RecordAction:hover { background: #92313E; border-color: #D05A68; }
QPushButton#TxRecordButton { background: #4B252E; color: #FFC9D0; border: 1px solid #8E4652; border-radius: 9px; padding: 5px 8px; font-size: 9pt; font-weight: 850; }
QPushButton#TxRecordButton:hover { background: #63303B; border-color: #C35B6A; }
QPushButton#TxRecordButton[recordingState="active"] { background: #D92F49; color: #FFFFFF; border: 1px solid #FF7183; }
QPushButton#TxRecordButton[recordingState="active"]:hover { background: #F03B55; border-color: #FF9AA7; }
QPushButton#TxRecordButton[pendingState="pending"] { background: #604B2B; color: #FFE7B0; border: 1px solid #AD8A4C; }
QPushButton#SharedTxVibrationButton { background: #1B2A38; border: 1px solid #466078; border-radius: 21px; padding: 4px; }
QPushButton#SharedTxVibrationButton:hover { background: #24465A; border: 1px solid #6DC7E0; }
QPushButton#SharedTxVibrationButton:disabled { background: #18212B; border-color: #2F3D4B; }
QPushButton#SharedTxVibrationButton[vibrationState="active"] { background: #123D31; border: 1px solid #36B980; }
QPushButton#SharedTxVibrationButton[vibrationState="pending"] { background: #514126; border: 1px solid #B58B45; }
QPushButton#SharedTxVibrationButton[vibrationState="failed"] { background: #4B2831; border: 1px solid #A85260; }
QFrame#StoragePlaybackPanel { background: #172331; border: 1px solid #2B3C50; border-radius: 10px; }
QPushButton#ConfigAction { background: #223247; color: #E8EEF6; border: 1px solid #34485F; border-radius: 9px; padding: 8px 12px; font-weight: 650; }
QPushButton#ConfigAction:hover { background: #2A4059; border-color: #4D6A88; }
QPushButton#BackAction { background: transparent; color: #A9C6DA; border: 1px solid #34485F; padding: 7px 10px; }
QPushButton#BackAction:hover { background: #1D2B3C; color: #F2F7FC; }
QPushButton#HeaderIconAction { background: transparent; border: 1px solid #34485F; padding: 6px; font-size: 12pt; }
QToolButton#SectionDisclosure { background: transparent; border: 0; color: #86CFE7; text-align: left; padding: 5px 3px; font-weight: 700; }
QToolButton#SectionDisclosure:hover { color: #C0F0FA; background: #20394C; }
QWidget#InlineSettingsPanel { background: #14202D; border: 1px solid #2B3D51; border-radius: 10px; }
QFrame#Card { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1C293A, stop:0.55 #182334, stop:1 #151F2E); border: 1px solid #2D3C52; border-radius: 16px; }
QFrame#Card[accent="true"] { border: 1px solid #365B7B; }
QFrame#SummaryStrip { background: transparent; border: 0; }
QFrame#SummaryPill { background: #182535; border: 1px solid #2D4055; border-radius: 9px; }
QFrame#RecordingMetricPill { background: #142334; border: 1px solid #30445A; border-radius: 9px; }
QLabel#RecordingMetricTitle { color: #A7B8C9; font-size: 8pt; font-weight: 650; }
QLabel#RecordingMetricValue { color: #F7FAFF; font-size: 11pt; font-weight: 800; }
QLabel#SummaryTitle { color: #8195AB; font-size: 8pt; font-weight: 800; letter-spacing: 1px; }
QLabel#SummaryValue { color: #E8F0F7; font-size: 9pt; font-weight: 700; }
QLabel#SummaryDot { color: #617488; font-size: 8pt; }
QLabel#SummaryDot[active="yes"] { color: #63E5A7; }
QLabel#SummaryDot[active="no"] { color: #D99C5B; }
QLabel#SummaryDot[active="unknown"] { color: #74869A; }
QLabel#StorageExperimentalNote { color: #D6AD73; }
QLabel#Brand { font-size: 15pt; font-weight: 750; color: #F7FAFF; }
QLabel#BrandMark { background: transparent; border: 0; }
QLabel#VersionTag { color: #69BBD9; font-size: 7.5pt; font-weight: 800; letter-spacing: 1.1px; }
QLabel#Eyebrow, QLabel#HeaderEyebrow { color: #71859C; font-size: 8pt; font-weight: 800; letter-spacing: 1.2px; }
QLabel#HeaderEyebrow { color: #95A8BE; }
QLabel#Muted { color: #8FA1B7; }
QLabel#ControlStatus { color: #6FB9DA; font-size: 8pt; font-weight: 600; }
QLabel#ConnectionText { color: #C5D1DF; font-weight: 650; }
QLabel#OnlineBadge { color: #4FE2A0; background: #12392F; border: 1px solid #1A6A51; border-radius: 10px; padding: 5px 9px; font-size: 8pt; font-weight: 750; }
QLabel#OfflineBadge { color: #F2BB73; background: #3A2D20; border: 1px solid #70502C; border-radius: 10px; padding: 5px 9px; font-size: 8pt; font-weight: 750; }
QLabel#ReceiverProductImage, QLabel#TransmitterProductImage { background: transparent; border: 0; }
QLabel#OnlineDot { color: #4FD1A5; font-size: 10pt; font-weight: 800; }
QLabel#OfflineDot { color: #D49A57; font-size: 10pt; font-weight: 800; }
QLabel#PageTitle { font-size: 23pt; font-weight: 750; color: #F7FAFF; }
QLabel#SectionTitle { font-size: 12pt; font-weight: 700; color: #F3F7FC; }
QLabel#MetricValue { font-size: 24pt; font-weight: 700; color: #F7FAFF; }
QLabel#Value { font-size: 14pt; font-weight: 700; color: #F7FAFF; }
QLabel#BatteryValue { color: #DCEAF5; font-weight: 700; }
QLabel#Success { color: #4FD1A5; font-weight: 650; }
QLabel#Warning { color: #F4BB67; font-weight: 650; }
QLabel#Error { color: #FF7B83; font-weight: 650; }
QPushButton, QToolButton { background: #223247; color: #E8EEF6; border: 1px solid #34485F; border-radius: 9px; padding: 8px 13px; font-weight: 600; }
QPushButton:hover, QToolButton:hover { background: #2A4059; border-color: #4D6A88; }
QToolButton#AuthorButton { background: transparent; color: #83CDE7; border: 1px solid transparent; padding: 8px 9px; font-size: 9pt; font-weight: 650; }
QToolButton#AuthorButton:hover { background: #20394C; color: #C0F0FA; border-color: #315B76; }
QToolButton#AuthorButton::menu-indicator { image: none; }
QFrame#HeaderSeparator { background: #34465B; border: 0; }
QMenu#AuthorMenu { background: #1A2635; color: #E8EEF6; border: 1px solid #3A4E65; border-radius: 9px; padding: 5px; }
QMenu#AuthorMenu::item { padding: 8px 24px; margin: 2px 3px; border-radius: 5px; }
QMenu#AuthorMenu::item:selected { background: #285D7B; color: #FFFFFF; }
QPushButton:pressed, QToolButton:pressed { background: #1D2A3A; }
QPushButton:disabled { background: #1A2431; color: #607087; border-color: #283647; }
QPushButton#Primary { background: #2786B7; border-color: #3296CA; color: white; }
QPushButton#Primary:hover { background: #3299CD; }
QPushButton#Danger { background: #512A34; border-color: #8B4455; color: #FFDCE2; }
QPushButton#Danger:hover { background: #703342; border-color: #FF765B; color: #FFF0E8; }
QPushButton#Danger[formatState="active"] { background: #8B351F; border: 1px solid #FF713D; color: #FFF4E8; font-weight: 850; }
QPushButton#Danger[formatState="active"]:hover { background: #A64224; border-color: #FF9B55; }
QLineEdit, QComboBox, QSpinBox, QPlainTextEdit { background: #101923; color: #E8EEF6; border: 1px solid #314156; border-radius: 8px; padding: 8px; selection-background-color: #287EA9; }
QComboBox::drop-down { border: 0; width: 25px; }
QComboBox#LanguageSelector { min-width: 90px; background: #172335; border-color: #354A64; }
QComboBox QAbstractItemView { background: #1A2635; color: #E8EEF6; border: 1px solid #3A4E65; selection-background-color: #285D7B; }
QCheckBox { spacing: 10px; color: #DDE6F0; }
QCheckBox::indicator { width: 38px; height: 22px; border-radius: 11px; background: #344356; border: 1px solid #485C73; }
QCheckBox::indicator:checked { background: #2797C8; border-color: #53B9E6; }
QCheckBox::indicator:unchecked:hover { border-color: #7A91AA; }
QSlider::groove:horizontal { height: 6px; background: #34465B; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #3BA7D7; border-radius: 3px; }
QSlider::handle:horizontal { width: 18px; margin: -7px 0; border-radius: 9px; background: #EAF7FF; border: 2px solid #3299CD; }
QProgressBar { background: #29394B; color: #E8EEF6; border: 0; border-radius: 5px; text-align: center; height: 9px; }
QProgressBar::chunk { background: #39A9D7; border-radius: 5px; }
QProgressBar#BatteryProgress { background: #29394B; border: 0; border-radius: 4px; height: 8px; }
QProgressBar#BatteryProgress::chunk { background: #48B77A; border-radius: 4px; }
QProgressBar#BatteryProgress[batteryState="low"]::chunk { background: #E46F78; }
QProgressBar#BatteryProgress[batteryState="critical"]::chunk { background: #E46F78; }
QProgressBar#BatteryProgress[batteryState="medium"]::chunk { background: #E5B45E; }
QTableWidget { background: #111B27; alternate-background-color: #172433; color: #DDE7F0; border: 1px solid #2D4055; border-radius: 8px; gridline-color: #27394B; selection-background-color: #24577A; selection-color: #FFFFFF; }
QHeaderView::section { background: #1B2A3A; color: #9EB4C8; border: 0; border-right: 1px solid #2D4055; padding: 8px; font-weight: 700; }
QScrollArea { border: 0; background-color: #10151D; }
QScrollArea::viewport { background-color: #10151D; }
QWidget#ScrollContent { background-color: #10151D; }
QScrollBar:vertical { width: 9px; background: transparent; margin: 3px; }
QScrollBar::handle:vertical { background: #3A4C60; border-radius: 4px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #506982; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QStatusBar { background: #151D28; color: #8FA1B7; border-top: 1px solid #263243; }
QToolTip { background: #243348; color: #F2F7FC; border: 1px solid #49617B; padding: 6px; }
"""

LIGHT_QSS = r"""
QMainWindow { background-color: #F2F5F8; color: #1C2A3A; }
QWidget#Root, QStackedWidget, QWidget#ScrollPage, QWidget#ScrollContent,
QScrollArea, QAbstractScrollArea::viewport { background-color: #F2F5F8; color: #1C2A3A; }
QWidget { color: #1C2A3A; font-family: "Segoe UI Variable", "Segoe UI", "Ubuntu", "Cantarell", "Noto Sans", sans-serif; font-size: 10pt; }
QFrame#Header { background: #FFFFFF; border-bottom: 1px solid #DCE4EC; }
QLabel#ConnectionBadge { color: #13744F; background: #E2F7EC; border: 1px solid #B4E7CB; border-radius: 9px; padding: 5px 8px; font-size: 8pt; font-weight: 800; }
QLabel#ConnectionBadgeOffline { color: #6C7E91; background: #EEF2F5; border: 1px solid #D3DEE8; border-radius: 9px; padding: 5px 8px; font-size: 8pt; font-weight: 750; }
QPushButton#RecordAction { background: #B82F40; color: #FFFFFF; border: 1px solid #A92738; border-radius: 9px; padding: 8px 12px; font-weight: 750; }
QPushButton#RecordAction:hover { background: #D13D50; border-color: #E66A79; }
QPushButton#TxRecordButton { background: #FBE8EB; color: #9E2638; border: 1px solid #E5AAB3; border-radius: 9px; padding: 5px 8px; font-size: 9pt; font-weight: 850; }
QPushButton#TxRecordButton:hover { background: #F7D6DC; border-color: #D66A7A; }
QPushButton#TxRecordButton[recordingState="active"] { background: #D92742; color: #FFFFFF; border: 1px solid #F45A70; }
QPushButton#TxRecordButton[recordingState="active"]:hover { background: #E83A54; border-color: #F67E8F; }
QPushButton#TxRecordButton[pendingState="pending"] { background: #FFF2D8; color: #8A5E16; border: 1px solid #E3C47F; }
QPushButton#SharedTxVibrationButton { background: #F0F5F8; border: 1px solid #B9C9D5; border-radius: 21px; padding: 4px; }
QPushButton#SharedTxVibrationButton:hover { background: #DFF1F8; border: 1px solid #69B8D5; }
QPushButton#SharedTxVibrationButton:disabled { background: #E7ECEF; border-color: #D0D9DF; }
QPushButton#SharedTxVibrationButton[vibrationState="active"] { background: #DDF7EA; border: 1px solid #5ABE8D; }
QPushButton#SharedTxVibrationButton[vibrationState="pending"] { background: #FFF2D8; border: 1px solid #E3C47F; }
QPushButton#SharedTxVibrationButton[vibrationState="failed"] { background: #FCEAEC; border: 1px solid #DA8994; }
QFrame#StoragePlaybackPanel { background: #F7FAFC; border: 1px solid #DFE7EF; border-radius: 10px; }
QPushButton#ConfigAction { background: #EAF0F5; color: #20364A; border: 1px solid #D3DEE8; border-radius: 9px; padding: 8px 12px; font-weight: 650; }
QPushButton#ConfigAction:hover { background: #DFEAF2; border-color: #B5CBDC; }
QPushButton#BackAction { background: transparent; color: #315A73; border: 1px solid #D3DEE8; padding: 7px 10px; }
QPushButton#BackAction:hover { background: #EDF3F7; color: #1C3348; }
QPushButton#HeaderIconAction { background: transparent; border: 1px solid #D3DEE8; padding: 6px; font-size: 12pt; }
QToolButton#SectionDisclosure { background: transparent; border: 0; color: #167BAA; text-align: left; padding: 5px 3px; font-weight: 700; }
QToolButton#SectionDisclosure:hover { color: #115F83; background: #E1F1F8; }
QWidget#InlineSettingsPanel { background: #F7FAFC; border: 1px solid #DFE7EF; border-radius: 10px; }
QFrame#Card { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #FFFFFF, stop:1 #F5F9FC); border: 1px solid #DFE7EF; border-radius: 16px; }
QFrame#Card[accent="true"] { border: 1px solid #A8D4E8; }
QFrame#SummaryStrip { background: transparent; border: 0; }
QFrame#SummaryPill { background: #FFFFFF; border: 1px solid #DFE7EF; border-radius: 9px; }
QFrame#RecordingMetricPill { background: #F7FAFC; border: 1px solid #D7E2EB; border-radius: 9px; }
QLabel#RecordingMetricTitle { color: #62768A; font-size: 8pt; font-weight: 650; }
QLabel#RecordingMetricValue { color: #14283A; font-size: 11pt; font-weight: 800; }
QLabel#SummaryTitle { color: #71859A; font-size: 8pt; font-weight: 800; letter-spacing: 1px; }
QLabel#SummaryValue { color: #1B344A; font-size: 9pt; font-weight: 700; }
QLabel#SummaryDot { color: #93A3B2; font-size: 8pt; }
QLabel#SummaryDot[active="yes"] { color: #1C9B69; }
QLabel#SummaryDot[active="no"] { color: #BB7A27; }
QLabel#SummaryDot[active="unknown"] { color: #93A3B2; }
QLabel#StorageExperimentalNote { color: #93631C; }
QLabel#Brand { font-size: 15pt; font-weight: 750; color: #14283A; }
QLabel#BrandMark { background: transparent; border: 0; }
QLabel#VersionTag { color: #167BAA; font-size: 7.5pt; font-weight: 800; letter-spacing: 1.1px; }
QLabel#Eyebrow, QLabel#HeaderEyebrow { color: #77899B; font-size: 8pt; font-weight: 800; letter-spacing: 1.2px; }
QLabel#HeaderEyebrow { color: #788A9D; }
QLabel#Muted { color: #6C7E91; }
QLabel#ControlStatus { color: #177BA5; font-size: 8pt; font-weight: 600; }
QLabel#ConnectionText { color: #465C70; font-weight: 600; }
QLabel#OnlineBadge { color: #13744F; background: #E2F7EC; border: 1px solid #B4E7CB; border-radius: 10px; padding: 5px 9px; font-size: 8pt; font-weight: 750; }
QLabel#OfflineBadge { color: #966018; background: #FFF4E4; border: 1px solid #F0D8B4; border-radius: 10px; padding: 5px 9px; font-size: 8pt; font-weight: 750; }
QLabel#ReceiverProductImage, QLabel#TransmitterProductImage { background: transparent; border: 0; }
QLabel#OnlineDot { color: #15845F; font-size: 10pt; font-weight: 800; }
QLabel#OfflineDot { color: #A96A12; font-size: 10pt; font-weight: 800; }
QLabel#PageTitle { font-size: 22pt; font-weight: 700; color: #14283A; }
QLabel#SectionTitle { font-size: 12pt; font-weight: 700; color: #1A3045; }
QLabel#MetricValue { font-size: 24pt; font-weight: 700; color: #14283A; }
QLabel#Value { font-size: 14pt; font-weight: 700; color: #14283A; }
QLabel#BatteryValue { color: #1A3045; font-weight: 700; }
QLabel#Success { color: #15845F; font-weight: 650; }
QLabel#Warning { color: #A96A12; font-weight: 650; }
QLabel#Error { color: #C43D49; font-weight: 650; }
QPushButton, QToolButton { background: #EAF0F5; color: #20364A; border: 1px solid #D3DEE8; border-radius: 9px; padding: 8px 13px; font-weight: 600; }
QPushButton:hover, QToolButton:hover { background: #DFEAF2; border-color: #B5CBDC; }
QToolButton#AuthorButton { background: transparent; color: #167BAA; border: 1px solid transparent; padding: 8px 9px; font-size: 9pt; font-weight: 650; }
QToolButton#AuthorButton:hover { background: #E1F1F8; color: #115F83; border-color: #B9DCEB; }
QToolButton#AuthorButton::menu-indicator { image: none; }
QFrame#HeaderSeparator { background: #D3DEE8; border: 0; }
QMenu#AuthorMenu { background: #FFFFFF; color: #1C2A3A; border: 1px solid #C9D7E3; border-radius: 9px; padding: 5px; }
QMenu#AuthorMenu::item { padding: 8px 24px; margin: 2px 3px; border-radius: 5px; }
QMenu#AuthorMenu::item:selected { background: #DFF1F8; color: #115F83; }
QPushButton#Primary { background: #167BAA; border-color: #167BAA; color: white; }
QPushButton#Primary:hover { background: #218CB9; }
QPushButton#Danger { background: #FCEAEC; border-color: #F0C3C9; color: #963C49; }
QPushButton#Danger:hover { background: #F7D6D9; border-color: #D65A45; color: #7D2935; }
QPushButton#Danger[formatState="active"] { background: #F26A3D; border: 1px solid #E04B27; color: #FFFFFF; font-weight: 850; }
QPushButton#Danger[formatState="active"]:hover { background: #E65A30; border-color: #C94120; }
QLineEdit, QComboBox, QSpinBox, QPlainTextEdit { background: #FFFFFF; color: #1C2A3A; border: 1px solid #D3DEE8; border-radius: 8px; padding: 8px; selection-background-color: #B8E1F3; }
QComboBox QAbstractItemView { background: #FFFFFF; color: #1C2A3A; border: 1px solid #C9D7E3; selection-background-color: #DFF1F8; }
QComboBox#LanguageSelector { min-width: 90px; background: #FFFFFF; border-color: #C8D6E3; }
QCheckBox { spacing: 10px; color: #30455A; }
QCheckBox::indicator { width: 38px; height: 22px; border-radius: 11px; background: #D5E0E9; border: 1px solid #BFCEDB; }
QCheckBox::indicator:checked { background: #1687B8; border-color: #1687B8; }
QSlider::groove:horizontal { height: 6px; background: #D5E0E9; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #1687B8; border-radius: 3px; }
QSlider::handle:horizontal { width: 18px; margin: -7px 0; border-radius: 9px; background: #FFFFFF; border: 2px solid #1687B8; }
QProgressBar { background: #E3EAF0; color: #24394B; border: 0; border-radius: 5px; text-align: center; height: 9px; }
QProgressBar::chunk { background: #1687B8; border-radius: 5px; }
QProgressBar#BatteryProgress { background: #E3EAF0; border: 0; border-radius: 4px; height: 8px; }
QProgressBar#BatteryProgress::chunk { background: #278B58; border-radius: 4px; }
QProgressBar#BatteryProgress[batteryState="low"]::chunk { background: #C94D59; }
QProgressBar#BatteryProgress[batteryState="critical"]::chunk { background: #C94D59; }
QProgressBar#BatteryProgress[batteryState="medium"]::chunk { background: #B77A1D; }
QTableWidget { background: #FFFFFF; alternate-background-color: #F4F8FB; color: #24394B; border: 1px solid #D4E0E9; border-radius: 8px; gridline-color: #E4EBF1; selection-background-color: #D7ECF7; selection-color: #173F59; }
QHeaderView::section { background: #ECF2F6; color: #51687D; border: 0; border-right: 1px solid #D4E0E9; padding: 8px; font-weight: 700; }
QScrollArea { border: 0; background-color: #F2F5F8; }
QScrollArea::viewport { background-color: #F2F5F8; }
QWidget#ScrollContent { background-color: #F2F5F8; }
QScrollBar:vertical { width: 9px; background: transparent; margin: 3px; }
QScrollBar::handle:vertical { background: #C4D1DD; border-radius: 4px; min-height: 28px; }
QStatusBar { background: #FFFFFF; color: #6C7E91; border-top: 1px solid #DCE4EC; }
QToolTip { background: #FFFFFF; color: #20364A; border: 1px solid #C6D5E1; padding: 6px; }
"""
