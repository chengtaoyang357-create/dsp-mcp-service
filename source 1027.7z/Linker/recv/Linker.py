# nuitka-project: --mode=standalone
# nuitka-project: --windows-console-mode=disable
# nuitka-project: --output-dir='./build'
# The PySide6 plugin covers qt-plugins
# nuitka-project: --enable-plugin=pyside6
# nuitka-project: --include-qt-plugins=sensible,styles
# nuitka-project: --include-data-files={MAIN_DIRECTORY}/ico/Linker.ico=ico/Linker.ico
# nuitka-project: --windows-icon-from-ico={MAIN_DIRECTORY}/ico/Linker.ico

# nuitka-project: --product-name='Linker'
# nuitka-project: --file-version=0.2

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtGui import QFont
from Log_linker import Log_linker
import argparse
import sys
import qdarktheme

if __name__ == '__main__':

    arg_parser = argparse.ArgumentParser(add_help=False)
    arg_parser.add_argument('--theme', required = False, \
                            help = '设置窗口主题, 可选值为light, dark, 默认为dark')
    arg_parser.add_argument('--window_x', required = False, \
                            help = '窗口左上角在屏幕上的横坐标, 默认为200')
    arg_parser.add_argument('--window_y', required = False, \
                            help = '窗口左上角在屏幕上的纵坐标, 默认为200')
    arg_parser.add_argument('--window_width', required = False, \
                            help = '窗口的宽度, 默认为500')
    arg_parser.add_argument('--window_height', required = False, \
                            help = '窗口的高度, 默认为700')

    if "--help" in sys.argv or "-h" in sys.argv:
        # 创建一个临时 QApplication 来承载消息框
        app = QApplication(sys.argv)
        help_text = arg_parser.format_help()  # 生成帮助文本，但不写入 stdout
        QMessageBox.information(None, "Scope 帮助信息", help_text)

    else:
        args = vars(arg_parser.parse_args())
        init_config = {x: args[x] for x in args.keys() if args[x] is not None}

        app = QApplication(sys.argv)

        tmp_theme = init_config.get('theme', 'dark')
        if tmp_theme not in ['light', 'dark']:
            tmp_theme = 'dark'
        qdarktheme.setup_theme(tmp_theme)

        font = QFont()
        font.setBold(True)
        app.setFont(font)

        ex = Log_linker(init_config)
        ex.show()
        sys.exit(app.exec())







