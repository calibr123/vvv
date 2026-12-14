"""Entry point for hosts whose launcher runs `python main.py`.

The real entry is `python -m bot`; this file exists only because a hosting panel
with a start-command field is often left on its default, and "python main.py"
then dies on a missing file instead of starting the panel. Everything else —
settings, database, collector, polling — is the same code.
"""

from __future__ import annotations

import asyncio

from bot.__main__ import main

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except SystemExit:
        raise
    except BaseException:  # noqa: BLE001 - a boot crash must be visible in the log
        import traceback

        traceback.print_exc()
        print("panel: boot failed, see the traceback above", flush=True)
        raise
