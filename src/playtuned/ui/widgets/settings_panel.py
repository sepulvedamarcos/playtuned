"""Panel de configuración dentro de la app.

No es una ventana del sistema: es una capa que se dibuja encima del shell. La
diferencia importa porque un modal nativo bloquea el resto de la ventana y en
Linux depende del gestor de ventanas; esto se ve igual en Windows, macOS y
Linux porque lo dibuja Flutter.

El panel no sabe persistir nada: acumula un borrador y avisa cuando el usuario
guarda. Quien lo instancia decide cómo llevarlo al TOML.
"""

from __future__ import annotations

import contextlib

import flet as ft

from playtuned.bootstrap.settings import Settings
from playtuned.ui.theme import (
    GAP,
    SETTINGS_PANEL_WIDTH,
    THEME_MODE_LABELS,
    THEME_SEEDS,
    muted,
)


class SettingsPanel(ft.Stack):
    """Capa de ajustes con dos pestañas: Tema y Globales."""

    def __init__(
        self,
        *,
        on_close,
        on_save,
        on_browse,
        on_rescan,
        on_preview,
    ) -> None:
        super().__init__(expand=True)
        self._on_close = on_close
        self._on_save = on_save
        self._on_browse = on_browse
        self._on_rescan = on_rescan
        self._on_preview = on_preview

        self._roots: list[str] = []
        self._theme_mode = "dark"
        self._theme_seed = THEME_SEEDS[0]

        self._roots_column = ft.Column(key="settings-roots", spacing=4)
        self._input = ft.TextField(
            key="settings-root-input",
            hint_text="/ruta/a/tu/música",
            expand=True,
            dense=True,
            on_submit=lambda _: self._add_from_input(),
        )
        self._theme_dropdown = ft.Dropdown(
            key="settings-theme-mode",
            value=self._theme_mode,
            dense=True,
            options=[
                ft.DropdownOption(key=mode, text=label) for mode, label in THEME_MODE_LABELS.items()
            ],
            on_select=self._on_mode_changed,
        )
        self._seed_chips: dict[str, ft.Container] = {
            seed: _seed_chip(seed, selected=seed == self._theme_seed, on_click=self._pick_seed)
            for seed in THEME_SEEDS
        }

        self.controls = [self._backdrop(), self._side()]
        self._render_roots()

    # ------------------------------------------------------------------ estado

    def load(self, settings: Settings) -> None:
        """Copia la configuración vigente al borrador."""
        self._roots = [str(root) for root in settings.music_roots]
        self._theme_mode = settings.theme_mode
        self._theme_seed = settings.theme_seed
        self._theme_dropdown.value = self._theme_mode
        self._paint_seeds()
        self._render_roots()

    @property
    def draft(self) -> tuple[tuple[str, ...], str, str]:
        """(rutas, modo, semilla) tal como quedaron en el borrador."""
        return tuple(self._roots), self._theme_mode, self._theme_seed

    def add_root(self, path: str) -> None:
        path = path.strip()
        if not path or path in self._roots:
            return
        self._roots.append(path)
        self._render_roots()

    # --------------------------------------------------------------- internos

    def _backdrop(self) -> ft.Container:
        return ft.Container(
            key="settings-backdrop",
            expand=True,
            bgcolor=ft.Colors.with_opacity(0.45, ft.Colors.BLACK),
            on_click=lambda _: self._on_close(),
        )

    def _side(self) -> ft.Row:
        """Alinea el panel a la derecha y lo estira a todo el alto."""
        return ft.Row(
            expand=True,
            alignment=ft.MainAxisAlignment.END,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[self._panel()],
        )

    def _panel(self) -> ft.Container:
        return ft.Container(
            key="settings-panel",
            width=SETTINGS_PANEL_WIDTH,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            border_radius=ft.BorderRadius.only(top_left=16, bottom_left=16),
            padding=ft.Padding(left=20, top=16, right=20, bottom=16),
            content=ft.Column(
                expand=True,
                spacing=GAP,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text("Configuración", size=18, weight=ft.FontWeight.W_700),
                            ft.IconButton(
                                key="settings-close",
                                icon=ft.Icons.CLOSE,
                                tooltip="Cerrar",
                                on_click=lambda _: self._on_close(),
                            ),
                        ],
                    ),
                    _settings_tabs(
                        theme_view=self._theme_view(),
                        globals_view=self._globals_view(),
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.END,
                        spacing=8,
                        controls=[
                            ft.TextButton(
                                key="settings-cancel",
                                content=ft.Text("Cancelar"),
                                on_click=lambda _: self._on_close(),
                            ),
                            ft.FilledButton(
                                key="settings-save",
                                content=ft.Text("Guardar"),
                                on_click=lambda _: self._on_save(),
                            ),
                        ],
                    ),
                ],
            ),
        )

    def _theme_view(self) -> ft.Control:
        return ft.Column(
            expand=True,
            spacing=GAP,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Text("Modo de color", size=13, weight=ft.FontWeight.W_600),
                self._theme_dropdown,
                ft.Text(
                    "Se aplica al instante para que puedas verlo antes de guardar.",
                    size=11,
                    color=muted(0.6),
                ),
                ft.Divider(height=1),
                ft.Text("Color de acento", size=13, weight=ft.FontWeight.W_600),
                ft.Row(
                    spacing=10,
                    wrap=True,
                    controls=list(self._seed_chips.values()),
                ),
            ],
        )

    def _globals_view(self) -> ft.Control:
        return ft.Column(
            expand=True,
            spacing=GAP,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Text("Carpetas de la biblioteca", size=13, weight=ft.FontWeight.W_600),
                ft.Text(
                    "PlayTuned indexa estas carpetas y guarda de cuál viene cada pista.",
                    size=11,
                    color=muted(0.6),
                ),
                self._roots_column,
                ft.Row(
                    spacing=6,
                    controls=[
                        self._input,
                        ft.IconButton(
                            key="settings-browse",
                            icon=ft.Icons.FOLDER_OPEN,
                            tooltip="Elegir carpeta",
                            on_click=lambda _: self._on_browse(lambda path: self.add_root(path)),
                        ),
                        ft.FilledButton(
                            key="settings-add-root",
                            content=ft.Text("Agregar"),
                            on_click=lambda _: self._add_from_input(),
                        ),
                    ],
                ),
                ft.Divider(height=1),
                ft.Text(
                    "El barrido completo corre al arrancar y cada cierto tiempo. "
                    "Reescanear ahora sólo relee los archivos que cambiaron.",
                    size=11,
                    color=muted(0.6),
                ),
                ft.OutlinedButton(
                    key="settings-rescan",
                    content=ft.Text("Reescanear ahora"),
                    icon=ft.Icons.REFRESH,
                    on_click=lambda _: self._on_rescan(),
                ),
            ],
        )

    def _render_roots(self) -> None:
        if not self._roots:
            self._roots_column.controls = [
                ft.Text(
                    "Todavía no hay carpetas.",
                    key="settings-roots-empty",
                    size=12,
                    color=muted(0.6),
                )
            ]
        else:
            self._roots_column.controls = [
                _root_row(index, path, on_remove=self._remove_root)
                for index, path in enumerate(self._roots)
            ]
        _safe_update(self._roots_column)

    def _add_from_input(self) -> None:
        self.add_root(self._input.value or "")
        self._input.value = ""
        _safe_update(self._input)

    def _remove_root(self, index: int) -> None:
        if 0 <= index < len(self._roots):
            self._roots.pop(index)
            self._render_roots()

    def remove_root(self, index: int) -> None:
        """Quita una carpeta del borrador (público para el test y la UI)."""
        self._remove_root(index)

    def _on_mode_changed(self, event: ft.Event[ft.Dropdown]) -> None:
        self._theme_mode = event.control.value or self._theme_mode
        self._on_preview(self._theme_mode, self._theme_seed)

    def _pick_seed(self, seed: str) -> None:
        self._theme_seed = seed
        self._paint_seeds()
        self._on_preview(self._theme_mode, seed)

    def _paint_seeds(self) -> None:
        for seed, chip in self._seed_chips.items():
            chip.border = _chip_border(selected=seed == self._theme_seed)
            _safe_update(chip)


