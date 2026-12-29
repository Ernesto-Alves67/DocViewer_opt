from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence


UI_SHORTCUTS = (
    ("new_file", "New file", "Ctrl+N"),
    ("open_file", "Open file", "Ctrl+O"),
    ("save_file", "Save file", "Ctrl+S"),
    ("refresh_preview", "Refresh preview", "Ctrl+R"),
    ("swap_panels", "Swap editor and preview", "Ctrl+\\"),
    ("toggle_orientation", "Toggle panel orientation", "Ctrl+Q"),
)
EDITOR_SHORTCUTS = (
    ("duplicate_lines", "Duplicate lines", "Ctrl+D"),
    ("delete_lines", "Delete lines", "Ctrl+Shift+K"),
    ("bold", "Bold", "Ctrl+B"),
    ("italic", "Italic", "Ctrl+I"),
    ("code_block", "Code block", "Ctrl+Alt+C"),
)
SHORTCUT_GROUPS = {"Interface": UI_SHORTCUTS, "Text editor": EDITOR_SHORTCUTS}
SHORTCUTS = UI_SHORTCUTS + EDITOR_SHORTCUTS
DEFAULT_SHORTCUTS = {action_id: keys for action_id, title, keys in SHORTCUTS}


class ShortcutConflict(ValueError):
    def __init__(self, action_id):
        super().__init__(action_id)
        self.action_id = action_id


def normalize_shortcut(value):
    if not isinstance(value, str):
        raise ValueError("Enter a valid shortcut.")
    if not value.strip():
        return ""
    sequence = QKeySequence.fromString(value, QKeySequence.SequenceFormat.PortableText)
    if sequence.isEmpty() or sequence.count() != 1 or sequence[0].key() == Qt.Key.Key_unknown:
        raise ValueError("Use a single key combination.")
    combination = sequence[0]
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.MetaModifier
    function_key = Qt.Key.Key_F1 <= combination.key() <= Qt.Key.Key_F35
    if not combination.keyboardModifiers() & modifiers and not function_key:
        raise ValueError("Use Ctrl, Alt, Meta or a function key.")
    return sequence.toString(QKeySequence.SequenceFormat.PortableText)


def validate_shortcut(action_id, value, bindings):
    if action_id not in DEFAULT_SHORTCUTS:
        raise ValueError("Unknown shortcut action.")
    normalized = normalize_shortcut(value)
    if normalized:
        for other_id, other_keys in bindings.items():
            if other_id != action_id and other_keys == normalized:
                raise ShortcutConflict(other_id)
    return normalized


def normalize_bindings(bindings):
    normalized = {
        action_id: normalize_shortcut(bindings.get(action_id, default))
        for action_id, title, default in SHORTCUTS
    }
    for action_id, value in normalized.items():
        validate_shortcut(action_id, value, normalized)
    return normalized
