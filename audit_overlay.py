"""LEDAmbilight 2.x — окно результатов аудита кода.

Запуск:  python audit_overlay.py
Окно всегда остаётся поверх остальных окон. Слева — список находок,
справа — краткое объяснение и место в коде.
"""

from __future__ import annotations

import sys

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QTextBrowser, QVBoxLayout, QWidget,
)

FINDINGS = [
    # severity, status, file, title, explanation
    ("КРИТИЧНО", "ИСПРАВЛЕНО", "automation_widget.py:254",
     "Текст в поле значения ронял вкладку автоматизации",
     "Для правила «Запущено приложение» в trigger.value лежит chrome.exe, "
     "а код всегда делал float(value). После перезапуска вкладка не строилась, "
     "а переключение правила могло аварийно завершить процесс. Теперь значение "
     "приводится к числу только для аудио-триггера и с защитой."),

    ("КРИТИЧНО", "ИСПРАВЛЕНО", "telegram_bot.py:90,93,111,135",
     "Токен Telegram мог попасть в app.log и support-ZIP",
     "requests кладёт URL с /bot<token>/getUpdates в текст ошибки. Ошибки "
     "логировались как есть, а support bundle вырезал только IP/MAC. Теперь "
     "токен заменяется на ***, а support bundle дополнительно удаляет "
     "сохранённые секреты из логов."),

    ("ВЫСОКАЯ", "ИСПРАВЛЕНО", "telegram_bot.py:123",
     "Бот без chat_id принимал команды от любого чата",
     "Проверка if self.chat_id and ... при пустом chat_id пропускала всех. "
     "Теперь без chat_id бот не запускается и пишет причину."),

    ("ВЫСОКАЯ", "ИСПРАВЛЕНО", "scene_engine.py:175-191",
     "Переход между композициями не работал",
     "Использовался _switch_at от предыдущей смены, затем кадр сразу уходил "
     "в ветку сглаживания. Добавлено состояние перехода: _transition_from "
     "и _transition_start; transition_ms теперь реально растягивает переход."),

    ("ВЫСОКАЯ", "ИСПРАВЛЕНО", "scene_engine.py:176-187",
     "Смена led_count ломала рендер композиции",
     "Один SceneRenderer используется для основной ленты и дополнительного "
     "монитора с другим числом диодов. blend падал на разных shape, и _last "
     "навсегда оставался старой формы. Теперь при несовпадении shape состояние "
     "сбрасывается."),

    ("ВЫСОКАЯ", "ИСПРАВЛЕНО", "effects.py:267",
     "Неизвестный эффект заливал всю ленту белым",
     "EFFECTS.get(name) or EFFECTS['solid'] превращал опечатку/старый пресет "
     "в белый solid. Теперь неизвестный эффект даёт чёрный кадр, а не белую "
     "вспышку."),

    ("ВЫСОКАЯ", "ИСПРАВЛЕНО", "config.py:506-540",
     "Infinity/NaN в конфиге роняли запуск",
     "json.load принимает Infinity, int(float('inf')) бросал OverflowError "
     "мимо аварийного отката. _to_number теперь ловит OverflowError и проверяет "
     "finite."),

    ("ВЫСОКАЯ", "ИСПРАВЛЕНО", "composer_widget.py:420; automation_widget.py:473",
     "Дубли ID слоёв/композиций/правил",
     "ID строились из len()+1; после удаления и добавления появлялись дубли, "
     "правки уходили в чужой слой, удаление правила убирало все совпадения. "
     "Теперь UUID и удаление по identity."),

    ("ВЫСОКАЯ", "ИСПРАВЛЕНО", "gui.py:1099-1125; game_setup_panel.py:96",
     "Панель выбора игры показывалась только один раз",
     "close() без WA_DeleteOnClose не уничтожал панель, _game_panel оставался "
     "не-None и блокировал все следующие незнакомые игры. Добавлены "
     "WA_DeleteOnClose и явный сброс _game_panel."),

    ("ВЫСОКАЯ", "ИСПРАВЛЕНО", "gui.py:1157-1176, 6093",
     "Выход во время игры сохранял игровые настройки",
     "Снапшот «до игры» жил только в памяти, а audio/brightness/last_scene "
     "уже сохранялись. При выходе теперь вызывается _end_game_session(), "
     "затем принудительное сохранение конфига."),

    ("ВЫСОКАЯ", "ИСПРАВЛЕНО", "gui.py:5865",
     "Перезапуск писал .bat в cp1251",
     "cmd читает bat в OEM-кодировке; путь с кириллицей ломался, приложение "
     "уже завершилось. Теперь chcp 65001 и UTF-8."),

    ("ВЫСОКАЯ", "ИСПРАВЛЕНО", "telegram_bot.py:61-68,139; spotify_client.py:301-324",
     "Stop/start убивал новый цикл интеграции",
     "Старый поток после таймаута ставил _running=False и убивал только что "
     "запущенный новый. Теперь финальный статус ставится только если "
     "generation совпала."),

    ("ВЫСОКАЯ", "ИСПРАВЛЕНО", "gui.py:3096-3109",
     "Кнопки Spotify замораживали GUI",
     "_control выполнял requests с timeout 15 + poll + download прямо в "
     "GUI-потоке. Теперь управление и logout идут в фоновом потоке."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "effects.py:audio_bars",
     "Зеркальный спектр при нечётном числе диодов давал чёрный кадр",
     "При n=87 получалось 86 строк, render_effect считал shape неверным и "
     "возвращал нули. Теперь count=(n+1)//2 и массив дополняется/обрезается "
     "до ровно n."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "color_engine.py:238-265",
     "Ограничение по току занижало яркость втрое",
     "arr.sum()/255 считает три канала, а led_ma задан на диод целиком. "
     "Теперь делим на 3: белая лента 90×55 мА = 4950 мА, а не 14850."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "worker.py:_send_extra_pixels",
     "Дополнительная WLED-лента получала двойной offset",
     "Основной кадр уже содержал offset, а _send_extra_pixels добавлял его "
     "ещё раз и обрезал хвост. Теперь offset вырезается и добавляется один раз."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "worker.py:_adaptive_for_frame",
     "Кэш AdaptiveSampler не замечал изменения средних боксов",
     "Ключ содержал только первый/последний бокс; после правки HUD-маски "
     "средние области оставались старыми. Теперь ключ содержит все boxes."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "worker.py:_send_spectrum",
     "Спектроанализатор не работал без маппинга и терял offset",
     "Отправлялся только средний цвет. Теперь per-pixel кадр отправляется "
     "и без led_boxes, с limit_power и одним offset."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "gui.py:3269,3284",
     "QLabel обновлялся из фонового потока Windows/Telegram",
     "on_status вызывал set_windows_status напрямую из чужого потока. "
     "Добавлен pyqtSignal windows_status_changed; GUI обновляется в своём "
     "потоке."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "windows_notifications.py:88-114",
     "При включении приходили все старые уведомления",
     "Первый get_notifications_async отдавал весь Action Center. Первый пакет "
     "теперь только запоминается без вспышек; int(item.id) защищён."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "gui.py:1285-1312",
     "Автопауза включала захват после ручного стопа",
     "_auto_paused оставался True, и возвращение активности запускало захват. "
     "Теперь ручной старт/стоп сбрасывает флаг, а автопауза останавливает "
     "воркер напрямую."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "gui.py:897",
     "Триггер wled_lost не срабатывал",
     "GUI ждал слово «перестал», а worker эмитил «WLED не отвечает» или "
     "«Связь потеряна». Теперь проверяются все три маркера."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "gui.py:6656,7027",
     "Последнее изменение терялось при закрытии",
     "Дебаунс 300 мс не сбрасывался в closeEvent. Теперь таймер останавливается "
     "и конфиг сохраняется принудительно."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "game_mode.py:60-68",
     "Maximized-окно считалось игрой",
     "Покрытие 0.97 > 0.95 у обычного maximized-окна; добавлена проверка "
     "WS_CAPTION и SnippingTool/GameBar в ignore."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "audio_engine.py:280-286",
     "Поток звука умирал молча",
     "last_error никто не читал. Worker теперь раз в тик проверяет, что "
     "audio.is_running, и один раз emits error_occurred."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "audio_engine.py:149,266",
     "При 44.1 кГц FFT-полосы были сдвинуты",
     "Маски считались для 48 кГц. Добавлен _configure_rate(rate): частоты, "
     "маски и спектральные срезы пересчитываются под фактическую частоту."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "weather.py:133-137",
     "Один сбой сети стирал последний цвет погоды",
     "None перезаписывал хорошее значение. Теперь цвет обновляется только "
     "при успешном ответе."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "presets.py",
     "Импорт частичного пресета стирал остальные настройки",
     "Секции заменялись целиком. Теперь словари мержатся с текущим конфигом; "
     "маппинг проверяет strip_width, лимит диодов и NaN."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "support_bundle.py",
     "В support-ZIP уходили chat_id, city и hostname",
     "_REDACT_TOP не трогал вложенные поля. Добавлены chat_id/client_id/"
     "weather_city/host/device_name и удаление сохранённых токенов из логов."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "i18n.py, gui.py:2186",
     "В EN боковое меню и подсказки страниц оставались русскими",
     "Не было QListWidget в translate_widget, а PAGE_HELP ключевался по "
     "переведённому tabText. Добавлены перевод пунктов и стабильный список "
     "исходных заголовков."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "hotkeys.py:90",
     "Чекбокс показывал горячие клавиши включёнными при полном отказе",
     "_registered=True ставился даже если все RegisterHotKey вернули 0. "
     "Теперь флаг true только при хотя бы одном успехе."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "gui.py:4265",
     "Закрытие схемы не отменяло тест-развёртку",
     "TestPatternWindow теперь emits closed, GUI вызывает cancel_test_sweep."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "style.py",
     "В светлой теме цвет deviceMode перебивался тёмным правилом",
     "Удалён поздний QLabel#deviceMode из LIGHT_OVERRIDES; добавлено отдельное "
     "правило для тёмной темы."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "now_playing.py",
     "Без numpy цвет обложки молча не работал",
     "is_available теперь учитывает HAS_NUMPY."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "automation_widget.py:156",
     "Комбо типа действия не меняло действие",
     "Не был подключён currentIndexChanged. Добавлен _on_action_type, который "
     "заменяет type и поля действия."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "config.py:562-596",
     "Некоторые мусорные значения проходили sanitize",
     "Accent '#-12345' и capture_region-строка. Добавлены regex и проверка "
     "четырёх чисел."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "frame_analysis.py:152",
     "Маленький кадр давал NaN в HUD-карте",
     "При height<18 или width<32 reshape давал пустые клетки. Теперь update "
     "пропускает слишком маленькие кадры."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "remote.py:182-214",
     "Пульт был без авторизации и CSRF",
     "Ссылка пульта теперь содержит случайный token; без него страница, "
     "state и POST дают 403. POST дополнительно требует X-Led-Token, тело "
     "ограничено 64 КБ. Ссылку с токеном не публикуй."),

    ("СРЕДНЯЯ", "ОСТАЛОСЬ", "telegram_bot.py:90-135",
     "Старые токены остаются в уже существующем app.log",
     "Новые ошибки маскируются, support bundle вырезает токены, но строки, "
     "записанные до исправления, уже лежат в файле. Их можно удалить вручную "
     "или очистить лог."),

    ("СРЕДНЯЯ", "ОСТАЛОСЬ", "updater.py:83-129",
     "Автообновление не проверяет Authenticode",
     "SHA-256 берётся из того же ответа GitHub; подпись exe не проверяется. "
     "Финальный редирект теперь проверяется по allowlist, но это не подпись "
     "издателя. Остаточный риск цепочки поставки."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "spotify_client.py:241-253",
     "Мёртвый Spotify refresh_token повторялся вечно",
     "При invalid_grant/invalid_client токены удаляются, клиент останавливается "
     "и просит повторную авторизацию."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "windows_notifications.py:81-84",
     "При отказе Windows fallback не включался",
     "GUI ловит статус denied и переключается на монитор заголовка Telegram "
     "Desktop."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "composer_widget.py:501",
     "Маска «Список» была без редактора индексов",
     "Добавлено поле «Индексы» (1, 3, 5-8), значения сохраняются в mask.indices."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "automation_widget.py:258-434",
     "UI правил только первое условие правила",
     "Добавлен список условий с кнопками добавить/удалить; редактируется "
     "выбранное условие, остальные сохраняются."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "gui.py:1202-1228",
     "Для ignore-сессии печаталось «настройки восстановлены»",
     "Без снапшота теперь статус «Игровой режим завершён»."),

    ("СРЕДНЯЯ", "ИСПРАВЛЕНО", "audio_engine.py:305-320",
     "Короткий чанк не обновлял spectrum/beat",
     "Для не-CHUNK добавлен _update_spectrum_dynamic по фактическим частотам "
     "и вызов _detect_beat."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "room_view.py:68-120",
     "Комната синхронно декодировала пять FullHD JPEG",
     "QImageReader декодирует сразу в 1280 px, а при hide кадры освобождаются."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "gui.py:4834",
     "Фон ручной раскладки брался с primaryScreen",
     "Теперь _selected_screen() или primary."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "gui.py:6169",
     "Кнопки «К подключению/К ленте» не работали в EN",
     "_goto_tab сравнивает и исходный заголовок из _page_help_titles."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "gui.py:6943",
     "Красный цвет ошибки в статусе жил <650 мс",
     "Ошибка держит красный цвет 8 секунд через _error_until."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "updates.py:72-82",
     "version_tuple игнорировал prerelease",
     "Стабильная версия теперь новее того же номера с суффиксом; nightly-2026 "
     "не притворяется версией 2026."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "support_bundle.py:26",
     "Имена дополнительных лент не вырезались",
     "Для extra_wleds[].name добавлена отдельная редакция."),

    ("НИЗКАЯ", "ИСПРАВЛЕНО", "config.py",
     "Строковые bool-поля не приводились",
     "Добавлен _normalize_bools: 'false'/'no'/'off' становятся False."),
]


