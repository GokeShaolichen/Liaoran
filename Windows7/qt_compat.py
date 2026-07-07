"""
PyQt6 -> PyQt5 兼容层
在 Windows7 上，PyQt6 不受支持（需要 Windows 10+）。
本模块提供与 PyQt6 完全相同的导入接口，但底层使用 PyQt5。

用法：main_win7.py 会通过 meta_path 拦截机制，
将项目中所有 'from PyQt6.QtWidgets import ...'
自动重定向到本模块。

注意：本文件仅供 Windows7 兼容模式使用，不要在 Windows10/11 环境中导入。
"""

import sys

# ============================================================
# PyQt5 底层导入 - QtWidgets
# ============================================================
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QDialog, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLabel, QPushButton, QLineEdit, QTextEdit, QComboBox,
    QCheckBox, QRadioButton, QGroupBox, QTabWidget, QStackedWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QListWidget, QListWidgetItem,
    QTreeWidget, QTreeWidgetItem, QScrollArea, QFrame, QSplitter,
    QProgressBar, QSpinBox, QDoubleSpinBox, QSlider, QAction, QActionGroup,
    QMenu, QMenuBar, QStatusBar, QToolBar, QToolButton, QFileDialog,
    QColorDialog, QFontDialog, QMessageBox, QInputDialog,
    QSizePolicy, QSpacerItem, QAbstractSpinBox, QAbstractItemView,
    QGraphicsDropShadowEffect, QStyleFactory, QWizard, QWizardPage,
    QSystemTrayIcon, QCompleter, QCalendarWidget, QDateEdit, QTimeEdit,
    QToolBox, QLCDNumber, QDial, QTextBrowser,
    # PyQt6 中从 QtGui 移到 QtWidgets 的
    QAction as QAction_Widgets,
)

# ============================================================
# PyQt5 底层导入 - QtCore
# ============================================================
from PyQt5.QtCore import (
    Qt, QTimer, QThread, pyqtSignal, pyqtSlot, QObject, QSize, QPoint,
    QRect, QUrl, QFileInfo, QDir, QFile, QIODevice, QSettings, QLocale,
    QTranslator, QLibraryInfo, QDateTime, QDate, QTime, QByteArray,
    QBuffer, QMimeData, QModelIndex, QAbstractItemModel, QStringListModel,
    QSortFilterProxyModel, QIdentityProxyModel, QRegExp, QRegularExpression,
    QEvent, QEventLoop, QCoreApplication, QPropertyAnimation, QEasingCurve,
    QParallelAnimationGroup, QSequentialAnimationGroup, QVariantAnimation,
    QMetaObject, QElapsedTimer, QReadWriteLock, QMutex, QSemaphore,
    QThreadPool, QRunnable,
)

# PyQt5 底层导入 - QtGui
# 注意：QDesktopServices 在 PyQt5 中属于 QtWidgets，在 PyQt6 中属于 QtGui
from PyQt5.QtGui import (
    QIcon, QPixmap, QImage, QPainter, QColor, QFont, QPen, QBrush,
    QPainterPath, QLinearGradient, QRadialGradient, QConicalGradient,
    QFontMetrics, QFontDatabase, QCursor, QKeyEvent, QMouseEvent,
    QWheelEvent, QResizeEvent, QPaintEvent, QCloseEvent, QShowEvent,
    QHideEvent, QFocusEvent, QDragEnterEvent, QDragMoveEvent, QDropEvent,
    QPalette, QKeySequence, QTextCharFormat, QTextFormat, QTextCursor,
    QTextDocument, QSyntaxHighlighter, QTextBlock, QTextLayout,
    QClipboard, QMovie, QBitmap, QRegion, QPolygon, QFontInfo,
    QTransform, QMatrix, QPainterPathStroker,
)

# 从 QtWidgets 补充 QDesktopServices（PyQt6 在 QtGui 中，PyQt5 在 QtWidgets 中）
from PyQt5.QtWidgets import QDesktopServices