def _settings_tabs(*, theme_view: ft.Control, globals_view: ft.Control) -> ft.Tabs:
    return ft.Tabs(
        key="settings-tabs",
        length=2,
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=0,
            controls=[
                ft.TabBar(tabs=[ft.Tab(label="Tema"), ft.Tab(label="Globales")]),
                ft.TabBarView(expand=True, controls=[theme_view, globals_view]),
            ],
        ),
    )


def _root_row(index: int, path: str, *, on_remove) -> ft.Row:
    return ft.Row(
        key=f"settings-root-{index}",
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Icon(ft.Icons.FOLDER, size=18, color=muted(0.75)),
            ft.Text(path, expand=True, size=12, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            ft.IconButton(
                key=f"settings-remove-root-{index}",
                icon=ft.Icons.DELETE_OUTLINE,
                icon_size=18,
                tooltip="Quitar carpeta",
                on_click=lambda _, i=index: on_remove(i),
            ),
        ],
    )


def _seed_chip(seed: str, *, selected: bool, on_click) -> ft.Container:
    return ft.Container(
        key=f"settings-seed-{seed.lstrip('#')}",
        width=30,
        height=30,
        bgcolor=seed,
        border_radius=15,
        border=_chip_border(selected=selected),
        on_click=lambda _: on_click(seed),
    )


def _chip_border(*, selected: bool) -> ft.Border:
    color = ft.Colors.ON_SURFACE if selected else ft.Colors.with_opacity(0.0, ft.Colors.ON_SURFACE)
    width = 3 if selected else 0
    return ft.Border.all(width, color)


def _safe_update(control: ft.Control) -> None:
    """`update()` falla si el control todavía no está montado (tests)."""
    with contextlib.suppress(RuntimeError, AssertionError):
        control.update()
