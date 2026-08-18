from pathlib import Path
import shutil


class SystemTools:
    """
    Utility methods for discovering external tools.
    """

    @staticmethod
    def find_ffmpeg() -> str | None:

        return shutil.which("ffmpeg")

    @staticmethod
    def find_deno() -> str | None:

        # -------------------------------------------------
        # 1. Buscar en PATH
        # -------------------------------------------------

        deno = shutil.which("deno")

        if deno:
            return deno

        # -------------------------------------------------
        # 2. Instalación estándar de Deno
        #
        #    C:\Users\<usuario>\.deno\bin\deno.exe
        # -------------------------------------------------

        deno_home = (
            Path.home()
            / ".deno"
            / "bin"
            / "deno.exe"
        )

        if deno_home.exists():

            return str(deno_home)

        # -------------------------------------------------
        # 3. Buscar instalación mediante WinGet
        # -------------------------------------------------

        winget_packages = (
            Path.home()
            / "AppData"
            / "Local"
            / "Microsoft"
            / "WinGet"
            / "Packages"
        )

        if winget_packages.exists():

            for exe in winget_packages.rglob(
                "deno.exe"
            ):

                return str(exe)

        # -------------------------------------------------
        # 4. No encontrado
        # -------------------------------------------------

        return None