# ============================================================
# PyQt6 枚举 -> PyQt5 枚举映射
# PyQt6 使用全限定枚举名（如 Qt.AlignmentFlag.AlignCenter）
# PyQt5 使用短名（如 Qt.AlignCenter）
# ============================================================
class QtCompat:
    """PyQt6 枚举名 -> PyQt5 枚举值
    将 PyQt6 的全限定枚举路径映射到 PyQt5 的短枚举值。
    """
    # ---- Alignment ----
    AlignLeft = Qt.AlignLeft
    AlignRight = Qt.AlignRight
    AlignCenter = Qt.AlignCenter
    AlignTop = Qt.AlignTop
    AlignBottom = Qt.AlignBottom
    AlignHCenter = Qt.AlignHCenter
    AlignVCenter = Qt.AlignVCenter
    AlignJustify = Qt.AlignJustify

    # ---- Window flags ----
    Window = Qt.Window
    Dialog = Qt.Dialog
    SplashScreen = Qt.SplashScreen
    FramelessWindowHint = Qt.FramelessWindowHint
    WindowStaysOnTopHint = Qt.WindowStaysOnTopHint
    CustomizeWindowHint = Qt.CustomizeWindowHint
    WindowTitleHint = Qt.WindowTitleHint
    WindowCloseButtonHint = Qt.WindowCloseButtonHint
    WindowMinMaxButtonsHint = Qt.WindowMinMaxButtonsHint
    WindowContextHelpButtonHint = Qt.WindowContextHelpButtonHint
    ToolTip = Qt.ToolTip
    Tool = Qt.Tool
    Popup = Qt.Popup
    SubWindow = Qt.SubWindow
    WindowMinimizeButtonHint = Qt.WindowMinimizeButtonHint
    WindowMaximizeButtonHint = Qt.WindowMaximizeButtonHint
    WindowSystemMenuHint = Qt.WindowSystemMenuHint

    # ---- ItemDataRole ----
    DisplayRole = Qt.DisplayRole
    EditRole = Qt.EditRole
    DecorationRole = Qt.DecorationRole
    UserRole = Qt.UserRole
    BackgroundRole = Qt.BackgroundRole
    ForegroundRole = Qt.ForegroundRole
    CheckStateRole = Qt.CheckStateRole
    FontRole = Qt.FontRole
    TextAlignmentRole = Qt.TextAlignmentRole
    SizeHintRole = Qt.SizeHintRole
    ToolTipRole = Qt.ToolTipRole
    StatusTipRole = Qt.StatusTipRole
    WhatsThisRole = Qt.WhatsThisRole

    # ---- CheckState ----
    Checked = Qt.Checked
    Unchecked = Qt.Unchecked
    PartiallyChecked = Qt.PartiallyChecked

    # ---- Keyboard modifiers ----
    NoModifier = Qt.NoModifier
    ControlModifier = Qt.ControlModifier
    ShiftModifier = Qt.ShiftModifier
    AltModifier = Qt.AltModifier
    MetaModifier = Qt.MetaModifier

    # ---- Mouse buttons ----
    LeftButton = Qt.LeftButton
    RightButton = Qt.RightButton
    MidButton = Qt.MidButton
    MiddleButton = Qt.MiddleButton

    # ---- Cursor shapes ----
    ArrowCursor = Qt.ArrowCursor
    WaitCursor = Qt.WaitCursor
    PointingHandCursor = Qt.PointingHandCursor
    IBeamCursor = Qt.IBeamCursor
    ForbiddenCursor = Qt.ForbiddenCursor
    SizeVerCursor = Qt.SizeVerCursor
    SizeHorCursor = Qt.SizeHorCursor
    SizeAllCursor = Qt.SizeAllCursor
    SplitVCursor = Qt.SplitVCursor
    SplitHCursor = Qt.SplitHCursor
    OpenHandCursor = Qt.OpenHandCursor
    ClosedHandCursor = Qt.ClosedHandCursor
    BlankCursor = Qt.BlankCursor

    # ---- Drop actions ----
    CopyAction = Qt.CopyAction
    MoveAction = Qt.MoveAction
    LinkAction = Qt.LinkAction
    IgnoreAction = Qt.IgnoreAction

    # ---- Orientation ----
    Horizontal = Qt.Horizontal
    Vertical = Qt.Vertical

    # ---- Widget attributes ----
    WA_TranslucentBackground = Qt.WA_TranslucentBackground
    WA_NoSystemBackground = Qt.WA_NoSystemBackground
    WA_TransparentForMouseEvents = Qt.WA_TransparentForMouseEvents
    WA_DeleteOnClose = Qt.WA_DeleteOnClose
    WA_StyledBackground = Qt.WA_StyledBackground
    WA_Hover = Qt.WA_Hover
    WA_Disabled = Qt.WA_Disabled

    # ---- Window states ----
    WindowNoState = Qt.WindowNoState
    WindowMinimized = Qt.WindowMinimized
    WindowMaximized = Qt.WindowMaximized
    WindowFullScreen = Qt.WindowFullScreen
    WindowActive = Qt.WindowActive

    # ---- Focus policy ----
    NoFocus = Qt.NoFocus
    ClickFocus = Qt.ClickFocus
    StrongFocus = Qt.StrongFocus
    WheelFocus = Qt.WheelFocus
    TabFocus = Qt.TabFocus

    # ---- Context menu policy ----
    DefaultContextMenu = Qt.DefaultContextMenu
    NoContextMenu = Qt.NoContextMenu
    PreventContextMenu = Qt.PreventContextMenu
    CustomContextMenu = Qt.CustomContextMenu
    ActionsContextMenu = Qt.ActionsContextMenu

    # ---- Size policies (映射到 QSizePolicy 枚举值) ----
    Fixed = QSizePolicy.Fixed
    Minimum = QSizePolicy.Minimum
    Maximum = QSizePolicy.Maximum
    Preferred = QSizePolicy.Preferred
    Expanding = QSizePolicy.Expanding
    MinimumExpanding = QSizePolicy.MinimumExpanding
    Ignored = QSizePolicy.Ignored

    # ---- Scroll bar policies ----
    ScrollBarAsNeeded = Qt.ScrollBarAsNeeded
    ScrollBarAlwaysOff = Qt.ScrollBarAlwaysOff
    ScrollBarAlwaysOn = Qt.ScrollBarAlwaysOn

    # ---- Selection behavior / mode ----
    NoSelection = QAbstractItemView.NoSelection
    SingleSelection = QAbstractItemView.SingleSelection
    MultiSelection = QAbstractItemView.MultiSelection
    ExtendedSelection = QAbstractItemView.ExtendedSelection
    ContiguousSelection = QAbstractItemView.ContiguousSelection
    SelectItems = QAbstractItemView.SelectItems
    SelectRows = QAbstractItemView.SelectRows
    SelectColumns = QAbstractItemView.SelectColumns

    # ---- Edit triggers ----
    NoEditTriggers = QAbstractItemView.NoEditTriggers
    CurrentChanged = QAbstractItemView.CurrentChanged
    DoubleClicked = QAbstractItemView.DoubleClicked
    SelectedClicked = QAbstractItemView.SelectedClicked
    EditKeyPressed = QAbstractItemView.EditKeyPressed
    AnyKeyPressed = QAbstractItemView.AnyKeyPressed
    AllEditTriggers = QAbstractItemView.AllEditTriggers

    # ---- Shadow (QFrame) ----
    Plain = QFrame.Plain
    Raised = QFrame.Raised
    Sunken = QFrame.Sunken

    # ---- Shape (QFrame) ----
    NoFrame = QFrame.NoFrame
    Box = QFrame.Box
    HLine = QFrame.HLine
    VLine = QFrame.VLine
    StyledPanel = QFrame.StyledPanel
    WinPanel = QFrame.WinPanel

    # ---- Connection type ----
    AutoConnection = Qt.AutoConnection
    DirectConnection = Qt.DirectConnection
    QueuedConnection = Qt.QueuedConnection
    BlockingQueuedConnection = Qt.BlockingQueuedConnection
    UniqueConnection = Qt.UniqueConnection

    # ---- Event types ----
    Timer = QEvent.Timer
    MouseButtonPress = QEvent.MouseButtonPress
    MouseButtonRelease = QEvent.MouseButtonRelease
    MouseButtonDblClick = QEvent.MouseButtonDblClick
    MouseMove = QEvent.MouseMove
    Resize = QEvent.Resize
    Paint = QEvent.Paint
    Show = QEvent.Show
    Hide = QEvent.Hide
    Close = QEvent.Close
    Enter = QEvent.Enter
    Leave = QEvent.Leave
    FocusIn = QEvent.FocusIn
    FocusOut = QEvent.FocusOut
    Wheel = QEvent.Wheel
    KeyPress = QEvent.KeyPress
    KeyRelease = QEvent.KeyRelease
    DragEnter = QEvent.DragEnter
    DragMove = QEvent.DragMove
    DragLeave = QEvent.DragLeave
    Drop = QEvent.Drop
    HoverEnter = QEvent.HoverEnter
    HoverLeave = QEvent.HoverLeave
    HoverMove = QEvent.HoverMove
    ChildAdded = QEvent.ChildAdded
    ChildRemoved = QEvent.ChildRemoved
    WindowDeactivate = QEvent.WindowDeactivate
    WindowActivate = QEvent.WindowActivate
    WindowStateChange = QEvent.WindowStateChange
    ContextMenu = QEvent.ContextMenu
    NonClientAreaMouseMove = QEvent.NonClientAreaMouseMove
    NonClientAreaMousePress = QEvent.NonClientAreaMousePress
    NonClientAreaMouseRelease = QEvent.NonClientAreaMouseRelease

    # ---- Item flags ----
    NoItemFlags = Qt.NoItemFlags
    ItemIsSelectable = Qt.ItemIsSelectable
    ItemIsEditable = Qt.ItemIsEditable
    ItemIsDragEnabled = Qt.ItemIsDragEnabled
    ItemIsDropEnabled = Qt.ItemIsDropEnabled
    ItemIsUserCheckable = Qt.ItemIsUserCheckable
    ItemIsEnabled = Qt.ItemIsEnabled
    ItemIsAutoTristate = Qt.ItemIsAutoTristate
    ItemIsTristate = Qt.ItemIsTristate
    ItemNeverHasChildren = Qt.ItemNeverHasChildren

    # ---- Sort order ----
    AscendingOrder = Qt.AscendingOrder
    DescendingOrder = Qt.DescendingOrder

    # ---- Match flags ----
    MatchExactly = Qt.MatchExactly
    MatchContains = Qt.MatchContains
    MatchStartsWith = Qt.MatchStartsWith
    MatchEndsWith = Qt.MatchEndsWith
    MatchRegExp = Qt.MatchRegExp
    MatchWildcard = Qt.MatchWildcard
    MatchFixedString = Qt.MatchFixedString
    MatchCaseSensitive = Qt.MatchCaseSensitive
    MatchRecursive = Qt.MatchRecursive
    MatchWrap = Qt.MatchWrap
    MatchReverse = Qt.MatchReverse

    # ---- Global color ----
    color0 = Qt.black
    color1 = Qt.white

    # ---- Key (Qt.Key) ----
    Key_Return = Qt.Key_Return
    Key_Enter = Qt.Key_Enter
    Key_Escape = Qt.Key_Escape
    Key_Tab = Qt.Key_Tab
    Key_Backspace = Qt.Key_Backspace
    Key_Space = Qt.Key_Space
    Key_F1 = Qt.Key_F1
    Key_F2 = Qt.Key_F2
    Key_F3 = Qt.Key_F3
    Key_F4 = Qt.Key_F4
    Key_F5 = Qt.Key_F5
    Key_F6 = Qt.Key_F6
    Key_F7 = Qt.Key_F7
    Key_F8 = Qt.Key_F8
    Key_F9 = Qt.Key_F9
    Key_F10 = Qt.Key_F10
    Key_F11 = Qt.Key_F11
    Key_F12 = Qt.Key_F12
    Key_0 = Qt.Key_0
    Key_1 = Qt.Key_1
    Key_2 = Qt.Key_2
    Key_3 = Qt.Key_3
    Key_4 = Qt.Key_4
    Key_5 = Qt.Key_5
    Key_6 = Qt.Key_6
    Key_7 = Qt.Key_7
    Key_8 = Qt.Key_8
    Key_9 = Qt.Key_9
    Key_A = Qt.Key_A
    Key_B = Qt.Key_B
    Key_C = Qt.Key_C
    Key_D = Qt.Key_D
    Key_E = Qt.Key_E
    Key_F = Qt.Key_F
    Key_G = Qt.Key_G
    Key_H = Qt.Key_H
    Key_I = Qt.Key_I
    Key_J = Qt.Key_J
    Key_K = Qt.Key_K
    Key_L = Qt.Key_L
    Key_M = Qt.Key_M
    Key_N = Qt.Key_N
    Key_O = Qt.Key_O
    Key_P = Qt.Key_P
    Key_Q = Qt.Key_Q
    Key_R = Qt.Key_R
    Key_S = Qt.Key_S
    Key_T = Qt.Key_T
    Key_U = Qt.Key_U
    Key_V = Qt.Key_V
    Key_W = Qt.Key_W
    Key_X = Qt.Key_X
    Key_Y = Qt.Key_Y
    Key_Z = Qt.Key_Z
    Key_Delete = Qt.Key_Delete
    Key_Home = Qt.Key_Home
    Key_End = Qt.Key_End
    Key_Up = Qt.Key_Up
    Key_Down = Qt.Key_Down
    Key_Left = Qt.Key_Left
    Key_Right = Qt.Key_Right
    Key_Insert = Qt.Key_Insert
    Key_PageUp = Qt.Key_PageUp
    Key_PageDown = Qt.Key_PageDown
    Key_Minus = Qt.Key_Minus
    Key_Plus = Qt.Key_Plus
    Key_Asterisk = Qt.Key_Asterisk
    Key_Slash = Qt.Key_Slash
    Key_Comma = Qt.Key_Comma
    Key_Period = Qt.Key_Period
    Key_Colon = Qt.Key_Colon
    Key_Semicolon = Qt.Key_Semicolon
    Key_QuoteLeft = Qt.Key_QuoteLeft
    Key_QuoteDbl = Qt.Key_QuoteDbl


