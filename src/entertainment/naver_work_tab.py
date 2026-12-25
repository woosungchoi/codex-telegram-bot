"""Manage one task-created page in an already connected Playwright context."""

from playwright.sync_api import BrowserContext, Page


class NaverWorkTab:
    """Close the owned page unless unsaved work or a recovery notice needs it."""

    def __init__(self, context: BrowserContext):
        self._context = context
        self._page: Page | None = None
        self._preserve = False

    @property
    def page(self) -> Page:
        if self._page is None or self._page.is_closed():
            raise RuntimeError("The Naver work tab is not open")
        return self._page

    def __enter__(self) -> "NaverWorkTab":
        if self._page is not None:
            raise RuntimeError("Use one NaverWorkTab per work session")
        self._page = self._context.new_page()
        return self

    def preserve(self) -> None:
        """Call before editing or when a recovery notice needs to stay open."""
        self._preserve = True

    def saved(self) -> None:
        """Call after verifying the save response and exact remote draft."""
        self._preserve = False

    def __exit__(self, exc_type, exc, traceback) -> None:
        page = self._page
        if self._preserve or page is None or page.is_closed():
            return
        try:
            page.close()
        except Exception as cleanup_error:
            if exc is None:
                raise
            exc.add_note(f"Naver work tab cleanup failed: {cleanup_error}")