class Row(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._drag = None

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            self._drag = event.globalPos()

    def mouseMoveEvent(self, event):  # noqa: N802
        if self._drag is not None and event.buttons() & Qt.LeftButton:
            delta = event.globalPos() - self._drag
            self.window().move(self.window().pos() + delta)
            self._drag = event.globalPos()

    def mouseReleaseEvent(self, event):  # noqa: N802
        self._drag = None


class AuditOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("LEDAmbilight — аудит кода")
        self.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.resize(1120, 700)
        self.setStyleSheet("""
            QWidget { background: #12141a; color: #e8eaf0; font-family: 'Segoe UI'; }
            QListWidget { background: #090b0f; border: 1px solid #303642;
                          border-radius: 8px; padding: 4px; font-size: 12px; }
            QListWidget::item { padding: 7px 6px; border-radius: 5px; }
            QListWidget::item:selected { background: #2b6fd6; color: #fff; }
            QTextBrowser { background: #1a1d25; border: 1px solid #303642;
                           border-radius: 8px; padding: 12px; }
            QPushButton { background: #242936; border: 1px solid #3d4555;
                          border-radius: 6px; padding: 5px 12px; }
            QPushButton:hover { background: #303747; }
        """)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 10, 12, 10)
        header = Row()
        head = QHBoxLayout(header)
        title = QLabel("LEDAmbilight 2.x — аудит кода")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        head.addWidget(title)
        fixed = sum(1 for item in FINDINGS if item[1] == "ИСПРАВЛЕНО")
        head.addWidget(QLabel(f"исправлено {fixed} · осталось {len(FINDINGS)-fixed}"))
        head.addStretch()
        close = QPushButton("Закрыть")
        close.clicked.connect(self.close)
        head.addWidget(close)
        outer.addWidget(header)

        body = QHBoxLayout()
        self.list = QListWidget()
        self.list.setMinimumWidth(370)
        self.list.setMaximumWidth(460)
        for severity, status, location, title, explanation in FINDINGS:
            mark = "✓" if status == "ИСПРАВЛЕНО" else "!"
            item = QListWidgetItem(f"[{mark}] {severity} · {title}")
            item.setToolTip(f"{location}\n{status}")
            if severity == "КРИТИЧНО":
                item.setForeground(QColor("#ff7b72"))
            elif severity == "ВЫСОКАЯ":
                item.setForeground(QColor("#ffb86b"))
            elif status == "ОСТАЛОСЬ":
                item.setForeground(QColor("#c8a2ff"))
            self.list.addItem(item)
        self.detail = QTextBrowser()
        self.list.currentRowChanged.connect(self.show_detail)
        body.addWidget(self.list)
        body.addWidget(self.detail, 1)
        outer.addLayout(body)
        self.list.setCurrentRow(0)

    def show_detail(self, row):
        if row < 0 or row >= len(FINDINGS):
            return
        severity, status, location, title, explanation = FINDINGS[row]
        color = "#ff7b72" if severity == "КРИТИЧНО" else (
            "#ffb86b" if severity == "ВЫСОКАЯ" else "#8fb8ff"
        )
        self.detail.setHtml(
            f"<h2 style='color:{color}'>{title}</h2>"
            f"<p><b>{severity}</b> · <b>{status}</b><br>"
            f"<code>{location}</code></p>"
            f"<p style='line-height:1.5'>{explanation}</p>"
        )


def main():
    app = QApplication(sys.argv)
    window = AuditOverlay()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