# ============================================================
# QMessageBox.StandardButton 兼容
# PyQt6: QMessageBox.StandardButton.Ok
# PyQt5: QMessageBox.Ok
# ============================================================
class MB:
    Ok = QMessageBox.Ok
    Open = QMessageBox.Open
    Save = QMessageBox.Save
    Cancel = QMessageBox.Cancel
    Close = QMessageBox.Close
    Discard = QMessageBox.Discard
    Apply = QMessageBox.Apply
    Reset = QMessageBox.Reset
    Help = QMessageBox.Help
    Yes = QMessageBox.Yes
    No = QMessageBox.No
    Abort = QMessageBox.Abort
    Retry = QMessageBox.Retry
    Ignore = QMessageBox.Ignore
    NCancel = QMessageBox.Cancel
    NoButton = QMessageBox.NoButton

    @staticmethod
    def __members():
        """模拟 enum members"""
        return {k: v for k, v in MB.__dict__.items() if not k.startswith('_')}


# ============================================================
# QHeaderView.ResizeMode 兼容
# ============================================================
class ResizeMode:
    Interactive = QHeaderView.Interactive
    Fixed = QHeaderView.Fixed
    Stretch = QHeaderView.Stretch
    ResizeToContents = QHeaderView.ResizeToContents
    Custom = QHeaderView.Custom


