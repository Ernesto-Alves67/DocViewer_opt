"""Report completed startup milestones to the existing one-file splash."""
import sys


class StartupProgress:
    stages = (
        "Loading editor components", "Starting Qt", "Reading preferences",
        "Building the interface", "Opening the first tab",
        "Applying shortcuts and appearance", "Displaying the editor",
    )

    def __init__(self):
        self.completed = 0
        self.splash = None
        if getattr(sys, "frozen", False):
            try:
                import pyi_splash
            except ImportError:
                return
            if pyi_splash.is_alive():
                self.splash = pyi_splash

    def show_status(self):
        if self.splash is None:
            return
        if self.completed == 0:
            label = "Carregando componentes do editor"
        else:
            from config.translations import tr
            label = tr(self.stages[self.completed] if self.completed < len(self.stages) else "Editor ready")
        percent = round(100 * self.completed / len(self.stages))
        self.splash.update_text(f"DV_STAGE:{percent}:{label}")

    def advance(self):
        self.completed += 1
        self.show_status()

    def close(self):
        if self.splash is not None:
            self.splash.close()
