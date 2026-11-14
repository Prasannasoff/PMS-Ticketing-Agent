
import os
import asyncio

from functools import partial
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright

from config.settings import AUTH_FILE
from browser.authentication import is_authenticated, login


class BrowserSession:

    def __init__(self, headless=True):

        self.headless = headless

        # All synchronous Playwright operations use this single thread.
        self.executor = ThreadPoolExecutor(max_workers=1)

        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

        self.initialized = False

    def _start(self):

        os.makedirs(os.path.dirname(AUTH_FILE), exist_ok=True)

        self.playwright = sync_playwright().start()

        self.browser = self.playwright.chromium.launch(
            headless=self.headless
        )

        if os.path.exists(AUTH_FILE):

            self.context = self.browser.new_context(
                storage_state=AUTH_FILE
            )

        else:

            self.context = self.browser.new_context()

        self.page = self.context.new_page()

        if not is_authenticated(self.page):

            print("PMS session expired. Logging in...")

            login(self.page)

            self.context.storage_state(
                path=AUTH_FILE
            )

            print("PMS session saved.")

        else:

            print("Existing PMS session is valid.")

        self.initialized = True

        print("Persistent PMS browser session initialized.")

    async def start(self):

        loop = asyncio.get_running_loop()

        await loop.run_in_executor(
            self.executor,
            self._start
        )

    def _execute(self, function, *args, **kwargs):

        if not self.initialized:

            raise RuntimeError(
                "Browser session is not initialized."
            )

        return function(
            self.page,
            *args,
            **kwargs
        )

    async def run(self, function, *args, **kwargs):

        loop = asyncio.get_running_loop()

        task = partial(
            self._execute,
            function,
            *args,
            **kwargs
        )

        return await loop.run_in_executor(
            self.executor,
            task
        )

    def _stop(self):

        try:

            if self.context:
                self.context.close()

            if self.browser:
                self.browser.close()

            if self.playwright:
                self.playwright.stop()

        finally:

            self.initialized = False

            print("PMS browser session closed.")

    async def close(self):

        if self.initialized:

            loop = asyncio.get_running_loop()

            await loop.run_in_executor(
                self.executor,
                self._stop
            )

        self.executor.shutdown(wait=True)