# ============================================================
# QFont.Weight 兼容
# ============================================================
class Weight:
    Thin = QFont.Thin
    ExtraLight = QFont.ExtraLight
    Light = QFont.Light
    Normal = QFont.Normal
    Medium = QFont.Medium
    DemiBold = QFont.DemiBold
    Bold = QFont.Bold
    ExtraBold = QFont.ExtraBold
    Black = QFont.Black


# ============================================================
# QSizePolicy.Policy 兼容
# ============================================================
class Policy:
    Fixed = QSizePolicy.Fixed
    Minimum = QSizePolicy.Minimum
    Maximum = QSizePolicy.Maximum
    Preferred = QSizePolicy.Preferred
    Expanding = QSizePolicy.Expanding
    MinimumExpanding = QSizePolicy.MinimumExpanding
    Ignored = QSizePolicy.Ignored


# ============================================================
# QMovie.State 兼容
# ============================================================
class MovieState:
    NotRunning = QMovie.NotRunning
    Paused = QMovie.Paused
    Running = QMovie.Running


# ============================================================
# 注入枚举类到 Qt 和各控件的命名空间
# 使 Qt.AlignmentFlag.AlignCenter 这样的 PyQt6 写法在 PyQt5 下也能工作
# ============================================================

# Qt 枚举类
Qt.AlignmentFlag = QtCompat
Qt.WindowType = QtCompat
Qt.ItemDataRole = QtCompat
Qt.CheckState = QtCompat
Qt.KeyboardModifier = QtCompat
Qt.MouseButton = QtCompat
Qt.CursorShape = QtCompat
Qt.DropAction = QtCompat
Qt.Orientation = QtCompat
Qt.WidgetAttribute = QtCompat
Qt.WindowState = QtCompat
Qt.FocusPolicy = QtCompat
Qt.ContextMenuPolicy = QtCompat
Qt.ScrollBarPolicy = QtCompat
Qt.SelectionMode = QtCompat
Qt.Shadow = QtCompat
Qt.Shape = QtCompat
Qt.ConnectionType = QtCompat
Qt.ItemFlag = QtCompat
Qt.SortOrder = QtCompat
Qt.MatchFlag = QtCompat
Qt.EventType = QtCompat
Qt.InputMethodHint = QtCompat
Qt.ToolBarArea = QtCompat
Qt.Key = QtCompat

