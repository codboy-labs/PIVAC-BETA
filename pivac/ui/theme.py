"""PIVAC cyberpunk palette and Qt stylesheet."""

APP_STYLESHEET = """
QWidget {
    color: #E8ECF8;
    font-family: "Segoe UI", "Inter", "DejaVu Sans", sans-serif;
    font-size: 10pt;
}
QMainWindow, QWidget#Root { background: #070A13; }
QWidget#WelcomeScreen {
    background: qlineargradient(x1:0, y1:0, x2:0.9, y2:1,
        stop:0 #A53AEF, stop:0.32 #7B20D3, stop:0.7 #390071, stop:1 #0B0715);
    border: 2px solid #260A43;
}
QLabel#WelcomeBrand { color: #FFFFFF; font-size: 15pt; font-weight: 850; letter-spacing: 2px; }
QLabel#WelcomeTitle { color: #FFFFFF; font-size: 22pt; font-weight: 800; letter-spacing: 1px; }
QLabel#WelcomeInstruction { color: #F7F1FF; font-size: 16pt; font-weight: 700; }
QLabel#WelcomeHint { color: #F1E5FF; font-size: 9pt; }
QLabel#WelcomeStatus { color: #F7EDFF; font-size: 10pt; font-weight: 600; }
QLabel#WelcomeFeedback { color: #F1DCFF; font-size: 11pt; font-weight: 550; }
QPushButton#WelcomeLanguageButton {
    min-width: 40px; padding: 6px 9px; color: #F5E9FF;
    background: rgba(18, 7, 31, 150); border: 1px solid rgba(241, 220, 255, 110); border-radius: 8px;
}
QPushButton#WelcomeLanguageButton:checked { color: #101020; background: #69E9FF; border-color: #D8FBFF; }
QPushButton#WelcomePrimaryButton {
    color: #FFFFFF; background: #140A24; border: 1px solid #CEACFF;
    border-radius: 10px; padding: 12px 18px; font-size: 10pt; font-weight: 750;
}
QPushButton#WelcomePrimaryButton:hover { background: #281044; border-color: #E8D8FF; }
QPushButton#WelcomeSecondaryButton {
    color: #1B0D2B; background: rgba(238, 216, 255, 80); border: 1px solid rgba(30, 9, 48, 150);
    border-radius: 9px; padding: 10px 14px; font-weight: 650;
}
QPushButton#WelcomeSecondaryButton:hover { background: rgba(250, 239, 255, 180); }
QPushButton#WelcomeDeveloperButton {
    color: #F1DCFF; background: rgba(18, 7, 31, 100);
    border: 1px solid rgba(241, 220, 255, 90); border-radius: 7px;
    padding: 5px 9px; font-size: 8pt;
}
QPushButton#WelcomeDeveloperButton:hover { color: #FFFFFF; border-color: #69E9FF; }
QWidget#Sidebar { background: #0A0E1A; border-right: 1px solid #1A2033; }
QWidget#Content { background: #070A13; }
QLabel { background: transparent; }
QLabel#BrandMark {
    color: #F7F8FF; font-size: 21pt; font-weight: 800; letter-spacing: 2px;
}
QLabel#BrandAccent { color: #54E4FF; }
QLabel#Tagline { color: #7E8AA8; font-size: 8pt; }
QLabel#SectionLabel { color: #65708D; font-size: 8pt; font-weight: 700; letter-spacing: 1.4px; }
QLabel#PageTitle { color: #F3F5FF; font-size: 12pt; font-weight: 650; }
QLabel#Eyebrow { color: #63DDF5; font-size: 8pt; font-weight: 700; letter-spacing: 1.2px; }
QLabel#HeroTitle { color: #FFFFFF; font-size: 25pt; font-weight: 750; }
QLabel#HeroCopy { color: #ADB6CF; font-size: 11pt; }
QLabel#CardTitle { color: #F0F3FF; font-size: 12pt; font-weight: 650; }
QLabel#CardCopy { color: #9BA6C0; font-size: 9pt; }
QLabel#Muted { color: #8994AE; }
QLabel#StatusDot { color: #FFCA72; font-size: 13pt; }
QLabel#Chip {
    color: #9BEFFF; background: #10232E; border: 1px solid #1D5260;
    border-radius: 10px; padding: 5px 10px; font-size: 8pt; font-weight: 700;
}
QLabel#ModuleTag {
    color: #BD9BFF; background: #211831; border: 1px solid #443163;
    border-radius: 9px; padding: 4px 8px; font-size: 8pt; font-weight: 700;
}
QFrame#Card { background: #0E1423; border: 1px solid #202A41; border-radius: 14px; }
QFrame#HeroCard {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #15162D, stop:0.55 #101828, stop:1 #0B2029);
    border: 1px solid #303353; border-radius: 18px;
}
QFrame#AccentLine { background: #9D62FF; border: none; border-radius: 2px; }
QPushButton {
    background: #151D30; color: #E8ECF8; border: 1px solid #29344D;
    border-radius: 9px; padding: 10px 14px; font-weight: 600;
}
QPushButton:hover { background: #1B2940; border-color: #3F7591; }
QPushButton:pressed { background: #111B2B; }
QPushButton:disabled { color: #58647D; background: #0B101B; border-color: #1B2436; }
QPushButton#PrimaryButton {
    background: #8A4DFF; color: #FFFFFF; border: 1px solid #A779FF;
    padding: 12px 18px; font-weight: 700;
}
QPushButton#PrimaryButton:hover { background: #9A65FF; border-color: #C4A5FF; }
QPushButton#PrimaryButton:pressed { background: #7136E4; }
QPushButton#PrimaryButton:disabled { color: #817A92; background: #282238; border-color: #393149; }
QPushButton#NavButton {
    background: transparent; color: #9BA6C0; border: 1px solid transparent;
    text-align: left; padding: 11px 12px; font-weight: 550;
}
QPushButton#NavButton:hover { color: #E8ECF8; background: #121A2A; }
QPushButton#NavButton:checked {
    color: #FFFFFF; background: #17172D; border: 1px solid #343050;
}
QPushButton#LanguageButton {
    min-width: 42px; padding: 7px 10px; color: #909AB3;
    background: #0E1422; border: 1px solid #202A41; border-radius: 8px;
}
QPushButton#LanguageButton:checked {
    color: #9BEFFF; background: #11242F; border-color: #226175;
}
QLineEdit {
    background: #0B1120; color: #E8ECF8; border: 1px solid #29344D;
    border-radius: 8px; padding: 9px 11px; selection-background-color: #8A4DFF;
}
QLineEdit:focus { border-color: #63DDF5; }
QLineEdit:disabled { color: #58647D; background: #0B101B; border-color: #1B2436; }
QListWidget {
    background: #0B1120; color: #E8ECF8; border: 1px solid #29344D;
    border-radius: 8px; padding: 6px; outline: none;
}
QListWidget::item {
    padding: 7px 10px; border-radius: 6px;
}
QListWidget::item:hover { background: #152038; }
QListWidget::item:selected {
    color: #FFFFFF; background: #2D1F54; border: 1px solid #8A4DFF;
}
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QProgressBar { background: #0B1020; border: 1px solid #202A41; border-radius: 4px; }
QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #8A4DFF, stop:1 #43DDF5); border-radius: 3px; }
QStatusBar { color: #68748E; background: #080B14; border-top: 1px solid #182033; }
"""
