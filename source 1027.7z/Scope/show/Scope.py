# nuitka-project: --mode=standalone
# nuitka-project: --windows-console-mode=disable
# nuitka-project: --output-dir='./build'
# The PySide6 plugin covers qt-plugins
# nuitka-project: --enable-plugin=pyside6
# nuitka-project: --include-qt-plugins=sensible,styles
# nuitka-project: --include-data-files={MAIN_DIRECTORY}/ico/Scope.ico=ico/Scope.ico
# nuitka-project: --windows-icon-from-ico={MAIN_DIRECTORY}/ico/Scope.ico

# nuitka-project: --product-name='Scope'
# nuitka-project: --file-version=0.2

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtGui import QFont
from Log_scope import Log_scope
from scope_backend import ScopeBackend
import argparse
import sys
import qdarktheme
if __name__ == '__main__':

    arg_parser = argparse.ArgumentParser(add_help=False)
    arg_parser.add_argument('-t', '--tags', required = False, \
                            help = '接收数据的标签, 默认为空, 支持表达式, 使用~分割横纵坐标, 示例: time:time*0.00005~ia1')
    arg_parser.add_argument('-l', '--len', required = False, \
                            help = '显示的数据点数, 默认为5000')
    arg_parser.add_argument('-p', '--port', required = False, \
                            help = '接受Linker广播的端口, 默认为11037, 需与Linker设置一致')
    arg_parser.add_argument('--source', choices=('mcp', 'linker'), default='mcp', \
                            help = '数据源：mcp 使用当前 MCP Web Client；linker 使用旧 ZeroMQ 发布端')
    arg_parser.add_argument('--api_url', default='http://127.0.0.1:8765', \
                            help = 'MCP Web Client 本地地址')
    arg_parser.add_argument('--refresh_ms', type=int, default=200, \
                            help = 'MCP 数据轮询周期（毫秒），默认100')
    arg_parser.add_argument('--capture_seconds', type=float, default=2.0,
                            help='Verified-enable capture duration in seconds (default: 2.0)')
    arg_parser.add_argument('--sample_rate_hz', type=float, default=20000,
                            help='Nominal DSP pwm_cnt rate in Hz (default: 20000)')
    arg_parser.add_argument('--time_name', required = False, \
                            help = '时间变量的标签名称, 默认为time, 时间变量会自动对齐到0')
    arg_parser.add_argument('--refresh_count', required = False, \
                            help = '界面刷新周期, 默认为40, 每接收到一次Linker广播的数据计数值-1, 计数值为0时刷新界面')
    arg_parser.add_argument('--theme', required = False, \
                            help = '设置窗口主题, 可选值为light, dark, 默认为dark')
    arg_parser.add_argument('--plot_theme', required = False, \
                            help = '设置示波器窗口主题, 可选值为light, dark, 默认和theme保持一致')
    arg_parser.add_argument('--window_x', required = False, \
                            help = '窗口左上角在屏幕上的横坐标, 默认为200')
    arg_parser.add_argument('--window_y', required = False, \
                            help = '窗口左上角在屏幕上的纵坐标, 默认为200')
    arg_parser.add_argument('--window_width', required = False, \
                            help = '窗口的宽度, 默认为500')
    arg_parser.add_argument('--window_height', required = False, \
                            help = '窗口的高度, 默认为700')
    arg_parser.add_argument('--opengl', required = False, \
                            help = '设置是否启用opengl渲染, 默认启用, 设置为False以禁用')
    arg_parser.add_argument('--xrange', required = False, 
                            help = '设置横坐标的范围, 使用~分隔, 例如: 0~1.0')
    arg_parser.add_argument('--yrange', required = False, \
                            help = '设置纵坐标的范围, 使用~分隔, 例如: -350.0~350')
    arg_parser.add_argument('--title', required = False, \
                            help = '设置窗口标题, 便于识别')

    if "--help" in sys.argv or "-h" in sys.argv:
        # 创建一个临时 QApplication 来承载消息框
        app = QApplication(sys.argv)
        help_text = arg_parser.format_help()  # 生成帮助文本，但不写入 stdout
        QMessageBox.information(None, "Scope 帮助信息", help_text)
    else:

        args = vars(arg_parser.parse_args())
        init_config = {x: args[x] for x in args.keys() if args[x] is not None}

        qdarktheme.enable_hi_dpi()
        app = QApplication(sys.argv)

        tmp_theme = init_config.get('theme', 'dark')
        if tmp_theme not in ['light', 'dark']:
            tmp_theme = 'dark'
        qdarktheme.setup_theme(tmp_theme)

        font = QFont()
        font.setBold(True)
        app.setFont(font)

        backend = None
        if init_config.get('source', 'mcp') == 'mcp':
            backend = ScopeBackend(init_config.get('api_url', 'http://127.0.0.1:8765'))
            backend.start()
            app.aboutToQuit.connect(backend.stop)

        ex = Log_scope(init_config)
        ex.show()
        if backend is not None:
            from PySide6.QtCore import QTimer

            def show_backend_error():
                if backend.error and hasattr(ex, 'scope'):
                    ex.scope._clear_mcp_display(backend.error)

            error_timer = QTimer(ex)
            error_timer.timeout.connect(show_backend_error)
            error_timer.start(500)
        sys.exit(app.exec())