# QMessageBox 枚举类
QMessageBox.StandardButton = MB
QMessageBox.DialogCode = type('DialogCode', (), {
    'Accepted': QDialog.Accepted,
    'Rejected': QDialog.Rejected,
})

# QHeaderView 枚举类
QHeaderView.ResizeMode = ResizeMode

# QFont 枚举类
QFont.Weight = Weight

# QMovie 枚举类
QMovie.State = MovieState

# QSizePolicy 枚举类
QSizePolicy.Policy = Policy

# QLineEdit 枚举类
class EchoMode:
    Normal = QLineEdit.Normal
    NoEcho = QLineEdit.NoEcho
    Password = QLineEdit.Password
    PasswordEchoOnEdit = QLineEdit.PasswordEchoOnEdit
QLineEdit.EchoMode = EchoMode

# QAbstractItemView 枚举类 - SelectionMode
class SelectionMode_:
    NoSelection = QAbstractItemView.NoSelection
    SingleSelection = QAbstractItemView.SingleSelection
    MultiSelection = QAbstractItemView.MultiSelection
    ExtendedSelection = QAbstractItemView.ExtendedSelection
    ContiguousSelection = QAbstractItemView.ContiguousSelection
QAbstractItemView.SelectionMode = SelectionMode_

# QAbstractItemView 枚举类 - EditTrigger
class EditTrigger:
    NoEditTriggers = QAbstractItemView.NoEditTriggers
    CurrentChanged = QAbstractItemView.CurrentChanged
    DoubleClicked = QAbstractItemView.DoubleClicked
    SelectedClicked = QAbstractItemView.SelectedClicked
    EditKeyPressed = QAbstractItemView.EditKeyPressed
    AnyKeyPressed = QAbstractItemView.AnyKeyPressed
    AllEditTriggers = QAbstractItemView.AllEditTriggers
QAbstractItemView.EditTrigger = EditTrigger

# QDialog 枚举类
QDialog.DialogCode = type('DialogCode', (), {
    'Accepted': QDialog.Accepted,
    'Rejected': QDialog.Rejected,
})

# ============================================================
# QFontMetrics 兼容
# PyQt6 中有些方法名有变化，这里统一
# ============================================================
class QFontMetricsCompat(QFontMetrics):
    """QFontMetrics PyQt6 兼容包装"""
    def horizontalAdvance(self, *args):
        """PyQt6 的 horizontalAdvance -> PyQt5 的 width"""
        try:
            return self.width(*args)
        except Exception:
            return super().horizontalAdvance(*args) if hasattr(super(), 'horizontalAdvance') else 0

# ============================================================
# exec() 兼容
# PyQt6 使用 exec()，PyQt5 使用 exec_()（但 5.15.x 也支持 exec()）
# 为安全起见，确保 exec() 可用
# ============================================================
_original_dialog_exec = QDialog.exec
if not hasattr(QDialog, 'exec'):
    QDialog.exec = QDialog.exec_
# 确认 app.exec() 也可用
_original_app_exec = QApplication.exec
if not hasattr(QApplication, 'exec'):
    QApplication.exec = QApplication.exec_

# ============================================================
# 模块级声明 - 让 importlib 能够按子模块名导入
# ============================================================
# 当 main_win7.py 的 meta_path finder 做
#   import PyQt6.QtWidgets -> qt_compat.QtWidgets
# 时，需要 qt_compat.QtWidgets 作为子模块存在。
# 由于本文件既是 qt_compat 又是 qt_compat.QtWidgets/QtCore/QtGui 的代理，
# 我们通过 setattr 让 sys.modules 指向本模块即可。
